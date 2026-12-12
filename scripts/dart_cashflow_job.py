"""Separate DART cash-flow worker, with atomic cohort-aware publishing."""
import os,sys
from pathlib import Path
try:
    from .dart_job import now,read,write
    from .dart_cashflow import collect,validate,due
except ImportError:
    from dart_job import now,read,write
    from dart_cashflow import collect,validate,due
def scan(snapshot,out):
    data=read(snapshot);screen=data.get("dartScreen",{})
    key=os.environ.get("JOAN_DART_KEY","").strip()
    if not key or os.environ.get("JOAN_DART_PUBLICATION")!="confirmed" or not due(data,screen,now()):
        print("CASHFLOW_SCAN_SKIPPED")
        return False
    result=collect(screen,now(),key,True)
    validate(result,screen,now())
    write(out,result)
    print("CASHFLOW_SCAN",result["status"],"evaluated",sum(r["status"]=="ok" for r in result["rows"]),"total",len(result["rows"]))
    return True
def merge(snapshot,out):
    if os.environ.get("JOAN_DART_ENABLED","").lower()!="true":raise ValueError("publication disabled")
    data=read(snapshot);candidate=read(out);screen=data.get("dartScreen",{})
    try:
        validate(candidate,screen,now())
    except (ValueError,KeyError,TypeError):
        print("CASHFLOW_MERGE_SKIPPED: cohort changed")
        return False
    if candidate["status"] not in ("ok","partial","error"):raise ValueError("invalid result")
    old=data.get("dartCashflow")
    try:
        validate(old,screen,now())
        if old["status"]=="ok" or (old.get("attemptDay") or "")>candidate["attemptDay"]:
            return False
    except (ValueError,KeyError,TypeError):pass
    data["dartCashflow"]=candidate
    write(snapshot,data)
    return True
if __name__=="__main__":
    try:
        mode,snapshot,out=sys.argv[1:]
        if mode not in ("scan","merge"):raise ValueError("mode")
        ready=(scan if mode=="scan" else merge)(Path(snapshot),Path(out))
        if mode=="scan" and os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as f:f.write("ready="+str(ready).lower()+"\n")
    except Exception as e:
        print("CASHFLOW_JOB_FAILED",type(e).__name__)
        raise SystemExit(1)
