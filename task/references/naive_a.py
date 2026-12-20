"""Rebuild the study in a clean app directory, with solver scratch outside fea/."""
from pathlib import Path
import json, collections, math, os, subprocess, tempfile
import numpy as np
import gmsh
import meshio

VARIANT = "naive_a"
APP = Path(os.getenv("PLATE_APP", "/app")).resolve()
HANDOUT = APP / "data/task"
LEVELS = ("coarse", "medium", "fine")
PADS = dict(RN=(15,-20), RP=(15,20), FN=(55,-20), FP=(55,20))

def require(valid, why):
    if not valid:
        raise ValueError(why)

def grid(t, factor):
    gmsh.clear()
    gmsh.model.add("plate")
    model = gmsh.model
    model.occ.importShapes(str(HANDOUT / f"bracket_t{t:02d}.step"))
    model.occ.synchronize()
    solids = model.getEntities(3)
    require(len(solids)==1 and np.allclose(model.getBoundingBox(*solids[0]),
            [0,-40,0,190,40,t], atol=1e-5,rtol=0), "STEP dimensions")
    require(abs(model.occ.getMass(*solids[0])-190*80*t)<1e-4, "STEP volume")
    for d, e in model.getEntities(1):
        box = np.array(model.getBoundingBox(d,e))
        axis = np.argmax(box[3:]-box[:3])
        model.mesh.setTransfiniteCurve(e, (19,8,2)[axis]*factor+1)
    for d, face in model.getEntities(2):
        model.mesh.setTransfiniteSurface(face)
        model.mesh.setRecombine(d,face)
    model.mesh.setTransfiniteVolume(solids[0][1])
    model.mesh.generate(3)
    with tempfile.TemporaryDirectory() as td:
        f = Path(td)/"plate.msh"
        gmsh.write(str(f))
        msh = meshio.read(f)
    bricks = msh.get_cells_type("hexahedron")
    require(len(bricks)==304*factor**3, "hex count")
    return msh.points, bricks

def deck(t, case, factor, dest):
    # The first two controls change one B assumption. The third changes the interaction calculation.
    fixed = case=="B" and VARIANT=="naive_a"
    yc = 20 if case=="B" and VARIANT!="naive_b" else 0
    force = (300,0,-1000) if case=="B" else (0,0,-1200)
    xyz, bricks = grid(t,factor)
    def patch(x0,y0,z):
        out = {}
        for n,(x,y,h) in enumerate(xyz,1):
            a,b = abs(x-x0),abs(y-y0)
            if a<=5.00001 and b<=10.00001 and abs(h-z)<1e-6:
                out[n]=(10/factor)**2/200/(2 if a>4.99999 else 1)/(2 if b>9.99999 else 1)
        require(abs(sum(out.values())-1)<1e-9, "patch coverage")
        return out
    pads={p:patch(*xy,0) for p,xy in PADS.items()}
    load=patch(175,yc,t)
    lines=["*HEADING","Actuator plate", "** UNITS mm N","*NODE"]
    for n,(x,y,z) in enumerate(xyz,1):
        lines.append(f"{n},{x:.8f},{y:.8f},{z:.8f}")
    lines.append("*ELEMENT,TYPE=C3D8I,ELSET=SOLID")
    for e,conn in enumerate(bricks+1,1):
        lines.append(str(e)+","+",".join(map(str,conn)))
    kmap=collections.defaultdict(list)
    for w in pads.values():
        for n,f in w.items():
            for d,k in enumerate((80000,80000,50000),1):
                kmap[d,k*f].append(n)
    if not fixed:
        props=[]
        eid=len(bricks)
        for j,((d,k),ns) in enumerate(kmap.items(),1):
            lines.append(f"*ELEMENT,TYPE=SPRING1,ELSET=SP{j}")
            for n in ns:
                eid+=1
                lines.append(f"{eid},{n}")
            props.extend([f"*SPRING,ELSET=SP{j}",str(d),f"{k:.8f}"])
        lines.extend(props)
    def putset(kind,name,ids):
        lines.append(f"*{kind},{kind}={name}")
        ids=sorted(ids)
        for i in range(0,len(ids),16):
            lines.append(",".join(map(str,ids[i:i+16])))
    mids=xyz[bricks,0].mean(axis=1)
    gauge=np.flatnonzero((mids>70)&(mids<150))+1
    putset("ELSET","GAUGE",gauge)
    putset("NSET","LOAD",load)
    putset("NSET","SUPPORTS",set().union(*pads.values()))
    lines+=["*MATERIAL,NAME=STEEL","*ELASTIC","210000.,0.30","*SOLID SECTION,ELSET=SOLID,MATERIAL=STEEL"]
    if fixed:
        lines+=["*BOUNDARY","SUPPORTS,1,3,0."]
    lines+=["*STEP","*STATIC","*CLOAD"]
    for n,weight in load.items():
        for d in (3,1):
            if force[d-1]:
                lines.append(f"{n},{d},{force[d-1]*weight:.8f}")
    lines+=["*NODE PRINT,NSET=LOAD","U","*NODE PRINT,NSET=SUPPORTS",
            "RF" if fixed else "U","*EL PRINT,ELSET=GAUGE","S","*END STEP"]
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text("\n".join(lines)+"\n")
    return pads,load,fixed,8*len(gauge)

def solve(t,case,i):
    dest=APP/f"fea/{case}/t{t:02d}/{LEVELS[i]}.inp"
    pads,load,fixed,nstress=deck(t,case,2**i,dest)
    print("Solving",dest.relative_to(APP),flush=True)
    with tempfile.TemporaryDirectory() as td:
        job=Path(td)/"plate.inp"
        job.write_bytes(dest.read_bytes())
        result=subprocess.run(["ccx","-i","plate"],cwd=td,stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,text=True,env=dict(os.environ,CCX_NPROC_EQUATION_SOLVER="1"),timeout=220)
        require(result.returncode==0 and "Job finished" in result.stdout and "*ERROR" not in result.stdout,result.stdout[-1500:])
        rows=job.with_suffix(".dat").read_text().splitlines()
    field={}
    stress=[]
    for raw in rows:
        v=raw.replace("D+","E+").replace("D-","E-").split()
        if not v or not v[0].isdigit(): continue
        if len(v)==4:
            field[int(v[0])]=np.array(v[1:],float)
        if len(v)==8:
            stress.append(list(map(float,v[2:])))
    require(len(stress)==nstress,"incomplete gauge stress record")
    sx,sy,sz,xy,xz,yz = np.array(stress).T
    S=np.sqrt(((sx-sy)**2+(sy-sz)**2+(sz-sx)**2)/2+3*(xy**2+xz**2+yz**2))
    rec={"U":max(abs(field[n][2]) for n in load),"S":max(S)}
    for p,w in pads.items():
        forces=sum((field[n] if fixed else -np.array([80000,80000,50000])*f*field[n]) for n,f in w.items())
        rec[p+"_RZ"]=forces[2]
        rec[p+"_V"]=math.hypot(*forces[:2])
    return rec


def interaction(r,p):
    return max(-r[p+"_RZ"],0.)/3000 + (r[p+"_V"]/350)**2

def envelope(a,b,p):
    qa,qb=interaction(a,p),interaction(b,p)
    if VARIANT=="naive_c":
        # Mistake: combine independent peaks which need not occur simultaneously.
        return max(0,-a[p+"_RZ"],-b[p+"_RZ"])/3000+(max(a[p+"_V"],b[p+"_V"])/350)**2
    return max(qa,qb)

def study(t,case):
    records=[solve(t,case,i) for i in range(3)]
    for rec in records:
        for pad in PADS:rec[pad+"_I"]=interaction(rec,pad)
    c,m,f=records
    ret=dict(f)
    for k in c:
        a,b=c[k]-m[k],m[k]-f[k]
        ret["GCI_"+k]=125*abs(b/f[k])/(a/b-1) if a*b>0 and abs(a)>abs(b) and f[k] else None
    if os.getenv("PLATE_RECORDS"):
        (Path(os.environ["PLATE_RECORDS"])/f"{case}{t}.json").write_text(json.dumps(records,indent=2))
    return ret

def physical(v):
    return (v["U"]<=.65 and v["S"]<=150 and
            all(abs(v[p+"_RZ"])<=3000 and v[p+"_V"]<=350 for p in PADS))

def govern(x,y,tol):
    return "TIE" if abs(x-y)<=tol else "A" if x>y else "B"

def main():
    require(not (APP/"answer.txt").exists() and not any((APP/"fea").glob("*")), "Use a fresh output directory")
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal",0)
        gmsh.option.setNumber("Mesh.MshFileVersion",2.2)
        gmsh.option.setNumber("Mesh.ElementOrder",1)
        sweep={t:study(t,"A") for t in (8,10,12,14,16)}
        second={t:study(t,"B") for t,v in sweep.items() if v["U"]<=.65}
    finally:
        gmsh.finalize()
    answer=[]
    def emit(key,v,unit=""):
        value="unresolved" if v is None else f"{v:.10g} {unit}".strip()
        answer.append(f"{key}: {value}")
    viable=[]
    for t,a in sweep.items():
        for k,unit in (("U","mm"),("GCI_U","%")):
            emit(f"A_t{t:02d}_{k}",a[k],unit)
        if VARIANT=="gold":
            require(a["GCI_U"] is not None and a["GCI_U"]<=1,"unresolved A screening")
        if t not in second:continue
        b=second[t]
        for c,v in [("A",a),("B",b)]:
            prefix=f"{c}_t{t:02d}_"
            if c=="B":
                emit(prefix+"U",v["U"],"mm")
                emit(prefix+"GCI_U",v["GCI_U"],"%")
            emit(prefix+"S",v["S"],"MPa")
            emit(prefix+"GCI_S",v["GCI_S"],"%")
            for p in PADS:
                for k in ("RZ","V"):
                    emit(prefix+p+"_"+k,v[p+"_"+k],"N")
            if VARIANT=="gold":
                require(v["GCI_U"] is not None and v["GCI_U"]<=1 and v["GCI_S"] is not None and v["GCI_S"]<=10,"insufficient convergence")
        q=[]
        for p in PADS:
            for k in ("RZ","V"):
                key=p+"_"+k
                answer.append(f"GOV_t{t:02d}_{key}: "+govern(abs(a[key]),abs(b[key]),.1))
            q.append(envelope(a,b,p))
            emit(f"I_t{t:02d}_{p}",q[-1])
            answer.append(f"GOV_t{t:02d}_{p}_I: "+govern(interaction(a,p),interaction(b,p),.0001))
        if physical(a) and physical(b) and max(q)<=1:viable.append(t)
    if viable:
        t=min(viable)
        emit("SELECTED",t,"mm")
        emit("MASS",190*80*t*7.85e-6,"kg")
    else:answer+=["SELECTED: NONE","MASS: NA"]
    size=sum(p.stat().st_size for p in (APP/"fea").rglob("*") if p.is_file())
    require(size<50_000_000,"artifact size")
    (APP/"answer.txt").write_text("\n".join(answer)+"\n")
    print(len(answer),"lines and",size,"input bytes",flush=True)
if __name__=="__main__":main()
