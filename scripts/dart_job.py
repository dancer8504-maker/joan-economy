"""Isolated approved DART scan and guarded snapshot merge; no credentials in files/logs."""
import json,os,sys
from datetime import datetime,timezone,timedelta
from pathlib import Path
try:
    from .dart_screen import collect,client,validate,scan_due
except ImportError:
    from dart_screen import collect,client,validate,scan_due

def now():return datetime.now(timezone(timedelta(hours=9)))
def read(path):return json.loads(path.read_text(encoding="utf-8"))
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    tmp.replace(path)
def scan(snapshot,out):
    key=os.environ.get("JOAN_DART_KEY","").strip()
    if not key or os.environ.get("JOAN_DART_PUBLICATION")!="confirmed":
        print("DART_SCAN_SKIPPED: missing key or publication gate")
        return False
    t=now()
    if not scan_due(read(snapshot),t):
        print("DART_SCAN_SKIPPED: within refresh interval")
        return False
    result=collect({},t,key,True,client(key,max_seconds=3900,timeout=45),batch_size=50,workers=2)
    validate(result,now())
    write(out,result)
    print("DART_SCAN",result["status"],"cohort",result["filings"],"evaluated",result["evaluated"],"qualified",result["qualified"])
    return True
def merge(snapshot,out):
    if os.environ.get("JOAN_DART_ENABLED","").lower()!="true":raise ValueError("publication disabled")
    t=now();candidate=read(out);validate(candidate,t)
    if candidate["status"] not in ("ok","error"):raise ValueError("invalid scan result")
    data=read(snapshot)
    old=data.get("dartScreen",{})
    if isinstance(old,dict) and old.get("period")==candidate["period"] and isinstance(old.get("attemptDay"),str):
        if old["attemptDay"]>candidate["attemptDay"] or (old["attemptDay"]==candidate["attemptDay"] and old.get("status")=="ok" and candidate["status"]!="ok"):
            print("DART_MERGE_SKIPPED: newer or same-day successful result")
            return False
    # Do not overwrite unrelated news, market or breaking data, or pretend they were refreshed.
    data["dartScreen"]=candidate
    write(snapshot,data)
    print("DART_MERGE",candidate["status"])
    return True
if __name__=="__main__":
    try:
        mode,snapshot,out=sys.argv[1:]
        if mode not in ("scan","merge"):raise ValueError("mode")
        changed=(scan if mode=="scan" else merge)(Path(snapshot),Path(out))
        if mode=="scan" and os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as f:f.write("ready="+str(changed).lower()+"\n")
    except Exception as e:
        print("DART_JOB_FAILED",type(e).__name__)
        raise SystemExit(1)
