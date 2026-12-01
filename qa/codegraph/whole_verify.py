"""Cross-check full function graph in DuckDB, Python and optionally Wolfram."""
import argparse
import collections
import hashlib
import json
import pathlib
import subprocess


def closure(n, edges):
    adj = collections.defaultdict(set)
    for a,b in edges:
        assert 1 <= a <= n and 1 <= b <= n
        adj[a].add(b)
    rows, witnesses = [], []
    for root in range(1,n+1):
        seen={root}
        queue=collections.deque([root])
        witness=[]
        while queue:
            a=queue.popleft()
            for b in sorted(adj[a]-seen):
                seen.add(b)
                queue.append(b)
                witness.append((a,b))
        rows.append(sorted(seen))
        witnesses.append(witness)
    return rows,witnesses


def digest(rows):
    canonical=";".join(",".join(map(str,r)) for r in rows)
    return hashlib.sha256(canonical.encode()).hexdigest()


def components(rows):
    remaining=set(range(1,len(rows)+1))
    groups=[]
    while remaining:
        a=min(remaining)
        group=[b for b in rows[a-1] if a in rows[b-1]]
        groups.append(group)
        remaining.difference_update(group)
    return groups


def wolfram(n, edges, rows, out):
    # Public-source-derived integer vertices/edges only; no source or credentials.
    wl=lambda x:json.dumps(x,separators=(",",":")).replace("[","{").replace("]","}")
    code=("g=Graph[Range[NVERT],DirectedEdge@@@EDGES];"
          "r=Table[Sort[VertexOutComponent[g,i]],{i,NVERT}];"
          's=StringRiffle[(StringRiffle[ToString/@#,","]&)/@r,";"];'
          'ExportString[<|"control"->Hash[ByteArray[{97,98,99}],"SHA256","HexString"],'
          '"digest"->Hash[ByteArray[ToCharacterCode[s,"UTF-8"]],"SHA256","HexString"],'
          '"counts"->(Length/@r),"vertices"->VertexCount[g],"edges"->EdgeCount[g],'
          '"components"->Gather[Range[NVERT],MemberQ[r[[#1]],#2]&&MemberQ[r[[#2]],#1]&]|>,"RawJSON"]')
    code=code.replace("EDGES",wl(edges)).replace("NVERT",str(n))
    (out/"verify.wl").write_text(code+"\n")
    raw=subprocess.check_output([str(pathlib.Path.home()/".local/bin/theseus-mcporter"),
        "call","wolfram.WolframLanguageEvaluator","code="+code,"--output","json"],text=True,timeout=100)
    (out/"wolfram-receipt.json").write_text(raw)
    env=json.loads(raw)
    assert not env.get("isError"),env
    texts=[r["text"] for r in env["content"] if r.get("type")=="text"]
    assert len(texts)==1,texts
    result=json.loads(json.loads(texts[0].split("=",1)[1].strip()))
    assert result["control"]==hashlib.sha256(b"abc").hexdigest()
    assert result["digest"]==digest(rows),result
    assert result["counts"]==list(map(len,rows))
    assert result["vertices"]==n and result["edges"]==len(edges)
    assert result["components"]==components(rows)
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("database",type=pathlib.Path)
    p.add_argument("output",type=pathlib.Path)
    p.add_argument("--wolfram",action="store_true")
    args=p.parse_args()
    args.output.mkdir()
    def sql(q):
        return json.loads(subprocess.check_output(["duckdb","-readonly","-json",str(args.database),"-c",q],text=True))
    functions=sql("SELECT id,name,path,line,crap,fan_in,command_roots FROM global_risk ORDER BY id")
    ids={f["id"]:i for i,f in enumerate(functions,1)}
    n=len(ids)
    assert n==len(functions)
    result={"functions":functions}
    for graph,table in (("static","static_reach"),("possible","possible_reach")):
        condition=" WHERE certainty='static'" if graph=="static" else ""
        edges=sorted({(ids[x["caller"]],ids[x["callee"]]) for x in sql("SELECT caller,callee FROM function_edges"+condition)})
        rows,witnesses=closure(n,edges)
        pairs=sorted((ids[x["root"]],ids[x["node"]]) for x in sql("SELECT root,node FROM "+table))
        assert pairs==[(i,j) for i,r in enumerate(rows,1) for j in r]
        groups=components(rows)
        sub=args.output/graph
        sub.mkdir()
        certificate={"edges":edges,"rows":rows,"witnesses":witnesses,"vertices":n}
        (sub/"certificate.json").write_text(json.dumps(certificate,separators=(",",":"))+"\n")
        result[graph]={"edges":len(edges),"pairs":len(pairs),"digest":digest(rows),"components":groups,
            "wolfram":"NOT_RUN"}
        if args.wolfram:
            wolfram(n,edges,rows,sub)
            result[graph]["wolfram"]="MATCH"
        print(graph,"vertices",n,"edges",len(edges),"reachable_pairs",len(pairs),
              "SCCs",len(groups),"nontrivial",sum(len(c)>1 for c in groups),
              "Wolfram",result[graph]["wolfram"],flush=True)
    (args.output/"summary.json").write_text(json.dumps(result,indent=2)+"\n")

if __name__=="__main__":
    main()
