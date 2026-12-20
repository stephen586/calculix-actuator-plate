from alternative import *
import gmsh
def mesh(ty):
    gmsh.initialize()
    gmsh.option.setNumber('General.Terminal',0)
    gmsh.option.setNumber('General.NumThreads',1)
    occ=gmsh.model.occ
    model=gmsh.model
    gmsh.model.add('test')
    occ.importShapes(str(Path("task/environment/data/task/bracket_t14.step").resolve()))
    occ.synchronize()
    vol=model.getEntities(3)
    if ty in ('C3D10','C3D4'):
        rect=[]
        for x,y,z in [(10,-30,0),(10,10,0),(50,-30,0),(50,10,0),(170,-10,14)]:
            rect.append((2,occ.addRectangle(x,y,z,10,20)))
        occ.fragment(vol,rect)
        occ.synchronize()
        model.mesh.setSize(model.getEntities(0),9.5)
        model.mesh.generate(3)
        kind=4
    else:
        for d,e in model.getEntities(1):
            box=np.array(model.getBoundingBox(d,e))
            model.mesh.setTransfiniteCurve(e,(20,9,3)[np.argmax(box[3:]-box[:3])])
        for d,s in model.getEntities(2):
            model.mesh.setTransfiniteSurface(s)
            model.mesh.setRecombine(d,s)
        model.mesh.setTransfiniteVolume(vol[0][1])
        model.mesh.generate(3)
        kind=5
    ids,x,_=model.mesh.getNodes()
    a={int(n):v for n,v in zip(ids,x.reshape(-1,3))}
    if kind==5:
        for n,xyz in a.items():
            x=round(xyz[0])
            # Planes at 70 and 150 disappear. Leave pad and patch edges untouched.
            if 65<=x<=155:xyz[0]+=4.2+0.3*np.sin(x*.2)
    e,c=model.mesh.getElementsByType(kind)
    cells={int(i):tuple(map(int,k)) for i,k in zip(e,c.reshape(-1,4 if kind==4 else 8))}
    gmsh.finalize()
    if p.NODES[ty] in (10,20):
        cache={}
        for e,c in list(cells.items()):
            ids=[]
            for i,j in (p.HE if kind==5 else p.TE):
                ed=tuple(sorted([c[i],c[j]]))
                if ed not in cache:
                    cache[ed]=len(a)+1
                    a[cache[ed]]=(a[c[i]]+a[c[j]])/2
                ids.append(cache[ed])
            cells[e]=c+tuple(ids)
    return a,cells
def test(ty):
    nodes,cells=mesh(ty)
    out=['*HEADING','test','*NODE,NSET=VERN']
    out += [str(n)+','+','.join(f'{x:.11f}' for x in xyz) for n,xyz in nodes.items()]
    out.append(f'*ELEMENT,TYPE={ty},ELSET=BODY')
    # Compute tributary shares directly. For quadratic facets each corner gets
    # 1/12 of triangular area or 1/12 of rectangular area. Balance at edge nodes.
    bed=defaultdict(float)
    loads=[]
    for e,c in cells.items():
        v=','.join(map(str,[e]+list(c[:15])))
        if len(c)>15:v+=',\n'+','.join(map(str,c[15:]))
        out.append(v)
        for j,fc in enumerate(p.face_indices(ty),1):
            ids=[c[k] for k in fc]
            X=np.array([nodes[n] for n in ids])
            if np.max(abs(X[:,2]-14))<1e-6 and np.max(abs(X[:,0]-175))<5.00001 and np.max(abs(X[:,1]))<10.0001:loads.append(f'{e},P{j},6.')
            if np.max(abs(X[:,2]))>1e-6:continue
            if not any(np.max(abs(X[:,0]-x))<=5.00001 and np.max(abs(X[:,1]-y))<=10.00001 for x,y in [(15,-20),(15,20),(55,-20),(55,20)]):continue
            nc=3 if len(ids) in (3,6) else 4
            area=np.linalg.norm(np.cross(X[1]-X[0],X[nc-1]-X[0]))/(2 if nc==3 else 1)
            for i,n in enumerate(ids):
                bed[n]+=area*(1/nc if len(ids)==nc else 1/12 if i<nc else (1-nc/12)/nc)
    out+=['*MATERIAL,NAME=ST','*ELASTIC','210000.,0.30','*SOLID SECTION,ELSET=BODY,MATERIAL=ST']
    e=max(cells)
    for n,area in bed.items():
        for i,k in enumerate((400,400,250),1):
            e+=1
            out.extend([f'*ELEMENT,TYPE=SPRING1,ELSET=K{e}',f'{e},{n}',f'*SPRING,ELSET=K{e}',str(i),f'{area*k:.9f}'])
    out+=['*STEP','*STATIC','*DLOAD',*loads,'*NODE PRINT,NSET=VERN','U','*EL PRINT,ELSET=BODY','S','*END STEP']
    path=Path('local')/(ty+'.inp')
    path.write_text('\n'.join(out)+'\n')
    m,v=go(path,'A',14)
    assert m["spring_ok"] and m["load_ok"],(m["spring_ok"],m["load_ok"],m['M'])
    partial=sum(len(ix)<len(p.scheme(ty)[0]) for ix in m["gauge"].values())
    assert partial or ty in ('C3D4','C3D8R')
    print('PASS',ty,len(cells),'cells,',partial,'partially sampled. U, S',v['U'],v['S'],flush=True)
if __name__=='__main__':
    import traceback
    for ty in ['C3D20R','C3D20','C3D10','C3D4','C3D8','C3D8I','C3D8R']:
        try:test(ty)
        except Exception:raise
