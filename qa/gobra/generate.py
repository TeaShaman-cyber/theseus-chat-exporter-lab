"""Translate arithmetic obligations, not whole Go CFGs, into Gobra.

The graph checker from #35 remains the authority for extracting mandatory
guards. No claim that these functions are a verified translation of Go.
"""
import json
import sys
from pathlib import Path

def check_certificate(c):
    def require(ok):
        if not ok: raise ValueError('inconsistent certificate')
    require(c['bits']==64)
    mn,mx=-2**63,2**63-1
    lo,hi=c['lower'],c['upper']
    require(mn<=lo<=hi<=mx)
    bases=[x['literal'] for x in c['bases']]
    require(bool(bases) and min(bases)==lo and all(lo<=x<=hi for x in bases))
    caps=[]
    for l in c['latches']:
        pre=l['pre'];post=l['post']
        opts=([pre['upper']+1] if pre else [])+([post['upper']] if post else [])
        require(bool(opts) and min(opts)==l['cap'])
        require(min(hi,pre['upper'] if pre else mx)<mx)
        caps.append(l['cap'])
    require(bool(caps) and max(bases+caps)==hi)
    g=c['target_guard'];top=min(hi,g['upper'] if g else mx)
    require(lo<=top<mx and (c['result_lo'],c['result_hi'])==(lo+1,top+1))

def generate(cs):
    chunks=['package obligations\n'];rows=[]
    for i,c in enumerate(cs):
        check_certificate(c)
        lo,hi=c['lower'],c['upper']
        for j,b in enumerate(c['bases']):
            name=f'c{i:03d}_base_{j:02d}'
            chunks.append(f'ensures {lo} <= y && y <= {hi}\nfunc {name}() (y int64) {{\n return {b["literal"]}\n}}')
            rows.append(dict(name=name,kind='base',certificate=i,function=c['function'],value=c['value'],part=j))
        for j,l in enumerate(c['latches']):
            name=f'c{i:03d}_latch_{j:02d}'
            pre=f'requires {lo} <= x && x <= {hi}\n'
            if l['pre']:pre+=f'requires x <= {l["pre"]["upper"]}\n'
            post=f'ensures ok ==> ({lo} <= y && y <= {hi})\n'
            body=' y = x + 1\n'
            if l['post']:body+=f' if y > {l["post"]["upper"]} {{ return x, false }}\n'
            body+=' return y, true\n'
            chunks.append(pre+post+f'func {name}(x int64) (y int64, ok bool) {{\n'+body+'}')
            rows.append(dict(name=name,kind='latch',certificate=i,function=c['function'],value=c['value'],part=j))
        name=f'c{i:03d}_target_00'
        pre=f'requires {lo} <= x && x <= {hi}\n'
        if c['target_guard']:pre+=f'requires x <= {c["target_guard"]["upper"]}\n'
        chunks.append(pre+f'ensures {c["result_lo"]} <= y && y <= {c["result_hi"]}\nfunc {name}(x int64) (y int64) {{\n y = x + 1\n return y\n}}')
        rows.append(dict(name=name,kind='target',certificate=i,function=c['function'],value=c['value'],part=0))
    return '\n\n'.join(chunks)+'\n',rows

def main():
    cs=list(map(json.loads,Path(sys.argv[1]).read_text().splitlines()))
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    src,rows=generate(cs)
    (out/'obligations.gobra').write_text(src)
    (out/'obligations.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(f'Generated {len(rows)} obligations')
if __name__=='__main__':main()
