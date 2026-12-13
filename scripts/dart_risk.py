"""Bounded recent disclosure-title screening, not a finding of misconduct or current trading status."""
from datetime import date,datetime,timedelta
import re
try:
    from .dart_screen import client,items,parse_day,ymd,MARKETS,SourceError
except ImportError:
    from dart_screen import client,items,parse_day,ymd,MARKETS,SourceError

GUIDE="https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001"
SCOPES=({"pblntf_ty":"B"},{"pblntf_ty":"I","pblntf_detail_ty":"I003"})
RULES=(
    ("사업·상장 위험 확인",r"부도|회생절차|해산사유|영업정지|상장폐지|거래정지|매매거래정지|횡령|배임|감사의견|관리종목"),
    ("자금조달·희석 확인",r"유상증자|유무상증자|전환사채|신주인수권부사채|교환사채|감자결정|감자 결정"),
    ("법률·재무 위험 확인",r"소송|채권은행|불성실공시|정정명령|정정제출요구"),
)
def flags(title):
    normalized=re.sub(r"\s+","",title)
    return [k for k,p in RULES if re.search(p,normalized)]
def context(screen,now):
    rows=screen.get("rows",[]) if screen.get("status")=="ok" else []
    return {"period":screen.get("period"),"cohortDay":screen.get("attemptDay"),
            "codes":sorted(r["code"] for r in rows),"from":(now.date()-timedelta(days=13)).isoformat(),
            "through":now.date().isoformat(),"sourceUrl":GUIDE,"version":1}
def collect(screen,previous,now,key,allowed,get=None):
    base={**context(screen,now),"status":"unconfigured","events":[],"checkedAt":now.isoformat()}
    if not allowed or not key:return base
    if screen.get("status")!="ok":return dict(base,status="waiting")
    if all(previous.get(k)==v for k,v in context(screen,now).items()) and previous.get("status")=="ok":
        try:
            validate(previous)
            age=now-datetime.fromisoformat(previous['checkedAt'])
            if timedelta(0)<=age<timedelta(hours=3):return previous
        except (ValueError,TypeError,KeyError):pass
    try:
        get=get or client(key,max_seconds=90,timeout=10)
        companies={r["corp"]:r for r in screen["rows"]}
        begin=date.fromisoformat(base["from"]);end=now.date()
        events={};seen=set()
        for market in MARKETS:
            for scope in SCOPES:
                total=None
                for page in range(1,51):
                    d=get("list.json",{"bgn_de":ymd(begin),"end_de":ymd(end),"corp_cls":market,
                         "last_reprt_at":"N","page_no":str(page),"page_count":"100","sort":"date","sort_mth":"asc",**scope})
                    rows=items(d)
                    if d.get("status")=="013":
                        if page!=1:raise SourceError("missing page")
                        break
                    n=int(d["total_count"]);pages=int(d["total_page"])
                    if not 0<n<=5000 or pages!=(n+99)//100 or int(d["page_no"])!=page or len(rows)!=min(100,n-(page-1)*100) or (total is not None and total!=n):
                        raise SourceError("incomplete page")
                    total=n
                    for row in rows:
                        receipt=row.get("rcept_no","")
                        if not re.fullmatch(r"\d{14}",receipt) or receipt in seen:raise SourceError("invalid or duplicate receipt")
                        seen.add(receipt)
                        dt=parse_day(row["rcept_dt"])
                        if not begin<=dt<=end or row.get("corp_cls")!=market:raise SourceError("scope")
                        company=companies.get(row.get("corp_code"))
                        if not company:continue
                        if row.get("stock_code")!=company["code"] or receipt[:8]!=ymd(dt) or company["market"]!=MARKETS[market]:
                            raise SourceError("candidate identity")
                        title=row.get("report_nm","")
                        if not isinstance(title,str) or not 0<len(title)<=300:raise SourceError("title")
                        kinds=flags(title)
                        if kinds:
                            events[receipt]={"code":company["code"],"receipt":receipt,"filed":dt.isoformat(),"title":title,
                                             "flags":kinds,"note":str(row.get("rm",""))[:30]}
                    if page==pages:break
                else:raise SourceError("page cap")
        result=dict(base,status="ok",events=sorted(events.values(),key=lambda r:(r["filed"],r["receipt"]),reverse=True))
        validate(result)
        return result
    except Exception:
        return dict(base,status="error")
def validate(d):
    if d.get("version")!=1 or d.get("sourceUrl")!=GUIDE or d.get("status") not in ("unconfigured","waiting","ok","error"):raise ValueError("risk schema")
    codes=d["codes"];rows=d["events"]
    start=date.fromisoformat(d["from"]);end=date.fromisoformat(d["through"])
    stamp=datetime.fromisoformat(d["checkedAt"])
    if stamp.tzinfo is None or stamp.date()!=end:raise ValueError("risk checked time")
    if (end-start).days!=13 or not isinstance(codes,list) or len(codes)>5000 or codes!=sorted(set(codes)) or not all(re.fullmatch(r"\d{6}",x) for x in codes):raise ValueError("risk scope")
    if not isinstance(rows,list) or len(rows)>10000 or (d["status"]!="ok" and rows):raise ValueError("risk events")
    receipts=set()
    for row in rows:
        dt=date.fromisoformat(row["filed"]);receipt=row["receipt"]
        if row["code"] not in codes or not re.fullmatch(r"\d{14}",receipt) or receipt in receipts or receipt[:8]!=ymd(dt) or not start<=dt<=end:raise ValueError("risk identity")
        if not isinstance(row["title"],str) or not 0<len(row["title"])<=300 or not row["flags"] or row["flags"]!=flags(row["title"]) or not isinstance(row["note"],str) or len(row["note"])>30:raise ValueError("risk title")
        receipts.add(receipt)
