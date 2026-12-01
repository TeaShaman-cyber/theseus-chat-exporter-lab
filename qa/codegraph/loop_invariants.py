"""Inductive bounds for direct signed unit-step SSA recurrences.

Only normal CFG and exact numeric guards. Split edges into vertices so
ordinary dominators prove that a guard is mandatory, including the final
latch edge. No loop unrolling, heap, exceptional entry or general solver.
"""
import csv
import json
import sys
from collections import defaultdict, deque
from pathlib import Path

def dom(start, edges):
    succ=defaultdict(set);pred=defaultdict(set)
    for a,b in edges:succ[a].add(b);pred[b].add(a)
    seen={start};todo=deque([start])
    while todo:
        for v in succ[todo.popleft()]-seen:seen.add(v);todo.append(v)
    d={v:({v} if v==start else set(seen)) for v in seen}
    changed=True
    while changed:
        changed=False
        for v in seen-{start}:
            new={v}|set.intersection(*(d[p] for p in pred[v]&seen))
            if new!=d[v]:d[v]=new;changed=True
    return d

def signed(bits):return -(1<<(bits-1)),(1<<(bits-1))-1

def constant(nodes,v):
    n=nodes[v]
    return int(n['literal']) if n['op']=='const' else None

def unit(nodes,v,phi):
    n=nodes[v]
    return (n['op']=='add' and n['bits']==nodes[phi]['bits'] and len(n['args'])==2
            and any(a==phi and constant(nodes,b)==1 and nodes[b]['bits']==n['bits']
                    for a,b in (n['args'],n['args'][::-1])))

def bounds(f):
    """Normalized upper bounds on an SSA value when an exact edge is taken."""
    nodes=f['nodes'];edges=set(map(tuple,f['cfg']))
    for g in f['guards']:
        for op,t in ((g['op'],g['true']),({'<':'>=','<=':'>','>':'<=','>=':'<','==':'!=','!=':'=='}[g['op']],g['false'])):
            if g['true']==g['false'] or (g['block'],t) not in edges:continue
            if op in ('<','<=','=='):
                yield dict(edge=[g['block'],t],value=g['value'],upper=int(g['literal'])-(op=='<'),kind='literal')
    for g in f.get('relations',[]):
        for op,t in ((g['op'],g['true']),({'<':'>=','<=':'>','>':'<=','>=':'<','==':'!=','!=':'=='}[g['op']],g['false'])):
            if g['true']==g['false'] or (g['block'],t) not in edges:continue
            for v,w,o in ((g['left'],g['right'],op),(g['right'],g['left'],{'<':'>','<=':'>=','>':'<','>=':'<=','==':'==','!=':'!='}[op])):
                if o not in ('<','<=','==') or v==w:continue
                if nodes[v]['bits']!=nodes[w]['bits']:continue
                k=constant(nodes,w)
                if k is None:k=signed(nodes[w]['bits'])[1]
                yield dict(edge=[g['block'],t],value=v,upper=k-(o=='<'),kind='relation',bound=w)

def edge_vertex(a,b):return ('edge',a,b)

def certify(f):
    ns=f['nodes'];cfg=set(map(tuple,f['cfg']));d=dom(0,cfg)
    all_bounds=list(bounds(f));certs=[]
    for p,pn in sorted(ns.items()):
        if pn['op']!='phi' or pn['block']==0 or pn['block'] not in d:continue
        h=pn['block'];bits=pn['bits'];mn,mx=signed(bits)
        preds=pn['preds'];args=pn['args']
        if len(preds)!=len(set(preds)) or set(preds)!={a for a,b in cfg if b==h}:continue
        if any(a not in d for a in preds):continue
        bases=[];latches=[]
        for pred,a in zip(preds,args):
            if h in d[pred]:latches.append((pred,a))
            else:bases.append((pred,a))
        if not bases or not latches:continue
        if any(constant(ns,a) is None or ns[a]['bits']!=bits for _,a in bases):continue
        if any(not unit(ns,a,p) for _,a in latches):continue
        base=[constant(ns,a) for _,a in bases]
        if any(not mn<=x<=mx for x in base):continue
        split=[]
        for a,b in cfg:
            e=edge_vertex(a,b);split.append((a,e))
            if b!=h:split.append((e,b))
        ld=dom(h,split)
        def best(v,target,after=None):
            opts=[g for g in all_bounds if g['value']==v and edge_vertex(*g['edge']) in ld.get(target,set())
                  and (after is None or after in ld.get(g['edge'][0],set()))]
            return min(opts,key=lambda g:(g['upper'],g['edge'],g['kind'])) if opts else None
        proofs=[]
        for pred,a in latches:
            u=ns[a];b=u['block'];end=edge_vertex(pred,h)
            if h not in d.get(b,set()) or b not in ld.get(end,set()):break
            if b==h and u['ordinal']<=pn['ordinal']:break
            pre=best(p,b);post=best(a,end,b)
            caps=([pre['upper']+1] if pre else [])+([post['upper']] if post else [])
            if not caps:break
            proofs.append(dict(pred=pred,update=a,pre=pre,post=post,cap=min(caps)))
        if len(proofs)!=len(latches):continue
        upper=max(base+[x['cap'] for x in proofs]);lower=min(base)
        if not lower<=upper<=mx:continue
        # The invariant and all updates are proved together by induction.
        if any(min(upper,x['pre']['upper'] if x['pre'] else mx)>=mx for x in proofs):continue
        # A certificate can also discharge other +1 uses of the invariant,
        # but only inside the same iteration, with exact phi identity.
        for v,n in sorted(ns.items()):
            if not unit(ns,v,p):continue
            b=n['block']
            if h not in d.get(b,set()) or b not in ld:continue
            if b==h and n['ordinal']<=pn['ordinal']:continue
            pre=best(p,b)
            hi=min(upper,pre['upper'] if pre else mx)
            if hi>=mx or hi<lower:continue
            certs.append(dict(function=f['function'],value=v,phi=p,header=h,bits=bits,lower=lower,upper=upper,
                              bases=[dict(pred=q,value=a,literal=constant(ns,a)) for q,a in bases],
                              latches=proofs,target_guard=pre,result_lo=lower+1,result_hi=hi+1))
    return certs

def run(root,out):
    fs={f['function']:f for f in map(json.loads,(root/'numeric_projection.jsonl').read_text().splitlines())}
    with (root/'symbolic-paths/results.csv').open() as h:old=list(csv.DictReader(h))
    cs=[c for f in fs.values() for c in certify(f)]
    by={(c['function'],c['value']):c for c in cs}
    assert len(by)==len(cs)
    rows=[]
    for r in old:
        c=by.get((r['function'],r['value']))
        # Never silently suppress an abstract witness from an earlier layer.
        state='SAFE_IN_INDUCTIVE_MODEL' if c and r['status']=='UNKNOWN_BUDGET' else r['status']
        rows.append(dict(function=r['function'],value=r['value'],line=r['line'],baseline=r['status'],status=state,certificate=bool(c)))
    out.mkdir()
    (out/'certificates.jsonl').write_text(''.join(json.dumps(c,sort_keys=True)+'\n' for c in cs))
    with (out/'results.csv').open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    summary=dict(certificates=len(cs),sites=len(rows),**{s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})},
                 prior_witnesses_with_certificate=sum(r['baseline']=='ABSTRACT_WITNESS' and r['certificate'] for r in rows))
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
