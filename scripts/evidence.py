"""Restricted primary-source extraction. No third-party article scraping or invented summaries."""
from datetime import date,timedelta
from html.parser import HTMLParser
from urllib.parse import urlsplit
from fractions import Fraction
import re

FED="https://www.federalreserve.gov"
PATH=re.compile(r"^/newsevents/pressreleases/monetary(\d{8})a\.htm$")
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links=[];self.text=[];self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"): self.skip+=1
        if tag=="a":
            href=dict(attrs).get("href","")
            u=urlsplit(href)
            if (not u.netloc or u.netloc=="www.federalreserve.gov") and PATH.fullmatch(u.path):
                self.links.append(u.path)
    def handle_endtag(self,tag):
        if tag in ("script","style") and self.skip: self.skip-=1
    def handle_data(self,data):
        if not self.skip: self.text.append(data)
def page(raw):
    p=Page();p.feed(raw.decode("utf-8",errors="strict"));return p
def rate(s):
    s=s.strip().replace("¼","-1/4").replace("½","-1/2").replace("¾","-3/4")
    if "-" in s:
        a,b=s.split("-",1);return float(Fraction(a)+Fraction(b))
    return float(Fraction(s))
RATE=r"\d+(?:\.\d+|-\d+/\d+|[¼½¾])?"
def parse_fomc(raw,path):
    match=PATH.fullmatch(path)
    if not match: raise ValueError("not FOMC statement path")
    text=" ".join(" ".join(page(raw).text).split())
    if "Federal Reserve issues FOMC statement" not in text:
        raise ValueError("not FOMC statement")
    hits=re.findall(r"Committee decided to (raise|lower|maintain) the target range for the federal funds rate[^.!?]{0,180}?\b(?:to|at)\s+("+RATE+r")\s+to\s+("+RATE+r")\s+percent\b",text,re.I)
    if len(hits)!=1: raise ValueError("no unique policy decision")
    action,a,b=hits[0];lo,hi=rate(a),rate(b)
    if not 0<=lo<=hi<=25 or hi-lo>2: raise ValueError("invalid rate range")
    rawdate=match.group(1);day=date.fromisoformat(rawdate[:4]+"-"+rawdate[4:6]+"-"+rawdate[6:])
    return {"id":"fed-fomc-"+day.isoformat(),"topic":"금리·통화정책","source":"미국 연방준비제도",
            "date":day.isoformat(),"title":"미국 연준 FOMC 기준금리 결정","lower":lo,"upper":hi,
            "unit":"%","action":{"raise":"인상","lower":"인하","maintain":"동결"}[action.lower()],
            "url":FED+path,"method":"연준 공식 성명 중 정책금리 목표 범위 직접 추출 · 기사 검증과 별개"}
def fetch_fomc(now,get):
    # A previous year may be the latest release in January. Never guess a release date.
    paths=set()
    for y in (now.year,now.year-1) if now.month==1 else (now.year,):
        raw=get(FED+f"/newsevents/pressreleases/{y}-press-fomc.htm")
        paths.update(page(raw).links)
    candidates=[]
    for path in paths:
        s=PATH.fullmatch(path).group(1)
        try: d=date.fromisoformat(s[:4]+"-"+s[4:6]+"-"+s[6:])
        except ValueError: continue
        if d<=now.date(): candidates.append((d,path))
    candidates.sort(reverse=True)
    if not candidates: raise ValueError("no statement links")
    out=[]
    # Latest matching statement must parse, otherwise fail closed.
    for _,path in candidates[:2]:
        out.append(parse_fomc(get(FED+path),path))
    return out
def combine_evidence(previous,result,now):
    state,value=result
    old=previous.get("primaryEvidence",[])
    if state=="ok" and old and value and value[0]["date"]<old[0]["date"]:
        state,value="error","older statement"
    rows=value if state=="ok" else old
    rows=[dict(x,status="ok" if state=="ok" else "previous") for x in rows]
    return {"primaryEvidence":rows,"evidenceHealth":{"status":state,
            "lastSuccess":now.isoformat() if state=="ok" else previous.get("evidenceHealth",{}).get("lastSuccess"),
            "error":None if state=="ok" else str(value)}}
def classify(news,evidence):
    # Topic reference is not confirmation of any particular statement in a headline.
    for n in news:
        title=n["title"]
        n["headlineType"]="전망·가능성 표현 포함" if re.search(r"전망|예상|가능성|우려|관측|forecast|outlook|expect",title,re.I) else "의견·발언 표현 포함" if re.search(r"주장|촉구|발언|인터뷰|말했다|says|said|urges",title,re.I) else "보도 제목 · 사실 여부 미검증"
        n["primaryReferences"]=[{"title":x["title"],"date":x["date"],"url":x["url"],"status":x["status"]} for x in evidence if x["topic"]==n.get("context",{}).get("topic")][:2]
        n["evidenceNotice"]="주제 관련 공식 자료이며 기사 내용·발언을 검증한 것은 아님"
