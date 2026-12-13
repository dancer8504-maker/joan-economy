"""Official release schedules, not confirmed release values. No API key."""
import re
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from hashlib import sha256
from html.parser import HTMLParser

KST=timezone(timedelta(hours=9))
ET=ZoneInfo("America/New_York")
BLS="https://www.bls.gov/schedule/news_release/bls.ics"
BOK="https://www.bok.or.kr/portal/stats/statsPublictSchdul/listCldr.do?menuNo=200775"
BEA="https://www.bea.gov/news/schedule"
FED="https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
FRED_CAL="https://fred.stlouisfed.org/releases/calendar"
CT=ZoneInfo("America/Chicago")
FRED_RELEASES={10:"Consumer Price Index",46:"Producer Price Index",50:"Employment Situation",192:"Job Openings and Labor Turnover Survey"}
SOURCES={"BLS":BLS,"FRED 주요 일정":FRED_CAL,"BEA":BEA,"BOK":BOK}
LINKS=[{"name":"미국 노동통계국 BLS","url":"https://www.bls.gov/schedule/"},
       {"name":"세인트루이스 연은 FRED 주요 발표 일정","url":FRED_CAL},
       {"name":"미국 경제분석국 BEA","url":BEA},
       {"name":"한국은행 통계 공표일정","url":BOK},
       {"name":"미국 연준 FOMC 회의 일정 (직접 확인)","url":FED}]
RULES=[
 (r"consumer price index|소비자물가지수","소비자물가 (CPI)","높음"),
 (r"employment situation|미국 고용보고서","미국 고용보고서","높음"),
 (r"producer price index|생산자물가지수","생산자물가 (PPI)","높음"),
 (r"^GDP\b|국내총생산|국민소득","국내총생산 (GDP)","높음"),
 (r"personal income and outlays","개인소득·소비 (PCE 포함)","높음"),
 (r"international trade|국제수지|수출입물가지수","무역·대외거래","중간"),
 (r"job openings|JOLTS|구인·이직 통계","구인·이직 통계","중간"),
 (r"소비자동향|기업경기조사","경기 심리","중간"),
 (r"통화 및 유동성|가중평균금리","통화·금리 통계","중간"),
]
def label(title):
    for pattern,name,level in RULES:
        if re.search(pattern,title,re.I):
            return name,level
    return "기타 통계","일반"

def item(source,title,dt,url,key=None):
    if not dt.tzinfo or not title.strip():
        raise ValueError("missing time or title")
    name,level=label(title)
    identity=source+"|"+(key or " ".join(title.split()).casefold())
    return {"id":sha256(identity.encode()).hexdigest()[:24],"source":source,
            "title":title,"label":name,"importance":level,"scheduledAt":dt.astimezone(KST).isoformat(),
            "sourceUrl":url,"actual":None,"previousValue":None,
            "method":"공식 공표 예정 시각 · 실제 발표 수치 미연결"}

def parse_bls(raw):
    text=raw.decode("utf-8-sig")
    lines=re.sub(r"\r?\n[ \t]","",text).splitlines()
    if "BEGIN:VCALENDAR" not in lines or "END:VCALENDAR" not in lines:
        raise ValueError("invalid ICS")
    rows=[]; block=None
    for line in lines:
        if line=="BEGIN:VEVENT":
            block={}
        elif line=="END:VEVENT" and block is not None:
            try:
                if block.get("STATUS",("", ""))[1]=="CANCELLED" or "RRULE" in block or "RECURRENCE-ID" in block:
                    continue
                params,value=block["DTSTART"]
                if not re.fullmatch(r"\d{8}T\d{6}Z?",value):
                    continue
                if value.endswith("Z"):
                    dt=datetime.strptime(value,"%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
                else:
                    if "TZID=" in params and not re.search(r"TZID=(?:America/New_York|US/Eastern)(?:;|$)",params):
                        continue
                    # BLS documents all calendar times as US Eastern.
                    dt=datetime.strptime(value,"%Y%m%dT%H%M%S").replace(tzinfo=ET)
                title=block["SUMMARY"][1].replace(r"\,",",").replace(r"\;",";").replace(r"\n"," ")
                uid=block["UID"][1]
                rows.append(item("BLS",title,dt,BLS,uid))
            except (KeyError,ValueError):
                pass
            finally:
                block=None
        elif block is not None and ":" in line:
            prop,val=line.split(":",1)
            key=prop.split(";",1)[0]
            block[key]=(prop,val)
    if not rows:
        raise ValueError("no valid BLS events")
    return rows

class Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows=[]; self.row=None; self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=="tr": self.row=[]
        elif tag in ("td","th") and self.row is not None: self.cell=[]
        elif tag=="br" and self.cell is not None: self.cell.append(" ")
    def handle_data(self,data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join(" ".join(self.cell).split())); self.cell=None
        elif tag=="tr" and self.row is not None:
            self.rows.append(self.row); self.row=None; self.cell=None

def table(raw):
    p=Rows();p.feed(raw.decode("utf-8-sig"));return p.rows

def parse_bok(raw,year,url):
    rows=[]
    for cells in table(raw):
        if len(cells)<3 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",cells[0]) or not re.fullmatch(r"\d{1,2}:\d{2}",cells[1]):
            continue
        try:
            dt=datetime.strptime(cells[0]+" "+cells[1],"%Y-%m-%d %H:%M").replace(tzinfo=KST)
            if dt.year==year and re.search(r"[가-힣]",cells[2]):
                rows.append(item("BOK",cells[2],dt,url))
        except ValueError:
            continue
    if not rows: raise ValueError("no valid BOK table rows")
    return rows

def parse_bea(raw,year,url):
    rows=[]
    for cells in table(raw):
        if len(cells)<3:
            continue
        match=re.fullmatch(r"([A-Za-z]+)\s+(\d{1,2})\s*(\d{1,2}:\d{2})\s*(AM|PM)",cells[0],re.I)
        if not match: continue
        try:
            dt=datetime.strptime(f"{year} {' '.join(match.groups())}","%Y %B %d %I:%M %p").replace(tzinfo=ET)
            rows.append(item("BEA",cells[2],dt,url))
        except ValueError:
            continue
    if not rows: raise ValueError("no valid BEA table rows")
    return rows

def parse_bls_table(raw,year,url):
    rows=[]
    for cells in table(raw):
        if len(cells)<3 or not re.fullmatch(r"[A-Za-z]+,\s+[A-Za-z]+\s+\d{1,2},\s+\d{4}",cells[0]):
            continue
        if not re.fullmatch(r"\d{1,2}:\d{2}\s*(?:AM|PM)",cells[1],re.I):
            continue
        try:
            dt=datetime.strptime(cells[0]+" "+cells[1],"%A, %B %d, %Y %I:%M %p").replace(tzinfo=ET)
            if dt.year==year: rows.append(item("BLS",cells[2],dt,url))
        except ValueError:
            continue
    if not rows: raise ValueError("no valid BLS table rows")
    return rows

def parse_fred_calendar(raw,year,rid,url):
    # Official aggregator, not evidence that BLS itself was successfully reached.
    text=raw.decode("utf-8-sig")
    if not re.search(r"All times are US Central Time",text,re.I):
        raise ValueError("unknown FRED calendar time zone")
    wanted=FRED_RELEASES[rid]
    current=None;out=[]
    for cells in table(raw):
        if not cells:continue
        header=re.fullmatch(r"([A-Za-z]+)\s+([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})(?:\s+Updated)?",cells[0],re.I)
        if header:
            day=datetime.strptime(" ".join(header.groups()),"%A %B %d %Y").date()
            if day.year!=year:raise ValueError("wrong FRED year")
            current=day
            continue
        if len(cells)<2 or cells[1]!=wanted:continue
        if current is None or not re.fullmatch(r"\d{1,2}:\d{2}\s*(AM|PM)",cells[0],re.I):
            raise ValueError("FRED event missing time or date")
        time=datetime.strptime(cells[0],"%I:%M %p").time()
        dt=datetime.combine(current,time,tzinfo=CT)
        out.append(item("FRED 주요 일정",wanted,dt,url,key=f"{rid}:{current.isoformat()}"))
    if not out or len({r["id"] for r in out})!=len(out):
        raise ValueError("empty or duplicate FRED calendar")
    return out

def fetch_fred_calendar(now,get):
    # Four release-specific calendars: narrow scope and at most 8 requests.
    start=(now-timedelta(days=7)).astimezone(CT)
    end=(now+timedelta(days=30)).astimezone(CT)
    rows=[]
    for year in range(start.year,end.year+1):
        for rid in FRED_RELEASES:
            url=f"{FRED_CAL}?rid={rid}&y={year}"
            rows.extend(parse_fred_calendar(get(url),year,rid,url))
    return rows

def fetch_calendar(source,now,get):
    if source=="FRED 주요 일정":return fetch_fred_calendar(now,get)
    if source=="BLS":
        try:
            return parse_bls(get(BLS))
        except Exception:
            # Cover the entire displayed window, including month/year boundaries.
            # Fail closed if any month is unavailable; never report partial coverage
            # as a successful refresh or infer disappearance from missing months.
            start=(now-timedelta(days=7)).astimezone(ET)
            end=(now+timedelta(days=30)).astimezone(ET)
            year,month=start.year,start.month
            rows=[]
            while (year,month)<=(end.year,end.month):
                url=f"https://www.bls.gov/schedule/{year}/{month:02d}_sched_list.htm"
                monthly=parse_bls_table(get(url),year,url)
                if any((datetime.fromisoformat(x["scheduledAt"]).astimezone(ET).year,datetime.fromisoformat(x["scheduledAt"]).astimezone(ET).month)!=(year,month) for x in monthly):
                    raise ValueError("BLS monthly schedule mismatch")
                rows.extend(monthly)
                year,month=(year+1,1) if month==12 else (year,month+1)
            return rows
    # Use explicit year endpoints; never infer year from the release reference period.
    year=now.year
    if source=="BOK":
        url=BOK+"&year="+str(year)
        return parse_bok(get(url),year,url)
    if source=="BEA":
        url=BEA+"/full"
        return parse_bea(get(url),year,url)
    raise ValueError("unknown source")

# Contingency snapshot: selected official BLS release dates manually checked on
# 2026-12-13 KST, not a successful automated download. Expires after 7 days.
BLS_MANUAL_ASOF="2026-12-13"
BLS_MANUAL_ROWS=[["2026-12-08","08:30","생산성 및 비용 (2026년 3분기 수정)"],["2026-12-10","08:30","소비자물가지수 (2026년 11월)"],["2026-12-15","08:30","생산자물가지수 (2026년 11월)"],["2026-12-16","10:00","고용주 보상 비용 (2026년 9월)"],["2026-12-17","08:30","미국 수출입물가지수 (2026년 11월)"],["2027-01-05","10:00","구인·이직 통계 (2026년 11월)"],["2027-01-08","08:30","미국 고용보고서 (2026년 12월)"],["2027-01-13","08:30","소비자물가지수 (2026년 12월)"],["2027-01-14","08:30","생산자물가지수 (2026년 12월)"],["2027-01-15","08:30","미국 수출입물가지수 (2026년 12월)"],["2027-01-29","08:30","고용비용지수 (2026년 4분기)"]]
def bls_manual(now):
    checked=datetime.fromisoformat(BLS_MANUAL_ASOF).date()
    if not 0<=(now.astimezone(KST).date()-checked).days<7:return []
    out=[]
    for day,clock,title in BLS_MANUAL_ROWS:
        dt=datetime.fromisoformat(day+"T"+clock).replace(tzinfo=ET)
        url=f"https://www.bls.gov/schedule/{dt.year}/{dt.month:02d}_sched_list.htm"
        out.append(dict(item("BLS",title,dt,url),manualAsOf=BLS_MANUAL_ASOF,
                        method="BLS 공식 일정 수동 확인 · 자동 갱신 실패 · 변경 가능"))
    return out

def combine_calendars(previous,results,now):
    old=previous.get("calendarBySource",{})
    oldhealth=previous.get("calendarHealth",{})
    cache={};health={};changes=[]
    start=now-timedelta(days=7);end=now+timedelta(days=30)
    def dt(x): return datetime.fromisoformat(x["scheduledAt"])
    for source in SOURCES:
        state,value=results.get(source,("error","not collected"))
        before={x["id"]:x for x in old.get(source,[]) if not x.get("manualAsOf")}
        if state=="ok":
            current={x["id"]:x for x in value}
            # Source may legitimately list no upcoming event. Preserve only still relevant prior records.
            for id,x in current.items():
                if id in before and x["scheduledAt"]!=before[id]["scheduledAt"]:
                    changes.append({"source":source,"title":x["title"],"before":before[id]["scheduledAt"],
                                    "after":x["scheduledAt"],"type":"공식 일정 시각 변경 확인"})
            for id,x in before.items():
                if id not in current and now<=dt(x)<=end:
                    changes.append({"source":source,"title":x["title"],"before":x["scheduledAt"],
                                    "after":None,"type":"기존 일정 미조회 · 취소 여부 미확인"})
            rows=list(current.values())
        else:
            rows=list(before.values())
            if source=="BLS" and not any(start<=dt(x)<=end for x in rows):
                rows=bls_manual(now)
        filtered=[]
        for x in rows:
            if start<=dt(x)<=end:
                filtered.append(dict(x,status="scheduled" if state=="ok" and dt(x)>now else
                                     "elapsed" if state=="ok" else "previous"))
        cache[source]=sorted(filtered,key=dt)[:100]
        health[source]={"status":state,"count":len(filtered),
                        "lastSuccess":now.isoformat() if state=="ok" else oldhealth.get(source,{}).get("lastSuccess"),
                        "error":None if state=="ok" else str(value)}
    # Prefer direct BLS events. If BLS is unavailable, show the independently
    # collected four-release FRED subset and avoid duplicates from the prior cache.
    fred="FRED 주요 일정"
    fred_labels={label(name)[0] for name in FRED_RELEASES.values()}
    visible=[]
    for source,rows in cache.items():
        if source==fred and health["BLS"]["status"]=="ok":continue
        if source=="BLS" and health["BLS"]["status"]!="ok" and health[fred]["status"]=="ok":
            rows=[r for r in rows if r["label"] not in fred_labels]
        visible.extend(rows)
    events=sorted(visible,key=dt)
    return {"calendarBySource":cache,"calendarHealth":health,"economicCalendar":events,
            "calendarChanges":changes[:30],"calendarLinks":LINKS,
            "calendarCoverage":"공식 일정 · 향후 30일 및 지난 7일 · BLS 실패 시 FRED의 CPI/PPI/고용/JOLTS 별도 일정 우선, 기타 이전·기한 내 수동 자료 · 출처별 상태 확인"}

def attention_candidates(news,now):
    # This is a queue of headlines to inspect, not confirmed breaking news.
    urgent=re.compile(r"긴급|비상|거래\s*(?:정지|중단)|emergency|trading halt",re.I)
    out=[]
    seen=set()
    for n in news:
        try:
            if n.get("status")!="ok" or not now-timedelta(hours=4)<=datetime.fromisoformat(n["publishedAt"])<=now:
                continue
            if not urgent.search(n["title"]) or n["url"] in seen: continue
            seen.add(n["url"])
            out.append({k:n[k] for k in ("title","url","source","publishedAt")}|{"method":"최근 4시간 제목 표현 감지 · 긴급 사실 및 영향 미확인"})
        except (KeyError,ValueError,TypeError):
            continue
    return sorted(out,key=lambda x:x["publishedAt"],reverse=True)[:8]
