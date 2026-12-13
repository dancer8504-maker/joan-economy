"""Optional MOLIT reported-sale aggregates. No individual property records or credentials published."""
from datetime import date,datetime,timedelta
from decimal import Decimal,InvalidOperation
from statistics import median
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode,unquote
from urllib.error import HTTPError,URLError
from urllib.request import Request,build_opener,HTTPRedirectHandler
import xml.etree.ElementTree as ET
import re

REGIONS={"31110":"울산 중구","31140":"울산 남구","31170":"울산 동구","31200":"울산 북구","31710":"울산 울주군"}
TYPES={"apt":("아파트","RTMSDataSvcAptTrade","15126469"),"land":("토지","RTMSDataSvcLandTrade","15126466"),"industrial":("공장·창고 등","RTMSDataSvcInduTrade","15126470")}
BASE="https://apis.data.go.kr/1613000/"
PAGE_SIZE=1000
MAX_PAGES=5
MIN_SAMPLE=5
COLLECTION_REVISION=3
APT_MIN_SAMPLE=3
DETAILS={'key_format','http_401','http_403','http_429','api_20','api_21','api_22','api_30','api_31','api_32'}
ERRORS={'authorization','quota','upstream','network','response','validation'}
class APIError(ValueError):
    def __init__(self,category,detail=None):
        self.category=category
        self.detail=detail if detail in DETAILS else None
        super().__init__(category)
def error_category(exc):
    if isinstance(exc,APIError):return exc.category
    if isinstance(exc,HTTPError):
        if exc.code in (401,403):return 'authorization'
        if exc.code==429:return 'quota'
        return 'upstream'
    if isinstance(exc,(URLError,TimeoutError,OSError)):return 'network'
    if isinstance(exc,ET.ParseError):return 'response'
    return 'validation'
def error_detail(exc):
    if isinstance(exc,APIError):return exc.detail
    if isinstance(exc,HTTPError):
        detail="http_"+str(exc.code)
        return detail if detail in DETAILS else None
    return None
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None
def months(today):
    # At least 30 days after the end of each comparison month; not a final count.
    end=today.replace(day=1)-timedelta(days=1)
    while (today-end).days<30:
        end=end.replace(day=1)-timedelta(days=1)
    prev=end.replace(day=1)-timedelta(days=1)
    return [prev.strftime("%Y%m"),end.strftime("%Y%m")]
def meta(code,kind,month):
    label,_,ident=TYPES[kind]
    return {"regionCode":code,"region":REGIONS[code],"kind":kind,"label":label,"month":month,
            "source":"국토교통부 실거래 신고자료","url":"https://www.data.go.kr/data/"+ident+"/openapi.do"}
def keys(today):
    return [(code,kind,month) for code in REGIONS for kind in TYPES for month in months(today)]
def normalized_key(key):
    # Portal provides raw and percent-encoded variants. Decode exactly once;
    # urlencode then encodes the parameter exactly once. Never log either form.
    key=key.strip()
    if "%" in key:
        if re.search(r"%(?![0-9a-fA-F]{2})",key):raise APIError("authorization","key_format")
        try:key=unquote(key,errors="strict")
        except UnicodeError:raise APIError("authorization","key_format") from None
    if not re.fullmatch(r"[A-Za-z0-9+/=_-]+",key):raise APIError("authorization","key_format")
    return key
def fetch_page(key,code,kind,month,page):
    svc=TYPES[kind][1]
    url=BASE+svc+"/get"+svc+"?"+urlencode({"serviceKey":normalized_key(key),"LAWD_CD":code,"DEAL_YMD":month,"pageNo":page,"numOfRows":PAGE_SIZE})
    # Never follow a redirect carrying credentials; do not emit the request URL or response.
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"JOAN-Economy/1.8.2.4","Accept":"application/xml"}),timeout=8) as r:
        raw=r.read(4_000_001)
    if len(raw)>4_000_000:raise ValueError("oversize")
    return raw
def parse_page(raw,page):
    upper=raw.upper().replace(b"\x00",b"")
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:raise ValueError("unsafe XML")
    root=ET.fromstring(raw)
    result=root.findtext("./header/resultCode","").strip() or root.findtext(".//returnReasonCode","").strip()
    if root.tag!="response" or result not in ("00","000"):
        code=result.lstrip("0")
        # Publish an allowlisted category only, never response body or URL.
        raise APIError("authorization" if code in ("20","21","30","31","32") else "quota" if code=="22" else "upstream" if code in ("1","2","3","4","5","12","99") else "response","api_"+code)
    body=root.find("body")
    if body is None:raise ValueError("missing body")
    total=int(body.findtext("totalCount","-1"))
    actual=int(body.findtext("pageNo","-1"))
    size=int(body.findtext("numOfRows","-1"))
    items=body.findall("./items/item")
    if not 0<=total<=PAGE_SIZE*MAX_PAGES or actual!=page or size!=PAGE_SIZE or len(items)!=min(PAGE_SIZE,max(0,total-(page-1)*PAGE_SIZE)):
        raise ValueError("pagination mismatch")
    return total,items
def value(item,tag):
    return item.findtext(tag,"").strip()
def positive(text):
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?",text):return None
    try:
        v=Decimal(text.replace(",",""))
        return v if 0<v<=Decimal("1e12") else None
    except InvalidOperation:return None
def apt_identity(item):
    # Basic API has no guaranteed stable complex ID. Use all available location
    # identity fields, and exact declared area (never rounded to 84 m²).
    fields=tuple(value(item,k) for k in ("umdNm","jibun","aptNm","buildYear"))
    if any(not x or len(x)>120 or any(ord(c)<32 for c in x) for x in fields):return None
    if not re.fullmatch(r"\d{4}",fields[3]) or not 1800<=int(fields[3])<=2100:return None
    ar=positive(value(item,"excluUseAr"))
    if ar is None or ar>10000:return None
    return (*fields,format(ar.normalize(),"f"))

def apt_groups(items):
    groups={};unassigned=0
    for item in items:
        if value(item,"cdealType") or value(item,"cdealDay"):continue
        ident=apt_identity(item)
        if ident is None:
            unassigned+=1
            continue
        groups.setdefault(ident,[]).append(positive(value(item,"dealAmount")))
    out=[]
    for (dong,lot,name,year,area),prices in sorted(groups.items()):
        valid=[x for x in prices if x is not None]
        out.append({"dong":dong,"lot":lot,"name":name,"buildYear":int(year),"area":area,
                    "count":len(prices),"validCount":len(valid),
                    "medianManwon":round(float(median(valid)),2) if len(valid)>=APT_MIN_SAMPLE and len(valid)==len(prices) else None})
    return {"groups":out,"unassignedCount":unassigned}

def valid_apt_groups(d,count):
    try:
        if not isinstance(d,dict) or not isinstance(d["groups"],list) or len(d["groups"])>count:return False
        missing=d["unassignedCount"]
        if type(missing) is not int or not 0<=missing<=count:return False
        seen=set();total=missing
        for r in d["groups"]:
            if set(r)!={"dong","lot","name","buildYear","area","count","validCount","medianManwon"}:return False
            if any(not isinstance(r[k],str) or not 0<len(r[k])<=120 or any(ord(c)<32 for c in r[k]) for k in ("dong","lot","name","area")):return False
            ar=positive(r["area"])
            if ar is None or ar>10000 or format(ar.normalize(),"f")!=r["area"] or type(r["buildYear"]) is not int or not 1800<=r["buildYear"]<=2100:return False
            ident=tuple(r[k] for k in ("dong","lot","name","buildYear","area"))
            if ident in seen:return False
            seen.add(ident)
            n,v,m=r["count"],r["validCount"],r["medianManwon"]
            if type(n) is not int or type(v) is not int or not 0<=v<=n<=count or n==0:return False
            if v>=APT_MIN_SAMPLE and v==n:
                if type(m) not in (float,int) or not 0<m<=1e12:return False
            elif m is not None:return False
            total+=n
        return total==count
    except (KeyError,TypeError,ValueError,OverflowError,InvalidOperation):return False

def aggregate(items,code,kind,month):
    count=cancelled=invalid_price=0
    prices=[]
    amounts=[]
    invalid_amount=0
    for item in items:
        y,m,d=(int(value(item,k)) for k in ("dealYear","dealMonth","dealDay"))
        day=date(y,m,d)
        if day.strftime("%Y%m")!=month or value(item,"sggCd")!=code:raise ValueError("wrong region/month")
        if value(item,"cdealType") or value(item,"cdealDay"):
            cancelled+=1
            continue
        count+=1
        amount=positive(value(item,"dealAmount"))
        if amount is None:invalid_amount+=1
        else:amounts.append(amount)
        if kind=="apt":
            area=positive(value(item,"excluUseAr"))
            if amount is None or area is None:
                invalid_price+=1
            else:prices.append(amount/area)
    return {"reportedCount":count,"cancelledCount":cancelled,"sampleCount":len(prices),"invalidPriceCount":invalid_price,
            "amountSampleCount":len(amounts),"invalidAmountCount":invalid_amount,
            "medianDealManwon":round(float(median(amounts)),2) if len(amounts)>=MIN_SAMPLE and invalid_amount==0 else None,
            "medianManwonM2":round(float(median(prices)),2) if kind=="apt" and len(prices)>=MIN_SAMPLE and invalid_price==0 else None,**({"aptGroups":apt_groups(items)} if kind=="apt" else {})}
def query_items(key,code,kind,month,fetch=fetch_page):
    total,items=parse_page(fetch(key,code,kind,month,1),1)
    # Repeated whole pages indicate an unstable or ignored pagination parameter.
    signatures={tuple(ET.tostring(x) for x in items)}
    for page in range(2,(total+PAGE_SIZE-1)//PAGE_SIZE+1):
        n,part=parse_page(fetch(key,code,kind,month,page),page)
        sig=tuple(ET.tostring(x) for x in part)
        if n!=total or sig in signatures:raise ValueError("unstable pagination")
        signatures.add(sig);items+=part
    if len(items)!=total:raise ValueError("incomplete response")
    return items

def query(key,code,kind,month,fetch=fetch_page):
    return aggregate(query_items(key,code,kind,month,fetch),code,kind,month)
def valid_row(row,now,allowed=None):
    try:
        code,kind,month=(row[k] for k in ("regionCode","kind","month"))
        if any(row[k]!=v for k,v in meta(code,kind,month).items()):return False
        if (code,kind,month) not in (keys(now.date()) if allowed is None else allowed):return False
        status=row["status"]
        if row.get("errorCategory") is not None and (status not in ("error","previous") or row["errorCategory"] not in ERRORS):return False
        if row.get("errorDetail") is not None and (row.get("errorCategory") not in ERRORS or row["errorDetail"] not in DETAILS):return False
        cols=("reportedCount","cancelledCount","sampleCount","invalidPriceCount","amountSampleCount","invalidAmountCount")
        v=row["medianManwonM2"]
        amount=row["medianDealManwon"]
        if status in ("unconfigured","error"):
            if row.get("aptGroups") is not None:return False
            return all(row[k] is None for k in cols) and v is None and amount is None and row["observedAt"] is None
        if status not in ("ok","previous"):return False
        stamp=datetime.fromisoformat(row["observedAt"])
        if stamp.tzinfo is None or stamp>now:return False
        if not all(type(row[k]) is int and 0<=row[k]<=PAGE_SIZE*MAX_PAGES for k in cols):return False
        count,cancel,sample,invalid,amount_n,amount_invalid=(row[k] for k in cols)
        if amount_n+amount_invalid!=count:return False
        if amount_n>=MIN_SAMPLE and amount_invalid==0:
            if not (type(amount) in (float,int) and 0<amount<=1e12):return False
        elif amount is not None:return False
        if count+cancel>PAGE_SIZE*MAX_PAGES:return False
        if kind=="apt":
            if "aptGroups" in row and not valid_apt_groups(row["aptGroups"],count):return False
            if sample+invalid!=count:return False
            if sample>=MIN_SAMPLE and invalid==0:
                return type(v) in (float,int) and 0<v<=1e12
            return v is None
        return sample==invalid==0 and v is None and row.get("aptGroups") is None
    except (KeyError,TypeError,ValueError,OverflowError):return False
def validate(snapshot,now):
    rows=snapshot["rows"]
    if snapshot.get("version")!=1 or snapshot.get("scope")!="울산 5개 구·군 시범" or not isinstance(rows,list):
        raise ValueError("property schema")
    if [(r.get("regionCode"),r.get("kind"),r.get("month")) for r in rows]!=keys(now.date()) or not all(valid_row(r,now) for r in rows):
        raise ValueError("property rows")
    if snapshot.get("attemptAt") is not None:
        stamp=datetime.fromisoformat(snapshot["attemptAt"])
        if stamp.tzinfo is None or stamp>now or stamp.date().isoformat()!=snapshot.get("attemptDay"):raise ValueError("property attempt timestamp")
    if snapshot.get("attemptDay")!=now.date().isoformat() and snapshot.get("attemptDay") is not None:
        raise ValueError("property attempt day")
def collect(previous,now,key,fetch=fetch_page,force_retry=False):
    wanted=keys(now.date())
    prior=previous.get("propertyMarket",{})
    if not isinstance(prior,dict):prior={}
    old={(r.get("regionCode"),r.get("kind"),r.get("month")):r for r in prior.get("rows",[]) if isinstance(r,dict) and valid_row(r,now)}
    def blank(k,status):
        return dict(meta(*k),status=status,observedAt=None,reportedCount=None,cancelledCount=None,sampleCount=None,invalidPriceCount=None,amountSampleCount=None,invalidAmountCount=None,medianDealManwon=None,medianManwonM2=None)
    day=now.date().isoformat()
    def complete(r):return r["status"]=="ok" and (r["kind"]!="apt" or "aptGroups" in r)
    stamp=None
    if not key:
        rows=[blank(k,"unconfigured") for k in wanted];attempt=None
    elif prior.get("attemptDay")==day and set(old)==set(wanted) and all(complete(r) for r in old.values()):
        rows=[old[k] for k in wanted];attempt=day
        stamp=prior.get("attemptAt")
    else:
        # Keep successful same-day observations; retry failed slots only.
        # Bound repeated unsuccessful requests to one batch per three hours,
        # unless migrating from the old snapshot without a receipt.
        try:
            last=datetime.fromisoformat(prior.get("attemptAt",""))
            recent=not force_retry and prior.get("collectionRevision")==COLLECTION_REVISION and last.tzinfo is not None and timedelta(0)<=now-last<timedelta(hours=3)
        except (ValueError,TypeError):recent=False
        def one(k):
            prev=old.get(k)
            if prior.get("attemptDay")==day and prev and (complete(prev) or (recent and prev["status"] in ("error","previous"))):
                return prev
            try:
                return dict(meta(*k),status="ok",observedAt=now.isoformat(),**query(key,*k,fetch=fetch))
            except Exception as exc:
                prev=old.get(k)
                err=error_category(exc)
                detail=error_detail(exc)
                return dict(prev,status="previous",errorCategory=err,errorDetail=detail) if prev and prev["status"] in ("ok","previous") else dict(blank(k,"error"),errorCategory=err,errorDetail=detail)
        with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(one,wanted))
        attempt=day
        stamp=prior.get("attemptAt") if recent and prior.get("attemptDay")==day and set(old)==set(wanted) else now.isoformat()
    out={"version":1,"collectionRevision":COLLECTION_REVISION,"scope":"울산 5개 구·군 시범","attemptDay":attempt,"attemptAt":stamp,"rows":rows}
    validate(out,now)
    # Safe operational receipt: counts and category only.
    for kind in TYPES:
        subset=[r for r in rows if r["kind"]==kind]
        print("MOLIT",kind,"status", {v:sum(r["status"]==v for r in subset) for v in ("ok","previous","error","unconfigured")}, "errors", {v:sum(r.get("errorCategory")==v for r in subset) for v in sorted(ERRORS) if any(r.get("errorCategory")==v for r in subset)})
    return out

def history_keys(today):
    end=datetime.strptime(months(today)[-1],"%Y%m").date()
    out=[]
    for i in range(12):
        out.append(end.strftime("%Y%m"))
        end=(end-timedelta(days=1)).replace(day=1)
    return [(c,"apt",m) for c in REGIONS for m in sorted(out)]

def history_blank(k,status):
    return dict(meta(*k),status=status,observedAt=None,reportedCount=None,cancelledCount=None,
                sampleCount=None,invalidPriceCount=None,amountSampleCount=None,invalidAmountCount=None,
                medianDealManwon=None,medianManwonM2=None)

def history_valid(row,now,allowed):
    return valid_row(row,now,allowed) and (row["status"] not in ("ok","previous") or "aptGroups" in row)

def collect_history(previous,market,now,key,fetch=fetch_page):
    # Use the two newly collected comparison months; older months refresh weekly.
    # Each batch is capped at 50 district-month queries; no individual sale records.
    wanted=history_keys(now.date())
    prior=previous.get("aptHistory",{})
    if not isinstance(prior,dict):prior={}
    old={(r.get("regionCode"),r.get("kind"),r.get("month")):r for r in prior.get("rows",[]) if isinstance(r,dict) and history_valid(r,now,wanted)}
    latest={(r["regionCode"],r["kind"],r["month"]):r for r in market["rows"] if r["kind"]=="apt"}
    day=now.date().isoformat()
    try:
        stamp=datetime.fromisoformat(prior.get("attemptAt",""))
        recent=stamp.tzinfo is not None and timedelta(0)<=now-stamp<timedelta(hours=3)
    except (TypeError,ValueError):recent=False
    if not key:
        rows=[history_blank(k,"unconfigured") for k in wanted]
        attempt=None
    else:
        def needs(k):
            if k in latest:return False
            r=old.get(k)
            if r and r["status"]=="ok":
                return now-datetime.fromisoformat(r["observedAt"])>=timedelta(days=7)
            return not recent or r is None
        pending=[k for k in wanted if needs(k)]
        def one(k):
            try:
                return dict(meta(*k),status="ok",observedAt=now.isoformat(),**query(key,*k,fetch=fetch))
            except Exception as exc:
                prev=old.get(k)
                return dict(prev,status="previous",errorCategory=error_category(exc),errorDetail=error_detail(exc)) if prev and prev["status"] in ("ok","previous") else dict(history_blank(k,"error"),errorCategory=error_category(exc),errorDetail=error_detail(exc))
        with ThreadPoolExecutor(max_workers=4) as pool:
            refreshed=dict(zip(pending,pool.map(one,pending)))
        rows=[]
        for k in wanted:
            r=latest.get(k)
            if r and history_valid(r,now,wanted):
                rows.append(r)
            elif r:
                prev=old.get(k)
                rows.append(dict(prev,status="previous") if prev and prev["status"] in ("ok","previous") else history_blank(k,"error"))
            else:
                rows.append(refreshed.get(k) or old.get(k) or history_blank(k,"error"))
        attempt=now.isoformat() if pending else prior.get("attemptAt")
    out={"version":1,"scope":"울산 아파트 12개 계약월","attemptAt":attempt,"rows":rows}
    if [(r["regionCode"],r["kind"],r["month"]) for r in rows]!=wanted or not all(history_valid(r,now,wanted) for r in rows):
        raise ValueError("apartment history validation")
    print("APT_HISTORY",day,{v:sum(r["status"]==v for r in rows) for v in ("ok","previous","error","unconfigured")})
    return out
