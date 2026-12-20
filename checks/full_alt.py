from alternative import *
app=Path("tests/equivalent")
shutil.copytree("tests/gold/fea",app/"fea")
for f in [app/"fea",*(app/"fea").rglob("*")]:f.chmod(f.stat().st_mode|0o200)
for key,scenario in [('A/t08','pressure direct'),('A/t10','pressure'),('A/t12','units'),('A/t14','sp2'),('A/t16','axial'),('B/t14','units sp2 include'),('B/t16','include')]:
    for f in (app/'fea'/key).glob('*.inp'):vary(f,scenario)
    print(key,scenario,flush=True)
out=[]
for line in Path('tests/gold/answer.txt').read_text().splitlines():
    k,v=line.split(': ')
    parts=v.split()
    if len(parts)==2:
        x,unit=parts
        scale,new={'N':(.001,'kN'),'MPa':(1e6,'Pa'),'mm':(.001,'m'),'kg':(1000,'g'),'%':(1,'percent')}[unit]
        v=f'{float(x)*scale:.9E} {new}'
    out.append(k.lower()+' = '+v)
(app/'answer.txt').write_text('\n'.join(out)+'\n')
