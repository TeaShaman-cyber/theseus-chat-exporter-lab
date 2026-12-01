"""Require semantic negative controls, not arbitrary nonzero exits."""
import json,re,sys
from pathlib import Path

def accepted(arm,rc,text):
    low=text.lower()
    if any(x in low for x in ('parser error','parsing failed','type checking failed','exception in thread','outofmemoryerror','timed out','terminated abnormally','aborted by an exception')):
        return False
    counts=re.findall(r'gobra found (\d+) errors?\.',low)
    if arm in ('loops','obligations'):
        return rc==0 and counts==['0']
    needle={'invalid-invariant':'loop invariant might not be preserved',
            'overflow':'expression may cause integer overflow',
            'invalid-post':'postcondition might not hold'}[arm]
    return rc==1 and counts==['1'] and needle in low and f'/input/{arm}.gobra:' in low

def verify(root):
    rows=[]
    for arm in ('loops','obligations','invalid-invariant','overflow','invalid-post'):
        if arm=='obligations' and (root/'obligations-status.txt').exists():
            if (root/'certificates.jsonl').stat().st_size != 0:
                raise ValueError('inconsistent empty obligation status')
            rows.append(dict(arm=arm,expected='NO_APPLICABLE_UNIT_CERTIFICATES',accepted=True))
            continue
        text=(root/'logs'/f'{arm}.txt').read_text()
        rc=int((root/'logs'/f'{arm}.exit').read_text())
        good=arm in ('loops','obligations')
        ok=accepted(arm,rc,text)
        rows.append(dict(arm=arm,exit=rc,expected='PASS' if good else 'REJECT',accepted=ok))
    result=dict(arms=rows,accepted=all(x['accepted'] for x in rows))
    (root/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    if not result['accepted']:raise SystemExit(1)
if __name__=='__main__':verify(Path(sys.argv[1]))
