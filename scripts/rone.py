"""National public headline statistics from Korea Real Estate Board R-ONE.
One public page request per KST day, not an authenticated regional transaction API.
"""
import re,math
from datetime import date,datetime,timedelta
from html.parser import HTMLParser
from urllib.request import Request,build_opener,HTTPRedirectHandler

URL="https://www.reb.or.kr/r-one/portal/main/indexPage.do"
TERMS="https://www.reb.or.kr/r-one/portal/intro/userAgreementPage.do"
SOURCE="한국부동산원 R-ONE"
SPECS={
 "apt_sale_index":("아파트 매매가격지수 변동률","전국주택가격동향조사",r"매매가격\s*지수\s*변동률\s*\(\s*%\s*\)\s*아파트","month","%"),
 "apt_real_index":("아파트 실거래가격지수 변동률","공동주택실거래가격지수",r"매매가격\s*지수\s*변동률\s*\(\s*%\s*\)\s*아파트","month","%"),
 "officetel_index":("오피스텔 매매가격지수 변동률","오피스텔가격동향조사",r"매매가격\s*지수\s*변동률\s*\(\s*%\s*\)\s*오피스텔\s*\(\s*규모\s*:\s*전체\s*\)","month","%"),
 "apt_sales":("아파트 매매거래호수","부동산거래현황",r"아파트\s*매매거래호수\s*\(\s*호수\s*\)","month","호"),
 "apt_jeonse":("아파트 전세가격지수 변동률","전국주택가격동향조사",r"전세가격\s*지수\s*변동률\s*\(\s*%\s*\)\s*아파트","month","%"),
 "land_index":("지가변동률","전국지가변동률조사",r"지가변동률\s*\(\s*%\s*\)","month","%"),
 "shop_rent":("중대형상가 임대가격지수 변동률","상업용부동산 임대동향조사",r"임대가격\s*지수\s*변동률\s*\(\s*%\s*\)\s*중대형상가","quarter","%"),
 "land_sales":("토지 매매거래 필지수","부동산거래현황",r"토지\s*매매거래\s*\(\s*필지수\s*\)","month","필지")
}
class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip=[];self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","template","noscript"):self.skip.append(tag)
    def handle_endtag(self,tag):
        if self.skip and tag==self.skip[-1]:self.skip.pop()
    def handle_data(self,data):
        if not self.skip and data.strip():self.parts.append(data.strip())
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def download():
    req=Request(URL,headers={"User-Agent":"JOAN-Economy/1.8.2.5 (daily public statistics reader)","Accept":"text/html"})
    with build_opener(NoRedirect()).open(req,timeout=15) as r:
        raw=r.read(3_000_001)
    if len(raw)>3_000_000:raise ValueError("oversize")
    return raw
def base(code):
    name,survey,_,freq,unit=SPECS[code]
    return {"id":code,"name":name,"survey":survey,"frequency":freq,"unit":unit,"source":SOURCE,"url":URL,"region":"전국"}
def period_end(period,freq):
    if freq=="month" and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])",period):
        y,m=map(int,period.split("-"))
    elif freq=="quarter" and re.fullmatch(r"\d{4}-Q[1-4]",period):
        y=int(period[:4]);m=int(period[-1])*3
    else:raise ValueError("period")
    return (date(y+1,1,1) if m==12 else date(y,m+1,1))-timedelta(days=1)
def valid(row,now):
    try:
        code=row["id"]
        if any(row[k]!=v for k,v in base(code).items()):return False
        if row["status"]=="error":
            return all(row[k] is None for k in ("value","period","observedAt"))
        if row["status"] not in ("ok","previous"):return False
        v=row["value"];period=row["period"]
        if type(v) not in (int,float) or not math.isfinite(v):return False
        if row["unit"]=="%" and not -100<=v<=100:return False
        if row["unit"]!="%" and (type(v) is not int or not 0<=v<=100_000_000):return False
        end=period_end(period,row["frequency"])
        stamp=datetime.fromisoformat(row["observedAt"])
        return stamp.tzinfo is not None and stamp<=now and end<=stamp.date()<=now.date() and (now.date()-end).days<=730
    except (KeyError,ValueError,TypeError,OverflowError):return False
def parse(raw,now):
    parser=Text();parser.feed(raw.decode("utf-8-sig"));text=" ".join(parser.parts)
    # Restrict each observation to an exact survey/period/metric/value sequence.
    text=text.replace("−","-")
    out={}
    for code,(_,survey,measure,freq,unit) in SPECS.items():
        if freq=="month":
            period=r"(\d{4})\s*년\s*(\d{1,2})\s*월"
        else:
            period=r"(\d{4})\s*년\s*([1-4])\s*분기"
        pattern=re.escape(survey)+r"\s*"+period+r"\s*"+measure+r"\s*([+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)(?![\d.,])"
        matches=set(re.findall(pattern,text))
        if len(matches)!=1:continue
        y,m,v=next(iter(matches))
        try:
            period=y+"-"+(f"{int(m):02d}" if freq=="month" else "Q"+m)
            number=float(v.replace(",","")) if unit=="%" else int(v.replace(",",""))
            row=dict(base(code),period=period,value=number,status="ok",observedAt=now.isoformat())
            if valid(row,now):out[code]=row
        except (ValueError,OverflowError):pass
    return out
def validate(snapshot,now):
    if not isinstance(snapshot,dict) or snapshot.get("version")!=1 or snapshot.get("scope")!="전국" or snapshot.get("url")!=URL or snapshot.get("terms")!=TERMS:raise ValueError("RONE metadata")
    rows=snapshot.get("rows")
    if not isinstance(rows,list) or [r.get("id") for r in rows]!=list(SPECS) or not all(valid(r,now) for r in rows):raise ValueError("RONE rows")
    attempt=date.fromisoformat(snapshot["attemptDay"])
    if attempt>now.date():raise ValueError("RONE attempt")
    if any(r["status"]=="ok" and datetime.fromisoformat(r["observedAt"]).date()!=attempt for r in rows):raise ValueError("RONE day")
def collect(previous,now,fetch=download):
    prior=previous.get("rone",{})
    try:validate(prior,now)
    except (ValueError,TypeError,KeyError,AttributeError):prior={}
    day=now.date().isoformat()
    if prior.get("attemptDay")==day:return prior
    old={r["id"]:r for r in prior.get("rows",[]) if valid(r,now)}
    try:new=parse(fetch(),now)
    except Exception:new={}
    rows=[]
    for code in SPECS:
        prev=old.get(code);row=new.get(code)
        if row and (not prev or prev["period"] is None or period_end(row["period"],row["frequency"])>=period_end(prev["period"],prev["frequency"])):rows.append(row)
        elif prev and prev["status"] in ("ok","previous"):rows.append(dict(prev,status="previous"))
        else:rows.append(dict(base(code),period=None,value=None,status="error",observedAt=None))
    result={"version":1,"scope":"전국","url":URL,"terms":TERMS,"attemptDay":day,"rows":rows}
    validate(result,now)
    return result
