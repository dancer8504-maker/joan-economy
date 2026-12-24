"""Weekly same-complex/exact-area pooled medians; no individual price publication."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
from statistics import median
import math
from time import monotonic
if __package__:
    from .property_market import REGIONS,history_keys,query_items,fetch_page,aggregate,apt_identity,value,positive
else:
    from property_market import REGIONS,history_keys,query_items,fetch_page,aggregate,apt_identity,value,positive

WINDOWS=(3,6,12)
MIN_COUNT=5
def month_list(now):
    return [m for c,k,m in history_keys(now.date()) if c==next(iter(REGIONS))]

def pooled_groups(by_month,months):
    # Inputs were checked by aggregate for district/date/cancellation.
    grouped=defaultdict(lambda:defaultdict(list))
    for m,items in by_month.items():
        for item in items:
            if value(item,"cdealType") or value(item,"cdealDay"):continue
            ident=apt_identity(item)
            if ident is not None:
                grouped[ident][m].append(positive(value(item,"dealAmount")))
    out=[]
    for ident,observations in sorted(grouped.items()):
        for window in WINDOWS:
            selected=[(m,observations[m]) for m in months[-window:] if m in observations]
            prices=[p for m,values in selected for p in values]
            if len(selected)<2 or len(prices)<MIN_COUNT or any(p is None for p in prices):continue
            dong,lot,name,year,area=ident
            out.append(dict(dong=dong,lot=lot,name=name,buildYear=int(year),area=area,window=window,
                            fromMonth=months[-window],throughMonth=months[-1],lastTradeMonth=selected[-1][0],
                            activeMonths=len(selected),count=len(prices),medianManwon=round(float(median(prices)),2)))
            break
    return out

def validate(snapshot,now):
    months=month_list(now)
    if not isinstance(snapshot,dict) or set(snapshot)!={"version","throughMonth","attemptAt","regions"} or snapshot["version"]!=1 or snapshot["throughMonth"]!=months[-1]:raise ValueError("pooled schema")
    stamp=datetime.fromisoformat(snapshot["attemptAt"])
    if stamp.tzinfo is None or stamp>now:raise ValueError("pooled timestamp")
    if not isinstance(snapshot["regions"],dict) or set(snapshot["regions"])!=set(REGIONS):raise ValueError("pooled regions")
    for code,r in snapshot["regions"].items():
        if not isinstance(r,dict) or set(r)!={"status","observedAt","groups"} or r["status"] not in ("ok","previous","error","unconfigured") or not isinstance(r["groups"],list) or len(r["groups"])>60000:raise ValueError("pooled region")
        if r["status"] in ("error","unconfigured"):
            if r["groups"] or r["observedAt"] is not None:raise ValueError("pooled unavailable")
            continue
        observed=datetime.fromisoformat(r["observedAt"])
        if observed.tzinfo is None or not observed<=stamp:raise ValueError("pooled observation")
        seen=set()
        for g in r["groups"]:
            if not isinstance(g,dict) or set(g)!={"dong","lot","name","buildYear","area","window","fromMonth","throughMonth","lastTradeMonth","activeMonths","count","medianManwon"}:raise ValueError("pooled group fields")
            if any(not isinstance(g[k],str) or not 0<len(g[k])<=120 or any(ord(c)<32 for c in g[k]) for k in ("dong","lot","name","area")):raise ValueError("pooled identity")
            ar=positive(g["area"])
            if ar is None or ar>10000 or format(ar.normalize(),"f")!=g["area"] or type(g["buildYear"]) is not int or not 1800<=g["buildYear"]<=2100:raise ValueError("pooled identity")
            ident=tuple(g[k] for k in ("dong","lot","name","buildYear","area"))
            if ident in seen:raise ValueError("pooled duplicate")
            seen.add(ident)
            w=g["window"];n=g["count"];active=g["activeMonths"];p=g["medianManwon"]
            if type(w) is not int or w not in WINDOWS or g["fromMonth"]!=months[-w] or g["throughMonth"]!=months[-1] or g["lastTradeMonth"] not in months[-w:]:raise ValueError("pooled window")
            if type(n) is not int or not MIN_COUNT<=n<=5000*w or type(active) is not int or not 2<=active<=min(w,n,months.index(g["lastTradeMonth"])-months.index(g["fromMonth"])+1):raise ValueError("pooled samples")
            if type(p) not in (float,int) or not math.isfinite(p) or not 0<p<=1e12:raise ValueError("pooled price")

def collect(previous,now,key,fetch=fetch_page):
    months=month_list(now);through=months[-1]
    prior=previous.get("aptPooled")
    try:
        validate(prior,now)
    except (ValueError,TypeError,KeyError,OverflowError):
        prior=None
    def blank(status):return dict(status=status,observedAt=None,groups=[])
    if not key:
        return dict(version=1,throughMonth=through,attemptAt=now.isoformat(),regions={c:blank("unconfigured") for c in REGIONS})
    # One weekly batch, failed districts retried no sooner than next day.
    due=[]
    for c in REGIONS:
        r=prior["regions"][c] if prior else None
        if r and r["status"]=="ok" and now-datetime.fromisoformat(r["observedAt"])<timedelta(days=7):continue
        if r and r["status"] in ("previous","error") and now-datetime.fromisoformat(prior["attemptAt"])<timedelta(days=1):continue
        due.append(c)
    if not due:return prior
    deadline=monotonic()+120
    def bounded_fetch(*args):
        if monotonic()>=deadline:raise TimeoutError('pooled batch budget')
        return fetch(*args)
    def one(pair):
        c,m=pair
        try:
            items=query_items(key,c,"apt",m,bounded_fetch)
            aggregate(items,c,"apt",m)
            return c,m,items
        except Exception:
            return c,m,None
    with ThreadPoolExecutor(max_workers=4) as pool:
        fetched=list(pool.map(one,[(c,m) for c in due for m in months]))
    regions=dict(prior["regions"]) if prior else {}
    for c in due:
        data={m:items for region,m,items in fetched if region==c and items is not None}
        if len(data)==12:
            regions[c]=dict(status="ok",observedAt=now.isoformat(),groups=pooled_groups(data,months))
        else:
            old=regions.get(c)
            regions[c]=dict(old,status="previous") if old and old["status"] in ("ok","previous") else blank("error")
    out=dict(version=1,throughMonth=through,attemptAt=now.isoformat(),regions=regions)
    validate(out,now)
    print("APT_POOLED",through,{s:sum(r["status"]==s for r in regions.values()) for s in ("ok","previous","error","unconfigured")})
    return out
