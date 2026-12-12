"""Bounded index of already collected headlines; no additional retrieval."""
from datetime import datetime,timedelta
from hashlib import sha256
import re
if __package__:
    from .briefing import context
    from .stories import canonical
else:
    from briefing import context
    from stories import canonical

REGIONS=[
 ("한국",r"한국|대한민국|국내|코스피|코스닥|한국은행|(?<![가-힣])한은|South Korea|\bKorea\b"),
 ("미국",r"미국|연준|뉴욕|나스닥|월가|FOMC|\b(?:U\.S\.|USA|United States|Federal Reserve|Wall Street|Nasdaq)\b"),
 ("중국",r"중국|상하이|베이징|홍콩|China|Chinese|Shanghai|Beijing|Hong Kong"),
 ("일본",r"일본|도쿄|닛케이|니케이|Japan|Tokyo|Nikkei"),
 ("유럽",r"유럽|유로존|독일|프랑스|영국|유럽중앙은행|Europe|Eurozone|Germany|France|\bUK\b|Britain|\bECB\b"),
]
def regions(title):
    return [name for name,rule in REGIONS if re.search(rule,title,re.I)] or ["미분류"]
def build(cache,now):
    unique={}
    for source,items in cache.items():
        for n in items:
            try:
                url=canonical(n["url"])
                stamp=datetime.fromisoformat(n["publishedAt"])
                title=n["title"]
                if not url or not isinstance(title,str) or not title or len(title)>1000 or not now-timedelta(days=7)<=stamp<=now:continue
                status=n.get("status")
                if status not in ("ok","previous"):continue
                row={"id":sha256(url.encode()).hexdigest()[:24],"url":url,"title":title,"source":source,
                     "publishedAt":stamp.isoformat(),"status":status,"cacheReason":n.get("cacheReason"),
                     "topic":context(n)["topic"],"regions":regions(title)}
                key=(status=="ok",stamp,source)
                if url not in unique or key>unique[url][0]:unique[url]=(key,row)
            except (TypeError,ValueError,KeyError):continue
    return [v[1] for v in sorted(unique.values(),key=lambda v:v[0],reverse=True)[:1200]]
def validate_index(d,now):
    if "searchIndex" not in d:return
    if d["searchIndex"]!=build(d.get("newsBySource",{}),now):raise ValueError("search index provenance mismatch")
