"""Independent headline watch; never assert a news claim has been fact checked."""
import json, re, os
from pathlib import Path
from datetime import datetime,timedelta
from hashlib import sha256
if __package__:
    from .update import FEEDS, KST, read_feed, run_jobs
    from .stories import canonical
    from .ops_monitor import record as record_collection
else:
    from update import FEEDS, KST, read_feed, run_jobs
    from stories import canonical
    from ops_monitor import record as record_collection

RULES=[
 ("금리",r"기준금리|정책금리|FOMC statement|federal funds rate",r"인상|인하|동결|결정|statement|raises?|lowers?|maintains?|cuts?"),
 ("금융위기",r"은행|금융기관|bank|financial institution|증시|거래소|trading",r"파산|지급불능|거래\s*(?:중단|정지)|긴급\s*구제|insolvency|bankruptcy|trading halt"),
 ("통상",r"관세|수출규제|tariff|export control",r"발효|부과|철회|폐지|시행|imposes?|takes effect|revokes?"),
 ("시장",r"환율|유가|원유|증시|코스피|나스닥|oil|stocks|currency",r"급락|폭락|급등|폭등|서킷브레이커|plunges?|surges?|circuit breaker"),
 ("물가·고용",r"소비자물가|실업률|비농업|고용보고서|consumer price index|employment situation",r"발표|급등|급락|기록|released|rises?|falls?"),
]
SPECULATION=re.compile(r"전망|예상|가능성|검토|촉구|요구|우려|관측|기대|예측|forecast|outlook|could|may|might|expects?|calls for|urges?",re.I)
URGENT=re.compile(r"긴급|속보|비상|emergency|breaking",re.I)
OFFICIAL={"Fed","ECB","BOK"}
def dt(x):return datetime.fromisoformat(x)
def identify(row):
    title=row["title"]
    if SPECULATION.search(title):return None
    for category,subject,event in RULES:
        if re.search(subject,title,re.I) and re.search(event,title,re.I):
            return category
    if URGENT.search(title) and any(re.search(subject,title,re.I) for _,subject,_ in RULES):
        return "기타 경제"
    return None

def collect(previous,results,now):
    cutoff=now-timedelta(hours=24)
    health={}; old={}
    for x in previous.get("items",[]):
        try:
            if cutoff<=dt(x["publishedAt"])<=now:
                old[x["id"]]=dict(x,status="previous")
        except (ValueError,KeyError,TypeError):continue
    byurl={x["url"]:x["id"] for x in old.values()}
    bytitle={(re.sub(r"\s+"," ",x["title"]).casefold(),x["category"]):x["id"] for x in old.values()}
    for source,(state,rows) in results.items():
        health[source]={"status":state,"count":len(rows) if state=="ok" else None,
                        "lastSuccess":now.isoformat() if state=="ok" else previous.get("health",{}).get(source,{}).get("lastSuccess")}
        if state!="ok":continue
        for row in rows:
            try:
                url=canonical(row["url"])
                published=dt(row["publishedAt"])
                category=identify(row)
                if not url or not category or not cutoff<=published<=now:continue
                key=(re.sub(r"\s+"," ",row["title"]).casefold(),category)
                id=byurl.get(url) or bytitle.get(key) or sha256(url.encode()).hexdigest()[:24]
                prior=old.get(id)
                official=row.get("owner") in OFFICIAL
                item={"id":id,"title":row["title"],"url":url,"source":source,"category":category,
                      "publishedAt":row["publishedAt"],"firstSeen":prior["firstSeen"] if prior else now.isoformat(),
                      "status":"ok","level":"공식기관 제목" if official else "언론 보도 후보",
                      "method":"경제 사건 제목 규칙 · 실제 사실 및 시장 영향 미검증"}
                if prior and prior.get("status")=="ok" and prior.get("level")=="공식기관 제목" and not official:continue
                old[id]=item;byurl[url]=id;bytitle[key]=id
            except (KeyError,TypeError,ValueError):continue
    items=sorted(old.values(),key=lambda x:(dt(x["publishedAt"]),x["level"]=="공식기관 제목"),reverse=True)[:40]
    return {"version":1,"checkedAt":now.isoformat(),"health":health,"items":items,
            "healthy":sum(v["status"]=="ok" for v in health.values()),
            "total":len(health),"method":"제목 기반 후보 · 독립적 사실확인 아님"}
def main(path):
    now=datetime.now(KST)
    previous=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    # Fixed, existing feed URLs only; no new scraping or paid service.
    jobs={s:(lambda s=s,v=v:read_feed(s,v,now)) for s,v in FEEDS.items()}
    result=collect(previous,run_jobs(jobs),now)
    monitor=record_collection(previous,result,now,datetime.now(KST),os.environ)
    if monitor is not None:result['monitor']=monitor
    elif 'monitor' in previous:result['monitor']=previous['monitor']
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    tmp.replace(path)
    print("BREAKING",result["healthy"],"/",result["total"],"candidates",len(result["items"]))
if __name__=="__main__":
    main(Path(os.environ.get("JOAN_BREAKING_PATH","data/breaking.json")))
