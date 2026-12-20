from scores import *
import numpy as np
from pathlib import Path
def audit(s,c='A',t=14):
    return p.inspect_deck(s.splitlines(),t,c)
def need_no(s,why):
    try:audit(s)
    except (p.EvidenceError,KeyError) as e:
        print('PASS',why,str(e))
        return
    raise AssertionError(why)
s=Path('tests/gold/fea/A/t14/coarse.inp').read_text()
b=Path('tests/gold/fea/B/t14/coarse.inp').read_text()
def scale(s,v):
    lines=s.splitlines()
    for i in range(lines.index('*CLOAD')+1,lines.index('*NODE PRINT,NSET=LOAD')):
        a,d,f=lines[i].split(',')
        lines[i]=f"{a},{d},{float(f)*v:.9f}"
    return '\n'.join(lines)
for q,why in [(scale(s,.5),'half coarse load'),(scale(s,-1),'wrong direction')]:
    assert not audit(q)['load_ok']
    print('PASS',why)
need_no(s.replace('210000.,0.30','190000.,0.30'),'wrong material')
need_no(s.replace('*STEP','*STEP,NLGEOM'),'large-displacement step')
need_no(s.replace('*STATIC','*DYNAMIC'),'dynamic step')
assert not audit(s.replace('*STEP','*BOUNDARY\n1,1,3,0.\n*STEP'))['spring_ok']
print('PASS extra plate clamp')
assert not audit(s.replace('*SPRING,ELSET=SP1\n1\n','*SPRING,ELSET=SP1\n2\n'))['spring_ok']
print('PASS incorrect stiffness direction')
assert not audit(Path('tests/naive_b/fea/B/t14/coarse.inp').read_text(),'B')['load_ok']
print('PASS centred offset load')
m=audit(s)
# Keep force and first moment unchanged. Move all vertical loads to the extreme two y rows.
q=[]
for ln in s.split('*CLOAD\n')[1].split('*NODE PRINT')[0].splitlines():
    n,d,force=ln.split(',')
    y=m['nodes'][int(n)][1]
    q.append(f'{n},{d},{-300. if abs(y)>9 else 0.}')
x=audit(s.split('*CLOAD\n')[0]+'*CLOAD\n'+'\n'.join(q)+'\n*END STEP\n')
assert not x['load_ok'] and np.allclose(x['F'],m['F']) and np.allclose(x['M'],m['M'])
print('PASS wrong pressure distribution despite correct total force and moment')
fields=grade.answers(Path('tests/gold/answer.txt').read_text())
for k in ('gold','equivalent','missing','corrupted','no evidence'):
    answer=dict(fields)
    runs=dict(hist)
    config=dict(configs)
    if k=='equivalent':answer=grade.answers(Path('tests/equivalent/answer.txt').read_text())
    if k=='corrupted':answer['B_T14_RP_RZ']='unreadable'
    if k=='missing':
        del runs['B',16]
        del config['B',16]
    if k=='no evidence':runs={};config={}
    ck=grade.score(answer,runs,{},config)
    failed=[key for key,result in ck.items() if not result['passed']]
    if k in ('gold','equivalent'):assert not failed
    if k=='corrupted':assert failed==['B_t14_RZ']
    if k=='missing':assert len(failed)==13 and all(n in failed for n in ['B_t16_V','t16_interaction','mass','selection'])
    if k=='no evidence':assert len(failed)==36
    print("PASS",k,"failed",len(failed))
