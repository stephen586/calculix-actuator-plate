import grade as g
import tempfile, subprocess
from pathlib import Path
def go(src,c,t,root=None):
    lines=list(g.include(src,root or src.parent))
    m=g.inspect_deck(lines,t,c)
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        (tmp/'a.inp').write_text(g.observed_input(lines,m))
        p=subprocess.run(['ccx','-i','a'],cwd=tmp,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if p.returncode or '*ERROR' in p.stdout:raise ValueError(p.stdout[-1500:])
        if not m["load_ok"] or not m["spring_ok"]:return m,None
        return m,g.results(m,tmp/'a.dat')
