"""Authorized repository-side diagnostic. Counts only; never print key, URL, or raw response."""
import os,re
from datetime import datetime,timezone,timedelta
from collections import Counter,defaultdict
from dart_screen import client,cohort,target,items,extract,candidate,screen
def main():
    key=os.environ.get("JOAN_DART_KEY","").strip()
    print("KEY_PRESENT",bool(key),flush=True)
    if not key:return 2
    now=datetime.now(timezone(timedelta(hours=9)))
    end,code,detail,report=target(now.date())
    raw=client(key)
    statuses=Counter()
    def get(endpoint,params):
        d=raw(endpoint,params)
        status=d.get("status")
        status=status if isinstance(status,str) and re.fullmatch(r"\d{3}",status) else "invalid"
        statuses[endpoint,status]+=1
        if endpoint=="list.json" and status=="000":
            print("PAGE",params["corp_cls"],params["page_no"],"rows",len(d.get("list",[])),"total",d.get("total_count") if isinstance(d.get("total_count"),(int,str)) and str(d.get("total_count")).isdigit() else "invalid",flush=True)
        if status not in ("000","013"):print("API_STATUS",endpoint,status,flush=True)
        return d
    try:
        firms=cohort(get,end,detail,report,now.date())
        print("COHORT",end.isoformat(),len(firms),dict(Counter(x["market"] for x in firms)),flush=True)
        group=firms[:100]; lookup={x["code"]:x for x in group}
        data=items(get("fnlttMultiAcnt.json",{"corp_code":",".join(x["corp"] for x in group),"bsns_year":str(end.year),"reprt_code":code}))
        print("BATCH",len(group),len(data),len(set(x.get("stock_code") for x in data)),flush=True)
        buckets=defaultdict(list)
        for x in data:
            if x.get("stock_code") in lookup:buckets[x["stock_code"]].append(x)
        valid=[extract(buckets[x["code"]],x,end,code) for x in group]
        valid=[x for x in valid if x]
        print("BATCH_VALID",len(valid),"QUALIFIED",sum(candidate(x) for x in valid),flush=True)
        from dart_screen import ACCOUNTS,check_period
        fields=Counter()
        for x in data:
            if (x.get("sj_div"),x.get("account_nm")) not in ACCOUNTS:continue
            f=lookup.get(x.get("stock_code"))
            if not f:continue
            fields["relevant"]+=1
            fields["receipt_match"]+=x.get("rcept_no")==f["receipt"]
            fields["currency_KRW"]+=x.get("currency")=="KRW"
            fields["current_period_match"]+=check_period(x.get("thstrm_dt"),end)
            if x.get("sj_div")=="IS":
                fields["IS"]+=1
                fields["prior_period_match"]+=check_period(x.get("frmtrm_dt"),end.replace(year=end.year-1))
                fields["prior_cumulative_present"]+=bool(x.get("frmtrm_add_amount"))
        print("FIELD_COUNTS",dict(fields),flush=True)
        if len(valid)<len(group)/2:return 3
        # Complete cohort assessment using a fresh bounded client.
        get2=client(key)
        total,n,q,_=screen(get2,end,code,detail,report,now.date())
        print("FULL_COHORT",total,"EVALUATED",n,"QUALIFIED",q,flush=True)
        return 0
    except Exception as e:
        from dart_screen import SourceError
        safe_reasons={"request budget","transport or response","API status","missing page","incomplete filing pages","duplicate or invalid filing","filing scope","stock identity conflict","market identity conflict","incomplete filings","page cap","empty or oversized cohort","unexpected stock","insufficient coverage"}
        print("VALIDATION_FAILED",type(e).__name__,str(e) if isinstance(e,SourceError) and str(e) in safe_reasons else "redacted",flush=True)
        return 4
    finally:
        print("API_COUNTS",dict(statuses),flush=True)
if __name__=="__main__":raise SystemExit(main())
