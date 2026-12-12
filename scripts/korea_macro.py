"""Korean annual structural indicators: World Bank WDI, explicitly CC BY 4.0."""
import json, math
from decimal import Decimal
SERIES={
 "NY.GDP.MKTP.KD.ZG":("실질 GDP 성장률","연간 실질 성장률","국가 통계기관·중앙은행, OECD 국민계정, 세계은행 추정","물가 변동을 제외한 국내 생산 규모가 전년보다 얼마나 변했는지 보여줍니다."),
 "FP.CPI.TOTL.ZG":("소비자물가 상승률","연간 물가 상승률","IMF International Financial Statistics","연간 소비자물가 변화율입니다. 월간 전년 동월 대비 물가와는 비교 기준이 다릅니다."),
 "NE.EXP.GNFS.ZS":("GDP 대비 수출 비중","상품·서비스 수출 / GDP","국가 통계기관·중앙은행 국민계정, 세계은행 추정","경제 규모에 비해 상품과 서비스 수출이 얼마나 큰지 보여줍니다. 수출의 GDP 기여율은 아닙니다."),
}
def meta(code):
    name,kind,provider,meaning=SERIES[code]
    return {"code":code,"name":name,"kind":kind,"provider":provider,"meaning":meaning,"unit":"%",
            "source":"세계은행 World Development Indicators (WDI)","url":"https://data.worldbank.org/indicator/"+code+"?locations=KR",
            "license":"CC BY 4.0","frequency":"annual"}
def parse(raw,code,now):
    data=json.loads(raw)
    if not isinstance(data,list) or len(data)!=2 or not isinstance(data[1],list) or data[0].get("pages")!=1:
        raise ValueError("invalid WDI response")
    rows={}
    for r in data[1]:
        if r.get("countryiso3code")!="KOR" or r.get("indicator",{}).get("id")!=code:
            raise ValueError("wrong country or series")
        year=r.get("date")
        if not isinstance(year,str) or len(year)!=4 or not year.isdigit():raise ValueError("invalid year")
        if not now.year-12<=int(year)<now.year:continue
        v=r.get("value")
        if v is None:continue
        if type(v) not in (int,float) or not math.isfinite(v):raise ValueError("invalid value")
        if code=="NE.EXP.GNFS.ZS" and v<0:raise ValueError("invalid export share")
        if year in rows and rows[year]!=v:raise ValueError("conflicting year")
        rows[year]=v
    if not rows:raise ValueError("no annual observations")
    year=max(rows); prev=str(int(year)-1)
    value=round(rows[year],2);previous=round(rows[prev],2) if prev in rows else None
    return dict(meta(code),period=year,value=value,previousPeriod=prev,previousValue=previous,
                delta=float(Decimal(str(value))-Decimal(str(previous))) if previous is not None else None,
                history=[{"period":y,"value":round(rows[y],2)} for y in sorted(rows)[-10:]],
                accessedOn=now.date().isoformat(),status="ok" if int(year)>=now.year-2 else "delayed",
                method="연간 WDI 공개 관측값 · 소수 둘째 자리 표시 · 월간·실시간·전망 아님")
def fetch(code,now,get):
    url=f"https://api.worldbank.org/v2/country/KOR/indicator/{code}?source=2&format=json&date={now.year-12}:{now.year}&per_page=50"
    return parse(get(url),code,now)
def combine(previous,results,now):
    old={x["code"]:x for x in previous.get("koreaIndicators",[])}
    rows=[];health={}
    for code in SERIES:
        state,v=results.get(code,("error","not collected"))
        prior=old.get(code)
        if state=="ok" and prior and prior.get("period") and v["period"]<prior["period"]:
            state,v="error","older observation"
        if state=="ok":row=v
        elif prior and prior.get("period"):row=dict(prior,status="previous")
        else:row=dict(meta(code),period=None,value=None,previousPeriod=None,previousValue=None,delta=None,history=[],status="unavailable")
        rows.append(row)
        health[code]={"status":row["status"] if state=="ok" else "error","error":None if state=="ok" else str(v),
          "lastSuccess":now.isoformat() if state=="ok" else previous.get("koreaHealth",{}).get(code,{}).get("lastSuccess")}
    return {"koreaIndicators":rows,"koreaHealth":health}
