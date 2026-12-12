"""BLS official monthly observations, not release-calendar or news fact checks."""
from datetime import date
import json
import math
import re

BASE="https://api.bls.gov/publicAPI/v1/timeseries/data/"
SERIES={
    "CUUR0000SA0":("미국 소비자물가 상승률","%","전년 동월 대비 · 계절조정 전","https://data.bls.gov/timeseries/CUUR0000SA0","같은 소비 묶음의 가격이 1년 전보다 얼마나 달라졌는지 나타냅니다."),
    "LNS14000000":("미국 실업률","%","계절조정 월간 실업률","https://data.bls.gov/timeseries/LNS14000000","일할 의사와 능력이 있는 경제활동인구 중 일자리를 찾고 있지만 일을 하지 못하는 비율입니다."),
    "CES0000000001":("미국 비농업 고용 증감","천 명","전월 대비 · 계절조정","https://data.bls.gov/timeseries/CES0000000001","농업 등을 제외한 사업체의 급여대장상 일자리 수가 전월보다 얼마나 달라졌는지 나타냅니다."),
}
def shift(period,months):
    y,m=map(int,period.split("-"))
    n=y*12+m-1+months
    return f"{n//12:04d}-{n%12+1:02d}"
def parse_series(raw,code,now):
    d=json.loads(raw)
    if d.get("status")!="REQUEST_SUCCEEDED":raise ValueError("BLS request failed")
    series=d["Results"]["series"]
    if len(series)!=1 or series[0]["seriesID"]!=code:raise ValueError("wrong series")
    rows={}
    for p in series[0]["data"]:
        if not re.fullmatch(r"M(?:0[1-9]|1[0-2])",p.get("period","")):continue
        period=f"{int(p['year']):04d}-{p['period'][1:]}"
        if period>=now.strftime("%Y-%m"):continue
        try:v=float(p["value"])
        except (ValueError,TypeError):continue
        if not math.isfinite(v) or v<0:continue
        if period in rows and rows[period][0]!=v:raise ValueError("conflicting month")
        rows[period]=(v,any(f.get("code")=="P" for f in p.get("footnotes",[]) if isinstance(f,dict)))
    if not rows:raise ValueError("no monthly observations")
    latest=max(rows)
    def calc(m):
        if m not in rows:return None
        v=rows[m][0]
        if code=="CUUR0000SA0":
            p=rows.get(shift(m,-12))
            return round((v/p[0]-1)*100,2) if p and p[0]>0 else None
        if code=="CES0000000001":
            p=rows.get(shift(m,-1))
            return round(v-p[0],1) if p else None
        if code=="LNS14000000" and not 0<=v<=100:raise ValueError("invalid unemployment rate")
        return v
    value=calc(latest)
    if value is None:raise ValueError("missing exact comparison period")
    prev=shift(latest,-1)
    name,unit,kind,url,meaning=SERIES[code]
    return {"code":code,"name":name,"unit":unit,"kind":kind,"source":"미국 노동통계국(BLS)","url":url,"period":latest,"value":value,
            "previousPeriod":prev,"previousValue":calc(prev),"preliminary":rows[latest][1] or (code=="CES0000000001" and rows.get(prev,(None,False))[1]),
            "meaning":meaning,"status":"ok","method":"공식 월간 시계열 계산 · 발표일 및 시장 예상치 아님 · 과거값 정정 가능"}
def fetch(code,now,get):
    return parse_series(get(BASE+code),code,now)
def combine_macro(previous,results,now):
    old={x["code"]:x for x in previous.get("macroIndicators",[])}
    health={};rows=[]
    for code,(name,unit,kind,url,meaning) in SERIES.items():
        state,value=results.get(code,("error","not collected"))
        prior=old.get(code)
        if state=="ok" and prior and value["period"]<prior.get("period",""):
            state,value="error","older observation"
        if state=="ok":
            row=dict(value)
            # Monthly observations two or more full months behind are labelled delayed.
            if row["period"]<shift(now.strftime("%Y-%m"),-2):row["status"]="delayed"
        elif prior:
            row=dict(prior,status="previous")
        else:
            row={"code":code,"name":name,"unit":unit,"kind":kind,"url":url,"source":"미국 노동통계국(BLS)",
                 "period":None,"value":None,"previousPeriod":None,"previousValue":None,"meaning":meaning,"status":"unavailable"}
        rows.append(row)
        health[code]={"status":row["status"] if state=="ok" else "error","error":None if state=="ok" else str(value),
                      "lastSuccess":now.isoformat() if state=="ok" else previous.get("macroHealth",{}).get(code,{}).get("lastSuccess")}
    return {"macroIndicators":rows,"macroHealth":health}
