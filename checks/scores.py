import grade,plate_audit as p, json
from pathlib import Path
hist={}
configs={}
for c,t in [('A',t) for t in grade.STOCK]+[('B',14),('B',16)]:
    h=json.loads(Path(f'evidence/reference/{c}{t}.json').read_text())
    hist[c,t]=p.collect(h,[304,2432,19456])
    configs[c,t]={"load":True,"supports":True}
if __name__=="__main__":
    for name in ("gold","naive_a","naive_b","naive_c","equivalent"):
        app=Path("tests")/name
        if not (app/"answer.txt").exists(): continue
        fields=grade.answers((app/"answer.txt").read_text())
        cfg=dict(configs)
        runs=dict(hist)
        if name in ['naive_a','naive_b']:
            for t in [14,16]:
                cfg['B',t]={'load':name=='naive_a','supports':name=='naive_b'}
                del runs['B',t]
        score=grade.score(fields,runs,{},cfg)
        print(name,sum(k['weight'] for k in score.values() if k['passed']),[k for k,v in score.items() if not v["passed"]])
    for k,v in hist.items():
        print(k,'unresolved',','.join(i for i,val in v.items() if val is None))
