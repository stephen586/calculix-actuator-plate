"""Rapid local preflight. No edits to an existing project, submissions or network calls."""
from pathlib import Path
import sys,hashlib,subprocess,shutil,os,math,json,time,tempfile
root=Path(__file__).resolve().parent
task=root/'task'
data=task/'environment/data/task'
def check(condition,msg):
    if not condition:raise RuntimeError(msg)
for line in (root/'manifest.txt').read_text().splitlines():
    digest,rel=line.split('  ',1)
    check(hashlib.sha256((root/rel).read_bytes()).hexdigest()==digest,'File differs '+rel)
print('PASS package contents')
import gmsh
import meshio
exe=shutil.which('ccx')
check(exe,'ccx missing')
info=subprocess.run([exe,'-v'],capture_output=True,text=True)
check('2.23' in info.stdout+info.stderr and gmsh.__version__=='4.15.2','check solver and Gmsh versions')
prior=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
if prior:
    data=prior/'environment/data/task'
    check((prior/'verifier/report.py').read_bytes()==(task/'verifier/report.py').read_bytes(),'wrapper differs')
gmsh.initialize()
try:
    gmsh.option.setNumber("General.Terminal",0)
    for t in [8,10,12,14,16]:
        gmsh.clear()
        gmsh.model.add("solid")
        gmsh.model.occ.importShapes(str(data/f'bracket_t{t:02d}.step'))
        gmsh.model.occ.synchronize()
        solids=gmsh.model.getEntities(3)
        check(len(solids)==1,'solid count')
        check(max(abs(x-y) for x,y in zip(gmsh.model.getBoundingBox(*solids[0]),[0,-40,0,190,40,t]))<1e-5,'plate bounds')
        check(abs(gmsh.model.occ.getMass(*solids[0])-190*80*t)<1e-4,'plate volume')
finally:gmsh.finalize()
print('PASS five plate dimensions and volumes, CalculiX 2.23 and Gmsh 4.15.2')
sys.path[:0]=[str(task/'verifier'),str(task/'references'),str(root/'checks')]
import grade,gold
from check_one import go
gold.HANDOUT=data
with tempfile.TemporaryDirectory() as tmp:
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal",0)
        gmsh.option.setNumber("Mesh.MshFileVersion",2.2)
        for t in [14,16]:
            f=Path(tmp)/'pilot.inp'
            gold.deck(t,'B',1,f)
            model,actual=go(f,'B',t)
            target=json.loads((root/'evidence/reference'/f'B{t}.json').read_text())[0]
            check(actual and all(math.isclose(actual[k],v,rel_tol=1e-4,abs_tol=1.e-5) for k,v in target.items()),'B coarse rerun discrepancy')
            print(f"PASS B {t} mm coarse, U={actual['U']:.7f} mm")
    finally:gmsh.finalize()
print("PREFLIGHT PASSED. Two coarse reruns only. Verify the complete revised draft on DOP.")
print("Revision folder",task)
