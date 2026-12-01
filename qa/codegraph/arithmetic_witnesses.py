"""Concrete operand witnesses for a signed arithmetic interval rectangle.

An operand witness is not a feasible source path. Independent input
correlations, heap effects, and reachability are not inferred from hulls.
For one fixed operand, solve the exact affine safe interval, rather than
sampling or selecting an arbitrary large value.
"""
import argparse
import csv
import json
from pathlib import Path
from intervals import machine_range

def evaluate(op,x,y):
    if op=='add':return x+y
    if op=='sub':return x-y
    if op=='mul':return x*y
    raise ValueError(op)

def wrap(v,bits):
    mn,mx=machine_range(bits)
    return (v-mn)%(mx-mn+1)+mn

def witnesses(op,a,b,bits):
    mn,mx=machine_range(bits)
    assert mn<=a[0]<=a[1]<=mx and mn<=b[0]<=b[1]<=mx
    corners=sorted({(evaluate(op,x,y),x,y) for x in a for y in b})
    result=[]
    for direction,entry,violates in [('UNDERFLOW',corners[0],corners[0][0]<mn),
                                     ('OVERFLOW',corners[-1],corners[-1][0]>mx)]:
        if violates:
            v,x,y=entry
            result.append(dict(direction=direction,lhs=x,rhs=y,raw=v,wrapped=wrap(v,bits)))
    return result

def ceildiv(x,y):return -((-x)//y)

def fixed_boundary(op,side,k,domain,bits):
    mn,mx=machine_range(bits)
    assert mn<=domain[0]<=domain[1]<=mx and mn<=k<=mx
    if side not in ('lhs','rhs'):raise ValueError(side)
    if op=='add':a,b=1,k
    elif op=='sub':a,b=(1,-k) if side=='rhs' else (-1,k)
    elif op=='mul':a,b=k,0
    else:raise ValueError(op)
    lo,hi=domain
    if a>0:lo,hi=max(lo,ceildiv(mn-b,a)),min(hi,(mx-b)//a)
    elif a<0:lo,hi=max(lo,ceildiv(mx-b,a)),min(hi,(mn-b)//a)
    elif not mn<=b<=mx:return dict(safe=None,adjacent=[])
    if lo>hi:return dict(safe=None,adjacent=[])
    adjacent=[]
    if lo>domain[0]:adjacent.append(dict(safe=lo,unsafe=lo-1))
    if hi<domain[1]:adjacent.append(dict(safe=hi,unsafe=hi+1))
    return dict(safe=(lo,hi),adjacent=adjacent)

def synthesize(rows):
    concrete=[];boundaries=[];replay=[]
    for r in rows:
        key={k:r[k] for k in ('function','value','line','op','bits','type')}
        bits=int(r['bits']);op=r['op']
        a=tuple(int(r[k]) for k in ('lhs_lo','lhs_hi'))
        b=tuple(int(r[k]) for k in ('rhs_lo','rhs_hi'))
        ws=witnesses(op,a,b,bits)
        assert bool(ws)==(r['may_wrap']=='True'),key
        for w in ws:concrete.append(dict(**key,**w,scope='OPERAND_RECTANGLE_ONLY'))
        pairs=[(w['lhs'],w['rhs'],'EXTREMAL_WITNESS') for w in ws]
        if not ws:pairs.extend((x,y,'SAFE_CORNER_CONTROL') for x,y in sorted({(x,y) for x in a for y in b}))
        if a[0]==a[1] or b[0]==b[1]:
            side,k,domain=('rhs',b[0],a) if b[0]==b[1] else ('lhs',a[0],b)
            result=fixed_boundary(op,side,k,domain,bits)
            for p in result['adjacent']:
                boundaries.append(dict(**key,fixed_side=side,fixed=k,safe=p['safe'],unsafe=p['unsafe'],
                    scope='EXACT_AFFINE_BOUNDARY_IN_RECTANGLE'))
                for label in ('safe','unsafe'):
                    x,y=(p[label],k) if side=='rhs' else (k,p[label])
                    pairs.append((x,y,'ADJACENT_'+label.upper()))
        for x,y,label in pairs:
            raw=evaluate(op,x,y);mn,mx=machine_range(bits)
            replay.append(dict(**key,lhs=x,rhs=y,raw=raw,wrapped=wrap(raw,bits),
                               overflow=not mn<=raw<=mx,case=label))
    return concrete,boundaries,replay

def generate_go(rows):
    # Runtime variables, not constant expressions. No generated upstream
    # calls: this is independent machine-arithmetic verification.
    lines=['package main','import ("fmt";"math/big")','func main(){']
    symbols={'add':'+','sub':'-','mul':'*'}
    for i,r in enumerate(rows):
        bits=int(r['bits']);typ='int'+str(bits);sym=symbols[r['op']]
        lines.append('{')
        lines.append(f'a,b:={typ}({r["lhs"]}),{typ}({r["rhs"]}); got:=a {sym} b')
        lines.append(f'if int64(got)!=int64({r["wrapped"]}){{panic("wrapped row {i}")}}')
        method={'add':'Add','sub':'Sub','mul':'Mul'}[r['op']]
        lines.append(f'z:=new(big.Int).{method}(big.NewInt(int64(a)),big.NewInt(int64(b)))')
        lines.append(f'if z.String()!="{r["raw"]}"{{panic("exact row {i}")}}')
        mn,mx=machine_range(bits)
        lines.append(f'overflow:=z.Cmp(big.NewInt({mn}))<0||z.Cmp(big.NewInt({mx}))>0')
        lines.append(f'if overflow!={str(r["overflow"]).lower()}{{panic("overflow row {i}")}}')
        lines.append('}')
    lines.append(f'fmt.Println("VERIFIED {len(rows)} arithmetic replay cases")')
    lines.append('}')
    return '\n'.join(lines)+'\n'

def run(source,out):
    with source.open(newline='') as f:rows=list(csv.DictReader(f))
    w,b,r=synthesize(rows)
    out.mkdir()
    for name,data in [('witnesses',w),('boundaries',b),('replay',r)]:
        with (out/(name+'.csv')).open('w',newline='') as f:
            if data:
                wr=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');wr.writeheader();wr.writerows(data)
    (out/'replay.go').write_text(generate_go(r))
    s=dict(operations=len(rows),flagged_sites=sum(x['may_wrap']=='True' for x in rows),
           witnesses=len(w),adjacent_boundaries=len(b),replay_cases=len(r),
           safe_sites=sum(x['may_wrap']=='False' for x in rows))
    (out/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
    print(json.dumps(s))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();run(a.source,a.out)
