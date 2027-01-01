"""JOAN ECONOMY v0.4. Standard library only; no paid APIs."""
import csv
if __package__:
    from .briefing import select, glossary
    from .stories import story_engine, story_map, canonical, topic_watch, numeric_tokens
    from .companies import catalog, company_links
    from .evidence import fetch_fomc, combine_evidence, classify
    from .quality import validate, diagnostics
    from .property_market import collect as collect_property, collect_history as collect_apt_history
    from .apt_pooled import collect as collect_apt_pooled
    from .rone import collect as collect_rone
    from .dart_screen import snapshot_for_update as cached_dart
    from .dart_risk import collect as collect_dart_risk, validate as validate_dart_risk
    from .dart_cashflow import cached as cached_cashflow
    from .insight import analyze as analyze_insights
    from .search_index import build as build_search
    from .learning import enrich as enrich_learning
    from .macro import SERIES as MACRO_SERIES, fetch as fetch_macro, combine_macro
    from .korea_macro import SERIES as KOREA_SERIES, fetch as fetch_korea, combine as combine_korea
    from .calendar_data import SOURCES as CALENDAR_SOURCES, fetch_calendar, combine_calendars, attention_candidates
    from .trends import points, merge_history, trend_stats, same_series
else:
    from briefing import select, glossary
    from stories import story_engine, story_map, canonical, topic_watch, numeric_tokens
    from companies import catalog, company_links
    from evidence import fetch_fomc, combine_evidence, classify
    from quality import validate, diagnostics
    from property_market import collect as collect_property, collect_history as collect_apt_history
    from apt_pooled import collect as collect_apt_pooled
    from rone import collect as collect_rone
    from dart_screen import snapshot_for_update as cached_dart
    from dart_risk import collect as collect_dart_risk, validate as validate_dart_risk
    from dart_cashflow import cached as cached_cashflow
    from insight import analyze as analyze_insights
    from search_index import build as build_search
    from learning import enrich as enrich_learning
    from macro import SERIES as MACRO_SERIES, fetch as fetch_macro, combine_macro
    from korea_macro import SERIES as KOREA_SERIES, fetch as fetch_korea, combine as combine_korea
    from calendar_data import SOURCES as CALENDAR_SOURCES, fetch_calendar, combine_calendars, attention_candidates
    from trends import points, merge_history, trend_stats, same_series
import io
from html.parser import HTMLParser
import json
import math
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone, date
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit

KST = timezone(timedelta(hours=9))
FEEDS = {
    "미국 연방준비제도": ("https://www.federalreserve.gov/feeds/press_all.xml", "Fed"),
    "유럽중앙은행": ("https://www.ecb.europa.eu/rss/press.html", "ECB"),
    "BBC 경제": ("https://feeds.bbci.co.uk/news/business/rss.xml", "BBC"),
    "연합뉴스 경제": ("https://www.yna.co.kr/rss/economy.xml", "Yonhap"),
    "한국경제": ("https://www.hankyung.com/feed/economy", "Hankyung"),
    "뉴시스 경제": ("https://nwww.newsis.com/RSS/economy.xml", "Newsis"),
    "한국은행 경제통계": ("https://www.bok.or.kr/portal/bbs/B0000501/news.rss?menuNo=201264", "BOK"),
    "한국은행 통화정책": ("https://www.bok.or.kr/portal/bbs/P0000559/news.rss?menuNo=200690", "BOK"),
}
# Public government series are enabled; copyrighted indices require permission.
FRED = {
    "S&P 500": ("SP500", "pt", True),
    "나스닥 종합": ("NASDAQCOM", "pt", True),
    "니케이 225": ("NIKKEI225", "pt", True),
    "원/달러": ("DEXKOUS", "KRW/USD", False),
    "달러/엔": ("DEXJPUS", "JPY/USD", False),
    "미국 10년 국채금리": ("DGS10", "%", False),
    "WTI": ("DCOILWTICO", "USD/bbl 현물", False),
    "브렌트유": ("DCOILBRENTEU", "USD/bbl 현물", False),
}
NAMES = ["코스피","코스닥","S&P 500","나스닥 종합","니케이 225","상하이종합",
         "원/달러","달러/엔","미국 10년 국채금리","WTI","브렌트유","금"]
REFERENCE_LINKS = {
    "코스피":"https://data.krx.co.kr/",
    "코스닥":"https://data.krx.co.kr/",
    "S&P 500":"https://fred.stlouisfed.org/series/SP500",
    "나스닥 종합":"https://fred.stlouisfed.org/series/NASDAQCOM",
    "니케이 225":"https://fred.stlouisfed.org/series/NIKKEI225",
    "상하이종합":"https://english.sse.com.cn/markets/indices/overview/",
}
class NotConfigured(Exception):
    pass

def download(url):
    if urlsplit(url).scheme != "https":
        raise ValueError("HTTPS required")
    req = urllib.request.Request(url, headers={"User-Agent":"JOAN-Economy/0.2 (personal noncommercial reader)"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=15) as res:
                raw = res.read(4_000_001)
            break
        except (TimeoutError, OSError) as e:
            if attempt or getattr(e,"code",None) in (400,401,403,404,429):
                raise
    if len(raw) > 4_000_000:
        raise ValueError("response too large")
    return raw

def iso_date(value):
    return date.fromisoformat(value).isoformat()

def number(value):
    if isinstance(value, bool):
        raise ValueError("boolean")
    n = float(str(value).replace(",", ""))
    if not math.isfinite(n):
        raise ValueError("invalid number")
    return n

def metric(name, rows, unit, source, url, now):
    clean = {}
    for d, v in rows:
        try:
            d, v = iso_date(d), number(v)
            if d > now.date().isoformat():
                continue
            if name not in ("WTI", "브렌트유", "미국 10년 국채금리") and v <= 0:
                continue
            clean[d] = v
        except (ValueError, TypeError):
            continue
    if not clean:
        raise ValueError("no valid observations")
    vals = sorted(clean.items())
    d, v = vals[-1]
    p = vals[-2][1] if len(vals) > 1 else None
    change = "미확인"
    if p is not None:
        if unit == "%":
            change = f"{v-p:+.2f}%p"
        elif p > 0:
            change = f"{(v-p)/p*100:+.2f}%"
    return {"name":name,"value":v,"change":change,"date":d,"unit":unit,
            "source":source,"sourceUrl":url,"status":"ok",
            "fetchedAt":now.isoformat(),"kind":"일별 관측값 (실시간 아님)",
            "history":points([{"date":dt,"value":v} for dt,v in vals],d)}

def fred(name, spec, now, get=download):
    code, unit, restricted = spec
    if restricted and code not in os.environ.get("JOAN_LICENSED_FRED", "").split(","):
        raise NotConfigured("데이터 권리 확인 필요")
    start = (now.date()-timedelta(days=100)).isoformat()
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}&cosd={start}"
    rows = csv.DictReader(io.StringIO(get(url).decode("utf-8-sig")))
    return metric(name, [(r.get("observation_date",r.get("DATE")),r.get(code)) for r in rows],
                  unit, f"FRED / {code}", f"https://fred.stlouisfed.org/series/{code}", now)

def ecb_fx(name, now, get=download):
    url="https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
    target={"원/달러":"KRW","달러/엔":"JPY"}[name]
    rows=[]
    for node in ET.fromstring(get(url)).iter():
        d=node.get("time")
        if not d:
            continue
        rates={x.get("currency"):x.get("rate") for x in node}
        try:
            usd,other=number(rates["USD"]),number(rates[target])
            if usd>0 and other>0:
                rows.append((d,round(other/usd,4)))
        except (KeyError,ValueError,TypeError):
            continue
    m=metric(name,rows,target+"/USD","ECB / 유로 기준환율로 교차 계산",
             "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html",now)
    m["kind"]="ECB 기준환율로 계산 (실시간 아님)"
    return m

def treasury(now,get=download):
    url=("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
         "?data=daily_treasury_yield_curve&field_tdr_date_value="+str(now.year))
    rows=[]
    for node in ET.fromstring(get(url)).iter():
        if node.tag.rsplit("}",1)[-1]!="properties":
            continue
        v={x.tag.rsplit("}",1)[-1]:x.text for x in node}
        if v.get("NEW_DATE") and v.get("BC_10YEAR"):
            rows.append((v["NEW_DATE"][:10],v["BC_10YEAR"]))
    return metric("미국 10년 국채금리",rows,"%","미국 재무부 / 일별 CMT",
        "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve",now)

class TableRows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows=[]
        self.row=None
        self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=="tr":
            self.row=[]
        elif tag in ("td","th") and self.row is not None:
            self.cell=[]
    def handle_data(self,data):
        if self.cell is not None:
            self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell=None
        elif tag=="tr" and self.row is not None:
            self.rows.append(self.row)
            self.row=None
            self.cell=None

def eia_oil(name,now,get=download):
    code={"WTI":"rwtcd","브렌트유":"rbrted"}[name]
    url=f"https://www.eia.gov/dnav/pet/hist/{code}.htm"
    parser=TableRows()
    parser.feed(get(url).decode("utf-8",errors="replace"))
    rows=[]
    for row in parser.rows:
        if len(row)!=6:
            continue
        hit=re.fullmatch(r"(\d{4})\s+([A-Za-z]{3})-\s*(\d{1,2})\s+to\s+([A-Za-z]{3})-\s*(\d{1,2})",row[0])
        if not hit:
            continue
        year,month,day,endmonth,endday=hit.groups()
        try:
            start=datetime.strptime(f"{year} {month} {day}","%Y %b %d").date()
            end=start+timedelta(days=4)
            if start.weekday()!=0 or end.strftime("%b")!=endmonth or end.day!=int(endday):
                continue
        except ValueError:
            continue
        for offset,value in enumerate(row[1:]):
            rows.append(((start+timedelta(days=offset)).isoformat(),value))
    m=metric(name,rows,"USD/bbl 현물","미국 에너지정보청 EIA",url,now)
    m["kind"]="일별 현물 가격 (주간 공개 일정)"
    return m

def fallback(primary, secondary, now):
    try:
        a=primary()
        if (now.date()-date.fromisoformat(a["date"])).days<=5:
            return a
    except Exception:
        a=None
    try:
        b=secondary()
        if a is None or b["date"]>a["date"]:
            return b
    except Exception:
        if a is None:
            raise
    return a

def korea(name, now, get=download):
    if os.environ.get("JOAN_KRX_PERMISSION") != "confirmed":
        raise NotConfigured("KRX 원천 데이터 공개 재배포 권리 확인 필요")
    url = "https://aikstockdata.com/data/public/today.json"
    data = json.loads(get(url))
    row = data["market_index"][name]
    d = datetime.strptime(row["as_of"], "%Y%m%d").date().isoformat()
    m = metric(name, [(d,row["close"])], "pt", "한국주식데이터 / 금융위원회 (비영리·출처표시)",url,now)
    m["change"] = f'{number(row["change_pct"]):+.2f}%'
    m["kind"] = "T+1 확정 종가"
    return m

def gold(now, get=download):
    url = "https://xaudaily.com/readings.en.json?src=joan-economy"
    g = json.loads(get(url))["readings"]["gold"]
    if g.get("stale") is not False:
        raise ValueError("upstream stale")
    return metric("금", [(r["d"],r["c"]) for r in g["rows"]], "USD/oz 선물",
                  "Gold Data Reading / xaudaily.com (CC BY 4.0)", "https://xaudaily.com/en/data/", now)

def shanghai(now, get=download):
    # Only an explicitly authorized HTTPS daily CSV, columns date,close.
    url = os.environ.get("JOAN_SHANGHAI_CSV", "")
    if not url:
        raise NotConfigured("재배포 허용 데이터 출처 미설정")
    rows = csv.DictReader(io.StringIO(get(url).decode("utf-8-sig")))
    m = metric("상하이종합", [(r["date"],r["close"]) for r in rows],
               "pt","승인된 상하이종합 CSV",REFERENCE_LINKS["상하이종합"],now)
    return m

def parse_time(raw):
    try:
        d = parsedate_to_datetime(raw)
    except (ValueError, TypeError):
        d = datetime.fromisoformat(raw.replace("Z","+00:00"))
    if d.tzinfo is None:
        raise ValueError("timezone absent")
    return d.astimezone(KST)

def read_feed(source, spec, now, get=download):
    url, owner = spec
    raw = get(url)
    if b"<!DOCTYPE" in raw.replace(b"\x00",b"").upper():
        raise ValueError("DOCTYPE rejected")
    root = ET.fromstring(raw)
    local = lambda t: t.rsplit("}",1)[-1]
    if local(root.tag).lower() not in ("rss","feed","rdf"):
        raise ValueError("invalid feed")
    entries = [x for x in root.iter() if local(x.tag) in ("item","entry")]
    out = []
    parsed = 0
    for item in entries:
        fields = {local(x.tag): x for x in item}
        def val(*keys):
            for k in keys:
                if k in fields and fields[k].text:
                    return fields[k].text.strip()
            return ""
        title = " ".join(val("title").split())
        link = val("link")
        if not link:
            link = next((x.get("href","") for x in item if local(x.tag)=="link" and x.get("rel","alternate")=="alternate"),"")
        try:
            d = parse_time(val("pubDate","published","updated","date"))
            if not title or not canonical(link):
                continue
            parsed += 1
            if not now-timedelta(hours=24) <= d <= now:
                continue
        except (ValueError, TypeError, OverflowError):
            continue
        out.append({"title":title,"description":f"{source} | {d:%m-%d %H:%M} KST | 원문 제목",
                    "url":link,"source":source,"owner":owner,"publishedAt":d.isoformat(),
                    "language":"ko" if re.search(r"[가-힣]",title) else "other"})
    if entries and not parsed:
        raise ValueError("no parseable entries")
    return out

def title_key(title):
    return re.sub(r"[\W_]+","",title.casefold())

def related(a,b):
    # Conservative candidate detection, NOT factual verification or proof of independence.
    if a.get("owner")==b.get("owner") or a.get("language")!=b.get("language"):
        return False
    x,y=a["title"],b["title"]
    if numeric_tokens(x)!=numeric_tokens(y):
        return False
    ax,by=set(re.findall(r"[가-힣]{2,}|[a-zA-Z]{3,}",x.lower())),set(re.findall(r"[가-힣]{2,}|[a-zA-Z]{3,}",y.lower()))
    return (len(title_key(x))>=12 and title_key(x)==title_key(y)) or (len(ax&by)>=4 and len(ax&by)/len(ax|by)>=0.75)

def run_jobs(jobs):
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures={key:pool.submit(fn) for key,fn in jobs.items()}
        result={}
        for key,f in futures.items():
            try:
                result[key]=("ok",f.result())
            except NotConfigured as e:
                result[key]=("unconfigured",str(e))
            except Exception as e:
                # Avoid leaking tokens or remote payloads into the public JSON.
                result[key]=("error",type(e).__name__)
    return result

def combine(previous, market_results, news_results, now):
    out=dict(previous)
    old={m["name"]:m for m in previous.get("markets",[]) if isinstance(m,dict) and "name" in m}
    markets=[]
    for name in NAMES:
        state,value=market_results[name]
        prior=old.get(name)
        if state=="ok" and prior and prior.get("date") and value["date"] < prior["date"]:
            state,value="error","older observation"
        if state=="ok":
            m=dict(value)
        else:
            m=dict(prior or {"name":name,"value":None,"date":None,"change":"미확인"})
            # Do not republish previously collected licensed values once authorization is absent.
            if state=="unconfigured":
                m={"name":name,"value":None,"date":None,"change":"미확인"}
            m["status"]=state
            m["error"]=value
            if not m.get("sourceUrl") and name in REFERENCE_LINKS:
                m["sourceUrl"]=REFERENCE_LINKS[name]
                m["source"]="공식 조회 링크 (자동 수집 미설정)"
        if m.get("date") and (now.date()-date.fromisoformat(m["date"])).days>5:
            if m["status"]=="ok":
                m["status"]="delayed"
        m["history"]=merge_history(m,prior)
        if state=="ok" and prior and prior.get("value") is not None and not same_series(m,prior):
            m["sourceChanged"]=True
        else:
            m.pop("sourceChanged",None)
        m["trends"]={str(days):trend_stats(m["history"],m.get("unit"),days) for days in (7,30,90)}
        markets.append(m)
    cache=dict(previous.get("newsBySource",{}))
    if not cache:
        for n in previous.get("news",[]):
            cache.setdefault(n["source"],[]).append(n)
    health={}
    for source,(state,value) in news_results.items():
        if state=="ok":
            # Preserve recent items when a valid feed temporarily publishes no new items.
            old_items=cache.get(source,[])
            merged={n["url"]:n for n in old_items+value}
            cache[source]=sorted(merged.values(),key=lambda n:parse_time(n["publishedAt"]),reverse=True)[:150]
        health[source]={"status":state,"count":len(value) if state=="ok" else None,
                        "lastSuccess":now.isoformat() if state=="ok" else previous.get("newsHealth",{}).get(source,{}).get("lastSuccess")}
        if state!="ok":
            health[source]["error"]=value
    all_news=[]
    for source,items in cache.items():
        kept=[]
        for n in items:
            try:
                d=parse_time(n["publishedAt"])
            except (ValueError, TypeError):
                continue
            if now-timedelta(days=7)<=d<=now:
                n=dict(n)
                n["owner"]=FEEDS.get(source,("",source))[1]
                n["language"]="ko" if re.search(r"[가-힣]",n["title"]) else "other"
                n["status"]="ok" if health.get(source,{}).get("status")=="ok" and d>=now-timedelta(hours=24) else "previous"
                n["cacheReason"]=None if n["status"]=="ok" else "source_error" if health.get(source,{}).get("status")!="ok" else "older"
                kept.append(n)
                all_news.append(n)
        cache[source]=kept
    all_news.sort(key=lambda n:(n["status"]=="ok",parse_time(n["publishedAt"])),reverse=True)
    unique=[]
    seen=set()
    for n in all_news:
        k=title_key(n["title"])
        if k in seen:
            continue
        seen.add(k)
        n=dict(n)
        n["related"]=[{"title":b["title"],"source":b["source"],"url":b["url"]} for b in all_news
                      if n["status"]==b["status"]=="ok" and related(n,b)][:3]
        n["verification"]="유사 제목 복수 출처 · 동일 통신사 전재 가능 · 사실 검증 전" if n["related"] else "단일 출처 · 사실 검증 전"
        unique.append(n)
    # Fresh news always outranks cached news; Korean is preferred within freshness.
    unique.sort(key=lambda n:(n["status"]=="ok",n["language"]=="ko",parse_time(n["publishedAt"])),reverse=True)
    other=[n for n in unique if n["language"]!="ko"]
    stories=story_engine(all_news,previous.get("stories",[]),now)
    lookup=story_map(stories)
    ranked=select(unique,limit=len(unique))
    top=[]
    seen_stories=set()
    seen_urls=set()
    for n in ranked:
        url=canonical(n["url"])
        if not url or url in seen_urls:
            continue
        sid=lookup.get(url)
        if sid and sid in seen_stories:
            continue
        if sid:
            n["storyId"]=sid
            seen_stories.add(sid)
        seen_urls.add(url)
        top.append(n)
        if len(top)==5:
            break
    out.update({"version":"1.0","attentionCandidates":attention_candidates(all_news,now),"companyCatalog":catalog(),"companyLinks":company_links(top),"stories":stories,"topicWatch":topic_watch(all_news,now),"updatedAt":now.strftime("%Y-%m-%d %H:%M KST"),
        "summary":f"시장지표 정상 {sum(m['status']=='ok' for m in markets)}/12 · 뉴스 출처 정상 {sum(h['status']=='ok' for h in health.values())}/{len(health)}. 실시간 시세 및 사실 검증 완료 뉴스가 아닙니다.",
        "markets":markets,"news":top,"glossary":glossary(),"selectionMethod":"최근 24시간 우선 · 경제 주제와 다양성 기반 자동 선별 · 편집자 검증 없음",
        "internationalNews":other[:10],"newsBySource":cache,"newsHealth":health})
    # Compact day-level records; preserve the existing archive separately.
    day=now.date().isoformat()
    history=[x for x in previous.get("briefingHistory",[]) if x.get("day")!=day]
    if any(n.get("status")=="ok" for n in top):
        history.append({"day":day,"updatedAt":out["updatedAt"],"news":[
            {k:n[k] for k in ("title","url","source","publishedAt","status") if k in n}
            for n in top if n.get("status")=="ok"]})
    else:
        history=[x for x in previous.get("briefingHistory",[])]
    out["briefingHistory"]=sorted(history,key=lambda x:x["day"],reverse=True)[:14]
    for key in ("stocks","events","archive"):
        out.setdefault(key,[])
    return out

def main(path=Path("data/latest.json")):
    now=datetime.now(KST)
    previous=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(previous,dict):
        raise ValueError("invalid previous snapshot")
    jobs={name:(lambda n=name,s=spec:fred(n,s,now)) for name,spec in FRED.items()}
    direct={
        "원/달러":lambda:ecb_fx("원/달러",now),
        "달러/엔":lambda:ecb_fx("달러/엔",now),
        "미국 10년 국채금리":lambda:treasury(now),
        "WTI":lambda:eia_oil("WTI",now),
        "브렌트유":lambda:eia_oil("브렌트유",now),
    }
    for name,primary in direct.items():
        jobs[name]=lambda n=name,fn=primary:fallback(fn,lambda:fred(n,FRED[n],now),now)
    jobs.update({n:(lambda n=n:korea(n,now)) for n in ("코스피","코스닥")})
    jobs.update({"금":lambda:gold(now),"상하이종합":lambda:shanghai(now)})
    markets=run_jobs(jobs)
    news=run_jobs({s:(lambda s=s,v=v:read_feed(s,v,now)) for s,v in FEEDS.items()})
    result=combine(previous,markets,news,now)
    calendar=run_jobs({s:(lambda s=s:fetch_calendar(s,now,download)) for s in CALENDAR_SOURCES})
    result.update(combine_calendars(previous,calendar,now))
    evidence=run_jobs({'FOMC':lambda:fetch_fomc(now,download)})['FOMC']
    result.update(combine_evidence(previous,evidence,now))
    classify(result['news'],result['primaryEvidence'])
    macro=run_jobs({c:(lambda c=c:fetch_macro(c,now,download)) for c in MACRO_SERIES})
    result.update(combine_macro(previous,macro,now))
    korea_results={}
    for code in KOREA_SERIES:
        # Serialize requests to the same public API to reduce contention.
        korea_results.update(run_jobs({code:lambda c=code:fetch_korea(c,now,download)}))
    result.update(combine_korea(previous,korea_results,now))
    analyze_insights(result)
    enrich_learning(result)
    result['searchIndex']=build_search(result['newsBySource'],now)
    result['propertyMarket']=collect_property(previous,now,os.environ.get('JOAN_MOLIT_KEY','').strip(),force_retry=os.environ.get('JOAN_MOLIT_FORCE_RETRY')=='true')
    result['aptHistory']=collect_apt_history(previous,result['propertyMarket'],now,os.environ.get('JOAN_MOLIT_KEY','').strip())
    result['aptPooled']=collect_apt_pooled(previous,now,os.environ.get('JOAN_MOLIT_KEY','').strip())
    result['rone']=collect_rone(previous,now)
    result['dartScreen']=cached_dart(previous,now,os.environ.get('JOAN_DART_ENABLED','').lower()=='true')
    result['dartRisk']=collect_dart_risk(result['dartScreen'],previous.get('dartRisk') or {},now,os.environ.get('JOAN_DART_KEY','').strip(),os.environ.get('JOAN_DART_ENABLED','').lower()=='true')
    validate_dart_risk(result['dartRisk'])
    result['dartCashflow']=cached_cashflow(previous,result['dartScreen'],now,os.environ.get('JOAN_DART_ENABLED','').lower()=='true')
    result['systemHealth']=diagnostics(result,previous,now)
    validate(result,now)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    temp.replace(path)
    print(result["summary"])

if __name__=="__main__":
    main(Path(os.environ.get("JOAN_OUTPUT_PATH","data/latest.json")))
