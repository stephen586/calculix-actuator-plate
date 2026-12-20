"""Independent reanalysis of the plate study. Entrypoint for the supplied report.py."""
import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from plate_audit import LEVELS, PADS, include, inspect_deck, results, collect, need, EvidenceError

STOCK=(8,10,12,14,16)
def quantity(lines,key,unit):
    val=lines.get(key.upper(),"").strip().lower().replace("−","-").replace("μ","u").replace("µ","u").replace("n/mm²","mpa").replace("n/mm^2","mpa").replace("n/mm2","mpa")
    m=re.fullmatch(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:[ed][-+]?\d+)?)\s*([a-z%]*)",val)
    if not m:return None
    scale={"mm":{"mm":1,"m":1000,"cm":10,"in":25.4,"um":.001},
           "kg":{"kg":1,"g":.001},"N":{"n":1,"kn":1000,"lbf":4.44822161526},
           "MPa":{"mpa":1,"pa":1e-6,"kpa":.001,"gpa":1000},
           "%":{"%":1,"percent":1},"1":{"":1,"1":1,"%":.01}}[unit].get(m[2] or unit.lower())
    if scale is None:return None
    return float(m[1].replace("d","e"))*scale

def near(lines,key,unit,true):
    v=quantity(lines,key,unit)
    if true is None or v is None:return False
    tol={"mm":.0001,"kg":.0001,"MPa":.01,"N":.1,"%":.03,"1":.0001}[unit]
    return abs(v-true)<=(tol if unit=="%" else max(tol,.005*abs(true)))

def answers(text):
    fields={}
    for line in text.splitlines():
        m=re.match(r"^\s*([a-zA-Z0-9_]+)\s*(?:[=:]|\s)\s*(.*?)\s*$",line)
        if m:
            k=m[1].upper()
            fields[k]=m[2] if k not in fields else ""
    return fields

# Families needed for scoring are fixed by independent reference analyses.
# The choice itself must still follow the submitted reanalyses and exclusion evidence.
DETAIL=(14,16)
def score(fields,runs,errors,model_checks=None):
    checks={}
    model_checks=model_checks or {}
    def add(key,value,w,note):
        checks[key]=dict(passed=bool(value),weight=w,note=str(note))
    def note(c,t):
        rec=runs.get((c,t))
        if rec:return f"{c} t{t:02d}  U {rec['U']:.7g} mm  S {rec['S']:.7g} MPa  GCI U/S (%) {rec['GCI_U']} / {rec['GCI_S']}"
        return errors.get((c,t),"missing evidence")
    def trend(r,k,limit):
        return r and r.get("GCI_"+k) is not None and 0<=r["GCI_"+k]<=limit
    def gov(a,b,tol):
        return "TIE" if abs(a-b)<=tol else "A" if a>b else "B"
    def tag(k):
        return fields.get(k.upper(),"").strip().upper()
    screened=[]
    for n in STOCK:
        a=runs.get(("A",n))
        pre=f"A_t{n:02d}_"
        add(pre+"U",a and near(fields,pre+"U","mm",a["U"]),2,note("A",n))
        screened.append(trend(a,"U",1) and near(fields,pre+"GCI_U","%",a["GCI_U"]))
    add("sweep_GCI",all(screened),2,"A sweep GCI in stock order "+str([bool(v) for v in screened]))
    viable=[]
    evidence=all(trend(runs.get(("A",n)),"U",1) and
                 ((runs["A",n]["U"]<=.65)==(n in DETAIL)) for n in STOCK)
    for t in DETAIL:
        A=runs.get(("A",t))
        B=runs.get(("B",t))
        for c,r in (("A",A),("B",B)):
            pre=f"{c}_t{t:02d}_"
            if c=="B":
                for x,w in [("load",1),("supports",2)]:
                    ok=model_checks.get((c,t),{}).get(x,False)
                    add(pre+x,ok,w,"All levels, "+x if ok else note(c,t))
                add(pre+"U",r and near(fields,pre+"U","mm",r["U"]),2,note(c,t))
                add(pre+"GCI_U",trend(r,"U",1) and near(fields,pre+"GCI_U","%",r["GCI_U"]),1,note(c,t))
            good=trend(r,"S",10) and near(fields,pre+"S","MPa",r["S"]) and near(fields,pre+"GCI_S","%",r["GCI_S"])
            add(pre+"stress",good,2,note(c,t))
            for k in ("RZ","V"):
                bad=[p for p in PADS if not r or not near(fields,pre+p+"_"+k,"N",r[p+"_"+k])]
                add(pre+k,not bad,2,"Check pads "+str(bad) if r else note(c,t))
            if not trend(r,"U",1) or not trend(r,"S",10):evidence=False
        for k in ("RZ","V","I"):
            expected={}
            if A and B:
                for p in PADS:
                    x=p+"_"+k
                    expected[f"GOV_t{t:02d}_"+x]=gov(abs(A[x]),abs(B[x]),.0001 if k=="I" else .1)
            add(f"t{t:02d}_governing_"+k,expected and all(tag(x)==y for x,y in expected.items()),1,
                expected or "Both case studies required")
        env={p:max(A[p+"_I"],B[p+"_I"]) for p in PADS} if A and B else {}
        add(f"t{t:02d}_interaction",env and all(near(fields,f"I_t{t:02d}_"+p,"1",q) for p,q in env.items()),3,
            env or "Concurrent signed pad loads required")
        if A and B and max(env.values())<=1 and all(
             r["U"]<=.65 and r["S"]<=150 and all(abs(r[p+"_RZ"])<=3000 and r[p+"_V"]<=350 for p in PADS)
             for r in (A,B)):viable.append(t)
    t=min(viable) if viable else None
    chosen=quantity(fields,"SELECTED","mm")
    choice=chosen is not None and t is not None and abs(chosen-t)<=.001
    if t is None:choice=tag("SELECTED")=="NONE"
    mass=near(fields,"MASS","kg",190*80*t*7.85e-6) if t else tag("MASS") in ("NA","N/A")
    add("selection",evidence and choice,5,f"Complete converged evidence {bool(evidence)}, feasible sizes {viable}")
    add("mass",evidence and mass,1,"Lightest feasible plate mass from geometry and density")
    return checks

def observed_input(lines,m):
    # Change only output requests. Always measure every region independently.
    packets=[]
    for kind,labels in [("NSET",set(m["patch"]).union(*m["pads"].values())),("ELSET",set(m["gauge"]))]:
        label="QPLATE"+kind
        need(not any(label in s.upper() for s in lines),"reserved internal observation name")
        packets.append(f"*{kind},{kind}={label}")
        seq=sorted(labels)
        packets.extend(",".join(map(str,seq[i:i+12])) for i in range(0,len(seq),12))
    out=[]
    skip=False
    for line in lines:
        s=line.strip().upper()
        if s.startswith("*") and not s.startswith("**"):
            k=s.split(",")[0].strip()
            skip=k in {"*NODE PRINT","*EL PRINT","*NODE FILE","*EL FILE","*OUTPUT","*NODE OUTPUT","*ELEMENT OUTPUT"}
            if k=="*STEP":out.extend(packets)
            if k=="*END STEP":out.extend(["*NODE PRINT,NSET=QPLATENSET","U","*EL PRINT,ELSET=QPLATEELSET","S"])
        if not skip:out.append(line)
    return "\n".join(out)+"\n"

def run_family(fea,case,t,exe,end,model_checks):
    folder=fea/case/f"t{t:02d}"
    vals=[]
    sizes=[]
    fail=[]
    types=[]
    for level in LEVELS:
        source=folder/(level+".inp")
        lines=list(include(source,fea))
        model=inspect_deck(lines,t,case)
        sizes.append(model["solids"])
        types.append(model["types"])
        with tempfile.TemporaryDirectory() as temp:
            td=Path(temp)
            (td/"model.inp").write_text(observed_input(lines,model))
            remaining=end-time.monotonic()
            if remaining<1:raise TimeoutError("budget exhausted")
            with (td/"log").open("w") as out:
                job=subprocess.run([exe,"-i","model"],cwd=td,stdout=out,stderr=subprocess.STDOUT,
                    timeout=remaining,env=dict(os.environ,CCX_NPROC_EQUATION_SOLVER="1",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1"))
            log=(td/"log").read_text(errors="replace")
            need(job.returncode==0 and "Job finished" in log and "*ERROR" not in log,level+" solver failure "+log[-250:])
            if not model["spring_ok"]:fail.append(level+" supports")
            if not model["load_ok"]:fail.append(level+" load/footprint")
            if model["spring_ok"] and model["load_ok"]:
                vals.append(results(model,td/"model.dat"))
    need(len(set(types))==1,"changed element family during refinement")
    model_checks[case,t]={"load":not any("load/" in e for e in fail),"supports":not any("supports" in e for e in fail)}
    need(not fail,", ".join(fail))
    return collect(vals,sizes)

def main(app,out):
    exe=shutil.which("ccx")
    if not exe:raise RuntimeError("CalculiX missing on verifier PATH")
    start=time.monotonic()
    fields=answers((app/"answer.txt").read_text(errors="replace"))
    runs={}
    errors={}
    model_checks={}
    category="wrong_answer"
    if not any(v and re.match(r"^(?:SELECTED$|MASS$|[ABI]_T|GOV_T)",k) for k,v in fields.items()):
        out.write_text(json.dumps({"checks":score({},{},{}),"failure_category":"not_measured"}))
        return
    src=app/"fea"
    try:
        need(src.is_dir() and not src.is_symlink(),"missing or linked fea")
        paths=list(src.rglob("*"))
        need(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in paths),"linked or special file")
        need(sum(p.stat().st_size for p in paths if p.is_file())<50_000_000,"over 50 MB")
        need(not any(p.is_dir() and p.name in ("build","dist","target",".git") for p in paths),"excluded directory")
        with tempfile.TemporaryDirectory() as temp:
            fea=Path(temp)/"fea"
            shutil.copytree(src,fea)
            for p in [fea,*fea.rglob("*")]:p.chmod(p.stat().st_mode|0o200)
            for case in ("A","B"):
                for t in STOCK:
                    if case=="B" and t not in DETAIL:continue
                    try:
                        runs[case,t]=run_family(fea,case,t,exe,start+1680,model_checks)
                    except (TimeoutError,subprocess.TimeoutExpired) as exc:
                        category="budget_breach"
                        errors[case,t]=str(exc)
                    except (ValueError,KeyError,IndexError,OSError,ArithmeticError,TypeError) as exc:
                        errors[case,t]=str(exc)
                    if (case,t) in errors:print(case,t,errors[case,t],flush=True)
    except EvidenceError as exc:
        errors={(c,n):str(exc) for c in ("A","B") for n in STOCK}
        category="not_measured"
    checks=score(fields,runs,errors,model_checks)
    if all(v["passed"] for v in checks.values()):category=None
    out.write_text(json.dumps({"checks":checks,"failure_category":category},allow_nan=False))
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
