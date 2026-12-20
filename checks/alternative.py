"""Construct and run independent deck representations for this task."""
import sys,os,re,tempfile,subprocess,shutil,json,math
import numpy as np
from pathlib import Path
from collections import defaultdict
from check_one import go
import plate_audit as p
def vary(file,scenario=''):
    t=int(file.parent.name[1:])
    case=file.parent.parent.name
    text=file.read_text()
    nodes={}
    groups=defaultdict(list)
    fixed=[]
    counter=0
    lines=text.splitlines()
    body=lines.index('*NODE')+1
    start=next(i for i,x in enumerate(lines) if x.startswith('*ELEMENT'))
    for ln in lines[body:start]:
        n,x,y,z=ln.split(',');nodes[int(n)]=np.array([x,y,z],float)
    unit='units' in scenario
    conv=1000 if unit else 1
    if unit:lines[2]='** UNITS m kN'
    alt=lines[:body]
    springs=next(i for i,x in enumerate(lines) if x.startswith('*ELEMENT,TYPE=SPRING'))
    cells={}
    for line in lines[start+1:springs]:
        q=list(map(int,line.split(',')));cells[q[0]]=q[1:]
    mid=[]
    props=lines.index('*ELSET,ELSET=GAUGE')
    if 'axial' in scenario or 'sp2' in scenario:
        spring_defs={}
        for i in range(springs,props):
            if lines[i].startswith('*SPRING,'):spring_defs[lines[i].split('=')[-1]]=int(lines[i+1])
        first=None
        for ln in lines[springs:props]:
            if ln.startswith('*ELEMENT,'):
                name=ln.split('=')[-1]
                mid.append(ln.replace('SPRING1','SPRING2' if 'sp2' in scenario else 'SPRINGA'))
            elif ln.startswith('*SPRING,'):first=True;mid.append(ln)
            elif first is True:
                first=False
                if 'sp2' in scenario:mid.append(ln+','+ln)
                else:mid.append('')
            elif ',' in ln:
                new=len(nodes)+1
                nod=int(ln.split(',')[1])
                nodes[new]=nodes[nod]-np.eye(3)[spring_defs[name]-1]*4
                fixed.append(new)
                mid.append(ln+','+str(new))
            else:mid.append(ln)
    else:mid=lines[springs:props]
    alt+=[str(n)+','+','.join(f'{x/conv:.12f}' for x in xyz) for n,xyz in nodes.items()]
    alt+=lines[start:springs]+mid+lines[props:lines.index('*STEP')]
    if unit:alt[alt.index('210000.,0.30')]='210000000.,0.30'
    if fixed:
        alt+=['*NSET,NSET=BASE,GENERATE',f'{fixed[0]},{fixed[-1]},1','*BOUNDARY','BASE,1,3,0.']
    force=['*STEP','*STATIC']
    if 'pressure' in scenario:
        assert case=='A'
        sides=defaultdict(list)
        for e,con in cells.items():
            for j,face in enumerate(p.HF,1):
                if all(170-1e-6<=nodes[con[k]][0]<=180+1e-6 and abs(nodes[con[k]][1])<=10+1e-6 and abs(nodes[con[k]][2]-t)<1e-6 for k in face):sides[j].append(e)
        assert sides
        for j,ee in sides.items():
            alt.append(f'*ELSET,ELSET=PATCH{j}')
            for i in range(0,len(ee),12):alt.append(','.join(map(str,ee[i:i+12])))
        alt+=['*SURFACE,NAME=TP,TYPE=ELEMENT']+[f'PATCH{j},S{j}' for j in sides]
        if 'direct' in scenario:force+=['*DLOAD']+[f'PATCH{j},P{j},{6*conv}.' for j in sides]
        else:force+=['*DLOAD','TP,P,'+str(6*conv)+'.']
    else:
        for line in lines[lines.index('*CLOAD')+1:lines.index('*NODE PRINT,NSET=LOAD')]:
            n,d,q=line.split(',')
            groups[d,float(q)].append(n)
        force+=['*CLOAD,OP=NEW']
        for i,((d,q),ns) in enumerate(groups.items()):
            alt.append(f'*NSET,NSET=GROUP{i}')
            for j in range(0,len(ns),12):alt.append(','.join(ns[j:j+12]))
            force.append(f'GROUP{i},{d},{q/conv:.12f}')
    force+=lines[lines.index('*NODE PRINT,NSET=LOAD'):]
    if 'include' in scenario:
        parts=file.parent/(file.stem+'_input')
        parts.mkdir(exist_ok=True)
        (parts/'load.inc').write_text('\n'.join(force)+'\n')
        (parts/'solve.inc').write_text('*INCLUDE,INPUT=load.inc\n')
        force=[f'*INCLUDE,INPUT={parts.name}/solve.inc']
    file.write_text('\n'.join(alt+force)+'\n')

def check(path,scenario):
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/path.parent.parent.name/path.parent.name/'coarse.inp'
        dest.parent.mkdir(parents=True)
        shutil.copyfile(path,dest)
        vary(dest,scenario)
        m,res=go(dest,path.parent.parent.name,int(path.parent.name[1:]))
        assert m['spring_ok'] and m['load_ok'],(scenario,m['F'],m['M'])
        base=go(path,path.parent.parent.name,int(path.parent.name[1:]))[1]
        assert all(abs(res[k]-v)<max(.00002,abs(v)*.0001) for k,v in base.items()),(scenario,res,base)
        print('PASS',scenario,res['U'],res['S'])
if __name__=='__main__':
    for x in ['pressure direct','pressure','sp2','axial','units','units sp2 include','include']:
        check(Path('tests/gold/fea/'+('A' if 'pressure' in x else 'B')+'/t14/coarse.inp'),x)
