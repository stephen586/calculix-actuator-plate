"""Reaction trend supplement. This solver run is outside the graded answer."""
import sys,math,json,tempfile
from pathlib import Path
from scipy.optimize import brentq
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'task/references'))
import gold
with tempfile.TemporaryDirectory() as scratch:
    gold.APP=Path(scratch)
    gold.HANDOUT=root/'task/environment/data/task'
    gold.gmsh.initialize()
    try:
        gold.gmsh.option.setNumber("General.Terminal",0)
        gold.gmsh.option.setNumber("Mesh.MshFileVersion",2.2)
        deck=gold.deck
        gold.deck=lambda t,case,factor,dest:deck(t,case,5,dest)
        gold.LEVELS=("factor5",)
        extra=gold.solve(16,"A",0)
        print("Factor 5",extra["RN_V"],extra["RP_V"],flush=True)
        gold.deck=lambda t,case,factor,dest:deck(t,case,3,dest)
        gold.LEVELS=("factor3",)
        third=gold.solve(16,"A",0)
    finally:gold.gmsh.finalize()
fourth=json.loads((root/'evidence/reference/A16.json').read_text())[-1]
for label in ("RN_V","RP_V"):
    c,m,f=third[label],fourth[label],extra[label]
    print(label,c,m,f)
    def residual(p):return ((4/3)**p-1)/(1-(4/5)**p)-(c-m)/(m-f)
    if residual(1.e-6)*residual(18.)<0:
        p=brentq(residual,1.e-6,18.)
        print("p",p,"GCI percent",125*abs((m-f)/f)/((5/4)**p-1))
    else:print("No positive stable order")
