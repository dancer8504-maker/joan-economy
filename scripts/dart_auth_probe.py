"""Authenticated full filing-cohort audit. Aggregates only; no publishing or persisted company data."""
import os,time
from datetime import datetime,timezone,timedelta
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import dart_screen as ds

def main():
    key=os.environ.get("JOAN_DART_KEY","").strip()
    print("KEY_PRESENT",bool(key),flush=True)
    if not key:return 2
    now=datetime.now(timezone(timedelta(hours=9)))
    end,report_code,detail,report=ds.target(now.date())
    # Independent diagnostic only. Bound calls and total wall time; no production timeout change.
    ds.MAX_SECONDS=4200
    ds.LIMIT=180
    started=time.monotonic()
    calls=Counter()
    base=ds.client(key)
    def get(endpoint,params):
        calls[endpoint]+=1
        return base(endpoint,params)
    filings=ds.cohort(get,end,detail,report,now.date())
    print("COHORT",end.isoformat(),len(filings),dict(Counter(x["market"] for x in filings)),"listing_requests",calls["list.json"],flush=True)
    groups=[filings[i:i+50] for i in range(0,len(filings),50)]
    if calls["list.json"]+len(groups)>180:raise ds.SourceError("request budget")
    def batch(group):
        if time.monotonic()-started>3900:raise ds.SourceError("request budget")
        # At most two simultaneous official requests. Never print URL, key, or response.
        raw=ds.items(ds.client(key)("fnlttMultiAcnt.json",{"corp_code":",".join(r["corp"] for r in group),"bsns_year":str(end.year),"reprt_code":report_code}))
        allowed={r["code"] for r in group}
        if any(r.get("stock_code") not in allowed for r in raw):raise ds.SourceError("unexpected stock")
        by=defaultdict(list)
        for r in raw:by[r["stock_code"]].append(r)
        count=Counter()
        for f in group:
            count["filings"]+=1
            if not by[f["code"]]:count["missing"]+=1
            r=ds.extract(by[f["code"]],f,end,report_code)
            if r:
                count["evaluated"]+=1
                if ds.candidate(r):count["qualified"]+=1
        return count
    total=Counter()
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i,c in enumerate(pool.map(batch,groups),1):
            total.update(c)
            print("BATCH_PROGRESS",i,"/",len(groups),"processed",total["filings"],"evaluated",total["evaluated"],"qualified",total["qualified"],"missing",total["missing"],flush=True)
    print("FULL_COHORT",len(filings),"EVALUATED",total["evaluated"],"QUALIFIED",total["qualified"],"ELAPSED_SECONDS",round(time.monotonic()-started),flush=True)
    if total["filings"]!=len(filings) or total["evaluated"]<100 or total["evaluated"]*2<len(filings):return 3
    return 0
if __name__=="__main__":
    try:rc=main()
    except Exception as e:
        print("AUDIT_FAILED",type(e).__name__,flush=True)
        rc=4
    raise SystemExit(rc)
