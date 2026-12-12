"""Bounded historical observations. Never mix different series or fill missing days."""
from datetime import date,timedelta
import math

def same_series(a,b):
    return all(a.get(k) and a.get(k)==b.get(k) for k in ("source","unit","sourceUrl","kind"))

def points(rows, asof, days=90):
    end=date.fromisoformat(asof)
    start=end-timedelta(days=days-1)
    good={}
    for row in rows:
        try:
            d=date.fromisoformat(row["date"])
            v=row["value"]
            if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):
                continue
            if start<=d<=end:
                good[d.isoformat()]=v
        except (KeyError,TypeError,ValueError,OverflowError):
            continue
    return [{"date":d,"value":good[d]} for d in sorted(good)]

def merge_history(metric, previous):
    if metric.get("status")=="unconfigured" or not metric.get("date"):
        return []
    rows=[]
    if previous and same_series(metric,previous):
        rows+=previous.get("history",[])
        rows.append({"date":previous.get("date"),"value":previous.get("value")})
    rows+=metric.get("history",[])
    rows.append({"date":metric["date"],"value":metric.get("value")})
    return points(rows,metric["date"])

def trend_stats(rows,unit,days):
    if not rows:
        return {"count":0,"change":None,"from":None,"to":None}
    rows=points(rows,rows[-1]["date"],days)
    first,last=rows[0],rows[-1]
    change=None
    if len(rows)>=2:
        a,b=first["value"],last["value"]
        if unit=="%":
            change=round(b-a,4)
        elif a>0:
            change=round((b-a)/a*100,4)
    return {"count":len(rows),"change":change,"from":first["date"],"to":last["date"],
            "changeUnit":"%p" if unit=="%" else "%"}
