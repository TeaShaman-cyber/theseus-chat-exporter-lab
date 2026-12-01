"""Check stored path/operand certificates independently of path exploration."""
import csv
import json
import sys
from pathlib import Path

def verify(root,out):
    fs={f['function']:f for f in map(json.loads,(root/'numeric_projection.jsonl').read_text().splitlines())}
    with (root/'interval-field-flow/operations.csv').open() as h:
        expected={(r['function'],r['value']) for r in csv.DictReader(h) if r['may_wrap']=='True'}
    rs=list(map(json.loads,(out/'results.jsonl').read_text().splitlines()))
    assert len(rs)==len(expected) and {(r['function'],r['value']) for r in rs}==expected
    points=[];paths=[]
    for r in rs:
        f=fs[r['function']];n=f['nodes'][r['value']]
        assert n['op']==r['op'] and n['bits']==r['bits']
        mn,mx=-(1<<(r['bits']-1)),(1<<(r['bits']-1))-1
        w=r['witness'];status=r['status']
        if status=='SAFE_IN_COMPLETE_MODEL':
            assert not r['cutoffs'] and r['hits']>0 and mn<=r['raw_lo']<=r['raw_hi']<=mx and w is None
        elif status=='UNREACHED_IN_MODEL':
            assert not r['cutoffs'] and not r['hits'] and w is None
        elif status=='UNKNOWN_BUDGET':
            assert r['cutoffs']>0 and w is None
        elif status=='ABSTRACT_WITNESS':
            assert w is not None
            path=w['path'];edges=set(map(tuple,f['cfg']))
            assert path[0]==0 and path[-1]==n['block']
            assert all(e in edges for e in zip(path,path[1:]))
            assignment=w['assignment']
            assert set(assignment)==set(w['root_domains'])
            assert all(lo<=assignment[k]<=hi for k,(lo,hi) in w['root_domains'].items())
            def eval_expr(e):
                v,a,b=e
                return b if v is None else a*assignment[v]+b
            x,y=map(eval_expr,[w['lhs_expression'],w['rhs_expression']])
            assert (x,y)==(w['lhs_value'],w['rhs_value'])
            assert mn<=x<=mx and mn<=y<=mx
            raw={'add':lambda:x+y,'sub':lambda:x-y,'mul':lambda:x*y}[r['op']]()
            assert raw==w['raw'] and (raw<mn or raw>mx)
            assert w['raw_lo']<=raw<=w['raw_hi']
            points.append(dict(function=r['function'],value=r['value'],bits=r['bits'],op=r['op'],lhs=x,rhs=y,raw=raw))
            for j,(a,b) in enumerate(zip(path,path[1:])):
                paths.append(dict(function=r['function'],value=r['value'],step=j,src=a,dst=b))
        else:raise ValueError(status)
    for name,data,keys in [('points',points,['function','value','bits','op','lhs','rhs','raw']),('paths',paths,['function','value','step','src','dst'])]:
        with (out/(name+'.csv')).open('w',newline='') as h:
            writer=csv.DictWriter(h,fieldnames=keys,lineterminator='\n');writer.writeheader();writer.writerows(data)
    print(json.dumps(dict(sites=len(rs),points=len(points),path_edges=len(paths),scope='ARITHMETIC_AND_CFG_CERTIFICATES_ONLY')))
if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]))
