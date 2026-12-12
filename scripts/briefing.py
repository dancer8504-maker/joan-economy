"""Deterministic topic ranking and educational context. No generated news claims."""
import re

TOPICS = [
    ("금리·통화정책", 9, r"기준\s*금리|금리\s*(?:인상|인하|동결|결정|전망)|연준|FOMC|중앙은행|금통위|interest rates?|rate (?:cut|hike|decision)|federal reserve|central bank|monetary policy",
     "기준금리", "중앙은행이 금융시장에 영향을 주는 정책금리입니다. 대출 이자와 저축 금리에도 영향을 줄 수 있습니다.",
     "금리가 달라지면 가계 이자 부담과 기업의 자금 조달 비용이 달라질 수 있습니다.",
     "은행·보험·건설", "금리 변동에 따라 이자 수익, 조달 비용, 주택 수요가 서로 다르게 반응할 수 있습니다."),
    ("물가·고용", 8, r"소비자\s*물가|인플레이션|생산자\s*물가|실업률|고용\s*(?:지표|보고서|시장)|비농업|inflation|consumer prices?|payrolls?|unemployment",
     "인플레이션", "상품과 서비스의 전반적인 가격이 오르는 현상입니다. 같은 돈으로 살 수 있는 양이 줄어들 수 있습니다.",
     "물가와 고용은 중앙은행의 금리 판단에 중요한 자료입니다.",
     "유통·소비재", "물가와 임금 변동에 따라 소비 여력과 기업 원가가 달라질 수 있습니다."),
    ("성장·경기", 8, r"경제\s*성장|성장률|국내총생산|경기\s*(?:침체|회복|전망)|GDP|economic growth|recession|manufacturing PMI|purchasing managers",
     "GDP", "일정 기간 한 나라 안에서 생산된 최종 재화와 서비스의 가치를 합친 지표입니다.",
     "성장률은 경제활동이 얼마나 늘거나 줄었는지 보는 지표 중 하나입니다.",
     "경기민감 제조업·운송", "경제활동 변화가 주문량과 운송 수요에 영향을 줄 수 있습니다."),
    ("무역·통상", 8, r"관세|무역\s*(?:전쟁|협정|수지|적자|흑자)|수출입|수출\s*(?:증가|감소|규제|실적)|tariffs?|trade (?:war|deal|deficit|surplus)|export controls?",
     "관세", "국경을 넘어 들어오는 상품에 부과하는 세금입니다.",
     "관세나 무역규칙의 변화는 수출입 비용과 공급망에 영향을 줄 수 있습니다.",
     "자동차·반도체·철강", "수출 비중, 생산지역, 부품 조달 구조에 따라 영향이 다를 수 있습니다."),
    ("환율·외환", 7, r"환율|원화\s*(?:강세|약세)|달러\s*(?:강세|약세)|엔화\s*(?:강세|약세)|exchange rates?|currency (?:weakens|strengthens)|dollar (?:rises|falls)",
     "환율", "한 나라의 돈을 다른 나라의 돈으로 바꿀 때 적용되는 가격입니다.",
     "원화 기준 환율은 해외 상품 구입 비용과 수출 대금의 원화 환산액에 영향을 줍니다.",
     "수출 제조업·항공", "수출 대금과 수입 원재료 비용, 외화 부채가 동시에 영향을 받을 수 있습니다."),
    ("에너지·원자재", 7, r"국제\s*유가|원유|브렌트|WTI|천연가스|OPEC|oil prices?|crude oil|natural gas",
     "원유", "정제해서 휘발유, 경유, 화학제품 등의 원료로 사용하는 석유입니다.",
     "원유 가격은 연료비와 물류비, 일부 제조 원가에 영향을 줄 수 있습니다.",
     "정유·화학·항공·운송", "판매가격과 원가, 재고 가치가 달라져 기업별 영향은 다를 수 있습니다."),
    ("금융시장", 6, r"코스피|코스닥|나스닥|S&P\s*500|증시|국채\s*금리|stock market|bond yields?|wall street|nasdaq",
     "주가지수", "여러 주식 가격의 움직임을 일정한 기준으로 묶어 보여 주는 숫자입니다.",
     "지수는 시장 전체의 흐름을 보는 데 도움이 되지만 개별 기업의 성과를 보장하지 않습니다.",
     "증권·자산운용", "거래량과 자산가격 변동이 사업 실적에 영향을 줄 수 있습니다."),
    ("산업·기술", 5, r"반도체|인공지능|공급망|배터리|전기차|semiconductors?|artificial intelligence|supply chain|electric vehicles?",
     "공급망", "원재료부터 제조, 운송, 판매까지 상품이 만들어져 전달되는 과정입니다.",
     "산업의 공급망과 투자 변화는 생산과 고용에 영향을 줄 수 있습니다.",
     "반도체·자동차·부품", "기술 투자와 공급망 변화에 대한 기업별 노출 정도를 확인할 필요가 있습니다."),
]

def context(item):
    title=item.get("title","")
    matches=[t for t in TOPICS if re.search(t[2],title,re.I)]
    if not matches:
        return {"topic":"기타 경제","score":0,"why":"경제 전문 출처의 최근 기사입니다. 중요도와 구체적인 영향은 원문 확인이 필요합니다.",
                "method":"제목 기반 분류 · 기사 본문 미검증"}
    name,score,_,term,definition,why,industry,impact=matches[0]
    return {"topic":name,"score":score,"term":term,"definition":definition,"why":why,
            "industry":industry,"industryContext":impact,
            "method":"제목 키워드 분류 및 일반 경제원리 · 기사 요약·사실검증 아님"}

def select(items, limit=5):
    # Keep actual article titles unchanged. Rank fresh articles first.
    enriched=[dict(n,context=context(n)) for n in items]
    def key(n):
        return (n.get("status")=="ok",n["context"]["score"],
                n.get("language")=="ko",n.get("publishedAt",""))
    ranked=sorted(enriched,key=key,reverse=True)
    chosen=[]
    used_topics=set()
    for fresh in (True,False):
        group=[n for n in ranked if (n.get("status")=="ok")==fresh]
        for diversify in (True,False):
            for n in group:
                if len(chosen)>=limit:
                    return chosen
                if n in chosen:
                    continue
                topic=n["context"]["topic"]
                if diversify and (topic in used_topics or topic=="기타 경제"):
                    continue
                chosen.append(n)
                used_topics.add(topic)
    return chosen

def glossary():
    return [{"term":t[3],"definition":t[4],"topic":t[0]} for t in TOPICS]
