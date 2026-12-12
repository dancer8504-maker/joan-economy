"""Limited official API diagnostics; only aggregate counts and allowlisted status codes."""
import os,re
from datetime import datetime,timezone,timedelta
from collections import Counter,defaultdict
from dart_screen import client,target,ymd,parse_day,items,extract,candidate,ACCOUNTS,check_period,MARKETS
def main():
    key=os.environ.get("JOAN_DART_KEY","").strip()
    print("KEY_PRESENT",bool(key),flush=True)
    if not key:return 2
    now=datetime.now(timezone(timedelta(hours=9)))
    end,code,detail,report=target(now.date())
    start=end+timedelta(days=1);stop=min(now.date(),start+timedelta(days=59))
    get=client(key)
    def page(market,page):
        d=get("list.json",{"bgn_de":ymd(start),"end_de":ymd(stop),"corp_cls":market,"pblntf_ty":"A","pblntf_detail_ty":detail,"last_reprt_at":"Y","page_no":str(page),"page_count":"100","sort":"date","sort_mth":"asc"})
        rows=items(d);print("PAGE",market,page,"rows",len(rows),"total",int(d.get("total_count",0)),flush=True)
        return rows
    def diag(rows,market):
        c=Counter()
        for r in rows:
            receipt=r.get("rcept_no","")
            try:dt=parse_day(r["rcept_dt"])
            except Exception:c["bad_date"]+=1;continue
            c["date_outside"]+=not start<=dt<=stop
            c["receipt_date_diff"]+=receipt[:8]!=ymd(dt)
            c["market_mismatch"]+=r.get("corp_cls")!=market
            if not start<=dt<=stop or receipt[:8]!=ymd(dt) or r.get("corp_cls")!=market:
                print("SCOPE_MISMATCH","date_in_window",start<=dt<=stop,"receipt_date_equal",receipt[:8]==ymd(dt),"market_equal",r.get("corp_cls")==market,flush=True)
        print("SCOPE_COUNTS",dict(c),flush=True)
    group=[]
    for market,pg in (("Y",9),("K",1)):
        rows=page(market,pg);diag(rows,market)
        for r in rows:
            if not re.fullmatch(r"\d{8}",r.get("corp_code","")) or not re.fullmatch(r"\d{6}",r.get("stock_code","")) or not re.fullmatch(r"\d{14}",r.get("rcept_no","")):continue
            if r.get("corp_cls")!=market or not start<=parse_day(r["rcept_dt"])<=stop or r["rcept_no"][:8]!=r["rcept_dt"]:continue
            if not re.fullmatch(r"(?:\[기재정정\]|\[첨부정정\]|\[첨부추가\])?\s*"+report+r"\s*\("+end.strftime("%Y.%m").replace(".","\\.")+r"\)\s*",r.get("report_nm","")):continue
            if any(s in r.get("rm","") for s in ("철","정")):continue
            group.append({"corp":r["corp_code"],"code":r["stock_code"],"name":r["corp_name"],"market":MARKETS[market],"receipt":r["rcept_no"],"filed":parse_day(r["rcept_dt"]).isoformat()})
    group=list({x["code"]:x for x in group}.values())[:10]
    if not group:print("NO_SAMPLE");return 3
    lookup={x["code"]:x for x in group}
    data=items(get("fnlttMultiAcnt.json",{"corp_code":",".join(x["corp"] for x in group),"bsns_year":str(end.year),"reprt_code":code}))
    print("BATCH",len(group),len(data),"unique",len(set(x.get("stock_code") for x in data)),flush=True)
    buckets=defaultdict(list)
    for x in data:
        if x.get("stock_code") in lookup:buckets[x["stock_code"]].append(x)
    valid=[extract(buckets[x["code"]],x,end,code) for x in group]
    valid=[x for x in valid if x]
    print("BATCH_VALID",len(valid),"QUALIFIED",sum(candidate(x) for x in valid),flush=True)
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
    from dart_screen import money
    details=Counter()
    names=Counter()
    for f in group:
        accounts=defaultdict(set)
        for x in buckets[f["code"]]:
            basis=x.get("fs_div")
            a=ACCOUNTS.get((x.get("sj_div"),x.get("account_nm")))
            # Aggregate only known API account names; no company records or raw amounts.
            if x.get("account_nm") in ("매출액","영업이익","당기순이익","부채총계","자본총계","당기순이익(손실)","영업이익(손실)"):
                names[(x.get("sj_div"),x.get("account_nm"))]+=1
            if basis not in ("CFS","OFS") or not a:continue
            accounts[basis].add(a)
            if x.get("rcept_no")!=f["receipt"]:details["receipt"]+=1
            if str(x.get("bsns_year"))!=str(end.year):details["year"]+=1
            if x.get("reprt_code")!=code:details["report"]+=1
            if x.get("currency")!="KRW":details["currency"]+=1
            if not check_period(x.get("thstrm_dt"),end):details["period"]+=1
            field="thstrm_amount" if a in ("debt","equity") else "thstrm_add_amount"
            try:money(x.get(field))
            except Exception:details["current_amount_"+a]+=1
            if a in ("sales","op"):
                if not check_period(x.get("frmtrm_dt"),end.replace(year=end.year-1)):details["prior_period"]+=1
                try:money(x.get("frmtrm_add_amount"))
                except Exception:details["prior_amount_"+a]+=1
        for basis,ac in accounts.items():
            details["basis_"+basis]+=1
            for a in set(ACCOUNTS.values())-ac:details["missing_"+basis+"_"+a]+=1
    print("DIAGNOSTIC",dict(details),"ACCOUNT_LABELS",dict(names),flush=True)
    return 0 if len(valid)>=len(group)/2 else 3
if __name__=="__main__":
    try:rc=main()
    except Exception as e:print("PROBE_ERROR",type(e).__name__,flush=True);rc=4
    raise SystemExit(rc)
