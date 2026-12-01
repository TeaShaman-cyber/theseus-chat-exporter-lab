"""Reviewed application adapters for exact SSA sites, not automatic path solving.

Select concrete values from the computed boundary table. Bind each adapter
to the exact function, coordinate, operation, width and fixed operand; fail
closed on missing/ambiguous sites or on a changed template.
"""

def select(rows,fn,line,op,fixed):
    found=[r for r in rows if r['function'].endswith(fn) and int(r['line'])==line
           and r['op']==op and int(r['bits'])==64 and r['fixed_side']=='rhs'
           and int(r['fixed'])==fixed and int(r['safe'])>=0 and int(r['unsafe'])==int(r['safe'])+1]
    if len(found)!=1:raise ValueError((fn,line,op,fixed,len(found)))
    return found[0]
