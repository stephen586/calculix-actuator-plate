"""Full local reproduction for trusted inputs. Does not update or send a platform draft."""
from pathlib import Path
import time,os,sys,json,shutil,tempfile,subprocess
root=Path(__file__).resolve().parent
run=Path(tempfile.mkdtemp(prefix="recheck-",dir=root))
print("Working directory",run,flush=True)
for item in ("tests","local"): (run/item).mkdir()
for d in ("task","evidence"): (run/d).symlink_to(root/d,target_is_directory=True)
verifier=root/'task/verifier'
env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",CCX_NPROC_EQUATION_SOLVER="1",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",PYTHONPATH=str(verifier)+os.pathsep+os.getenv("PYTHONPATH",""))
def call(path):
    subprocess.run([sys.executable,str(path)],env=env,cwd=run,check=True)
for name in ("gold","naive_a","naive_b","naive_c","equivalent","empty","missing","no_decks"):
    app=run/'tests'/name
    out=app.with_suffix(".json")
    env.update(PLATE_APP=str(app),APP_DIR=str(app),TESTS_DIR=str(verifier),REWARD_OUT=str(out))
    print("Testing",name,flush=True)
    if name=="equivalent":
        call(root/"checks/full_alt.py")
    else:
        app.mkdir()
        if name.startswith('naive') or name=="gold":
            shutil.copytree(root/'task/environment/data',app/'data')
            call(root/f"task/references/{name}.py")
        elif name=="empty":(app/"answer.txt").write_text("")
        elif name=="no_decks":shutil.copyfile(app.parent/'gold/answer.txt',app/'answer.txt')
    fea=app/'fea'
    if fea.exists():
        for p in [fea,*fea.rglob('*')]:p.chmod(p.stat().st_mode&~0o222)
    start=time.monotonic()
    call(verifier/'report.py')
    r=json.loads(out.read_text())
    ref=json.loads((root/'evidence/receipts'/out.name).read_text())
    print(name,r["reward"],round(time.monotonic()-start,2),"seconds",flush=True)
    if (r["reward"]!=ref["reward"] or r["strict_pass"]!=ref["strict_pass"] or
        set(r["info"]["failed"])!=set(ref["info"]["failed"])):raise RuntimeError(str(out))
call(root/"checks/negative.py")
print("LOCAL RUN PASSED")
