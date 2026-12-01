"""Normal-CFG reaching definitions for direct, nonescaping nonheap cells.

Every allocation resets its cell to zero. A store strongly replaces all
previous definitions. Join is set union. No exceptional entry or heap alias
claims. The result is a may relation within the represented normal CFG.
"""
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
import csv
import json
import sys

@dataclass(frozen=True, order=True)
class Event:
    block: int
    ordinal: int
    kind: str
    value: str

def solve(blocks, edges, events):
    if 0 not in blocks:
        raise ValueError("missing entry")
    succ=defaultdict(set)
    for a,b in edges:
        if a not in blocks or b not in blocks:
            raise ValueError("invalid CFG edge")
        succ[a].add(b)
    per=defaultdict(list)
    coords=set()
    for e in events:
        if e.block not in blocks or e.ordinal<0 or (e.block,e.ordinal) in coords or e.kind not in ('alloc','store','load'):
            raise ValueError("invalid memory event")
        coords.add((e.block,e.ordinal))
        per[e.block].append(e)
    for es in per.values():es.sort()
    incoming={0:set()}
    queue=deque([0])
    pairs=set()
    while queue:
        b=queue.popleft()
        state=incoming[b].copy()
        for e in per[b]:
            if e.kind in ('alloc','store'):
                state={e}
            else:
                pairs.update((d,e) for d in state)
        for t in succ[b]:
            if t not in incoming:
                incoming[t]=set(state);queue.append(t)
            elif not state<=incoming[t]:
                incoming[t].update(state);queue.append(t)
    return pairs

def run(root,out):
    def read(name):
        with (root/(name+".csv")).open(newline="") as f:return list(csv.DictReader(f))
    bs=defaultdict(set);cs=defaultdict(list);cells=defaultdict(list)
    for r in read("blocks"):bs[r["function_id"]].add(int(r["block"]))
    for r in read("cfg"):cs[r["function_id"]].append((int(r["src"]),int(r["dst"])))
    for r in read("memory_events"):
        cells[r["function_id"],r["cell"]].append(Event(int(r["block"]),int(r["ordinal"]),r["kind"],r["value"]))
    rows=set();flow=set();loads=set()
    for (fn,cell),events in cells.items():
        assert sum(e.kind=="alloc" for e in events)==1
        loads.update((fn,cell,e.block,e.ordinal) for e in events if e.kind=="load")
        for a,b in solve(bs[fn],cs[fn],events):
            rows.add((fn,cell,a.block,a.ordinal,a.kind,b.block,b.ordinal))
            if a.kind=="store":flow.add((a.value,b.value,"reaching_store_load",""))
    out.mkdir()
    def write(name,header,rows):
        with (out/name).open("w",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(header);w.writerows(sorted(rows))
    write("definitions.csv",["function_id","cell","def_block","def_ordinal","def_kind","load_block","load_ordinal"],rows)
    write("edges.csv",["src","dst","kind","callsite"],flow)
    summary={"cells":len(cells),"events":sum(map(len,cells.values())),"loads":len(loads),
             "definition_load_pairs":len(rows),"cross_block_pairs":sum(r[2]!=r[5] for r in rows),
             "zero_definition_pairs":sum(r[4]=="alloc" for r in rows),
             "loads_with_definition":len({(r[0],r[1],r[5],r[6]) for r in rows}),
             "value_edges":len(flow)}
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(json.dumps(summary))

if __name__=="__main__":run(Path(sys.argv[1]),Path(sys.argv[2]))
