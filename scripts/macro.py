"""BLS official monthly observations, not release-calendar or news fact checks."""
from datetime import date
import json
import math
import re
from decimal import Decimal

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
    history=[{"period":month,"value":v} for month in sorted(rows) if month>=shift(latest,-11) and (v:=calc(month)) is not None]
    return {"code":code,"name":name,"unit":unit,"kind":kind,"source":"미국 노동통계국(BLS)","url":url,"period":latest,"value":value,
            "previousPeriod":prev,"previousValue":calc(prev),"preliminary":rows[latest][1] or (code=="CES0000000001" and rows.get(prev,(None,False))[1]),
            "meaning":meaning,"history":history,"status":"ok","method":"공식 월간 시계열 계산 · 발표일 및 시장 예상치 아님 · 과거값 정정 가능"}
def fetch(code,now,get):
    return parse_series(get(BASE+code),code,now)
def combine_macro(previous,results,now):
    old={x["code"]:x for x in previous.get("macroIndicators",[])}
    health={};rows=[]
    for code,(name,unit,kind,url,meaning) in SERIES.items():
        state,value=results.get(code,("error","not collected"))
        prior=old.get(code)
        if state=="ok" and prior and prior.get("period") and value["period"]<prior["period"]:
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
        row=add_comparison(code,row,prior)
        rows.append(row)
        health[code]={"status":row["status"] if state=="ok" else "error","error":None if state=="ok" else str(value),
                      "lastSuccess":now.isoformat() if state=="ok" else previous.get("macroHealth",{}).get(code,{}).get("lastSuccess")}
    return {"macroIndicators":rows,"macroHealth":health}

# Comparison between adjacent observed months, not a market consensus surprise.
def add_comparison(code,row,prior=None):
    row=dict(row)
    row["expectedValue"]=None
    row["expectedReason"]="검증된 무료 시장 예상치 미확보"
    row["delta"]=None
    row["deltaUnit"]="천 명" if code=="CES0000000001" else "%p"
    row["revision"]=None
    row["interpretation"]="비교할 공식 수치가 부족합니다."
    current,previous=row.get("value"),row.get("previousValue")
    if current is not None and previous is not None and row.get("period") and row.get("previousPeriod")==shift(row["period"],-1):
        delta=float(Decimal(str(current))-Decimal(str(previous)))
        row["delta"]=delta
        if code=="CUUR0000SA0":
            row["interpretation"]=("물가 상승률이 높아졌습니다. 물가 압력이 커질 수 있습니다." if delta>0 else "물가 상승률이 낮아졌습니다. 물가 수준 자체가 하락했다는 뜻은 아닙니다." if delta<0 else "물가 상승률이 이전 달과 같습니다.")
        elif code=="LNS14000000":
            row["interpretation"]=("실업률이 높아졌습니다. 노동시장이 약해졌을 가능성을 점검해야 합니다." if delta>0 else "실업률이 낮아졌습니다. 경제활동 참가율 등도 함께 확인해야 합니다." if delta<0 else "실업률이 이전 달과 같습니다.")
        else:
            row["interpretation"]=("전월 대비 일자리 증감 폭이 개선됐습니다." if delta>0 else "전월 대비 일자리 증감 폭이 약해졌습니다." if delta<0 else "전월 대비 일자리 증감 폭이 이전 달과 같습니다.")
            row["interpretation"]+= " 이번 달 일자리는 "+("늘었습니다." if current>0 else "줄었습니다." if current<0 else "변화가 없습니다.")
    if row.get("status")=="ok" and prior and prior.get("period") and prior.get("value") is not None:
        # Compare the identical observation period, never adjacent months as revisions.
        history={x["period"]:x["value"] for x in row.get("history",[])}
        month=prior["period"]
        if month in history and history[month]!=prior["value"]:
            row["revision"]={"period":month,"before":prior["value"],"after":history[month],
                             "delta":float(Decimal(str(history[month]))-Decimal(str(prior["value"]))),
                             "unit":row["deltaUnit"],"method":"이전 저장값과 같은 기준 월의 최신 계산값 비교 · 공식 정정 공지 여부 미확인"}
    return row
