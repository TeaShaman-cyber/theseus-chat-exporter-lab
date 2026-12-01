"""Bounded path-sensitive affine refinement of the signed SSA projection.

Opaque values and unmodeled branch conditions are nondeterministic. A
complete safe result applies to this overapproximating normal-CFG model,
not to all Go behavior. A witness is abstract, not an actual program input.
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from intervals import machine_range, arithmetic, restrict
from arithmetic_witnesses import evaluate

# Expression (root, coefficient, offset), root=None for constants.
def bounds(e, domains):
    v,a,b=e
    if v is None:return b,b
    lo,hi=domains[v]
    return min(a*lo+b,a*hi+b),max(a*lo+b,a*hi+b)

def affine(op,x,y):
    u,a,b=x;v,c,d=y
    if op=='mul':
        if u is None:return v,b*c,b*d
        if v is None:return u,d*a,d*b
        return None
    s=1 if op=='add' else -1
    if u is None:return v,s*c,b+s*d
    if v is None:return u,a,b+s*d
    if u==v:return u,a+s*c,b+s*d
    return None

def concrete(e,assignment):
    v,a,b=e
    return b if v is None else a*assignment[v]+b

def extrema(op,x,y,domains):
    roots=sorted({x[0],y[0]}-{None})
    from itertools import product
    choices=[set(domains[v]) for v in roots]
    if op=='mul' and len(roots)==1 and x[0]==y[0]:
        a,b=x[1:];c,d=y[1:]
        if a*c:
            floor=-(a*d+b*c)//(2*a*c)
            choices[0].update(z for z in (floor,floor+1) if domains[roots[0]][0]<=z<=domains[roots[0]][1])
    points=[]
    for vals in product(*(sorted(c) for c in choices)):
        a=dict(zip(roots,vals));lhs=concrete(x,a);rhs=concrete(y,a)
        points.append((evaluate(op,lhs,rhs),lhs,rhs,a))
    return min(points,key=lambda p:p[0]),max(points,key=lambda p:p[0])

def exact_range(op,x,y,domains):
    e=affine(op,x,y)
    if e is not None:return bounds(e,domains)
    low,high=extrema(op,x,y,domains)
    return low[0],high[0]

def trunc_div(a,b):
    if b==0:raise ValueError('zero divisor')
    return (abs(a)//abs(b)) * (-1 if (a<0)!=(b<0) else 1)

def relation(x,y,domains,op,truth):
    # Same-root difference can be constrained exactly without machine wrap:
    # this is a mathematical comparison, not a Go subtraction.
    e=affine('sub',x,y)
    if e is not None:return constrain(e,domains,op,0,truth)
    if not truth:op={'<':'>=','<=':'>','>':'<=','>=':'<','==':'!=','!=':'=='}[op]
    a,b=bounds(x,domains);c,d=bounds(y,domains)
    if op=='<':return constrain(x,domains,'<',d,True) and constrain(y,domains,'>',a,True)
    if op=='<=':return constrain(x,domains,'<=',d,True) and constrain(y,domains,'>=',a,True)
    if op=='>':return relation(y,x,domains,'<',True)
    if op=='>=':return relation(y,x,domains,'<=',True)
    if op=='==':
        return constrain(x,domains,'>=',c,True) and constrain(x,domains,'<=',d,True) and constrain(y,domains,'>=',a,True) and constrain(y,domains,'<=',b,True)
    return not(a==b==c==d)

def constrain(e,domains,op,k,truth):
    v,a,b=e
    r=restrict(bounds(e,domains),op,k,truth)
    if r is None:return False
    if v is None or a==0:return True
    # Invert the interval through an affine expression; holes from !=
    # remain conservatively represented by their hull.
    lo,hi=r
    ceil=lambda x,y:-((-x)//y)
    if a>0:p,q=ceil(lo-b,a),(hi-b)//a
    else:p,q=ceil(hi-b,a),(lo-b)//a
    p=max(p,domains[v][0]);q=min(q,domains[v][1])
    if p>q:return False
    domains[v]=(p,q)
    return True

def classify(f,target,visit_limit=8,state_limit=1200,target_priority=False):
    nodes=f['nodes'];t=nodes[target]
    adj=defaultdict(set);rev=defaultdict(set)
    for a,b in f['cfg']:adj[a].add(b);rev[b].add(a)
    relevant={t['block']};todo=list(relevant)
    while todo:
        for p in rev[todo.pop()]-relevant:relevant.add(p);todo.append(p)
    distance={t['block']:0}
    queue=[t['block']]
    for b in queue:
        for p in sorted(rev[b]):
            if p not in distance:distance[p]=distance[b]+1;queue.append(p)
    guards={}
    for g in f['guards']:
        if g['true']!=g['false']:
            guards[g['block'],g['true']]=(g,True)
            guards[g['block'],g['false']]=(g,False)
    relations={}
    for g in f.get('relations',[]):
        if g['true']!=g['false']:
            relations[g['block'],g['true']]=(g,True)
            relations[g['block'],g['false']]=(g,False)
    actions=defaultdict(list)
    for v,n in nodes.items():
        if n['block']>=0:actions[n['block']].append((n['ordinal'],v,n))
    for a in actions.values():a.sort(key=lambda x:x[:2])
    env={};domains={}
    def opaque(v,n,path,ds,interval=None):
        root=v+'@'+'.'.join(map(str,path))
        ds[root]=interval if interval is not None else machine_range(n['bits'])
        return root,1,0
    for v,n in sorted(nodes.items()):
        if n['block']<0:
            env[v]=(None,0,int(n['literal'])) if n['op']=='const' else opaque(v,n,(),domains)
    stack=[(0,None,(),env,domains)] if 0 in relevant else []
    steps=hits=cutoffs=0;observed_lo=None;observed_hi=None
    witness=None
    while stack:
        b,p,path,env,ds=stack.pop()
        if path.count(b)>=visit_limit or steps>=state_limit:
            cutoffs+=1
            if steps>=state_limit:break
            continue
        path=path+(b,);steps+=1
        env=dict(env);ds=dict(ds)
        # Phi operands are read from the predecessor state simultaneously.
        phis={}
        for _,v,n in actions[b]:
            if n['op']=='phi':
                if p in n['preds']:
                    a=n['args'][n['preds'].index(p)]
                    phis[v]=env[a] if a in env else opaque(v,n,path,ds)
                else:phis[v]=opaque(v,n,path,ds)
        env.update(phis)
        for _,v,n in actions[b]:
            op=n['op'];args=n.get('args',[])
            if op=='phi':continue
            for a in args:
                if a not in env:env[a]=opaque(a,nodes[a],path,ds)
            if op in ('add','sub','mul'):
                x,y=(env[a] for a in args)
                lo,hi=exact_range(op,x,y,ds)
                mn,mx=machine_range(n['bits'])
                if v==target:
                    hits+=1
                    observed_lo=lo if observed_lo is None else min(observed_lo,lo)
                    observed_hi=hi if observed_hi is None else max(observed_hi,hi)
                    if lo<mn or hi>mx:
                        low,high=extrema(op,x,y,ds)
                        raw,lhs,rhs,assignment=low if lo<mn else high
                        assert raw<mn or raw>mx
                        witness=dict(assignment=assignment,lhs_value=lhs,rhs_value=rhs,raw=raw,
                                     path=list(path),lhs=list(bounds(x,ds)),rhs=list(bounds(y,ds)),
                                     raw_lo=lo,raw_hi=hi,lhs_expression=list(x),rhs_expression=list(y),
                                     root_domains={z:list(ds[z]) for z in sorted({x[0],y[0]}-{None})})
                        break
                e=affine(op,x,y)
                if mn<=lo<=hi<=mx and e is not None:env[v]=e
                elif lo==hi:
                    env[v]=(None,0,(lo-mn)%(mx-mn+1)+mn)
                else:
                    # Keep sound signed hull; wrapping destroys affine form.
                    r=arithmetic(op,bounds(x,ds),bounds(y,ds),n['bits'])[0]
                    env[v]=opaque(v,n,path,ds,r)
            elif op=='div':
                x,y=(env[a] for a in args)
                xlo,xhi=bounds(x,ds);c,d=bounds(y,ds);mn,mx=machine_range(n['bits'])
                if c==d and c!=0 and not(c==-1 and xlo==mn):
                    vals=sorted((trunc_div(xlo,c),trunc_div(xhi,c)))
                    env[v]=(None,0,vals[0]) if vals[0]==vals[1] else opaque(v,n,path,ds,tuple(vals))
                else:env[v]=opaque(v,n,path,ds)
            elif op in ('convert','copy'):
                e=env[args[0]];lo,hi=bounds(e,ds);mn,mx=machine_range(n['bits'])
                if mn<=lo<=hi<=mx:env[v]=e
                elif lo==hi:env[v]=(None,0,(lo-mn)%(mx-mn+1)+mn)
                else:env[v]=opaque(v,n,path,ds)
            elif op=='len':env[v]=opaque(v,n,path,ds,(0,machine_range(n['bits'])[1]))
            else:env[v]=opaque(v,n,path,ds)
        if witness:break
        for dest in sorted(adj[b]&relevant,key=lambda z:(distance[z],z) if target_priority else (z,),reverse=True):
            ed=dict(ds);g=guards.get((b,dest))
            if g:
                guard,truth=g
                e=env.get(guard['value'])
                if e is not None and not constrain(e,ed,guard['op'],int(guard['literal']),truth):continue
            rel=relations.get((b,dest))
            if rel:
                g,truth=rel;x=env.get(g['left']);y=env.get(g['right'])
                if x is not None and y is not None and not relation(x,y,ed,g['op'],truth):continue
            stack.append((dest,b,path,dict(env),ed))
    status='ABSTRACT_WITNESS' if witness else ('UNKNOWN_BUDGET' if cutoffs else ('SAFE_IN_COMPLETE_MODEL' if hits else 'UNREACHED_IN_MODEL'))
    return dict(function=f['function'],value=target,line=t.get('line',0),op=t['op'],bits=t['bits'],
                status=status,steps=steps,hits=hits,cutoffs=cutoffs,raw_lo=observed_lo,raw_hi=observed_hi,witness=witness)

def run(projection,operations,out):
    fs={f['function']:f for f in map(json.loads,projection.read_text().splitlines())}
    with operations.open(newline='') as h:rows=list(csv.DictReader(h))
    result=[]
    for r in rows:
        if r['may_wrap']!='True':continue
        f=fs[r['function']]
        first=classify(f,r['value'])
        final=first
        if first['status']=='UNKNOWN_BUDGET':
            final=classify(f,r['value'],visit_limit=24,state_limit=2000,target_priority=True)
        final.update(first_status=first['status'],first_steps=first['steps'],
                     retry_steps=final['steps'] if final is not first else 0)
        result.append(final)
    out.mkdir()
    (out/'results.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in result))
    with (out/'results.csv').open('w',newline='') as h:
        keys=[k for k in result[0] if k!='witness']
        w=csv.DictWriter(h,fieldnames=keys,lineterminator='\n');w.writeheader()
        w.writerows({k:r[k] for k in keys} for r in result)
    summary={s:sum(r['status']==s for r in result) for s in sorted({r['status'] for r in result})}
    summary.update(sites=len(result),states=sum(r['first_steps']+r['retry_steps'] for r in result),visit_limit=8,state_limit=1200,retry_visit_limit=24,retry_state_limit=2000)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('projection',type=Path);p.add_argument('operations',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();run(a.projection,a.operations,a.out)
