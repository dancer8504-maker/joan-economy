"""Conservative headline clusters. They are not confirmed events or fact checks."""
from datetime import datetime,timedelta
from hashlib import sha256
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
import re
import unicodedata
if __package__:
    from .briefing import context
else:
    from briefing import context

STOP=set("관련 전망 분석 속보 단독 종합 오늘 어제 내일 이후 이번 지난 대해 대한 발표 기자 news update latest says said report reports the and for with from that this after".split())
NUM=re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*(?:\s*(?:%p|%|bp|원|달러|명|건|억|조))?",re.I)
UP=re.compile(r"상승|인상|증가|반등|\b(?:rise[sn]?|rose|hike[sd]?|increase[sd]?|surge[sd]?)\b",re.I)
DOWN=re.compile(r"하락|인하|감소|급락|\b(?:fall[sn]?|fell|cut[ s]?|decrease[sd]?|drop(?:s|ped)?)\b",re.I)
RISK=re.compile(r"긴급|비상|거래\s*중단|거래\s*정지|긴급\s*금리|emergency|trading halt",re.I)
TRACK={"utm_source","utm_medium","utm_campaign","utm_content","utm_term","fbclid","gclid"}

def canonical(url):
    try:
        u=urlsplit(url)
        if u.scheme!="https" or not u.hostname or u.username is not None or u.password is not None:
            return ""
        return urlunsplit(("https",u.netloc.lower(),u.path or "/",urlencode(sorted((k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if k.lower() not in TRACK)), ""))
    except (ValueError,TypeError):
        return ""

def numeric_tokens(title):
    # Only remove conventional thousands separators, never decimal punctuation.
    return [re.sub(r"(?<=\d),(?=\d{3}(?:,|\.|$))","",x) for x in re.findall(r"\d+(?:[.,]\d+)*",unicodedata.normalize("NFKC",title))]

def norm(title):
    return re.sub(r"[\W_]+","",unicodedata.normalize("NFKC",title).casefold())

def tokens(title):
    return {x for x in re.findall(r"[가-힣]{2,}|[a-zA-Z]{3,}",title.casefold()) if x not in STOP}

def stamp(item):
    return datetime.fromisoformat(item["publishedAt"])

def numbers(title):
    return {re.sub(r"[\s,]","",n.lower()) for n in NUM.findall(title)}

def similar(a,b):
    if a.get("language")!=b.get("language"):
        return False
    if abs(stamp(a)-stamp(b))>timedelta(hours=48):
        return False
    x,y=a["title"],b["title"]
    if len(norm(x))>=12 and norm(x)==norm(y) and numeric_tokens(x)==numeric_tokens(y):
        return True
    if a["topic"]=="기타 경제" or a["topic"]!=b["topic"]:
        return False
    at,bt=tokens(x),tokens(y)
    return len(at&bt)>=4 and len(at&bt)/max(len(at|bt),1)>=.72

def disagreement(a,b):
    x,y=a["title"],b["title"]
    flags=[]
    nx,ny=numbers(x),numbers(y)
    if nx and ny and nx!=ny:
        flags.append("제목 수치 차이 · 단위와 대상 확인 필요")
    if (UP.search(x) and not DOWN.search(x) and DOWN.search(y) and not UP.search(y)) or (DOWN.search(x) and not UP.search(x) and UP.search(y) and not DOWN.search(y)):
        flags.append("상승·하락 표현 차이 · 동일 대상인지 확인 필요")
    return flags

def story_engine(items,previous,now):
    cutoff=now-timedelta(days=7)
    old_urls=set()
    for group in previous:
        for row in group.get("articles",[]):
            url=canonical(row.get("url",""))
            if url:
                old_urls.add(url)
    valid={}
    for row in items:
        try:
            url=canonical(row["url"])
            dt=stamp(row)
            if not url or not row["title"] or not cutoff<=dt<=now:
                continue
            item={k:row[k] for k in ("title","url","source","owner","language","publishedAt","status","cacheReason") if k in row}
            item.update({"url":url,"topic":context(row)["topic"]})
            prior=valid.get(url)
            if prior is None or (item.get("status")=="ok",dt)>(prior.get("status")=="ok",stamp(prior)):
                valid[url]=item
        except (ValueError,TypeError,KeyError):
            continue
    ordered=sorted(valid.values(),key=lambda x:(stamp(x),x["url"]))
    groups=[]
    for row in ordered:
        # Require a match with the fixed earliest anchor, not a chain of weak matches.
        group=next((g for g in groups if similar(g[0],row)),None)
        if group is None:
            groups.append([row])
        else:
            group.append(row)
    result=[]
    claimed=set()
    for group in groups:
        urls={a["url"] for a in group}
        matches=[(len(urls & {canonical(x.get("url","")) for x in g.get("articles",[])}),g.get("id","")) for g in previous if g.get("id") and g.get("id") not in claimed]
        overlap,old_id=max(matches,default=(0,""))
        id=old_id if overlap else sha256(group[0]["url"].encode()).hexdigest()[:20]
        claimed.add(id)
        articles=sorted(group,key=lambda x:(stamp(x),x["url"]),reverse=True)[:12]
        for row in articles:
            row["newlyObserved"]=row["url"] not in old_urls
        fresh=[a for a in articles if a.get("status")=="ok"]
        owners={a.get("owner") or a.get("source") for a in fresh}
        flags=sorted({flag for i,a in enumerate(articles) for b in articles[i+1:] if similar(a,b) for flag in disagreement(a,b)})
        representative=next((a for a in fresh if a.get("language")=="ko"),None) or (fresh or articles)[0]
        result.append({"id":id,"title":representative["title"],"topic":representative["topic"],
            "firstAt":group[0]["publishedAt"],"lastAt":group[-1]["publishedAt"],
            "articleCount":len(group),"freshCount":len(fresh),"sourceCount":len(owners),
            "newCount":sum(a["newlyObserved"] for a in articles),"flags":flags,"articles":articles,
            "attention":bool(fresh and any(RISK.search(a["title"]) for a in fresh)),
            "method":"제목 유사성 기반 사건 후보 · 사실관계 및 독립취재 미확인"})
    result.sort(key=lambda g:(g["attention"] or g["articleCount"]>1,g["freshCount"]>0,g["attention"],g["articleCount"]>1,g["lastAt"]),reverse=True)
    return result[:60]

def story_map(stories):
    return {a["url"]:g["id"] for g in stories for a in g["articles"]}

def topic_watch(items,now):
    """Topic-level browsing, explicitly distinct from same-event clustering."""
    topics={}
    for row in items:
        try:
            url=canonical(row["url"])
            if not url or not now-timedelta(hours=24)<=stamp(row)<=now or row.get("status")!="ok":
                continue
            c=context(row)
            if c["topic"]=="기타 경제":
                continue
            group=topics.setdefault(c["topic"],{"topic":c["topic"],"score":c["score"],"items":{}})
            group["items"][url]={k:row[k] for k in ("title","source","publishedAt")}|{"url":url}
        except (TypeError,KeyError,ValueError):
            continue
    out=[]
    for g in topics.values():
        rows=sorted(g["items"].values(),key=lambda a:(stamp(a),a["url"]),reverse=True)
        out.append({"topic":g["topic"],"articleCount":len(rows),"articles":rows[:5],"score":g["score"],
                    "method":"동일 경제 주제의 최근 보도 · 서로 다른 사건일 수 있음"})
    return sorted(out,key=lambda g:(g["score"],g["articleCount"]),reverse=True)
