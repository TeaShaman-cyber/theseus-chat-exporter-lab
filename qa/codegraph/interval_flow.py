"""Normal-CFG signed interval worklist, with local-cell and matched-call transfer.

No alias assumptions: only the existing direct nonescaping cells are tracked.
The independent reaching-definition relation gates each modeled load.
Calls are evaluated with the actual signed argument intervals and matched
result slots; opaque/recursive/depth-limited calls return the full type range.
Acyclic and cyclic normal paths are handled by joins and bounded widening.
"""
import csv
import json
import sys
from collections import defaultdict, deque
from pathlib import Path
from intervals import arithmetic, hull, machine_range, restrict, wrap_hull, reachable


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def load_projection(root,field_seeds=None):
    fs={f['function']:f for f in map(json.loads,(root/'numeric_projection.jsonl').read_text().splitlines())}
    memory={(r['function_id'],r['cell'].rsplit('|',1)[1],int(r['block']),int(r['ordinal']),r['kind'])
            for r in rows(root/'memory_events.csv')}
    rd=defaultdict(set)
    for r in rows(root/'reaching'/'definitions.csv'):
        rd[r['function_id'],r['cell'].rsplit('|',1)[1],int(r['load_block']),int(r['load_ordinal'])].add(
            (int(r['def_block']),int(r['def_ordinal']),r['def_kind']))
    calls={(r['caller'],int(r['block']),int(r['ordinal'])):r for r in rows(root/'calls.csv')}
    bounds=defaultdict(list)
    for r in rows(root/'boundary.csv'):
        bounds[r['caller'],int(r['block']),int(r['ordinal'])].append(r)
    for name,f in fs.items():
        events={(m['cell'],m['block'],m['ordinal'],m['kind']) for m in f.get('memory',[])}
        cells={m[0] for m in events}
        assert {(cell,b,o,k) for fn,cell,b,o,k in memory if fn==name and cell in cells}==events,name
        f['rd']={}
        for m in f.get('memory',[]):
            if m['kind']=='load':
                key=(m['cell'],m['block'],m['ordinal'])
                defs=rd[name,*key]
                assert all((m['cell'],*d) in events for d in defs),(name,key)
                f['rd'][key]=defs
        for n in f['nodes'].values():
            if n['op']=='call':
                c=calls[name,n['block'],n['ordinal']]
                assert c['resolution']=='static_local' and c['callee']==n['callee']
                boundary=bounds[name,n['block'],n['ordinal']]
                assert any(r['kind']=='call_kind' and r['value']=='*ssa.Call' for r in boundary)
                target=fs[n['callee']]
                expected_returns={(r['block'],r['ordinal']) for r in target.get('returns',[]) if r['slot']==n['result_slot']}
                actual_returns={tuple(map(int,r['origin'].split(':')[1:])) for r in boundary
                                if r['kind']=='return' and int(r['slot'])==n['result_slot']}
                assert expected_returns==actual_returns,(name,n['callee'],n['result_slot'])
                assert target['result_bits'][str(n['result_slot'])]==n['bits']
                for p,v in n.get('call_args',{}).items():
                    assert target['nodes'][p]['bits']==f['nodes'][v]['bits'],(name,p,v)
                    actual=[r for r in boundary if r['kind']=='argument' and r['slot']==p.split(':')[1]]
                    assert len(actual)==1
                    origin=actual[0]['origin']
                    if v.startswith(('i:','p:','f:')):
                        expected=v.replace('i:','instruction:',1).replace('p:','parameter:',1).replace('f:','free:',1)
                        assert origin==expected,(name,p,v,origin)
                    elif v.startswith('c:'):
                        assert origin=='constant'
    if field_seeds is not None:
        for name,seeds in field_seeds.items():
            f=fs[name]
            for v,r in seeds.items():
                n=f['nodes'][v]
                assert n['op']=='top' and n['block']>=0
                assert len(r)==2 and r[0]<=r[1] and contains(machine_range(n['bits']),r)
            f['field_seeds']={v:tuple(r) for v,r in seeds.items()}
    return fs


def join(a,b):
    return min(a[0],b[0]),max(a[1],b[1])


def contains(a,b):
    return a[0]<=b[0] and b[1]<=a[1]


class Analyzer:
    def __init__(self,functions,max_depth=5,max_contexts=4000):
        self.fs=functions
        self.max_depth=max_depth
        self.max_contexts=max_contexts
        self.cache={}
        self.fallbacks=0
        self.steps=0
        self.widenings=0

    def call(self,n,env,stack):
        callee=n['callee'];slot=str(n['result_slot']);top=machine_range(n['bits'])
        args={p:env[v] for p,v in n.get('call_args',{}).items()}
        key=(callee,tuple(sorted(args.items())),stack)
        if callee in stack or len(stack)>=self.max_depth or len(self.cache)>=self.max_contexts:
            self.fallbacks+=1
            return top
        if key not in self.cache:
            self.cache[key]=self.solve(self.fs[callee],args,stack+(callee,))[0]
        return self.cache[key].get(slot,top)

    def solve(self,f,params,stack,record=False):
        nodes=f['nodes'];name=f['function']
        tops={v:machine_range(n['bits']) for v,n in nodes.items()}
        for m in f.get('memory',[]):
            tops['mem:'+m['cell']]=machine_range(m['bits'])
        initial=dict(tops)
        for v,n in nodes.items():
            if n['op']=='const':initial[v]=(int(n['literal']),)*2
        for v,r in params.items():
            assert v.startswith('p:') and contains(tops[v],r)
            initial[v]=r
        adj=defaultdict(set);pred=defaultdict(set)
        for a,b in f['cfg']:adj[a].add(b);pred[b].add(a)
        normal=reachable(adj)
        indeg={b:len(pred[b]) for b in f['blocks']}
        q=deque(b for b,d in indeg.items() if not d)
        visited=0
        while q:
            a=q.popleft();visited+=1
            for b in adj[a]:
                indeg[b]-=1
                if indeg[b]==0:q.append(b)
        acyclic=visited==len(indeg)
        guards={}
        for g in f['guards']:
            if g['true']!=g['false']:
                guards[g['block'],g['true']]=(g,True)
                guards[g['block'],g['false']]=(g,False)
        actions=defaultdict(list)
        for v,n in nodes.items():
            if n['block']>=0:actions[n['block']].append((n['ordinal'],0,v,n))
        for m in f.get('memory',[]):actions[m['block']].append((m['ordinal'],1,m['cell'],m))
        for s in f['sinks']:actions[s['block']].append((s['ordinal'],2,s['value'],s))
        for r in f.get('returns',[]):actions[r['block']].append((r['ordinal'],3,r['value'],r))
        for a in actions.values():a.sort(key=lambda x:x[:3])
        incoming={}
        changes=defaultdict(int)
        ops=[];sinks=[];loads=[];call_results=[];returns={}
        def add_result(slot,r):
            returns[slot]=join(returns[slot],r) if slot in returns else r
        def transfer(b,emit=False):
            states=[incoming[p,b] for p in sorted(pred[b]) if (p,b) in incoming]
            if b==0:states.insert(0,initial)
            if not states:return None
            env=dict(states[0])
            for s in states[1:]:
                env={v:join(r,s[v]) for v,r in env.items()}
            # Phi operands are read from their own incoming edge, simultaneously.
            phis={}
            for _,kind,v,n in actions[b]:
                if kind==0 and n['op']=='phi':
                    parts=[incoming[p,b][a] for a,p in zip(n['args'],n['preds']) if (p,b) in incoming]
                    phis[v]=hull(parts) if parts else tops[v]
            env.update(phis)
            for _,kind,v,n in actions[b]:
                if kind==0:
                    op=n['op'];args=n.get('args',[])
                    if op=='phi':continue
                    if op in ('add','sub','mul'):
                        a,c=(env[x] for x in args)
                        r,flag=arithmetic(op,a,c,n['bits'])
                        env[v]=r
                        if emit:ops.append(dict(function=name,value=v,block=b,ordinal=n['ordinal'],line=n['line'],bits=n['bits'],op=op,type=n['type'],
                            lhs_lo=a[0],lhs_hi=a[1],rhs_lo=c[0],rhs_hi=c[1],lo=r[0],hi=r[1],may_wrap=flag,acyclic=acyclic))
                    elif op=='convert':env[v]=wrap_hull(*env[args[0]],n['bits'])
                    elif op=='copy':env[v]=env[args[0]]
                    elif op=='len':env[v]=(0,tops[v][1])
                    elif op=='call':
                        env[v]=self.call(n,env,stack)
                        if emit:
                            r=env[v];call_results.append(dict(function=name,value=v,block=b,ordinal=n['ordinal'],callee=n['callee'],slot=n['result_slot'],bits=n['bits'],lo=r[0],hi=r[1],status='NARROWER_THAN_TYPE' if r!=tops[v] else 'FULL_TYPE_RANGE'))
                    else:env[v]=f.get('field_seeds',{}).get(v,tops[v])
                elif kind==1:
                    key='mem:'+v
                    if n['kind']=='alloc':env[key]=(0,0)
                    elif n['kind']=='store':env[key]=env.get(n.get('value'),tops[key])
                    else:
                        defs=f['rd'].get((v,b,n['ordinal']),set())
                        value=n['value'];env[value]=env[key] if defs else tops[value]
                        if emit:loads.append(dict(function=name,cell=v,block=b,ordinal=n['ordinal'],
                            definitions=len(defs),lo=env[value][0],hi=env[value][1],status='RD_LINKED' if defs else 'UNKNOWN'))
                elif kind==2:
                    if emit:
                        r=env[v];sinks.append(dict(function=name,**n,bits=nodes[v]['bits'],lo=r[0],hi=r[1],normal_entry=True,acyclic=acyclic))
                elif emit:add_result(str(n['slot']),env[v])
            return env
        def successor(a,b,env):
            result=dict(env)
            if (a,b) in guards:
                g,truth=guards[a,b];v=g['value']
                r=restrict(result[v],g['op'],int(g['literal']),truth)
                if r is None:return None
                result[v]=r
            return result
        queue=deque([0]);pending={0};steps=0
        while queue:
            b=queue.popleft();pending.remove(b);steps+=1
            if steps>max(2000,100*len(f['blocks'])):raise RuntimeError('interval convergence budget exceeded: '+name)
            env=transfer(b)
            if env is None:continue
            for t in sorted(adj[b]):
                state=successor(b,t,env)
                if state is None:continue
                key=(b,t);old=incoming.get(key)
                if old is not None:
                    state={v:join(old[v],r) for v,r in state.items()}
                    if changes[key]>=8:
                        wide={v:(tops[v][0] if r[0]<old[v][0] else r[0],
                                 tops[v][1] if r[1]>old[v][1] else r[1]) for v,r in state.items()}
                        self.widenings+=sum(wide[v]!=state[v] for v in state)
                        state=wide
                if old!=state:
                    incoming[key]=state;changes[key]+=1
                    if t not in pending:queue.append(t);pending.add(t)
        self.steps+=steps
        # Independently re-evaluate every reachable edge at the fixed point;
        # the resulting abstract transfer must be included in the saved state.
        for b in sorted(normal):
            env=transfer(b,emit=True)
            if env is None:continue
            for t in sorted(adj[b]):
                state=successor(b,t,env)
                if state is not None:
                    assert (b,t) in incoming and all(contains(incoming[b,t][v],r) for v,r in state.items()),(name,b,t)
        # Recovery blocks are not ordinary CFG predecessors. If a function
        # exposes a non-normal return, do not summarize its result narrowly.
        for slot,bits in f.get('result_bits',{}).items():
            if slot not in returns or any(str(r['slot'])==slot and r['block'] not in normal for r in f.get('returns',[])):
                returns[slot]=machine_range(bits)
        if not record:return returns,None
        # Explicit unknown evidence for sinks outside the normal entry.
        observed={(s['block'],s['ordinal'],s['slot']) for s in sinks}
        for s in f['sinks']:
            if (s['block'],s['ordinal'],s['slot']) not in observed:
                r=tops[s['value']]
                sinks.append(dict(function=name,**s,bits=nodes[s['value']]['bits'],lo=r[0],hi=r[1],normal_entry=False,acyclic=acyclic))
        seen_loads={(r['cell'],r['block'],r['ordinal']) for r in loads}
        for m in f.get('memory',[]):
            if m['kind']=='load' and (m['cell'],m['block'],m['ordinal']) not in seen_loads:
                lo,hi=tops[m['value']]
                loads.append(dict(function=name,cell=m['cell'],block=m['block'],ordinal=m['ordinal'],definitions=len(f['rd'].get((m['cell'],m['block'],m['ordinal']),set())),lo=lo,hi=hi,status='UNKNOWN_NOT_VISITED'))
        return returns,dict(operations=ops,sinks=sinks,loads=loads,call_results=call_results)

    def run(self):
        result={'operations':[],'sinks':[],'loads':[],'call_results':[]}
        for name,f in sorted(self.fs.items()):
            _,r=self.solve(f,{},(name,),record=True)
            for k in result:result[k].extend(r[k])
        return result


def run(root,out,field_seeds=None):
    analyzer=Analyzer(load_projection(root,field_seeds))
    result=analyzer.run()
    out.mkdir()
    for name,rs in result.items():
        with (out/(name+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
    summary=dict(operations=len(result['operations']),may_wrap=sum(r['may_wrap'] for r in result['operations']),
                 sinks=len(result['sinks']),positive_sinks=sum(r['lo']>0 and r['normal_entry'] for r in result['sinks']),
                 loads=len(result['loads']),rd_linked_loads=sum(r['status']=='RD_LINKED' for r in result['loads']),
                 call_results=len(result['call_results']),narrow_call_results=sum(r['status']=='NARROWER_THAN_TYPE' for r in result['call_results']),
                 contexts=len(analyzer.cache),fallbacks=analyzer.fallbacks,worklist_steps=analyzer.steps,
                 widened_values=analyzer.widenings,postfixpoint='PASS')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--field-seeds',type=Path)
    a=p.parse_args()
    run(a.root,a.out,json.loads(a.field_seeds.read_text()) if a.field_seeds else None)
