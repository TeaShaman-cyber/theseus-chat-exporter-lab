"""Independent graph algorithms on finite, unit-weight function graphs."""
import argparse
import collections
import csv
import hashlib
import heapq
import json
import pathlib
import subprocess


def adjacency(n, edges):
    adj=[set() for _ in range(n+1)]
    for a,b in edges:
        if not (1<=a<=n and 1<=b<=n):
            raise ValueError("invalid graph endpoint")
        adj[a].add(b)
    return [sorted(a) for a in adj]


def bfs(n, edges, root):
    adj=adjacency(n,edges)
    d=[-1]*(n+1)
    d[root]=0
    parent={}
    queue=collections.deque([root])
    while queue:
        a=queue.popleft()
        for b in adj[a]:
            if d[b]<0:
                d[b]=d[a]+1
                parent[b]=a
                queue.append(b)
    return d[1:],parent


def floyd_warshall(n,edges):
    adjacency(n,edges)
    inf=n+1
    d=[[inf]*n for _ in range(n)]
    for i in range(n):
        d[i][i]=0
    for a,b in edges:
        d[a-1][b-1]=min(d[a-1][b-1],1)
    for k in range(n):
        for i in range(n):
            if d[i][k]==inf:
                continue
            for j in range(n):
                d[i][j]=min(d[i][j],d[i][k]+d[k][j])
    return [[-1 if v==inf else v for v in r] for r in d]


def kosaraju(n,edges):
    adj=adjacency(n,edges)
    rev=adjacency(n,[(b,a) for a,b in edges])
    seen=set()
    finish=[]
    for root in range(1,n+1):
        if root in seen:
            continue
        seen.add(root)
        stack=[(root,iter(adj[root]))]
        while stack:
            a,it=stack[-1]
            b=next(it,None)
            if b is None:
                finish.append(a)
                stack.pop()
            elif b not in seen:
                seen.add(b)
                stack.append((b,iter(adj[b])))
    seen.clear()
    groups=[]
    for root in reversed(finish):
        if root in seen:
            continue
        group=[]
        stack=[root]
        seen.add(root)
        while stack:
            a=stack.pop()
            group.append(a)
            for b in rev[a]:
                if b not in seen:
                    seen.add(b)
                    stack.append(b)
        groups.append(sorted(group))
    return sorted(groups)


def analyze(n,edges):
    adj=adjacency(n,edges)
    distances=[]
    parents=[]
    for a in range(1,n+1):
        d,p=bfs(n,edges,a)
        assert d[a-1]==0
        for b in range(1,n+1):
            if b!=a and d[b-1]>=0:
                assert b in p and b in adj[p[b]] and d[p[b]-1]+1==d[b-1]
            if d[b-1]>=0:
                assert all(0<=d[c-1]<=d[b-1]+1 for c in adj[b])
        distances.append(d)
        parents.append(p)
    assert distances==floyd_warshall(n,edges)
    groups=kosaraju(n,edges)
    assert groups==[ [b for b in range(1,n+1) if distances[a-1][b-1]>=0 and distances[b-1][a-1]>=0] for a in range(1,n+1) if not any(distances[a-1][b-1]>=0 and distances[b-1][a-1]>=0 for b in range(1,a))]
    comp={v:i for i,g in enumerate(groups,1) for v in g}
    condensed=sorted({(comp[a],comp[b]) for a,b in edges if comp[a]!=comp[b]})
    cadj=adjacency(len(groups),condensed)
    indegree=[0]*(len(groups)+1)
    for a,b in condensed:
        indegree[b]+=1
    ready=[i for i in range(1,len(groups)+1) if indegree[i]==0]
    heapq.heapify(ready)
    order=[]
    while ready:
        a=heapq.heappop(ready)
        order.append(a)
        for b in cadj[a]:
            indegree[b]-=1
            if indegree[b]==0:
                heapq.heappush(ready,b)
    assert len(order)==len(groups)
    return {"distances":distances,"parents":parents,"components":groups,
            "condensation_edges":[list(e) for e in condensed],"topological_order":order}


def digest(d):
    return hashlib.sha256(";".join(",".join(map(str,row)) for row in d).encode()).hexdigest()


def verify_wolfram(n,edges,d,output):
    pairs="{"+",".join("{%d,%d}"%(a,b) for a,b in edges)+"}"
    code=f'g=Graph[Range[{n}],DirectedEdge@@@{pairs}];d=GraphDistanceMatrix[g]/.Infinity->-1;s=StringRiffle[(StringRiffle[ToString/@#,","]&)/@d,";"];ExportString[<|"digest"->Hash[ByteArray[ToCharacterCode[s,"UTF-8"]],"SHA256","HexString"],"vertices"->VertexCount[g],"edges"->EdgeCount[g]|>,"RawJSON"]'
    raw=subprocess.check_output([str(pathlib.Path.home()/".local/bin/theseus-mcporter"),"call","wolfram.WolframLanguageEvaluator","code="+code,"--output","json"],text=True,timeout=100)
    output.write_text(raw)
    env=json.loads(raw)
    assert not env.get("isError"),env
    result=json.loads(json.loads(env["content"][0]["text"].split("=",1)[1].strip()))
    assert result=={"digest":digest(d),"vertices":n,"edges":len(edges)},result
    return result


def path(parents,a,b):
    if a==b:
        return [a]
    p=parents[a-1]
    if b not in p:
        return []
    route=[b]
    while route[-1]!=a:
        route.append(p[route[-1]])
    return list(reversed(route))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("evidence",type=pathlib.Path)
    p.add_argument("output",type=pathlib.Path)
    p.add_argument("--wolfram",action="store_true")
    args=p.parse_args()
    args.output.mkdir()
    summary=json.loads((args.evidence/"summary.json").read_text())
    functions=summary["functions"]
    results={}
    distances=[]
    membership=[]
    condensation=[]
    for layer in ("static","possible"):
        c=json.loads((args.evidence/layer/"certificate.json").read_text())
        n=c["vertices"]
        edges=c["edges"]
        r=analyze(n,edges)
        assert [[i for i,v in enumerate(row,1) if v>=0] for row in r["distances"]]==c["rows"]
        assert r["components"]==summary[layer]["components"]
        distances.extend((layer,functions[a-1]["id"],functions[b-1]["id"],d,
                          functions[r["parents"][a-1][b]-1]["id"] if b in r["parents"][a-1] else "")
                         for a,row in enumerate(r["distances"],1) for b,d in enumerate(row,1))
        membership.extend((layer,functions[v-1]["id"],i) for i,g in enumerate(r["components"],1) for v in g)
        ranks={c:i for i,c in enumerate(r["topological_order"],1)}
        condensation.extend((layer,a,b,ranks[a],ranks[b]) for a,b in r["condensation_edges"])
        (args.output/(layer+"-algorithms.json")).write_text(json.dumps(r,separators=(",",":"))+"\n")
        receipt={"vertices":n,"distance_pairs":n*n,"reachable_pairs":sum(v>=0 for row in r["distances"] for v in row),
                 "diameter_of_reachable_pairs":max(max(row) for row in r["distances"]),"distance_sha256":digest(r["distances"]),
                 "components":len(r["components"]),"condensation_edges":len(r["condensation_edges"]),"wolfram":"NOT_RUN"}
        if args.wolfram:
            verify_wolfram(n,edges,r["distances"],args.output/(layer+"-wolfram.json"))
            receipt["wolfram"]="MATCH"
        roots=[i for i,f in enumerate(functions,1) if f["command_roots"] and f["name"].startswith("run") and "$" not in f["id"] and "/cmd." in f["id"]]
        targets=[i for i,f in enumerate(functions,1) if f["name"] in ("errorTypeForCode","Load","RetryAfter","writeCache","ChatCompletionStream")]
        receipt["witnesses"]=[[functions[v-1]["id"] for v in path(r["parents"],a,b)] for a in roots for b in targets if r["distances"][a-1][b-1]>=0]
        receipt["nontrivial_components"]=[[functions[v-1]["id"] for v in g] for g in r["components"] if len(g)>1]
        results[layer]=receipt
        print(layer,json.dumps({k:v for k,v in receipt.items() if k!="witnesses"}))
    for name,header,rows in (
        ("distances",("layer","root","node","distance","predecessor"),distances),
        ("membership",("layer","function_id","component"),membership),
        ("condensation",("layer","src","dst","src_rank","dst_rank"),condensation)):
        with (args.output/(name+".csv")).open("w",newline="") as file:
            writer=csv.writer(file)
            writer.writerow(header)
            writer.writerows(rows)
    (args.output/"summary.json").write_text(json.dumps(results,indent=2)+"\n")

if __name__=="__main__":
    main()
