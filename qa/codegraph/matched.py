"""Finite callsite-matched value-flow summaries over explicit SSA provenance.

No dynamic calls, capture binding, heap effects or implicit control dependence.
A summary describes a possible value dependency, not an actual runtime path.
"""
from collections import defaultdict, deque
import argparse
import csv
import json
from pathlib import Path

class Graph:
    def __init__(self,nodes,edges):
        self.nodes=nodes
        self.local=defaultdict(set)
        self.arguments=defaultdict(list)
        self.returns=defaultdict(list)
        self.params=sorted(n for n in nodes if n.rsplit('|',1)[1].startswith('p:'))
        self.return_nodes={n for n in nodes if n.rsplit('|',1)[1].startswith('r:')}
        for a,b,kind,site in edges:
            if a not in nodes or b not in nodes:
                raise ValueError("missing endpoint")
            if kind=='call_argument':
                self.arguments[site].append((a,b))
            elif kind=='call_return':
                self.returns[site].append((a,b))
            elif kind!='capture':
                if nodes[a]!=nodes[b]:
                    raise ValueError("nonlocal local edge")
                self.local[a].add(b)
        for site in self.arguments.keys() & self.returns.keys():
            if len({nodes[b] for a,b in self.arguments[site]} | {nodes[a] for a,b in self.returns[site]})!=1:
                raise ValueError("mixed callee at static callsite")
            if len({nodes[a] for a,b in self.arguments[site]} | {nodes[b] for a,b in self.returns[site]})!=1:
                raise ValueError("mixed caller at static callsite")

def reachable(adj,root):
    seen={root}
    queue=deque([root])
    while queue:
        for v in adj.get(queue.popleft(),set())-seen:
            seen.add(v);queue.append(v)
    return seen

def summarize(g):
    local=defaultdict(set,{a:set(bs) for a,bs in g.local.items()})
    pairs=set()
    shortcuts=set()
    while True:
        new={(p,r) for p in g.params for r in reachable(local,p) & g.return_nodes}
        assert pairs <= new
        added={(a,b,site) for site,args in g.arguments.items()
               for a,p in args for r,b in g.returns.get(site,[]) if (p,r) in new}
        assert shortcuts <= added
        if new==pairs and added==shortcuts:
            return new,added,local
        pairs,shortcuts=new,added
        for a,b,_ in shortcuts:
            local[a].add(b)

def explicit_pairs(g, roots, targets, budget=2_000_000):
    """Independent push/pop traversal; refuse to claim parity if budget exceeded."""
    push=defaultdict(list);pop=defaultdict(list)
    for site,args in g.arguments.items():
        for a,b in args: push[a].append((site,b))
    for site,rets in g.returns.items():
        for a,b in rets: pop[a].append((site,b))
    results=set()
    states=0
    for p in roots:
        seen={(p,())};todo=deque(seen)
        while todo:
            u,stack=todo.popleft();states+=1
            if states>budget: raise RuntimeError("explicit matched traversal budget exceeded")
            if not stack and u in targets:results.add((p,u))
            next_states=[(v,stack) for v in g.local.get(u,())]
            next_states.extend((v,stack+(site,)) for site,v in push[u])
            if stack:
                next_states.extend((v,stack[:-1]) for site,v in pop[u] if site==stack[-1])
            for state in next_states:
                if state not in seen:seen.add(state);todo.append(state)
    return results

def explicit_returns(g, budget=2_000_000):
    return explicit_pairs(g,g.params,g.return_nodes,budget)

def run(root,out,extra_edges=None):
    def rows(name):
        with (root/(name+".csv")).open(newline="") as f:return list(csv.DictReader(f))
    nodes={r["id"]:r["function_id"] for r in rows("provenance_nodes")}
    edges=rows("provenance_edges")
    if extra_edges is not None:
        with extra_edges.open(newline="") as f:edges.extend(csv.DictReader(f))
    g=Graph(nodes,[(r["src"],r["dst"],r["kind"],r["callsite"]) for r in edges])
    pairs,shortcuts,local=summarize(g)
    assert pairs==explicit_returns(g)
    flat=defaultdict(set,{a:set(bs) for a,bs in g.local.items()})
    for rel in (g.arguments,g.returns):
        for edges in rel.values():
            for a,b in edges:flat[a].add(b)
    # Compare same-function call-result destinations for actual argument origins.
    targets=defaultdict(set)
    origins=defaultdict(set)
    for site,rets in g.returns.items():
        for _,b in rets:targets[nodes[b]].add(b)
    for site,args in g.arguments.items():
        for a,_ in args:origins[nodes[a]].add(a)
    plain=set();matched=set()
    for f,aa in origins.items():
        for a in aa:
            plain.update((a,b) for b in reachable(flat,a)&targets[f])
            matched.update((a,b) for b in reachable(local,a)&targets[f])
    assert matched <= plain
    direct=explicit_pairs(g,sorted(set().union(*origins.values())),set().union(*targets.values()))
    assert matched=={(a,b) for a,b in direct if nodes[a]==nodes[b]}
    def write(name,header,rows):
        with (out/name).open("w",newline="") as f:
            w=csv.writer(f);w.writerow(header);w.writerows(sorted(rows))
    out.mkdir()
    write("summaries.csv",["parameter","return_slot"],pairs)
    write("shortcuts.csv",["src","dst","callsite"],shortcuts)
    write("unmatched_only.csv",["src","dst"],plain-matched)
    write("matched_pairs.csv",["src","dst"],matched)
    result={"parameters":len(g.params),"summaries":len(pairs),"shortcuts":len(shortcuts),
            "flat_pairs":len(plain),"matched_pairs":len(matched),"unmatched_only":len(plain-matched),
            "explicit_stack_parity":True,"explicit_argument_pair_parity":True}
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--extra-edges",type=Path)
    args=p.parse_args();run(args.root,args.out,args.extra_edges)
