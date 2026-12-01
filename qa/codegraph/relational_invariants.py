"""Bounded relational induction: a nonnegative stuttering counter x is
bounded by a certified unit-step counter y plus a constant offset.

All latch values must be x or x+1.  A mandatory strict guard on the
anchor's increment must precede every x+1 latch update.  The anchor's
own induction certificate is checked independently.  Normal CFG only.
"""
import csv,json,sys
from pathlib import Path
from loop_invariants import dom,edge_vertex,unit,constant,signed
from verify_loop_invariants import reach,verify as verify_unit

def incoming(n):
    return dict(zip(n['preds'],n['args']))

def cut_graph(cfg,h):
    return {(a,b) for a,b in cfg if b!=h}|{(a,('latch',a)) for a,b in cfg if b==h}

def infer(f,anchors):
    ns=f['nodes'];cfg=set(map(tuple,f['cfg']));d=dom(0,cfg);out=[]
    for a in anchors:
        h=a['header'];y=a['phi'];yn=ns[y];bits=a['bits'];mn,mx=signed(bits)
        if a['value'] not in {l['update'] for l in a['latches']}:continue
        if any(l['update']!=a['value'] or l['post'] is None for l in a['latches']):continue
        if any(l['post']['value']!=a['value'] for l in a['latches']):continue
        # Edge-split dominators in one iteration, ending at latch edges.
        split=[]
        for s,t in cfg:
            e=edge_vertex(s,t);split.append((s,e))
            if t!=h:split.append((e,t))
        ld=dom(h,split)
        for x,xn in sorted(ns.items()):
            if x==y or xn['op']!='phi' or xn['block']!=h or xn['bits']!=bits:continue
            if len(xn['args'])!=len(xn['preds']) or set(xn['preds'])!=set(yn['preds']):continue
            xp=incoming(xn);yp=incoming(yn)
            bs=[];ls=[];targets={}
            for b in a['bases']:
                xv=constant(ns,xp[b['pred']]);yv=b['literal']
                if xv is None or xv<0 or ns[xp[b['pred']]]['bits']!=bits:break
                bs.append(dict(pred=b['pred'],x=xv,y=yv))
            if len(bs)!=len(a['bases']):continue
            k=max(b['x']-b['y'] for b in bs)
            if k<0 or a['upper']+k>mx:continue
            for l in a['latches']:
                pred=l['pred'];v=xp[pred]
                if v==x:delta=0
                elif unit(ns,v,x):delta=1
                else:break
                g=l['post']
                if delta:
                    b=ns[v]['block']
                    if h not in d.get(b,set()) or b not in ld.get(edge_vertex(pred,h),set()):break
                    if b==h:break # post-guard cannot precede header increment
                    opts=[q['post'] for q in a['latches'] if edge_vertex(*q['post']['edge']) in ld.get(b,set())
                          and q['post']['upper']+k<=mx]
                    if not opts:break
                    guard=min(opts,key=lambda q:(q['upper'],q['edge']))
                    targets[v]=dict(value=v,guard=guard,result_lo=min(t['x'] for t in bs)+1,result_hi=guard['upper']+k)
                ls.append(dict(pred=pred,x_value=v,delta=delta,y_value=yp[pred]))
            if len(ls)!=len(a['latches']) or not targets:continue
            c=dict(function=f['function'],header=h,bits=bits,x=x,y=y,anchor=a['value'],offset=k,
                   lower=min(b['x'] for b in bs),bases=bs,latches=ls,targets=sorted(targets.values(),key=lambda t:t['value']))
            # No certificate is emitted until the independent cut checker accepts it.
            verify(f,c,anchors);out.append(c)
    return out

def verify(f,c,anchors):
    ns=f['nodes'];cfg=set(map(tuple,f['cfg']));h=c['header'];x,y=c['x'],c['y'];bits=c['bits'];mn,mx=signed(bits)
    assert c['function']==f['function'] and x!=y
    a=next(a for a in anchors if (a['header'],a['phi'],a['value'])==(h,y,c['anchor']))
    verify_unit(f,a)
    assert a['bits']==bits and all(l['update']==a['value'] and l['post'] is not None and l['post']['value']==a['value'] for l in a['latches'])
    xn,yn=ns[x],ns[y]
    assert xn['op']==yn['op']=='phi' and xn['block']==yn['block']==h and xn['bits']==yn['bits']==bits
    xp,yp=incoming(xn),incoming(yn)
    assert len(xp)==len(xn['args'])==len(xn['preds']) and set(xp)==set(yp)
    bases=[]
    for b in a['bases']:
        v=ns[xp[b['pred']]];assert v['op']=='const' and v['bits']==bits
        z=int(v['literal']);assert 0<=z<=mx
        bases.append(dict(pred=b['pred'],x=z,y=b['literal']))
    assert bases==c['bases']
    k=max(b['x']-b['y'] for b in bases);lo=min(b['x'] for b in bases)
    assert c['offset']==k and c['lower']==lo and k>=0 and a['upper']+k<=mx
    local=cut_graph(cfg,h);normal=reach(0,cfg);without_h=reach(0,{(u,v) for u,v in cfg if v!=h})
    targets={t['value']:t for t in c['targets']};assert len(targets)==len(c['targets']) and targets
    seen=set();ls=[]
    for l in a['latches']:
        pred=l['pred'];v=xp[pred];delta=int(v!=x)
        if delta:
            n=ns[v];assert n['op']=='add' and n['bits']==bits and len(n['args'])==2 and x in n['args']
            z=n['args'][1] if n['args'][0]==x else n['args'][0]
            assert ns[z]['op']=='const' and ns[z]['bits']==bits and int(ns[z]['literal'])==1
            b=n['block'];end=('latch',pred)
            assert b!=h and b in normal and b not in without_h and b in reach(h,local)
            assert end in reach(h,local) and end not in reach(h,{(u,w) for u,w in local if w!=b})
            t=targets[v];g=t['guard'];assert g in [q['post'] for q in a['latches']]
            u,w=g['edge'];edge=(u,('latch',u)) if w==h else (u,w)
            assert b not in reach(h,local,edge)
            assert g['upper']+k<=mx and (t['result_lo'],t['result_hi'])==(lo+1,g['upper']+k)
            seen.add(v)
        ls.append(dict(pred=pred,x_value=v,delta=delta,y_value=yp[pred]))
    assert seen==set(targets) and ls==c['latches']
    return True

def run(root,out):
    fs={f['function']:f for f in map(json.loads,(root/'numeric_projection.jsonl').read_text().splitlines())}
    anchors={}
    for c in map(json.loads,(root/'loop-invariants/certificates.jsonl').read_text().splitlines()):
        anchors.setdefault(c['function'],[]).append(c)
    cs=[c for fn,aa in anchors.items() for c in infer(fs[fn],aa)]
    targets={(c['function'],t['value']) for c in cs for t in c['targets']}
    with (root/'loop-invariants/results.csv').open() as h:old=list(csv.DictReader(h))
    rows=[dict(function=r['function'],value=r['value'],line=r['line'],baseline=r['status'],
               status='SAFE_IN_RELATIONAL_MODEL' if r['status']=='UNKNOWN_BUDGET' and (r['function'],r['value']) in targets else r['status'])
          for r in old]
    out.mkdir()
    (out/'certificates.jsonl').write_text(''.join(json.dumps(c,sort_keys=True)+'\n' for c in cs))
    with (out/'results.csv').open('w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    summary=dict(certificates=len(cs),targets=len(targets),sites=len(rows),**{s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})})
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
