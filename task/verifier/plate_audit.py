"""Inspect the entire plate, recover physical gauge points and audit the two interfaces."""
from collections import defaultdict
from pathlib import Path
import math, re
import numpy as np

LEVELS=("coarse","medium","fine")
PADS={"RN":(10,20,-30,-10),"RP":(10,20,10,30),"FN":(50,60,-30,-10),"FP":(50,60,10,30)}
class EvidenceError(ValueError):
    pass
def need(ok,why):
    if not ok: raise EvidenceError(why)
def num(s):
    x=float(s.upper().replace("D","E"))
    need(math.isfinite(x),"nonfinite entry")
    return x
def norm(v):
    return float(np.linalg.norm(v))
def include(path,root,stack=(),budget=None):
    if budget is None: budget=[55_000_000]
    path=path.resolve()
    need(path.is_relative_to(root.resolve()) and path not in stack and len(stack)<20,"include outside fea or cycle")
    budget[0]-=path.stat().st_size
    need(budget[0]>=0,"expanded input too large")
    for line in path.read_text().splitlines():
        if re.match(r"^\s*\*INCLUDE\b",line,re.I):
            m=re.fullmatch(r"\s*\*INCLUDE\s*,\s*INPUT\s*=\s*(.+?)\s*",line,re.I)
            need(m,"include syntax")
            rel=Path(m[1].strip("\"'"))
            need(not rel.is_absolute(),"absolute include")
            yield from include(path.parent/rel,root,stack+(path,),budget)
        else:
            yield line
def parse(lines):
    blocks=[]
    for line in lines:
        s=line.strip().upper()
        if not s or s.startswith("**"): continue
        if s.startswith("*"):
            parts=[a.strip() for a in s[1:].split(",")]
            opts={}
            for a in parts[1:]:
                k,_,v=a.partition("=")
                opts[k.strip()]=v.strip()
            blocks.append((parts[0],opts,[]))
        else:
            need(blocks,"orphan data")
            blocks[-1][-1].append([x.strip() for x in s.rstrip(",").split(",")])
    return blocks

def addset(sets,key,opts,rows):
    for r in rows:
        if "GENERATE" in opts:
            a,b=map(int,r[:2])
            step=int(r[2]) if len(r)>2 else 1
            need(0<a<=b and step>0 and (b-a)//step<500000,"set bounds")
            sets[key].update(range(a,b+1,step))
        else:
            for x in r: sets[key].update(ids(sets,x))
def ids(sets,x):
    if x.isdigit():return [int(x)]
    need(x in sets,"unknown set "+x)
    return sets[x]
from functools import lru_cache
from itertools import product
# CCX element connectivity, face IDs and integration-point order (gauss.f).
NODES={"C3D4":4,"C3D10":10,"C3D8":8,"C3D8R":8,"C3D8I":8,"C3D20":20,"C3D20R":20}
HEX=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
HE=[(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
TE=[(0,1),(1,2),(2,0),(0,3),(1,3),(2,3)]
HF=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
TF=[(0,1,2),(0,3,1),(1,3,2),(2,3,0)]
EPS=2.e-5

def shapes(ty,q):
    n=NODES[ty]
    if n in (4,10):
        l=np.r_[1-sum(q),q]
        return l if n==4 else np.r_[l*(2*l-1),[4*l[i]*l[j] for i,j in TE]]
    a=HEX*q
    corners=np.prod(1+a,axis=1)/8
    if n==8:return corners
    mids=[]
    for i,j in HE:
        h=(HEX[i]+HEX[j])/2
        mids.append(np.prod(1+h*q)*(1-np.sum((h==0)*q*q))/4)
    return np.r_[corners*(a.sum(1)-2),mids]

@lru_cache(None)
def scheme(ty):
    n=NODES[ty]
    if n in (4,10):
        a,b=.138196601125011,.585410196624968
        pts=[(.25,)*3] if n==4 else [(a,a,a),(b,a,a),(a,b,a),(a,a,b)]
        integ=[(pts[0],1/6)]
    else:
        order=1 if ty=="C3D8R" else 3 if ty=="C3D20" else 2
        pts=[p[::-1] for p in product(np.polynomial.legendre.leggauss(order)[0],repeat=3)]
        integ=[(p,1.) for p in product([-1/np.sqrt(3),1/np.sqrt(3)],repeat=3)]
    # Straight edges. Quadratic geometry reduces to its linear map.
    base="C3D4" if n in (4,10) else "C3D8"
    gradients=[(np.stack([shapes(base,np.array(q)+1e-25j*d).imag/1e-25 for d in np.eye(3)]),w) for q,w in integ]
    return np.array([shapes(ty,np.array(q)) for q in pts]),gradients

@lru_cache(None)
def face_indices(ty):
    n=NODES[ty]
    edges,faces,nc=(TE,TF,4) if n in (4,10) else (HE,HF,8)
    pos={tuple(sorted(e)):i+nc for i,e in enumerate(edges)}
    return [(f+tuple(pos[tuple(sorted(ij))] for ij in zip(f,f[1:]+f[:1])) if n>nc else f) for f in faces]

def geometry(nodes,solids,t):
    # Pair matching solid faces by connectivity rather than assuming a tensor grid.
    groups=defaultdict(list)
    for e,(ty,con) in solids.items():groups[ty].append(e)
    gauge={}
    outer={}
    volume=0.
    plate=set()
    hsum=0.
    for ty,eids in groups.items():
        n=NODES[ty]
        ne=4 if n in (4,10) else 8
        faces=face_indices(ty)
        N,D=scheme(ty)
        for start in range(0,len(eids),8192):
            batch=eids[start:start+8192]
            conn=np.array([solids[e][1] for e in batch])
            plate.update(int(x) for x in conn.ravel())
            xyz=np.array([[nodes[j] for j in solids[e][1]] for e in batch])
            need(np.all(xyz.min((0,1))>=[-EPS,-40-EPS,-EPS]) and
                 np.all(xyz.max((0,1))<=[190+EPS,40+EPS,t+EPS]),"solid outside STEP envelope")
            if n!=ne:
                for j,(a,b) in enumerate(TE if ne==4 else HE,ne):
                    need(np.max(abs(xyz[:,j]-.5*(xyz[:,a]+xyz[:,b])))<EPS,"curved element geometry needs review")
            for grad,w in D:
                jac=np.linalg.det(grad@xyz[:,:ne,:])
                need(np.min(jac)>1e-12,"non-positive solid Jacobian")
                volume+=float(jac.sum())*w
            # Use physical integration points even when an element straddles the strip.
            x=xyz[:,:,0]@N.T
            mask=(x>=70-1e-7)&(x<=150+1e-7)
            for j,e in enumerate(batch):
                if mask[j].any():gauge[e]=frozenset(np.where(mask[j])[0]+1)
                con=solids[e][1]
                for side,ind in enumerate(faces,1):
                    fc=tuple(con[k] for k in ind)
                    key=tuple(sorted(fc))
                    if key in outer:del outer[key]
                    else:outer[key]=(e,side,fc)
    need(gauge and abs(volume-190*80*t)<.00001*190*80*t,"volume or gauge coverage")
    xyz=np.array([nodes[j] for j in plate])
    need(len(np.unique(xyz.round(7),axis=0))==len(plate),"unjoined coincident solid nodes")
    skins={}
    area=np.zeros(6)
    # No internal free faces and all six outside areas must match the STEP solid.
    for e,side,fc in outer.values():
        k=3 if len(fc) in (3,6) else 4
        pts=np.array([nodes[j] for j in fc[:k]])
        where=np.where((np.ptp(pts,axis=0)<EPS)&((abs(pts[0]-[0,-40,0])<EPS)|(abs(pts[0]-[190,40,t])<EPS)))[0]
        need(len(where)==1,"unpaired interior, degenerate or nonconforming face")
        j=int(where[0])
        plane=2*j+int(abs(pts[0,j]-[190,40,t][j])<EPS)
        area[plane]+=.5*norm(np.cross(pts[2]-pts[0],pts[-1]-pts[1]))
        if plane in (4,5):skins[e,side]=(fc,pts[:,:2],plane)
    need(np.allclose(area,[80*t]*2+[190*t]*2+[190*80]*2,rtol=2e-5),"outside face areas")
    return plate,skins,gauge,frozenset(groups)

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def area_basis(pts,n):
    # Integrate the face shape functions for pressure, plus positive alternatives
    # for a lumped elastic bed. Each rule has the same total area.
    if len(pts)==3:
        A=abs(cross(pts[1]-pts[0],pts[2]-pts[0]))/2
        if n==3:W=np.full((3,n),A/3)
        else:
            W=A*np.array([[0.]*3+[1/3]*3,[1/12]*3+[1/4]*3,[1/19]*3+[16/57]*3])
        return W
    W=np.zeros((3,n))
    q,w=quad_rule()
    for i,r in enumerate(q):
        for j,s in enumerate(q):
            a=HEX[:4,0]
            b=HEX[:4,1]
            B=(1+r*a)*(1+s*b)/4
            dx=(a*(1+s*b)/4)@pts
            dy=(b*(1+r*a)/4)@pts
            da=w[i]*w[j]*abs(cross(dx,dy))
            if n==4:val=B
            else:
                val=np.r_[B*(a*r+b*s-1),np.array([(1-r*r)*(1-s),(1-s*s)*(1+r),(1-r*r)*(1+s),(1-s*s)*(1-r)])/2]
            W[0]+=da*val
            W[1]+=da*val**2
            W[2]+=da*(B if n==4 else np.r_[B/3,(B+np.roll(B,-1))/3])
    W[1]*=W[0].sum()/W[1].sum()
    return W

@lru_cache(None)
def quad_rule():return np.polynomial.legendre.leggauss(3)

def region(skins,plane,box):
    x0,x1,y0,y1=box
    W=defaultdict(lambda:np.zeros(3))
    faces={}
    for key,(fc,q,side) in skins.items():
        if side!=plane:continue
        if q[:,0].min()<x0-EPS or q[:,0].max()>x1+EPS or q[:,1].min()<y0-EPS or q[:,1].max()>y1+EPS:continue
        vals=area_basis(q,len(fc))
        faces[key]=(fc,vals[0])
        for node,v in zip(fc,vals.T):W[node]+=v/200
    need(W and np.max(abs(sum(W.values())-1))<1e-5,"resolve the actual pad or contact patch edges")
    return dict(W),faces

def equivalent(weights,obs,nodes):
    # Normalised shares for a nonzero component. Compare distributions and centroids.
    ids=list(weights)
    vals=np.asarray([obs.get(n,0.) for n in ids])
    ref=np.array([weights[j] for j in ids])
    if not np.isfinite(vals).all() or abs(vals.sum()-1)>1.e-5:return False
    if np.min(np.sum(abs(vals[:,None]-ref),axis=0))<1e-4:return True
    # Other positive lumpings need local coverage as well as matching first/second moments.
    if vals.min()<-1.e-7:return False
    xy=np.asarray([nodes[n][:2] for n in ids])
    x,y=((xy-(ref[:,0]@xy))/[5.,10.]).T
    moments=np.column_stack((x,y,x*x,y*y,x*y))
    for r in ref.T:
        if r.min()<-1e-8:continue
        diff=vals-r
        if (abs(diff).sum()<=.12 and np.max(abs(diff) / np.maximum(r,1.e-10))<=.45 and
            np.max(abs(diff@moments))<.018 and np.max(abs(diff@moments[:,:2]))<.003):return True
    return False

def inspect_deck(lines,t,case):
    units=[s.strip().lower().split()[2:] for s in lines if s.strip().lower().startswith("** units ")]
    need(len({tuple(u) for u in units})<=1,"inconsistent unit declarations")
    lu,fu=units[0] if units else ("mm","n")
    l={"mm":1.,"m":1000.,"cm":10.,"in":25.4}[lu]
    f={"n":1.,"kn":1000.,"lbf":4.44822161526}[fu]
    B=parse(lines)
    nodes,solids,springs,params={},{},{},{}
    ns,es=defaultdict(set),defaultdict(set)
    mat,sections,surfaces={},[],{}
    loads=defaultdict(lambda:np.zeros(3))
    K=defaultdict(lambda:np.zeros((3,3)))
    fixed=defaultdict(set)
    allowed={"HEADING","NODE","ELEMENT","NSET","ELSET","SPRING","MATERIAL","ELASTIC","DENSITY","SOLID SECTION",
        "STEP","STATIC","CLOAD","DLOAD","DSLOAD","SURFACE","NODE PRINT","EL PRINT","NODE FILE","EL FILE","OUTPUT",
        "NODE OUTPUT","ELEMENT OUTPUT","END STEP","BOUNDARY"}
    kinds=[k for k,_,_ in B]
    need(kinds.count("STEP")==kinds.count("STATIC")==kinds.count("END STEP")==1,"expected one static step")
    need(kinds.index("STEP")<kinds.index("STATIC")<kinds.index("END STEP")==len(B)-1,"step order")
    material=None
    for k,o,rows in B:
        need(k in allowed and not {"INPUT","FILE","AMPLITUDE","ORIENTATION"}.intersection(o),"review keyword "+k)
        if k=="STEP":need(o.get("NLGEOM","NO")=="NO" and "PERTURBATION" not in o,"linear static only")
        if k=="NODE":
            for row in rows:
                n=int(row[0])
                need(n>0 and n not in nodes and len(row)==4,"node data")
                nodes[n]=np.array(list(map(num,row[1:])))*l
                if "NSET" in o:ns[o["NSET"]].add(n)
        elif k=="ELEMENT":
            ty=o["TYPE"]
            size={**NODES,"SPRING1":1,"SPRING2":2,"SPRINGA":2}.get(ty)
            need(size,"unimplemented element "+ty)
            it=iter(rows)
            for row in it:
                data=row.copy()
                while len(data)<size+1:
                    extra=next(it,None)
                    need(extra,"connectivity continuation")
                    data.extend(extra)
                e=int(data[0])
                need(len(data)==size+1 and e>0 and e not in solids and e not in springs,"element connectivity")
                con=tuple(map(int,data[1:]))
                need(len(set(con))==size,"repeated nodes")
                (solids if ty in NODES else springs)[e]=(ty,con)
                if "ELSET" in o:es[o["ELSET"]].add(e)
        elif k=="NSET":
            if "ELSET" in o:
                for e in es[o["ELSET"]]:ns[o["NSET"]].update((solids.get(e) or springs[e])[1])
            addset(ns,o["NSET"],o,rows)
        elif k=="ELSET":addset(es,o["ELSET"],o,rows)
        elif k=="MATERIAL":material=o["NAME"]
        elif k=="ELASTIC":
            need(o.get("TYPE","ISO") in ("ISO","ISOTROPIC") and len(rows)==1 and material not in mat,"elastic law")
            mat[material]=(num(rows[0][0])*f/l**2,num(rows[0][1]))
        elif k=="SOLID SECTION":sections.append((o["ELSET"],o["MATERIAL"]))
        elif k=="SURFACE":
            need(o.get("TYPE","ELEMENT")=="ELEMENT","facial surface required")
            surfaces[o["NAME"]]=rows
    need(solids and nodes,"empty solid")
    covered=set()
    for group,m in sections:
        need(np.allclose(mat[m],[210000,.30],rtol=1e-5,atol=1e-8),"steel E or nu")
        covered.update(es[group])
    need(covered==set(solids),"solid section coverage")
    plate,skins,gauge,types=geometry(nodes,solids,t)
    pads={p:region(skins,4,box)[0] for p,box in PADS.items()}
    y=0 if case=="A" else 20
    patch,loadfaces=region(skins,5,(170,180,y-10,y+10))
    target=np.array([0.,0.,-1200.]) if case=="A" else np.array([300.,0.,-1000.])
    for k,o,rows in B:
        if k=="BOUNDARY":
            need("OP" not in o or o["OP"]=="MOD","support history")
            for row in rows:
                low=int(row[1])
                high=int(row[2]) if len(row)>2 and row[2] else low
                need(1<=low<=high<=6 and (len(row)<4 or not row[3] or num(row[3])==0),"ground motion")
                for n in ids(ns,row[0]):fixed[n].update(range(low-1,high))
        if k=="SPRING":
            need(len(rows) in (1,2) and "NONLINEAR" not in o,"linear springs")
            dofs=tuple(int(i)-1 for i in rows[0] if i) if len(rows)==2 else ()
            stiffness=num(rows[-1][0])*f/l
            need(all(d in range(3) for d in dofs) and stiffness>0,"positive spring properties")
            for e in ids(es,o["ELSET"]):
                need(e not in params,"duplicate spring property")
                params[e]=(dofs,stiffness)
    need(set(springs)==set(params),"spring assignment")
    grounded=not set(fixed).intersection(plate)
    for e,(ty,con) in springs.items():
        dofs,stiff=params[e]
        active=[j for j,n in enumerate(con) if n in plate]
        need(len(active)==1,"springs must connect plate to stationary base")
        i=active[0]
        n=con[i]
        if ty=="SPRINGA":
            need(not dofs,"axial spring direction")
            g=con[1-i]
            v=nodes[g]-nodes[n]
            need(norm(v)>1.e-10,"zero axial spring length")
            v=v/norm(v)
            grounded &= all(d in fixed[g] for d in range(3) if abs(v[d])>1e-10)
        else:
            need(len(dofs)==len(con),"spring direction count")
            v=np.eye(3)[dofs[i]]
            if ty=="SPRING2":grounded &= dofs[1-i] in fixed[con[1-i]]
        K[n]+=stiff*np.outer(v,v)
    spring_ok=bool(grounded and set(K)<=set().union(*pads.values()))
    for W in pads.values():
        for d,k in enumerate([8.e4,8.e4,5.e4]):
            obs={n:K[n][d,d]/k for n in W}
            spring_ok &= equivalent(W,obs,nodes)
        spring_ok &= all(np.max(abs(K[n]-np.diag(np.diag(K[n]))))<1e-5 for n in W)
    valid_faces=True
    def pressure(group,side,p):
        nonlocal valid_faces
        for e in ids(es,group):
            if (e,side) not in loadfaces:
                valid_faces=False
                continue
            face,areas=loadfaces[e,side]
            for n,a in zip(face,areas):loads[n][2]-=p*a
    seen=set()
    for j,(k,o,rows) in enumerate(B):
        if k in ("CLOAD","DLOAD","DSLOAD"):
            cls="C" if k=="CLOAD" else "D"
            need(j>kinds.index("STATIC") and (o.get("OP","MOD")=="MOD" or (o["OP"]=="NEW" and cls not in seen)),"load history")
            seen.add(cls)
            for group,d,q in rows:
                if k=="CLOAD":
                    need(int(d) in (1,2,3),"load DOF")
                    for n in ids(ns,group):loads[n][int(d)-1]+=f*num(q)
                else:
                    p=num(q)*f/l**2
                    if d=="P" and group in surfaces:
                        for e,side in surfaces[group]:
                            need(side.startswith("S"),"face specification")
                            pressure(e,int(side[1:]),p)
                    else:
                        need(d.startswith("P"),"pressure direction")
                        pressure(group,int(d[1:]),p)
    F=sum(loads.values(),np.zeros(3))
    M=sum((np.cross(nodes[n],q) for n,q in loads.items()),np.zeros(3))
    load_ok=valid_faces and norm(F-target)<.01 and norm(M-np.cross([175,y,t],target))<1
    load_ok=load_ok and all(n in patch or norm(q)<1e-7 for n,q in loads.items())
    for d,force in enumerate(target):
        if force:load_ok &= equivalent(patch,{n:v[d]/force for n,v in loads.items()},nodes)
        else:load_ok &= sum(abs(v[d]) for v in loads.values())<.001
    return dict(nodes=nodes,solids=len(solids),types=types,gauge=gauge,pads=pads,patch=patch,
        springs=K,loads=loads,F=F,M=M,load_ok=bool(load_ok),spring_ok=bool(spring_ok),
        stress_scale=f/l**2,length_scale=l)

def results(model,path):
    disp={}
    stress={}
    kind=None
    with path.open() as fh:
        for s in fh:
            w=s.lower().split()
            if not w:continue
            if not w[0].isdigit():kind=w[0]
            elif kind=="displacements" and len(w)==4:
                disp[int(w[0])]=np.array(list(map(num,w[1:])))*model["length_scale"]
            elif kind=="stresses" and len(w)==8 and int(w[1]) in model["gauge"].get(int(w[0]),()):
                stress[int(w[0]),int(w[1])]=list(map(num,w[2:]))
    need(len(stress)==sum(map(len,model["gauge"].values())),"missing integration points in gauge")
    output={"U":float(max(abs(disp[n][2]) for n in model["patch"]))}
    st=np.array(list(stress.values()))*model["stress_scale"]
    normal=st[:,:3]
    vm2=1.5*np.sum((normal-normal.mean(axis=1,keepdims=True))**2,axis=1)+3*np.sum(st[:,3:]**2,axis=1)
    output["S"]=float(np.sqrt(vm2.max()))
    F=model["F"].copy()
    M=model["M"].copy()
    for p,weights in model["pads"].items():
        r=np.zeros(3)
        for n in weights:
            force=-model["springs"][n]@disp[n]
            r+=force
            F+=force
            M+=np.cross(model["nodes"][n],force)
        output[p+"_RZ"]=float(r[2])
        output[p+"_V"]=math.hypot(*r[:2])
        output[p+"_I"]=max(0.,-r[2])/3000+(output[p+"_V"]/350)**2
    need(norm(F)<.02 and norm(M)<2,"equilibrium residual")
    return output

def gci(values):
    c,m,f=values
    a,b=c-m,m-f
    if not f or not b or a/b<=1:return None
    return 125*abs(b/f)/(a/b-1)

def collect(records,counts):
    need(len(records)==len(counts)==3,"all three levels")
    r,s=(np.asarray(counts[1:],float)/np.asarray(counts[:-1],float))**(1/3)
    need(min(r,s)>1 and abs(r/s-1)<=.03,"linear refinement ratios differ by over 3%")
    out=dict(records[-1])
    for key in records[-1]:out["GCI_"+key]=gci([a[key] for a in records])
    return out
