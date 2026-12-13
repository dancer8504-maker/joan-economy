"""Publication invariants and operational diagnostics."""
from datetime import datetime,date,timedelta
import math
from urllib.parse import urlsplit
if __package__:
    from .insight import validate_insights
    from .search_index import validate_index
    from .learning import validate_learning
    from .property_market import validate as validate_property
    from .apt_pooled import validate as validate_apt_pooled
    from .rone import validate as validate_rone
    from .dart_screen import validate as validate_dart
else:
    from insight import validate_insights
    from search_index import validate_index
    from learning import validate_learning
    from property_market import validate as validate_property
    from apt_pooled import validate as validate_apt_pooled
    from rone import validate as validate_rone
    from dart_screen import validate as validate_dart

def need(condition,message):
    if not condition: raise ValueError(message)
def safe(url):
    try:
        u=urlsplit(url)
        return u.scheme=="https" and bool(u.hostname) and not u.username and not u.password
    except (TypeError,ValueError): return False
def validate(d,now):
    need(d.get("version")=="1.0","version")
    names=[m["name"] for m in d["markets"]]
    need(len(names)==len(set(names))==12,"market slots")
    for m in d["markets"]:
        h=m.get("history",[])
        dates=[p["date"] for p in h]
        need(dates==sorted(set(dates)) and len(dates)<=90,"history order")
        if m["status"]=="unconfigured":
            need(m.get("value") is None and not h,"unlicensed data")
        if m.get("value") is not None:
            need(type(m["value"]) in (int,float) and math.isfinite(m["value"]),"invalid quote")
            need(date.fromisoformat(m["date"])<=now.date(),"future quote")
        if h:
            need(h[-1]["date"]==m["date"] and h[-1]["value"]==m["value"],"latest mismatch")
            need(all(type(p["value"]) in (int,float) and math.isfinite(p["value"]) for p in h),"invalid point")
    validate_insights(d)
    validate_index(d,now)
    validate_learning(d)
    if 'propertyMarket' in d:validate_property(d['propertyMarket'],now)
    if 'aptPooled' in d:validate_apt_pooled(d['aptPooled'],now)
    if 'rone' in d:validate_rone(d['rone'],now)
    if 'dartScreen' in d:validate_dart(d['dartScreen'],now)
    news=d["news"]
    need(len(news)<=5 and len({n["url"] for n in news})==len(news),"duplicate news")
    for n in news:
        need(safe(n["url"]) and datetime.fromisoformat(n["publishedAt"])<=now,"invalid news")
    for e in d.get("economicCalendar",[]):
        need(safe(e["sourceUrl"]) and e["actual"] is None and e["previousValue"] is None,"unsupported release value")
    for e in d.get("primaryEvidence",[]):
        need(safe(e["url"]) and date.fromisoformat(e["date"])<=now.date() and 0<=e["lower"]<=e["upper"]<=25,"invalid primary record")
    need(len(d.get("companyCatalog",[]))==7,"company catalog")
    for m in d.get("macroIndicators",[]):
        need(safe(m["url"]),"macro source")
        if m["value"] is not None:
            need(type(m["value"]) in (int,float) and math.isfinite(m["value"]),"macro value")
            need(m["period"]<now.strftime("%Y-%m"),"future macro month")
        if m["previousValue"] is not None:
            need(type(m["previousValue"]) in (int,float) and math.isfinite(m["previousValue"]),"macro previous")
        need(m.get("expectedValue") is None,"unverified expectation")
        history=m.get("history",[])
        periods=[r["period"] for r in history]
        need(len(periods)<=12 and periods==sorted(set(periods)),"macro history")
        need(all(r["period"]<now.strftime("%Y-%m") and type(r["value"]) in (int,float) and math.isfinite(r["value"]) for r in history),"macro history values")
        if history:
            need(history[-1]["period"]==m["period"] and history[-1]["value"]==m["value"],"macro history mismatch")
        if m.get("delta") is not None:
            need(m["value"] is not None and m["previousValue"] is not None and math.isclose(m["delta"],m["value"]-m["previousValue"],abs_tol=1e-9),"macro delta")
        if m.get("revision"):
            r=m["revision"]
            need(any(x["period"]==r["period"] and x["value"]==r["after"] for x in history),"macro revision mismatch")
    for m in d.get("koreaIndicators",[]):
        need(safe(m["url"]) and m["license"]=="CC BY 4.0" and m["frequency"]=="annual","annual source")
        h=m["history"];periods=[r["period"] for r in h]
        need(len(h)<=10 and periods==sorted(set(periods)),"annual history")
        need(all(x.isdigit() and len(x)==4 and int(x)<now.year for x in periods),"annual period")
        need(all(type(r["value"]) in (int,float) and math.isfinite(r["value"]) for r in h),"annual value")
        if m["value"] is not None:
            need(bool(h) and h[-1]["period"]==m["period"] and h[-1]["value"]==m["value"],"annual mismatch")
        if m["delta"] is not None:
            need(m["previousPeriod"]==str(int(m["period"])-1) and m["previousValue"] is not None and math.isclose(m["delta"],m["value"]-m["previousValue"],abs_tol=1e-9),"annual delta")
def diagnostics(d,previous,now):
    old=previous.get("systemHealth",{}).get("sources",{})
    current={}
    for prefix,key in (("뉴스","newsHealth"),("일정","calendarHealth"),("공식 월간통계","macroHealth"),("한국 연간통계","koreaHealth")):
        for name,v in d.get(key,{}).items(): current[prefix+" · "+name]=v["status"]
    for m in d["markets"]: current["시장 · "+m["name"]]=m["status"]
    current["공식 원문 · FOMC"]=d["evidenceHealth"]["status"]
    for k,label in (("dartScreen","DART · 재무"),("dartCashflow","DART · 영업현금흐름"),("dartRisk","DART · 공시 제목")):
        if k in d:current[label]=d[k]["status"]
    if "propertyMarket" in d:
        for kind,label in (("apt","아파트"),("land","토지"),("industrial","공장·창고")):
            states=[r["status"] for r in d["propertyMarket"]["rows"] if r["kind"]==kind]
            current["지역 부동산 · "+label]="ok" if states and all(s=="ok" for s in states) else "unconfigured" if states and all(s=="unconfigured" for s in states) else "partial" if "ok" in states else "error"
    if "rone" in d:
        for row in d["rone"]["rows"]:current["전국 부동산 · "+row["name"]]=row["status"]
    entries={}
    for k,v in current.items():
        failures=old.get(k,{}).get("consecutiveFailures",0)+1 if v in ("error","delayed","partial","previous") else 0
        entries[k]={"status":v,"consecutiveFailures":failures,
                    "recovered":v=="ok" and old.get(k,{}).get("status") in ("error","delayed")}
    return {"checkedAt":now.isoformat(),"sources":entries,"degraded":sum(x["status"] in ("error","delayed","partial","previous") for x in entries.values()),
            "unconfigured":sum(x["status"]=="unconfigured" for x in entries.values()),
            "pending":sum(x["status"] in ("pending","waiting") for x in entries.values()),
            "method":"출처·분석 단위별 수집 상태 및 구조 검증 · 수치의 독립적 사실검증 아님"}
