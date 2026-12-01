"""Independent certificate checker: reachability cuts, not dominator sets."""
import csv
import json
import sys
from pathlib import Path
from collections import deque, defaultdict

def reach(start,edges,removed=None):
    adj=defaultdict(set)
    for a,b in edges:
        if (a,b)!=removed:adj[a].add(b)
    seen={start};todo=deque([start])
    while todo:
        for v in adj[todo.popleft()]-seen:seen.add(v);todo.append(v)
    return seen

def verify(f,c):
    ns=f['nodes'];cfg=set(map(tuple,f['cfg']));h=c['header'];p=c['phi'];pn=ns[p];bits=c['bits']
    mn,mx=-(2**(bits-1)),2**(bits-1)-1
    assert c['function']==f['function'] and pn['op']=='phi' and pn['block']==h and h!=0 and pn['bits']==bits
    normal=reach(0,cfg);without_h=reach(0,{(a,b) for a,b in cfg if b!=h})
    assert h in normal
    pairs=dict(zip(pn['preds'],pn['args']))
    assert len(pairs)==len(pn['preds'])==len(pn['args']) and set(pairs)=={a for a,b in cfg if b==h} and set(pairs)<=normal
    bs={x['pred']:x for x in c['bases']};ls={x['pred']:x for x in c['latches']}
    assert bs and ls and set(bs)==set(pairs)&without_h and set(ls)==set(pairs)-without_h
    assert len(bs)==len(c['bases']) and len(ls)==len(c['latches'])
    def const(v):
        assert ns[v]['op']=='const' and ns[v]['bits']==bits
        return int(ns[v]['literal'])
    base=[]
    for pred,x in bs.items():
        assert x['value']==pairs[pred]
        k=const(x['value']);assert k==x['literal'] and mn<=k<=mx;base.append(k)
    # Terminate one iteration at its latch edge. Give each latch its own sink.
    dag={(a,b) for a,b in cfg if b!=h}|{(a,('latch',a)) for a,b in cfg if b==h}
    local=reach(h,dag)
    def check_unit(v):
        n=ns[v];assert n['op']=='add' and n['bits']==bits and len(n['args'])==2 and p in n['args']
        a,b=n['args'];assert const(b if a==p else a)==1
        block=n['block'];assert block in normal and block not in without_h and block in local
        if block==h:assert n['ordinal']>pn['ordinal']
        return block
    negate={'<':'>=','<=':'>','>':'<=','>=':'<','==':'!=','!=':'=='}
    reverse={'<':'>','<=':'>=','>':'<','>=':'<=','==':'==','!=':'!='}
    def bound(g,v,target,after=None):
        if g is None:return None
        assert g['value']==v
        a,b=g['edge'];assert (a,b) in cfg
        e=(a,('latch',a)) if b==h else (a,b)
        assert target in local and target not in reach(h,dag,e)
        if after is not None:
            assert after==h or a==after or a not in reach(h,{(x,y) for x,y in dag if y!=after})
        candidates=[]
        if g['kind']=='literal':
            for q in f['guards']:
                if q['block']!=a or q['value']!=v or q['true']==q['false']:continue
                op=q['op'] if b==q['true'] else negate[q['op']] if b==q['false'] else None
                if op in ('<','<=','=='):candidates.append(int(q['literal'])-(op=='<'))
        else:
            assert g['kind']=='relation'
            w=g['bound'];assert w!=v and ns[w]['bits']==ns[v]['bits']
            for q in f.get('relations',[]):
                if q['block']!=a or q['true']==q['false']:continue
                op=q['op'] if b==q['true'] else negate[q['op']] if b==q['false'] else None
                if op is None:continue
                if (q['right'],q['left'])==(v,w):op=reverse[op]
                elif (q['left'],q['right'])!=(v,w):continue
                if op in ('<','<=','=='):candidates.append((int(ns[w]['literal']) if ns[w]['op']=='const' else mx)-(op=='<'))
        assert g['upper'] in candidates
        return g['upper']
    caps=[];pres=[]
    for pred,x in ls.items():
        v=x['update'];assert v==pairs[pred];b=check_unit(v);end=('latch',pred)
        assert end in local and (b==h or end not in reach(h,{(x,y) for x,y in dag if y!=b}))
        pre=bound(x['pre'],p,b)
        post=bound(x['post'],v,end,b)
        options=([pre+1] if pre is not None else [])+([post] if post is not None else [])
        assert options and min(options)==x['cap']
        caps.append(x['cap']);pres.append(pre)
    lower=min(base);upper=max(base+caps)
    assert (lower,upper)==(c['lower'],c['upper']) and lower<=upper<=mx
    assert all(min(upper,x if x is not None else mx)<mx for x in pres)
    b=check_unit(c['value']);pre=bound(c['target_guard'],p,b)
    hi=min(upper,pre if pre is not None else mx)
    assert lower<=hi<mx and (c['result_lo'],c['result_hi'])==(lower+1,hi+1)

def run(root,out):
    fs={f['function']:f for f in map(json.loads,(root/'numeric_projection.jsonl').read_text().splitlines())}
    cs=list(map(json.loads,(out/'certificates.jsonl').read_text().splitlines()))
    cfg=defaultdict(set)
    with (root/'cfg.csv').open() as h:
        for r in csv.DictReader(h):cfg[r['function_id']].add((int(r['src']),int(r['dst'])))
    blocks=defaultdict(set)
    with (root/'blocks.csv').open() as h:
        for r in csv.DictReader(h):blocks[r['function_id']].add(int(r['block']))
    for fn,f in fs.items():
        assert cfg[fn]==set(map(tuple,f['cfg'])) and blocks[fn]==set(f['blocks'])
    with (root/'instructions.csv').open() as h:
        ins={(r['function_id'],int(r['block']),int(r['ordinal'])):r['kind'] for r in csv.DictReader(h)}
    for c in cs:
        f=fs[c['function']]
        for v,kind in [(c['phi'],'*ssa.Phi'),(c['value'],'*ssa.BinOp')]+[(l['update'],'*ssa.BinOp') for l in c['latches']]:
            n=f['nodes'][v];assert ins[c['function'],n['block'],n['ordinal']]==kind
    keys=set()
    for c in cs:
        k=c['function'],c['value'];assert k not in keys;keys.add(k);verify(fs[k[0]],c)
    with (out/'results.csv').open() as h:rows=list(csv.DictReader(h))
    with (root/'symbolic-paths/results.csv').open() as h:old={(r['function'],r['value']):r['status'] for r in csv.DictReader(h)}
    assert len(rows)==len(old)==len({(r['function'],r['value']) for r in rows})
    for r in rows:
        k=r['function'],r['value'];assert old[k]==r['baseline']
        assert (r['certificate']=='True')==(k in keys)
        assert r['status']==('SAFE_IN_INDUCTIVE_MODEL' if k in keys and old[k]=='UNKNOWN_BUDGET' else old[k])
    print(json.dumps(dict(certificates=len(cs),latches=sum(len(c['latches']) for c in cs),rows=len(rows),independent_cut_check='PASS')))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
