"""Small manually verified learning catalog, not an investable universe or recommendations."""
from urllib.parse import urlencode

DART="https://dart.fss.or.kr/dsab001/main.do"
CATALOG=[
 ("005930","삼성전자","반도체·전자","https://www.samsung.com/sec/ir/stock-information/listing-info/","반도체 수요·가격, 수출규제, 환율, 설비투자"),
 ("000660","SK하이닉스","반도체","https://www.skhynix.com/ir/UI-FR-IR03/","메모리 수요·가격, 수출규제, 설비투자"),
 ("005380","현대차","자동차","https://kind.krx.co.kr/external/2026/04/08/000881/20260408002703/00634.htm","지역별 판매량, 관세, 환율, 부품비"),
 ("105560","KB금융","금융","https://www.kbfg.com/kor/ir/disclosure/adhoc/1208261_6122.htm","순이자마진, 대손비용, 자본비율"),
 ("003490","대한항공","항공","https://kind.krx.co.kr/external/2026/06/19/000749/20260619001483/00634.htm","항공유 비용, 외화부채, 여객·화물 수요"),
 ("010950","S-Oil","정유","https://kind.krx.co.kr/external/2024/01/08/000327/20240108001128/00637.htm","정제마진, 원유 조달비, 재고 평가손익"),
 ("005490","POSCO홀딩스","철강·소재 지주","https://kind.krx.co.kr/external/2026/07/16/001006/20260716000769/00634.htm","철강 수요, 원료비, 무역규제, 자회사 실적"),
]
# Each pair is a general conditional business mechanism, not a news-specific impact.
RULES={
 "금리·통화정책":{
  "105560":("예대마진 확대 또는 신용위험 완화 가능","조달비용·대손비용 증가 또는 마진 축소 가능"),
  "005380":("금융비용 하락 시 할부 수요 개선 가능","금융비용 상승 시 소비·할부 수요 약화 가능")},
 "무역·통상":{
  "005930":("무역장벽 완화 시 시장 접근 개선 가능","수출규제·관세 강화 시 판매·공급망 부담 가능"),
  "000660":("규제 완화 시 고객 접근 개선 가능","규제 강화 시 출하·투자 제약 가능"),
  "005380":("관세 완화 시 판매가격 경쟁력 개선 가능","관세 강화 시 현지 판매비용 증가 가능"),
  "005490":("무역장벽 완화 시 수출 기회 확대 가능","관세·수입규제 강화 시 판매 제약 가능")},
 "환율·외환":{
  "005930":("외화 매출의 원화 환산액 증가 가능","외화 조달비·환헤지 비용 증가 가능"),
  "005380":("외화 매출의 원화 환산액 증가 가능","외화 원재료·현지 비용 증가 가능"),
  "003490":("원화 강세 시 외화 연료비·부채 부담 완화 가능","원화 약세 시 외화 비용 부담 증가 가능")},
 "에너지·원자재":{
  "003490":("항공유 가격 하락 시 연료비 부담 완화 가능","항공유 가격 상승 시 연료비 부담 증가 가능"),
  "010950":("정제마진 확대 시 수익성 개선 가능","정제마진 축소·재고 손실 시 수익성 악화 가능"),
  "005490":("원료비 하락 시 제조원가 완화 가능","원료비 상승 시 제조원가 부담 증가 가능")},
 "성장·경기":{
  "005380":("소비 회복 시 차량 수요 개선 가능","경기 둔화 시 차량 수요 약화 가능"),
  "005490":("건설·제조 수요 회복 시 철강 수요 개선 가능","경기 둔화 시 철강 수요 약화 가능")},
 "물가·고용":{
  "005380":("실질소득 개선 시 소비 여력 증가 가능","물가·금융비용 증가 시 소비 여력 감소 가능"),
  "105560":("고용 개선 시 차주의 상환능력 개선 가능","고용 악화 시 연체·신용비용 증가 가능")},
 "산업·기술":{
  "005930":("제품 수요 증가 시 사업 기회 확대 가능","설비투자 비용·경쟁 심화 부담 가능"),
  "000660":("메모리 수요 증가 시 사업 기회 확대 가능","공급 과잉·투자비용 증가 부담 가능")},
}

def catalog():
    return [{"code":code,"name":name,"sector":sector,"evidenceUrl":url,"check":check,
             "verifiedOn":"2026-12-12","dartUrl":DART+"?"+urlencode({"autoSearch":"true","textCrpNm":code})}
            for code,name,sector,url,check in CATALOG]

def company_links(news):
    companies={c["code"]:c for c in catalog()}
    rows=[]
    for n in news:
        if n.get("status")!="ok":
            continue
        topic=n.get("context",{}).get("topic")
        if not topic:
            continue
        for code,(positive,negative) in RULES.get(topic,{}).items():
            if code not in companies:
                continue
            rows.append({"code":code,"topic":topic,"title":n["title"],"url":n["url"],
                "positiveIf":positive,"negativeIf":negative,
                "method":"주제별 일반 사업 경로 · 기사에서 기업을 직접 언급했거나 영향이 확정된 것은 아님"})
    return rows[:30]
