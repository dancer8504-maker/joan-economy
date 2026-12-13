"""Report live-source status, and fail if usable core data is absent."""
import json
import sys
from pathlib import Path

d=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert d["version"]=="1.0"
assert len(d["glossary"])==186
assert sum(r["core"] for r in d["glossary"])==96
print("CORE_LEARNING",d["learningGuide"]["coreCount"])
assert all(x["example"] for x in d["glossary"])
assert all("learningTerms" in n for n in d["news"])
print("LEARNING",len(d["glossary"]),"news links",sum(len(n["learningTerms"]) for n in d["news"]))
idx=d["searchIndex"]
assert 1<=len(idx)<=1200
assert len({x["id"] for x in idx})==len(idx)
assert len({x["url"] for x in idx})==len(idx)
assert all(x["regions"] and x["topic"] for x in idx)
print("SEARCH_INDEX",len(idx),"fresh",sum(x["status"]=="ok" for x in idx))
assert all(n.get("insight") and "미검증" in n["insight"]["method"] for n in d["news"])
refs=sum(len(n["insight"]["observations"]) for n in d["news"])
assert refs>0,"No related observations"
print("INSIGHTS",len(d["news"]),"linked observations",refs)
assert len(d["koreaIndicators"])==3
assert len({m["code"] for m in d["koreaIndicators"]})==3
assert any(m["status"]=="ok" for m in d["koreaIndicators"]), "No live Korea annual indicators"
for m in d["koreaIndicators"]:
    assert m["frequency"]=="annual" and m["license"]=="CC BY 4.0"
    print("KOREA",m["code"],m["status"],m["period"],m["value"],m["previousValue"],"history",len(m["history"]),d["koreaHealth"][m["code"]]["error"])
assert len(d["macroIndicators"])==3
assert len({x["code"] for x in d["macroIndicators"]})==3
for m in d["macroIndicators"]:
    assert m["expectedValue"] is None
    assert len(m.get("history",[]))<=12
    print("MACRO",m["code"],m["status"],m["period"],m["value"],m["previousValue"],"delta",m["delta"],"history",len(m.get("history",[])))
assert any(x["status"]=="ok" for x in d["macroIndicators"]), "No live official monthly observations"
assert d["evidenceHealth"]["status"]=="ok", "Primary source extraction failed"
assert d["primaryEvidence"], "No official FOMC statement"
assert all(0<=x["lower"]<=x["upper"]<=25 for x in d["primaryEvidence"])
assert all(n.get("headlineType") for n in d["news"])
print("EVIDENCE",d["evidenceHealth"]["status"],len(d["primaryEvidence"]))
print("SYSTEM",d["systemHealth"]["degraded"],"unconfigured",d["systemHealth"]["unconfigured"])
assert set(d["calendarHealth"])=={"BLS","BEA","BOK","FRED 주요 일정"}
assert any(v["status"]=="ok" for v in d["calendarHealth"].values()), "No official calendar source"
assert d["economicCalendar"], "No schedule rows in window"
assert len({(x["source"],x["id"]) for x in d["economicCalendar"]})==len(d["economicCalendar"])
assert all(x["actual"] is None and x["previousValue"] is None for x in d["economicCalendar"])
assert all(x["scheduledAt"].endswith("+09:00") for x in d["economicCalendar"])
for k,v in d["calendarHealth"].items(): print("CALENDAR",k,v["status"],v["count"],v["error"])
print("CALENDAR_EVENTS",len(d["economicCalendar"]),"ATTENTION",len(d["attentionCandidates"]))
assert d["calendarHealth"]["FRED 주요 일정"]["status"]=="ok", "FRED alternative not yet verified live"
assert len(d["companyCatalog"])==7
codes={c["code"] for c in d["companyCatalog"]}
assert len(codes)==7
assert all(len(c)==6 and c.isdigit() for c in codes)
assert all(x["code"] in codes and x["positiveIf"] and x["negativeIf"] for x in d["companyLinks"])
print("COMPANIES",len(codes),"conditional links",len(d["companyLinks"]))
assert len(d["stories"])<=60
assert len({g["id"] for g in d["stories"]})==len(d["stories"])
for g in d["stories"]:
    assert g["articleCount"]>=len(g["articles"])>=1
    assert all(a["url"].startswith("https://") for a in g["articles"])
    assert len({a["url"] for a in g["articles"]})==len(g["articles"])
    assert [a["publishedAt"] for a in g["articles"]]==sorted([a["publishedAt"] for a in g["articles"]],reverse=True)
print("STORIES",len(d["stories"]),"multi",sum(g["articleCount"]>1 for g in d["stories"]))
assert len(d["topicWatch"])<=8
for g in d["topicWatch"]:
    assert 1<=len(g["articles"])<=5
    assert g["articleCount"]>=len(g["articles"])
    assert len({a["url"] for a in g["articles"]})==len(g["articles"])
print("TOPIC_WATCH",len(d["topicWatch"]),"articles",sum(g["articleCount"] for g in d["topicWatch"]))
assert len(d["markets"])==12
assert len({m["name"] for m in d["markets"]})==12
assert all(m["status"]=="unconfigured" for m in d["markets"] if m["name"] in ("코스피","코스닥")), "Unlicensed Korean market adapter regression"
for m in d["markets"]:
    rows=m.get("history",[])
    assert len(rows)<=90
    assert [r["date"] for r in rows]==sorted(set(r["date"] for r in rows))
    if rows:
        assert rows[-1]["date"]==m["date"] and rows[-1]["value"]==m["value"]
    if m["status"]=="unconfigured":
        assert not rows and m.get("value") is None
    print("MARKET",m["name"],m["status"],m.get("date"),"points",len(rows),m.get("error",""))
for name,h in d["newsHealth"].items():
    print("NEWS",name,h["status"],h["count"],h.get("error",""))
ok=[m for m in d["markets"] if m["status"]=="ok" and m["value"] is not None]
news_ok=sum(h["status"]=="ok" for h in d["newsHealth"].values())
print(f"Live markets: {len(ok)}/12; healthy news sources: {news_ok}/{len(d['newsHealth'])}")
assert len(ok)>=5, "Fewer than five fresh market observations"
assert news_ok>=2, "Fewer than two usable news feeds"
assert sum(h["status"]=="ok" and (h["count"] or 0)>0 for h in d["newsHealth"].values())>=2, "Fewer than two feeds with new items"

assert sum(len(m.get("history",[]))>=2 for m in ok)>=5, "Fewer than five usable historical series"

# Require actual R-ONE observations during the integration gate, not synthetic fixtures.
print('RONE',[(r['id'],r['period'],r['value'],r['status']) for r in d.get('rone',{}).get('rows',[])])
assert sum(r['status']=='ok' for r in d.get('rone',{}).get('rows',[]))>=6, 'R-ONE live source unavailable'
