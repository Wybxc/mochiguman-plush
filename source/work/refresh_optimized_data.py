"""After running optimize_gore.py, replace the embedded optimized UV data.
Edit the same design parameters in both mochi_core_analytic.py and mochi_core.py
before recomputing; check & revise the page layout if dimensions change."""
from pathlib import Path
import json
W=Path(__file__).resolve().parent
p=W/'mochi_core.py'
D=json.loads((W/'gore_optimized.json').read_text())
def rnd(v):
    if isinstance(v,float):return round(v,7)
    if isinstance(v,list):return [rnd(q) for q in v]
    if isinstance(v,dict):return {k:rnd(q) for k,q in v.items()}
    return v
s=p.read_text().splitlines(keepends=True)
i=next(i for i,q in enumerate(s) if q.startswith('_OPT_DATA = '))
s[i]='_OPT_DATA = '+repr(rnd(D))+'\n'
p.write_text(''.join(s),encoding='utf-8')
