"""Bounded collection receipts; not a record of nominal GitHub trigger times or deployment success."""
from datetime import datetime,timedelta
import re

MAX_RECORDS=1000
WINDOW=timedelta(days=7)
KINDS={"full","breaking","test"}
EVENTS={"schedule","push","workflow_dispatch","pull_request","local"}
SCHEDULES={"7,22,37,52 * * * *","30 22 * * *","30 2,6,10,14,18 * * *"}

def stamp(value):
    d=datetime.fromisoformat(value)
    if d.tzinfo is None:raise ValueError("timezone required")
    return d

def valid_record(r):
    try:
        return (r["kind"] in KINDS and r["event"] in EVENTS and
                isinstance(r["runId"],str) and bool(re.fullmatch(r"\d{1,24}",r["runId"])) and
                isinstance(r["attempt"],str) and bool(re.fullmatch(r"\d{1,8}",r["attempt"])) and
                (r["schedule"] in SCHEDULES if r["event"]=="schedule" else r["schedule"] is None) and
                stamp(r["startedAt"])<=stamp(r["finishedAt"]) and
                type(r["healthy"]) is int and type(r["total"]) is int and 0<=r["healthy"]<=r["total"]<=100)
    except (KeyError,ValueError,TypeError,OverflowError):return False

def record(previous,result,started,finished,env):
    kind=env.get("JOAN_COLLECTION_KIND")
    event=env.get("GITHUB_EVENT_NAME","local")
    if kind not in KINDS:return None
    row={"kind":kind,"event":event,"runId":env.get("GITHUB_RUN_ID","0"),
         "attempt":env.get("GITHUB_RUN_ATTEMPT","1"),
         "schedule":env.get("JOAN_EVENT_SCHEDULE") if event=="schedule" else None,
         "startedAt":started.isoformat(),"finishedAt":finished.isoformat(),
         "healthy":result["healthy"],"total":result["total"]}
    if not valid_record(row):raise ValueError("invalid collection receipt")
    old=previous.get("monitor",{})
    if not isinstance(old,dict) or old.get("version")!=1:old={}
    prior=old.get("records",[])
    if not isinstance(prior,list):prior=[]
    try:
        since=stamp(old["trackingSince"])
        if since>finished:raise ValueError("future baseline")
    except (KeyError,ValueError,TypeError,OverflowError):since=finished
    rows={}
    for r in prior+[row]:
        if valid_record(r) and finished-WINDOW<=stamp(r["finishedAt"])<=finished and stamp(r["finishedAt"])>=since:
            rows[(r["runId"],r["attempt"],r["kind"])]=r
    records=sorted(rows.values(),key=lambda r:stamp(r["finishedAt"]))[-MAX_RECORDS:]
    # If more records than retained, move baseline to earliest retained completion.
    if len(rows)>MAX_RECORDS:since=max(since,stamp(records[0]["finishedAt"]))
    return {"version":1,"trackingSince":since.isoformat(),"records":records,
            "method":"실제 수집 완료 기록 · 예정 트리거별 지연 및 배포 성공 기록은 아님"}
