"""Official OpenDART filing-cohort research; no prices, orders or return predictions.
Requires approved key and explicit publication permission. Financials are not a verified current trading universe.
"""
from datetime import date,datetime,timedelta
from calendar import monthrange
from decimal import Decimal
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import urlencode
from collections import defaultdict
import json,re,math,time
from threading import Lock
from concurrent.futures import ThreadPoolExecutor

BASE="https://opendart.fss.or.kr/api/"
GUIDE="https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS002&apiId=2019017"
LIMIT=180
MAX_SECONDS=180
MAX_COHORT=5000
MARKETS={"Y":"코스피","K":"코스닥"}
REPORTS={3:("11013","A003","분기보고서",60),6:("11012","A002","반기보고서",60),9:("11014","A003","분기보고서",60),12:("11011","A001","사업보고서",100)}
ACCOUNTS={("BS","부채총계"):"debt",("BS","자본총계"):"equity",("IS","매출액"):"sales",("IS","영업이익"):"op",("IS","당기순이익"):"net",("IS","당기순이익(손실)"):"net",("IS","영업이익(손실)"):"op"}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
class SourceError(ValueError):pass
def target(today):
    for year in (today.year,today.year-1):
        for month in (12,9,6,3):
            end=date(year,month,monthrange(year,month)[1])
            if end+timedelta(days=REPORTS[month][3])<=today:
                code,detail,name,_=REPORTS[month]
                return end,code,detail,name
    raise ValueError("report date")
def ymd(d):return d.strftime("%Y%m%d")
def parse_day(s):
    if not isinstance(s,str) or not re.fullmatch(r"\d{8}",s):raise ValueError("date")
    return date(int(s[:4]),int(s[4:6]),int(s[6:]))
def client(key, *, max_seconds=None, timeout=8,max_calls=LIMIT):
    if not 1<=max_calls<=5000:raise ValueError('request cap')
    calls=0;start=time.monotonic();lock=Lock()
    budget=MAX_SECONDS if max_seconds is None else max_seconds
    def get(endpoint,params):
        nonlocal calls
        with lock:
            if endpoint not in ("list.json","fnlttMultiAcnt.json","fnlttSinglAcntAll.json") or calls>=max_calls or time.monotonic()-start>budget:raise SourceError("request budget")
            calls+=1
        url=BASE+endpoint+"?"+urlencode({"crtfc_key":key,**params})
        try:
            with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"JOAN-Economy/1.8.2.6","Accept":"application/json"}),timeout=timeout) as r:
                raw=r.read(5_000_001)
            if len(raw)>5_000_000:raise ValueError()
            d=json.loads(raw)
            if not isinstance(d,dict):raise ValueError()
            return d
        except Exception:
            # Do not leak credentials via exception details or URL.
            raise SourceError("transport or response") from None
    return get
def items(d):
    if d.get("status")=="013":return []
    if d.get("status")!="000" or not isinstance(d.get("list"),list) or not all(isinstance(x,dict) for x in d["list"]):raise SourceError("API status")
    return d["list"]
def cohort(get,end,detail,report,today):
    # Query final periodic filings in bounded date windows, not a historical KRX listing.
    found={};stock_to_corp={};quarantined=set()
    start=end+timedelta(days=1)
    while start<=today:
        stop=min(today,start+timedelta(days=59))
        for market in MARKETS:
            receipts=set();total=None;pages=None
            for page in range(1,101):
                d=get("list.json",{"bgn_de":ymd(start),"end_de":ymd(stop),"corp_cls":market,"pblntf_ty":"A","pblntf_detail_ty":detail,"last_reprt_at":"Y","page_no":str(page),"page_count":"100","sort":"date","sort_mth":"asc"})
                rows=items(d)
                if d.get("status")=="013":
                    if page!=1:raise SourceError("missing page")
                    break
                n=int(d["total_count"]);p=int(d["total_page"])
                if not 0<n<=10000 or p!=(n+99)//100 or int(d["page_no"])!=page or len(rows)!=min(100,n-(page-1)*100) or (total is not None and (total,pages)!=(n,p)):raise SourceError("incomplete filing pages")
                total,pages=n,p
                for r in rows:
                    receipt=r.get("rcept_no","")
                    if not re.fullmatch(r"\d{14}",receipt) or receipt in receipts:raise SourceError("duplicate or invalid filing")
                    receipts.add(receipt)
                    dt=parse_day(r["rcept_dt"])
                    if not start<=dt<=stop or r.get("corp_cls")!=market:raise SourceError("filing scope")
                    # An inconsistent receipt/date pair is an individual-company uncertainty.
                    # Never substitute an earlier filing for a quarantined company.
                    if receipt[:8]!=ymd(dt):
                        corp=r.get("corp_code","")
                        if not re.fullmatch(r"\d{8}",corp):raise SourceError("filing scope")
                        quarantined.add(corp)
                        continue
                    title=r.get("report_nm","")
                    if not re.fullmatch(r"(?:\[기재정정\]|\[첨부정정\]|\[첨부추가\])?\s*"+report+r"\s*\("+end.strftime("%Y.%m").replace(".","\\.")+r"\)\s*",title):continue
                    if any(s in r.get("rm","") for s in ("철","정")):continue
                    corp=r.get("corp_code","");stock=r.get("stock_code","");name=r.get("corp_name","").strip()
                    if not re.fullmatch(r"\d{8}",corp) or not re.fullmatch(r"\d{6}",stock) or not 0<len(name)<=100:continue
                    if stock in stock_to_corp and stock_to_corp[stock]!=corp:raise SourceError("stock identity conflict")
                    stock_to_corp[stock]=corp
                    candidate={"corp":corp,"code":stock,"name":name,"market":MARKETS[market],"receipt":receipt,"filed":dt.isoformat()}
                    old=found.get(corp)
                    if old and (old["code"]!=stock or old["market"]!=candidate["market"]):raise SourceError("market identity conflict")
                    if not old or receipt>old["receipt"]:found[corp]=candidate
                if page==pages:
                    if len(receipts)!=total:raise SourceError("incomplete filings")
                    break
            else:raise SourceError("page cap")
        start=stop+timedelta(days=1)
    if not 0<len(found)<=MAX_COHORT:raise SourceError("empty or oversized cohort")
    return sorted((r for k,r in found.items() if k not in quarantined),key=lambda r:r["corp"])
def money(v):
    if not isinstance(v,str) or not re.fullmatch(r"-?(?:\d+|\d{1,3}(?:,\d{3})+)",v.strip()):raise ValueError("amount")
    n=int(v.replace(",",""))
    if abs(n)>10**17:raise ValueError("amount range")
    return n
def check_period(s,end):
    # Date strings may be a point or a range. Require last explicit date to match.
    dates=re.findall(r"(?<!\d)(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})(?!\d)",str(s))
    try:return bool(dates) and date(*map(int,dates[-1]))==end
    except ValueError:return False
def extract(rows,filing,end,report_code):
    # API has no market cap, trading status or operating cash flow. Never impute them.
    buckets=defaultdict(dict);bad=set()
    for r in rows:
        if r.get("stock_code")!=filing["code"]:continue
        basis=r.get("fs_div")
        account=ACCOUNTS.get((r.get("sj_div"),r.get("account_nm")))
        if basis not in ("CFS","OFS") or not account:continue
        try:
            if r.get("rcept_no")!=filing["receipt"] or str(r.get("bsns_year"))!=str(end.year) or r.get("reprt_code")!=report_code or r.get("currency")!="KRW" or not check_period(r.get("thstrm_dt"),end):raise ValueError("context")
            if account in ("sales","op","net"):
                if report_code=="11011" or report_code=="11013":amount=money(r.get("thstrm_amount"))
                else:amount=money(r.get("thstrm_add_amount"))
                if account in ("sales","op"):
                    prior=end.replace(year=end.year-1)
                    if not check_period(r.get("frmtrm_dt"),prior):raise ValueError("comparison period")
                    prior_amount=money(r.get("frmtrm_amount") if report_code in ("11011","11013") else r.get("frmtrm_add_amount"))
                    values=(amount,prior_amount)
                else:values=(amount,)
            else:values=(money(r.get("thstrm_amount")),)
            if account in buckets[basis] and buckets[basis][account]!=values:raise ValueError("conflict")
            buckets[basis][account]=values
        except (ValueError,TypeError):bad.add(basis)
    basis="CFS" if "CFS" in buckets or "CFS" in bad else "OFS"
    a=buckets[basis]
    if basis in bad or set(a)!=set(ACCOUNTS.values()):return None
    sales,old_sales=a["sales"];op,old_op=a["op"];net=a["net"][0];debt=a["debt"][0];equity=a["equity"][0]
    if min(sales,old_sales,equity)<=0 or debt<0:return None
    growth=100*(Decimal(sales)/old_sales-1);margin=100*Decimal(op)/sales;leverage=100*Decimal(debt)/equity
    opgrowth=100*(Decimal(op)/old_op-1) if old_op>0 else None
    if max(abs(growth),abs(margin),abs(leverage),abs(opgrowth or 0))>10**9:return None
    rounded=lambda v:None if v is None else float(round(v,2))
    return {**filing,"basis":basis,"sales":sales,"priorSales":old_sales,"op":op,"priorOp":old_op,"net":net,"debt":debt,"equity":equity,
            "growth":rounded(growth),"margin":rounded(margin),"leverage":rounded(leverage),"opGrowth":rounded(opgrowth)}
def candidate(r):
    # Deterministic quality filter. No price, industry or trading-risk verification.
    return (r["priorSales"]>0 and r["sales"]>0 and r["equity"]>0 and r["priorOp"]>0
            and r["sales"]*100>=r["priorSales"]*105 and r["op"]*100>=r["sales"]*5
            and r["op"]*100>=r["priorOp"]*110 and 0<=r["debt"]<=r["equity"] and r["op"]>0 and r["net"]>0)
def screen(get,end,code,detail,report,today,*,batch_size=100,workers=1):
    if not 1<=batch_size<=100 or workers not in (1,2):raise ValueError("batch configuration")
    filings=cohort(get,end,detail,report,today)
    def batch(group):
        valid=[];by_stock={r["code"]:r for r in group}
        rows=items(get("fnlttMultiAcnt.json",{"corp_code":",".join(r["corp"] for r in group),"bsns_year":str(end.year),"reprt_code":code}))
        if any(r.get("stock_code") not in by_stock for r in rows):raise SourceError("unexpected stock")
        grouped=defaultdict(list)
        for r in rows:grouped[r["stock_code"]].append(r)
        for filing in group:
            r=extract(grouped[filing["code"]],filing,end,code)
            if r:valid.append(r)
        return valid
    groups=[filings[i:i+batch_size] for i in range(0,len(filings),batch_size)]
    if workers==1:valid=[r for group in groups for r in batch(group)]
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:valid=[r for part in pool.map(batch,groups) for r in part]
    if len(filings)<100 or len(valid)<100 or len(valid)*2<len(filings):raise SourceError("insufficient coverage")
    qualifying=[r for r in valid if candidate(r)]
    coverage={}
    for market in MARKETS.values():
        n=sum(r["market"]==market for r in filings);v=sum(r["market"]==market for r in valid)
        q=sum(r["market"]==market for r in qualifying)
        if n<1 or v*2<n:raise SourceError("insufficient market coverage")
        coverage[market]={"filings":n,"evaluated":v,"qualified":q}
    # Keep all qualifying observations; UI sorting is not a return prediction.
    out=sorted(qualifying,key=lambda r:(r["market"],r["code"]))
    return len(filings),len(valid),len(qualifying),out,coverage
def collect(previous,now,key,allowed,get=None,*,batch_size=100,workers=1):
    end,code,detail,report=target(now.date())
    day=now.date().isoformat()
    base={"version":2,"period":end.isoformat(),"reportCode":code,"attemptDay":None,"status":"unconfigured","filings":None,"evaluated":None,"qualified":None,"marketCoverage":None,"rows":[],"sourceUrl":GUIDE}
    if not key or not allowed:return base
    old=previous.get("dartScreen",{})
    # One attempt every seven days, except when report period changes or unconfigured becomes enabled.
    try:
        validate(old,now)
        if old["period"]==base["period"] and old["attemptDay"] and (now.date()-date.fromisoformat(old["attemptDay"])).days<7:return old
    except (TypeError,ValueError,KeyError,AttributeError):pass
    base.update(attemptDay=day,status="error")
    try:
        total,n,q,rows,coverage=screen(get or client(key),end,code,detail,report,now.date(),batch_size=batch_size,workers=workers)
        result={**base,"status":"ok","filings":total,"evaluated":n,"qualified":q,"rows":rows,"marketCoverage":coverage}
        validate(result,now)
        return result
    except Exception:
        # No stale recommendations if data or coverage cannot be validated.
        return base
def validate(d,now):
    if not isinstance(d,dict) or d.get("version")!=2 or d.get("sourceUrl")!=GUIDE:raise ValueError("DART schema")
    end,code,_,_=target(now.date())
    if d["period"]!=end.isoformat() or d["reportCode"]!=code:raise ValueError("DART period")
    rows=d["rows"];status=d["status"]
    if not isinstance(rows,list) or len(rows)>MAX_COHORT:raise ValueError("DART rows")
    if status in ("unconfigured","pending","error"):
        if rows or any(d[k] is not None for k in ("filings","evaluated","qualified","marketCoverage")):raise ValueError("unsupported values")
        if status in ("unconfigured","pending") and d["attemptDay"] is not None:raise ValueError("DART key")
    elif status=="ok":
        if not all(type(d[k]) is int for k in ("filings","evaluated","qualified")) or not 0<=len(rows)==d["qualified"]<=d["evaluated"]<=d["filings"]<=MAX_COHORT or d["evaluated"]<100 or d["evaluated"]*2<d["filings"]:raise ValueError("DART coverage")
        coverage=d["marketCoverage"]
        if not isinstance(coverage,dict) or set(coverage)!=set(MARKETS.values()):raise ValueError("DART market coverage")
        for market,stats in coverage.items():
            if not isinstance(stats,dict) or set(stats)!={"filings","evaluated","qualified"} or not all(type(v) is int for v in stats.values()):raise ValueError("DART market stats")
            if not 0<=stats["qualified"]<=stats["evaluated"]<=stats["filings"] or stats["filings"]<1 or stats["evaluated"]*2<stats["filings"]:raise ValueError("DART market ratio")
            if stats["qualified"]!=sum(r.get("market")==market for r in rows):raise ValueError("DART market candidate count")
        if any(sum(v[k] for v in coverage.values())!=d[k] for k in ("filings","evaluated","qualified")):raise ValueError("DART market totals")
        if len({r["code"] for r in rows})!=len(rows):raise ValueError("DART duplicates")
        for r in rows:
            if not re.fullmatch(r"\d{6}",r["code"]) or not re.fullmatch(r"\d{8}",r["corp"]) or not re.fullmatch(r"\d{14}",r["receipt"]) or r["market"] not in MARKETS.values() or r["basis"] not in ("CFS","OFS") or not isinstance(r["name"],str) or not 0<len(r["name"])<=100:raise ValueError("DART identity")
            filed=date.fromisoformat(r["filed"])
            if not end<filed<=date.fromisoformat(d["attemptDay"]) or r["receipt"][:8]!=ymd(filed):raise ValueError("DART filing date")
            if not all(type(r[k]) is int and abs(r[k])<=10**17 for k in ("sales","priorSales","op","priorOp","net","debt","equity")) or min(r["sales"],r["priorSales"],r["equity"],r["priorOp"])<=0 or r["debt"]<0:raise ValueError("DART amounts")
            expected={"growth":100*(Decimal(r["sales"])/r["priorSales"]-1),"margin":100*Decimal(r["op"])/r["sales"],"opGrowth":100*(Decimal(r["op"])/r["priorOp"]-1),"leverage":100*Decimal(r["debt"])/r["equity"]}
            if any(type(r[k]) not in (int,float) or not math.isfinite(r[k]) or r[k]!=float(round(v,2)) for k,v in expected.items()) or not candidate(r):raise ValueError("DART ratios")
    else:raise ValueError("DART status")
    if status not in ("unconfigured","pending") and not end<date.fromisoformat(d["attemptDay"])<=now.date():raise ValueError("DART attempt")

def snapshot_for_update(previous,now,enabled):
    """Fast path: never fetch DART in the news/market collector."""
    blank=collect({},now,"",False)
    if not enabled:return blank
    old=previous.get("dartScreen")
    try:
        validate(old,now)
        if old["status"] in ("ok","error"):return old
    except (TypeError,ValueError,KeyError,AttributeError):pass
    return dict(blank,status="pending")

def scan_due(previous,now):
    old=snapshot_for_update(previous,now,True)
    if old["status"] not in ("ok","error"):return True
    age=(now.date()-date.fromisoformat(old["attemptDay"])).days
    return age>=(7 if old["status"]=="ok" else 1)
