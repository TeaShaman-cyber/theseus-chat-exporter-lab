"""Signed integer interval hulls over a bounded explicit SSA projection.

Opaque values are full machine ranges; no interprocedural memory or
correlation assumptions. Branch refinements only on normal acyclic CFGs.
Arithmetic uses mathematical integers before applying signed machine wrap.
"""
import argparse
import csv
import json
from collections import defaultdict, deque
from functools import lru_cache
from pathlib import Path


def machine_range(bits):
    return -(1 << (bits-1)), (1 << (bits-1))-1


def wrap_hull(lo, hi, bits):
    mn,mx=machine_range(bits)
    mod=1<<bits
    q1,q2=(lo-mn)//mod,(hi-mn)//mod
    if q1!=q2:
        return mn,mx
    return lo-q1*mod,hi-q2*mod


def arithmetic(op,a,b,bits):
    x,y=a;u,v=b
    if op=='add':
        lo,hi=x+u,y+v
    elif op=='sub':
        lo,hi=x-v,y-u
    elif op=='mul':
        z=[x*u,x*v,y*u,y*v];lo,hi=min(z),max(z)
    else:
        raise ValueError(op)
    mn,mx=machine_range(bits)
    return wrap_hull(lo,hi,bits),lo<mn or hi>mx


def reachable(adj, excluded=None):
    seen={0};queue=deque([0])
    while queue:
        a=queue.popleft()
        for b in adj[a]:
            if (a,b)!=excluded and b not in seen:
                seen.add(b);queue.append(b)
    return seen


def restrict(interval, op, k, truth):
    if not truth:
        op={'<':'>=','<=':'>','>':'<=','>=':'<','==':'!=','!=':'=='}[op]
    lo,hi=interval
    if op=='<': hi=min(hi,k-1)
    elif op=='<=': hi=min(hi,k)
    elif op=='>': lo=max(lo,k+1)
    elif op=='>=': lo=max(lo,k)
    elif op=='==': lo,hi=max(lo,k),min(hi,k)
    elif op=='!=':
        if lo==k:lo+=1
        elif hi==k:hi-=1
    return (lo,hi) if lo<=hi else None


def hull(parts):
    parts=[p for p in parts if p is not None]
    return (min(p[0] for p in parts),max(p[1] for p in parts)) if parts else None


def analyze_function(f):
    nodes=f['nodes'];adj=defaultdict(set);indeg={b:0 for b in f['blocks']}
    for a,b in f['cfg']:
        adj[a].add(b);indeg[b]+=1
    q=deque(b for b,d in indeg.items() if not d);visited=0
    while q:
        a=q.popleft();visited+=1
        for b in adj[a]:
            indeg[b]-=1
            if not indeg[b]:q.append(b)
    acyclic=visited==len(indeg)
    normal=reachable(adj)
    dominated=defaultdict(list);edge_guards=defaultdict(list)
    if acyclic:
        for g in f['guards']:
            if g['block'] not in normal or g['true']==g['false']:continue
            for truth,dst in [(True,g['true']),(False,g['false'])]:
                e=(g['block'],dst);condition=(g['value'],g['op'],int(g['literal']),truth)
                edge_guards[e].append(condition)
                for b in normal-reachable(adj,e):dominated[b].append(condition)

    def refine(v,r,guards):
        for value,op,k,truth in guards:
            if value==v and r is not None:r=restrict(r,op,k,truth)
        return r

    active=set()
    @lru_cache(maxsize=None)
    def value(v,block):
        n=nodes[v];top=machine_range(n['bits']);op=n['op'];args=n.get('args',[])
        if block not in normal:return top
        if (v,block) in active:return top
        active.add((v,block))
        try:
            if op=='const':r=(int(n['literal']),)*2
            elif op=='len':r=(0,top[1])
            elif op in ('add','sub','mul'):
                a,b=(value(x,n['block']) for x in args)
                r=arithmetic(op,a,b,n['bits'])[0] if a is not None and b is not None else None
            elif op=='convert':
                a=value(args[0],n['block'])
                r=wrap_hull(*a,n['bits']) if a is not None else None
            elif op=='phi':
                r=hull(refine(x,value(x,p),edge_guards[p,n['block']])
                       for x,p in zip(args,n['preds']) if p in normal)
            else:r=top
            return refine(v,r,dominated[block])
        finally:active.remove((v,block))

    operations=[]
    for v,n in nodes.items():
        if n['op'] not in ('add','sub','mul'):continue
        b=n['block'];a,c=(value(x,b) for x in n['args'])
        if b not in normal or a is None or c is None:
            continue
        r,overflow=arithmetic(n['op'],a,c,n['bits'])
        operations.append(dict(function=f['function'],value=v,block=b,ordinal=n.get('ordinal',-1),
                               line=n.get('line',0),bits=n['bits'],op=n['op'],type=n.get('type',''),
                               lhs_lo=a[0],lhs_hi=a[1],rhs_lo=c[0],rhs_hi=c[1],
                               lo=r[0],hi=r[1],may_wrap=overflow,acyclic=acyclic))
    sinks=[]
    for s in f['sinks']:
        r=value(s['value'],s['block'])
        if r is None:continue
        sinks.append(dict(function=f['function'],**s,bits=nodes[s['value']]['bits'],
                          lo=r[0],hi=r[1],normal_entry=s['block'] in normal,
                          acyclic=acyclic))
    return {'operations':operations,'sinks':sinks}


def run(source,out):
    fs=[json.loads(line) for line in source.read_text().splitlines()]
    result=[analyze_function(f) for f in fs]
    out.mkdir()
    ops=[r for f in result for r in f['operations']]
    sinks=[r for f in result for r in f['sinks']]
    for name,rows in [('operations',ops),('sinks',sinks)]:
        with (out/(name+'.csv')).open('w',newline='') as h:
            writer=csv.DictWriter(h,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(rows)
    summary=dict(functions=len(fs),operations=len(ops),may_wrap=sum(r['may_wrap'] for r in ops),
                 sinks=len(sinks),positive_sinks=sum(r['lo']>0 and r['normal_entry'] for r in sinks))
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();run(a.source,a.out)
