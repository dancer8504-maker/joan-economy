"""Receipt-matched cash-flow and short-term liquidity research. No price or forecast."""
from datetime import date,timedelta
from concurrent.futures import ThreadPoolExecutor
import re
try:
    from .dart_screen import client,items,money,SourceError
except ImportError:
    from dart_screen import client,items,money,SourceError

GUIDE="https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS003&apiId=2019020"
MAX_SAFE=9_000_000_000_000_000
ACCOUNTS={
    ("CF","CashFlowsFromUsedInOperatingActivities"):"ocf",
    ("CF","PurchaseOfPropertyPlantAndEquipment"):"ppe",
    ("CF","PurchaseOfIntangibleAssets"):"intangibles",
    ("CF","PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities"):"ppe",
    ("CF","PurchaseOfIntangibleAssetsClassifiedAsInvestingActivities"):"intangibles",
    ("BS","CurrentAssets"):"currentAssets",
    ("BS","CurrentLiabilities"):"currentLiabilities",
}
KEYS=tuple(dict.fromkeys(ACCOUNTS.values()))
METHOD_REVISION=2
def base(screen):
    return {"version":1,"methodRevision":METHOD_REVISION,"period":screen.get("period"),"cohortDay":screen.get("attemptDay"),
            "attemptDay":None,"status":"pending","rows":[],"sourceUrl":GUIDE}
def identity(r):
    return {k:r[k] for k in ("code","receipt","basis")}
def extract(raw,r,screen):
    expected=identity(r)
    found={};conflicts=set()
    for row in raw:
        if row.get("corp_code")!=r["corp"] or row.get("rcept_no")!=r["receipt"] or str(row.get("bsns_year"))!=screen["period"][:4] or row.get("reprt_code")!=screen["reportCode"]:
            raise SourceError("filing identity")
        account=row.get("account_id","")
        if not isinstance(account,str) or not account.startswith(("ifrs-full_","ifrs_")):continue
        key=ACCOUNTS.get((row.get("sj_div"),account.split("_",1)[1]))
        if not key:continue
        try:
            if row.get("currency")!="KRW":raise ValueError("currency")
            amount=money(row.get("thstrm_amount"))
            if abs(amount)>MAX_SAFE or (key in ("currentAssets","currentLiabilities") and amount<0):raise ValueError("amount")
            # CF current-term amount is cumulative; if the API supplies another
            # nonempty accumulation value, require agreement instead of guessing.
            if row.get("sj_div")=="CF" and row.get("thstrm_add_amount") not in (None,"","-"):
                if money(row["thstrm_add_amount"])!=amount:raise ValueError("period disagreement")
            # These purchase concepts denote cash outflows; normalize sign before comparing aliases.
            if key in ("ppe","intangibles"):amount=abs(amount)
            if key in found and found[key]!=amount:raise ValueError("duplicate account disagreement")
            found[key]=amount
        except (ValueError,TypeError):conflicts.add(key)
    out={k:found.get(k) if k not in conflicts else None for k in KEYS}
    return {**expected,**out,"status":"ok" if out["ocf"] is not None else "missing"}
def blank(r,state):
    return {**identity(r),**{k:None for k in KEYS},"status":state}
def collect(screen,now,key,allowed,get=None,workers=2):
    d=base(screen)
    if not allowed or not key:return dict(d,status="unconfigured")
    if screen.get("status")!="ok":return d
    rows=screen["rows"]
    if not rows or len(rows)>5000:return dict(d,status="error",attemptDay=now.date().isoformat())
    get=get or client(key,max_seconds=3500,timeout=20,max_calls=len(rows))
    def one(r):
        try:
            raw=items(get("fnlttSinglAcntAll.json",{"corp_code":r["corp"],"bsns_year":screen["period"][:4],
                    "reprt_code":screen["reportCode"],"fs_div":r["basis"]}))
            return extract(raw,r,screen)
        except Exception:
            return blank(r,"error")
    if workers==1:
        out=[one(r) for r in rows]
    else:
        with ThreadPoolExecutor(max_workers=2) as pool:
            out=list(pool.map(one,rows))
    n=sum(r["status"]=="ok" for r in out)
    result=dict(d,attemptDay=now.date().isoformat(),status="ok" if n==len(out) else "partial" if n else "error",rows=out)
    validate(result,screen,now)
    return result
def validate(d,screen,now):
    if not isinstance(d,dict) or d.get("version")!=1 or d.get("methodRevision")!=METHOD_REVISION or d.get("sourceUrl")!=GUIDE or d.get("period")!=screen.get("period") or d.get("cohortDay")!=screen.get("attemptDay"):raise ValueError("cashflow scope")
    state=d["status"];rows=d["rows"]
    if state in ("pending","unconfigured"):
        if rows or d["attemptDay"] is not None:raise ValueError("cashflow pending")
        return
    if state not in ("ok","partial","error") or screen.get("status")!="ok" or not date.fromisoformat(screen["attemptDay"])<=date.fromisoformat(d["attemptDay"])<=now.date():raise ValueError("cashflow state")
    expected={r["code"]:identity(r) for r in screen["rows"]}
    if not isinstance(rows,list) or len(rows)!=len(expected) or {r["code"] for r in rows}!=set(expected):raise ValueError("cashflow coverage")
    for r in rows:
        if identity(r)!=expected[r["code"]] or r["status"] not in ("ok","missing","error"):raise ValueError("cashflow identity")
        if any(r[k] is not None and (type(r[k]) is not int or abs(r[k])>MAX_SAFE) for k in KEYS):raise ValueError("cashflow amount")
        if any(r[k] is not None and r[k]<0 for k in ("currentAssets","currentLiabilities")):raise ValueError("cashflow liquidity")
        if (r["status"]=="ok")!=(r["ocf"] is not None) or (r["status"]=="error" and any(r[k] is not None for k in KEYS)):raise ValueError("cashflow row state")
    n=sum(r["status"]=="ok" for r in rows)
    if state!=("ok" if n==len(rows) and n else "partial" if n else "error"):raise ValueError("cashflow aggregate")
def cached(previous,screen,now,enabled):
    if not enabled:return dict(base(screen),status="unconfigured")
    try:
        old=previous.get("dartCashflow")
        validate(old,screen,now)
        return old
    except (ValueError,KeyError,TypeError,AttributeError):
        return base(screen)
def due(previous,screen,now):
    if screen.get("status")!="ok" or not screen.get("rows"):return False
    old=cached(previous,screen,now,True)
    if old["status"] in ("pending","unconfigured"):return True
    if old["status"]=="ok":return False
    return (now.date()-date.fromisoformat(old["attemptDay"])).days>=1
