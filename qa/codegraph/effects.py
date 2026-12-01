"""Finite may-effect summaries; deliberately not a path-sensitive state analysis."""
import argparse
import collections
import hashlib
import json
import pathlib
import subprocess
import csv

# Exact typed API symbols, not substring guesses. Unlisted external calls remain opaque.
RULES = {
    "http_request": ["(*net/http.Client).Do"],
    "file_read": ["os.ReadFile", "os.Open", "(*os.File).Read"],
    "file_metadata": ["os.Stat", "(*os.File).Stat"],
    "file_write": ["os.WriteFile", "os.CreateTemp", "(*os.File).Write", "os.MkdirAll"],
    "file_rename": ["os.Rename"],
    "file_remove": ["os.Remove"],
    "file_close": ["(*os.File).Close"],
    "process_launch": ["(*os/exec.Cmd).Run", "(*os/exec.Cmd).Start"],
    "context_create": ["context.WithCancel", "context.WithTimeout"],
    "error_construct": ["fmt.Errorf", "errors.New"],
    "error_inspect": ["errors.As", "errors.Is", "(error).Error"],
}
LABELS = sorted([*RULES, "opaque_external", "unresolved_dispatch", "unmodeled_local"])
LOOKUP = {symbol: label for label, symbols in RULES.items() for symbol in symbols}
assert len(LOOKUP) == sum(map(len, RULES.values()))


def propagate(n, edges, seeds):
    reverse = [set() for _ in range(n)]
    for a,b in edges:
        if not (1 <= a <= n and 1 <= b <= n):
            raise ValueError("invalid graph endpoint")
        reverse[b-1].add(a-1)
    state = [0]*n
    queue = collections.deque()
    pending = set()
    for a,k in seeds:
        if not (1 <= a <= n and 0 <= k < len(LABELS)):
            raise ValueError("invalid seed")
        state[a-1] |= 1 << k
        if a-1 not in pending:
            queue.append(a-1)
            pending.add(a-1)
    updates = 0
    while queue:
        b = queue.popleft()
        pending.remove(b)
        for a in sorted(reverse[b]):
            new = state[a] | state[b]
            if new != state[a]:
                state[a] = new
                updates += 1
                if a not in pending:
                    queue.append(a)
                    pending.add(a)
    return state,updates


def query(db, sql):
    return json.loads(subprocess.check_output(["duckdb","-readonly","-json",str(db),"-c",sql],text=True))


def hash_state(state):
    return hashlib.sha256(",".join(map(str,state)).encode()).hexdigest()


def wolfram(n, edges, seeds, state, out):
    wl=lambda x:json.dumps(x,separators=(",",":")).replace("[","{").replace("]","}")
    code = ('n=NV;es=ED;ss=SE;start=ConstantArray[0,n];'
            'Scan[(start[[#[[1]]]]=BitOr[start[[#[[1]]]],2^#[[2]]])&,ss];'
            'advance[v_]:=Module[{w=v},Scan[(w[[#[[1]]]]=BitOr[w[[#[[1]]]],v[[#[[2]]]]])&,es];w];'
            'r=FixedPoint[advance,start];s=StringRiffle[ToString/@r,","];'
            'ExportString[<|"digest"->Hash[ByteArray[ToCharacterCode[s,"UTF-8"]],"SHA256","HexString"],"states"->r|>,"RawJSON"]'
            ).replace("NV",str(n)).replace("ED",wl(edges)).replace("SE",wl(seeds))
    raw=subprocess.check_output([str(pathlib.Path.home()/".local/bin/theseus-mcporter"),
        "call","wolfram.WolframLanguageEvaluator","code="+code,"--output","json"],text=True,timeout=100)
    out.write_text(raw)
    env=json.loads(raw)
    assert not env.get("isError"),env
    result=json.loads(json.loads(env["content"][0]["text"].split("=",1)[1].strip()))
    assert result=={"digest":hash_state(state),"states":state},result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("database",type=pathlib.Path)
    p.add_argument("output",type=pathlib.Path)
    p.add_argument("--wolfram",action="store_true")
    args=p.parse_args()
    args.output.mkdir()
    fs=query(args.database,"SELECT id FROM functions ORDER BY id")
    ids={f["id"]:i for i,f in enumerate(fs,1)}
    calls=query(args.database,"SELECT * FROM calls ORDER BY caller,block,ordinal")
    seeds=[]
    for c in calls:
        label=LOOKUP.get(c["callee"])
        if label:
            seeds.append((c,label))
        if c["resolution"] in ("interface","indirect"):
            seeds.append((c,"unresolved_dispatch"))
        elif c["resolution"]=="static_unmodeled":
            seeds.append((c,"unmodeled_local"))
        elif c["resolution"]=="static_external" and not label:
            seeds.append((c,"opaque_external"))
    # Seed classification is shared input, not an independent semantic oracle.
    with (args.output/"seeds.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["function_id","block","ordinal","effect","callee","path","line"])
        w.writerows((c["caller"],c["block"],c["ordinal"],label,c["callee"],c["path"],c["line"]) for c,label in seeds)
    numeric=sorted({(ids[c["caller"]],LABELS.index(label)) for c,label in seeds})
    results=[]
    summary={"labels":LABELS,"seed_callsites":len(seeds),"seed_facts":len(numeric),"layers":{}}
    for layer in ("static","possible"):
        where=" WHERE certainty='static'" if layer=="static" else ""
        edges=sorted({(ids[e["caller"]],ids[e["callee"]]) for e in query(args.database,"SELECT caller,callee FROM function_edges"+where)})
        states,updates=propagate(len(ids),edges,numeric)
        # Least solution cross-check via union of the seeds of all reachable callees.
        reach=query(args.database,f"SELECT root,node FROM {layer}_reach")
        expected=[0]*len(ids)
        direct=collections.defaultdict(int)
        for a,k in numeric:
            direct[a] |= 1<<k
        for r in reach:
            expected[ids[r["root"]]-1] |= direct[ids[r["node"]]]
        assert expected==states
        assert all(states[a-1] | states[b-1] == states[a-1] for a,b in edges)
        facts=[(layer,f["id"],label) for f,v in zip(fs,states) for k,label in enumerate(LABELS) if v & (1<<k)]
        results.extend(facts)
        summary["layers"][layer]={"facts":len(facts),"worklist_updates":updates,"digest":hash_state(states),
            "counts":dict(sorted(collections.Counter(r[2] for r in facts).items())),"wolfram":"NOT_RUN"}
        if args.wolfram:
            wolfram(len(ids),edges,numeric,states,args.output/(layer+"-wolfram.json"))
            summary["layers"][layer]["wolfram"]="MATCH"
    with (args.output/"effects.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["layer","function_id","effect"]);w.writerows(results)
    (args.output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary))

if __name__=="__main__":
    main()
