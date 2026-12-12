"""Evidence-linked education, not article-body analysis or causal inference."""
from datetime import date
import math
from urllib.parse import urlsplit

# (conditional trigger, transmission chain, Korea impact, countercondition, check)
RULES={
 "금리·통화정책":(
  "정책금리가 실제로 인상되는 경우","금리 인상 → 신규 대출·차환 비용 상승 가능 → 소비·투자 둔화 가능",
  "한국의 가계 대출이자와 기업 자금조달 비용도 영향을 받을 수 있습니다.",
  "고정금리 대출은 즉시 변하지 않을 수 있고, 한국은행이 미국과 같은 결정을 내린다는 보장은 없습니다.",
  "공식 금리 결정, 실제 대출금리, 물가와 고용을 함께 확인하세요."),
 "물가·고용":(
  "물가 상승률이 높아지거나 고용이 약해지는 경우","물가 압력·고용 변화 → 실질 구매력 및 소비 변화 → 통화정책 판단에 영향 가능",
  "한국 수출 수요와 수입물가에 영향을 줄 수 있습니다.",
  "임금 상승, 경제활동 참가율, 기저효과에 따라 해석이 달라질 수 있습니다.",
  "물가의 기준 월·전년비/전월비, 고용 증감과 실업률을 각각 확인하세요."),
 "성장·경기":(
  "주요 교역국의 실질 성장률이 낮아지는 경우","해외 소비·투자 약화 가능 → 수입 수요 감소 가능 → 한국 수출 주문에 영향",
  "수출 제조업의 주문과 생산에 영향을 줄 수 있습니다.",
  "성장 구성, 지역별 수요, 환율과 개별 산업의 사이클이 영향을 바꿀 수 있습니다.",
  "GDP 발표의 연간/분기 기준, 소비·투자·수출 구성과 한국의 수출 흐름을 확인하세요."),
 "무역·통상":(
  "관세 또는 수입규제가 실제로 시행되는 경우","통관 비용·규제 부담 변화 → 판매가격·공급망 조정 가능 → 무역량 및 수익성 변화 가능",
  "한국 수출기업의 시장 접근과 해외 생산 비용에 영향을 줄 수 있습니다.",
  "관세 적용 품목·국가·발효일, 예외 조항, 비용 분담 및 현지 생산 여부에 따라 영향이 달라집니다.",
  "공식 법령·관세 공고에서 적용 대상과 시행일을 확인하세요."),
 "환율·외환":(
  "원/달러 환율이 상승하는 경우(원화 약세)","같은 달러를 사는 데 더 많은 원화 필요 → 수입 원가·외화 채무 부담 증가 가능",
  "수입물가 부담이 커질 수 있지만, 달러 매출의 원화 환산액은 늘어날 수 있습니다.",
  "환헤지, 결제 통화, 수입 원재료 비중에 따라 기업별 손익 방향이 달라집니다.",
  "현물·기준환율·장중 시세의 시각과 산출 방식을 구분하세요."),
 "에너지·원자재":(
  "원유 가격이 지속적으로 상승하는 경우","원유 조달 비용 증가 가능 → 연료·물류·제조 비용에 전달 가능",
  "한국의 에너지 수입비와 일부 생활물가에 상승 압력이 생길 수 있습니다.",
  "원/달러 환율, 정제마진, 재고, 세금 및 계약 조건에 따라 영향과 시차가 다릅니다.",
  "WTI·브렌트, 현물·선물, 관측일과 환율을 구분해 확인하세요."),
 "금융시장":(
  "시장 금리 상승 또는 위험 회피가 지속되는 경우","투자자 요구수익률 상승 가능 → 자산 가치 평가와 자금 조달 조건 변화",
  "한국 금융시장과 해외 자금 흐름에도 영향을 줄 수 있습니다.",
  "기업 실적, 정책 대응, 환율, 투자자의 기대에 따라 시장은 반대로 움직일 수도 있습니다.",
  "시장별 종가 시각, 지수 구성, 국채금리와 기업 실적을 함께 확인하세요."),
 "산업·기술":(
  "제품 수요나 설비투자가 실제로 증가하는 경우","주문·투자 확대 가능 → 생산·고용·공급망 수요 변화 가능",
  "한국 반도체·자동차 등 수출 산업에 기회 또는 비용 부담이 생길 수 있습니다.",
  "경쟁 심화, 공급 과잉, 수출 규제, 투자의 회수 기간에 따라 결과가 달라집니다.",
  "기업 공시의 실제 주문·매출·투자 계획과 산업별 수출 자료를 확인하세요."),
}
# Stable IDs; references can only be resolved from the same published snapshot.
REFERENCES={
 "금리·통화정책":[("macro","CUUR0000SA0"),("macro","LNS14000000"),("market","미국 10년 국채금리")],
 "물가·고용":[("macro","CUUR0000SA0"),("macro","LNS14000000"),("macro","CES0000000001")],
 "성장·경기":[("annual","NY.GDP.MKTP.KD.ZG"),("macro","CES0000000001")],
 "무역·통상":[("annual","NE.EXP.GNFS.ZS"),("market","원/달러")],
 "환율·외환":[("market","원/달러"),("market","달러/엔"),("market","미국 10년 국채금리")],
 "에너지·원자재":[("market","WTI"),("market","브렌트유"),("market","원/달러")],
 "금융시장":[("market","미국 10년 국채금리"),("market","원/달러"),("market","금")],
 "산업·기술":[("annual","NE.EXP.GNFS.ZS"),("annual","NY.GDP.MKTP.KD.ZG")],
}
GROUPS={"macro":("macroIndicators","code","period","url"),"annual":("koreaIndicators","code","period","url"),"market":("markets","name","date","sourceUrl")}
METHOD="제목의 주제 기반 조건부 경제원리 · 기사 본문·원인·결과·사실관계 미검증"
def safe(url):
    try:
        u=urlsplit(url)
        return u.scheme=="https" and bool(u.hostname) and not u.username and not u.password
    except (ValueError,TypeError):return False

def observations(d,topic):
    out=[]
    for group,key in REFERENCES.get(topic,[]):
        field,idfield,periodfield,urlfield=GROUPS[group]
        row=next((r for r in d.get(field,[]) if r.get(idfield)==key),None)
        if not row or row.get("status")!="ok":continue
        v=row.get("value");period=row.get(periodfield);url=row.get(urlfield)
        if type(v) not in (int,float) or not math.isfinite(v) or not period or not safe(url):continue
        if not row.get("unit") or not row.get("source"):continue
        name=row.get("name",key)
        if group=="annual":name="한국 "+name
        out.append({"group":group,"key":key,"name":name,"value":v,"unit":row["unit"],
                    "period":period,"source":row["source"],"url":url,"kind":row.get("kind",""),
                    "frequency":{"annual":"연간","macro":"월간","market":"일별 관측"}[group]})
    return out

def analyze(d):
    for n in d["news"]:
        topic=n.get("context",{}).get("topic")
        rule=RULES.get(topic)
        base={"method":METHOD,"verification":"제목 및 출처 연결만 확인 · 원인과 결과는 원문 확인 필요",
              "relatedNotice":"관련 경제지표는 별도 관측값이며 기사 속 숫자나 주장에 대한 사실검증이 아닙니다.",
              "observations":observations(d,topic)}
        if rule:
            base.update(zip(("condition","chain","korea","counter","check"),rule))
        else:
            base["check"]="기사 원문에서 사건, 발생 시점, 수치와 출처를 확인하세요."
        n["insight"]=base

def validate_insights(d):
    for n in d["news"]:
        x=n.get("insight")
        if x is None:continue # backwards compatibility for fixture and previous schema
        topic=n.get("context",{}).get("topic")
        if x.get("method")!=METHOD or x.get("observations")!=observations(d,topic):
            raise ValueError("insight source mismatch")
        if topic in RULES:
            if tuple(x.get(k) for k in ("condition","chain","korea","counter","check"))!=RULES[topic]:
                raise ValueError("insight conditional template mismatch")
        elif any(k in x for k in ("condition","chain","korea","counter")):
            raise ValueError("unsupported topic inference")
