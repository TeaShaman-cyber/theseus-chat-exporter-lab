"""Bounded value-struct contracts on normal SSA control flow.

Direct allocation identity and field index, no arbitrary aliasing.
Unknown escaping roots never establish a fact. YAML synchronous write
is a named model assumption; all calls invalidate that escaping root.
The scalar analysis is reused for interval arithmetic and guard operations.
"""
import csv
import json
import sys
from collections import defaultdict,deque
from pathlib import Path
from intervals import machine_range,restrict,reachable
from interval_flow import join,contains,rows

def load(root):
    fs={f['function']:f for f in map(json.loads,(root/'field_projection.jsonl').read_text().splitlines())}
    numeric={f['function']:f for f in map(json.loads,(root/'numeric_projection.jsonl').read_text().splitlines())}
    calls={(r['caller'],int(r['block']),int(r['ordinal'])):r for r in rows(root/'calls.csv')}
    inst={(r['function_id'],int(r['block']),int(r['ordinal'])):r for r in rows(root/'instructions.csv')}
    for name,f in fs.items():
        n=numeric[name];f.update(blocks=n['blocks'],cfg=n['cfg'])
        roots={r['id']:r for r in f['roots']}
        for e in f['events']:
            assert e['root'] in roots
            assert (name,e['block'],e['ordinal']) in inst
            kind=inst[name,e['block'],e['ordinal']]['kind']
            assert kind in {'alloc':{'*ssa.Alloc'},'whole_store':{'*ssa.Store'},'field_store':{'*ssa.Store'},'load':{'*ssa.UnOp'},'havoc':{'*ssa.Call','*ssa.Go','*ssa.Defer','*ssa.RunDefers'}}[e['kind']]
            if e['kind']=='load':
                assert n['nodes'][e['value']]['bits']==next(p['bits'] for p in roots[e['root']]['fields'] if p['index']==e['field'])
        for e in f['edges']:
            assert [e['from'],e['to']] in f['cfg']
            assert e['root'] in roots
            if e['kind']=='success_import':
                _,b,o=e['callsite'].split(':');c=calls[name,int(b),int(o)]
                assert c['callee']==e['callee'] and c['resolution']=='static_local'
    return fs

def solve(f,contracts):
    name=f['function']
    roots={r['id']:r for r in f['roots']}
    fields={(r['id'],p['index']):p for r in roots.values() for p in r['fields']}
    top={k:machine_range(p['bits']) for k,p in fields.items()}
    active={k for k in fields if roots[k[0]]['scope']!='OPAQUE_ESCAPE'}
    adj=defaultdict(set);pred=defaultdict(set)
    for a,b in f['cfg']:adj[a].add(b);pred[b].add(a)
    normal=reachable(adj)
    events=defaultdict(list);edges=defaultdict(list)
    for e in f['events']:events[e['block']].append(e)
    for r in f['returns']:events[r['block']].append(dict(r,kind='return'))
    for es in events.values():es.sort(key=lambda e:e['ordinal'])
    for e in f['edges']:edges[e['from'],e['to']].append(e)
    incoming={};changes=defaultdict(int)
    loads=[];returns={}
    def transfer(b,emit=False):
        states=[incoming[p,b] for p in sorted(pred[b]) if (p,b) in incoming]
        if b==0:states.insert(0,top)
        if not states:return None
        env=dict(states[0])
        for s in states[1:]:env={k:join(v,s[k]) for k,v in env.items()}
        for e in events[b]:
            kind=e['kind'];root=e['root']
            if kind=='return':
                if emit:returns[b,e['ordinal'],e['slot']]={k[1]:env[k] for k in fields if k[0]==root}
                continue
            if kind in ('alloc','whole_store','havoc'):
                for k in fields:
                    if k[0]==root:env[k]=(0,0) if kind=='alloc' and k in active else top[k]
                continue
            k=root,e['field']
            if kind=='field_store':
                if k not in active:env[k]=top[k]
                elif 'literal' in e:env[k]=(int(e['literal']),)*2
                elif 'guard_op' in e:
                    # An impossible guarded write gives no useful precision.
                    env[k]=restrict(top[k],e['guard_op'],int(e['guard_literal']),e.get('guard_truth',False)) or top[k]
                else:env[k]=top[k]
            elif kind=='load' and emit:
                p=fields[k];lo,hi=env[k]
                loads.append(dict(function=name,root=root,field=p['name'],index=k[1],block=b,ordinal=e['ordinal'],value=e['value'],
                    bits=p['bits'],lo=lo,hi=hi,scope=roots[root]['scope'],status='NARROW' if env[k]!=top[k] else 'FULL_TYPE_RANGE'))
        return env
    def successor(a,b,env):
        state=dict(env)
        for e in edges[a,b]:
            root=e['root'];k=root,e['field']
            if e['kind']=='guard' and k in active:
                r=restrict(state[k],e['op'],int(e['literal']),e.get('truth',False))
                if r is None:return None
                state[k]=r
            elif e['kind']=='success_import':
                facts=contracts.get((e['callee'],e.get('slot',0)),{})
                for k in active:
                    if k[0]==root:
                        # Result identity is slot-specific; match field index,
                        # name, width and exact named struct type.
                        p=fields[k];fact=facts.get(k[1])
                        if fact and fact['type']==roots[root]['type'] and fact['field']==p['name'] and fact['bits']==p['bits']:
                            state[k]=(fact['lo'],fact['hi'])
        return state
    q=deque([0]);pending={0};steps=0
    while q:
        b=q.popleft();pending.remove(b);steps+=1
        if steps>max(2000,100*len(f['blocks'])):raise RuntimeError('field convergence budget: '+name)
        env=transfer(b)
        if env is None:continue
        for t in sorted(adj[b]):
            state=successor(b,t,env)
            if state is None:continue
            key=b,t;old=incoming.get(key)
            if old is not None:
                state={k:join(old[k],v) for k,v in state.items()}
                if changes[key]>=8:
                    state={k:(top[k][0] if v[0]<old[k][0] else v[0],top[k][1] if v[1]>old[k][1] else v[1]) for k,v in state.items()}
            if state!=old:
                incoming[key]=state;changes[key]+=1
                if t not in pending:q.append(t);pending.add(t)
    for b in sorted(normal):
        env=transfer(b,emit=True)
        if env is None:continue
        for t in sorted(adj[b]):
            s=successor(b,t,env)
            if s is not None:assert (b,t) in incoming and all(contains(incoming[b,t][k],v) for k,v in s.items())
    # No narrowing if a possible successful return is unmodeled, or if
    # a non-normal recovery return exists.
    output={}
    for slot in sorted({r['slot'] for r in f['returns']}):
        rs=[r for r in f['returns'] if r['slot']==slot and (r['status']!='NONNIL' or r['block'] not in normal)]
        if not rs or any(r['root'] not in roots or r['block'] not in normal or (r['block'],r['ordinal'],slot) not in returns for r in rs):continue
        first=roots[rs[0]['root']]
        if any(roots[r['root']]['type']!=first['type'] for r in rs):continue
        output[slot]={}
        for p in first['fields']:
            j=p['index'];interval=None
            for r in rs:
                v=returns[r['block'],r['ordinal'],slot].get(j,machine_range(p['bits']))
                interval=v if interval is None else join(interval,v)
            if interval!=machine_range(p['bits']):
                output[slot][j]=dict(function=name,slot=slot,field=p['name'],index=j,bits=p['bits'],type=first['type'],
                    lo=interval[0],hi=interval[1],possible_success_returns=len(rs),scope='NORMAL_NIL_ERROR_CONTRACT')
    return output,loads,steps

def analyze(root):
    fs=load(root)
    # First derive contracts without assuming any imported contract.
    # This is deliberately one-level: no circular contract inference.
    contracts={}
    for name,f in sorted(fs.items()):
        r,_,_=solve(f,{})
        for slot,facts in r.items():contracts[name,slot]=facts
    loads=[];steps=0
    for name,f in sorted(fs.items()):
        _,ls,n=solve(f,contracts)
        loads.extend(ls);steps+=n
    result=[v for _,facts in sorted(contracts.items()) for _,v in sorted(facts.items())]
    return dict(contracts=result,loads=loads,steps=steps)

def run(root,out):
    d=analyze(root);out.mkdir()
    for name in ('contracts','loads'):
        rs=d[name]
        with (out/(name+'.csv')).open('w',newline='') as f:
            if rs:
                w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
    seeds=defaultdict(dict)
    for r in d['loads']:
        if r['status']=='NARROW':seeds[r['function']][r['value']]=[r['lo'],r['hi']]
    (out/'seeds.json').write_text(json.dumps(seeds,sort_keys=True,indent=2)+'\n')
    summary=dict(contracts=len(d['contracts']),loads=len(d['loads']),narrow_loads=sum(map(len,seeds.values())),steps=d['steps'],postfixpoint='PASS')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))

if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
