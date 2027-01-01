# JOAN ECONOMY v1.0
개인 비영리 경제정보 PWA. 무료 소스, Python 표준 라이브러리.

- 기존 5개 탭, 5분마다 화면 새로고침, 4시간마다 서버 수집(기존 일정) 유지.
- 12개 지표 슬롯. 기본 수집: ECB 교차환율 2개, 미 재무부 금리 1개, EIA 현물유가 2개 (실패 시 FRED), XAU Daily 금 선물 1개. 코스피·코스닥은 원천 KRX의 공개 재배포 제한과 중간 제공자 조건이 상충하여 JOAN_KRX_PERMISSION=confirmed 설정 전 비활성화. 공식 확인: https://www.data.go.kr/en/data/15094807/openapi.do . S&P500/NASDAQ/Nikkei는 권리 확보 후 Repository variable JOAN_LICENSED_FRED에 허용된 시리즈 코드(SP500,NASDAQCOM,NIKKEI225)를 설정. 상하이종합은 배포 허용 HTTPS CSV(date,close) 출처를 secret JOAN_SHANGHAI_CSV로 설정. 승인되지 않은 데이터는 수집하지 않음. 실시간 아님. 데이터 출처 및 이용조건 확인: https://fred.stlouisfed.org/legal/ , https://aikstockdata.com/en , https://xaudaily.com/en/data/ .
- 뉴스 제목/링크만 수집, 최신 기사 우선 및 동일 최신도에서 한국어 제목 우선. 기존 영문 원문 보존. 유사 제목 및 수치 일치 후보는 출처별 링크 제공하며 사실검증·독립취재 완료로 표시하지 않음. RSS 권리는 출처별 조건 준수(개인 비영리 전용, 상업 이용 금지). 번역/AI 분석 미구현.
- 장애 시 종전 값과 기준일 유지, 출처별 오류/지연 표시. 뉴스 최대 7일 보존.
- ECB 환율은 EUR 기준 교차 계산으로 FRED 관측 시점과 다를 수 있다. EIA 유가는 주간 공개되는 일별 현물이며 실시간 선물이 아니다. 이용조건: https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html , https://www.eia.gov/about/copyrights_reuse.php .
- 실데이터 검증: PR의 live-smoke 작업은 임시 파일만 생성하고 실제 출처별 결과와 기준일을 기록한다. 배포 및 운영 데이터 수정 없음. 미설정 6개는 공식 링크로 직접 조회 가능.
- 테스트: python3 -m unittest discover -s tests -v. 배포 시 PNG 아이콘 생성. Chrome 홈 화면 추가 / 설치.

- v0.3: 제목 기반 주제 중요도·다양성 선별, 일반 경제원리 설명, 경제용어 8개, 관련 산업의 일반 영향 경로, 일별 브리핑 14일. 실제 뉴스 요약·번역·사실확인은 미구현이며 원문과 구분한다.
- 루트에 PNG 아이콘을 저장하여 브랜치 기반 Pages 배포에서도 설치 파일 제공. main 코드 변경 시 자동 갱신 작업 실행. PR 실데이터 검증은 기존 스냅샷의 복사본에서 실행.

- v0.4: 7/30/90일 범위 내 실제 관측점 그래프, 원시 관측일/값, 변화율(%)/금리 변화(%p). 휴장·결측일 값 생성 없음. 지표별 자동 스케일, 서로 다른 출처/단위/산식 혼합 금지. 공개 허용 지표만 최대 90일 저장. 90일 버튼은 범위이며 데이터 소스에 따라 관측점 수가 다름. KRX/S&P 등의 원천 재배포 제한은 유지: https://www.data.go.kr/data/15094807/openapi.do , https://fred.stlouisfed.org/series/SP500 .

- v0.5: 최근 7일 제목 유사 사건 후보, URL 추적 파라미터 제거, 동일 사건 후보 TOP5 중복 방지, 출처 그룹·신규 관측·보도시간·수치/방향 표현 차이 표시. 48시간 이내 고유 제목 또는 높은 토큰 유사성만 묶고 연쇄 확장 금지. 최대 60개 후보/후보당 12개 원문 링크. 동일 사건/독립 보도/긴급 사실 확정 또는 새로운 사실 감지는 아님. 신규 관측은 직전 저장 후보 내 URL 기준이며 상한 밖 기사는 재등장할 수 있음.

- 엄격 사건 후보가 없을 때도 최근 24시간 경제 주제별 보도 흐름 제공. 주제별 그룹은 동일 사건이 아님을 명시.

- v0.6: 공식 IR·KRX 공시로 회사명과 종목코드를 확인한 교육용 초기 기업 7개. 주제별 조건부 사업 영향 경로, DART 검색, 기기별 로컬 관심목록. 시세·종목 추천·예측 없음. 기사에서 기업 직접 언급 또는 실제 수혜를 확인한 것이 아님. 목록은 수동 갱신. 검증: Node DOM 모형 테스트(실제 브라우저·PWA 설치 시험 아님), 기존 Python 및 실데이터 검사.

- v0.7: BLS 공식 ICS, BEA 연도별 발표표, BOK 연도별 공표표를 독립 수집. 한국시간 변환, 일정 변경/미조회 및 출처 오류 표시, 이전 일정 보존. 현 연도만 자동 수집(연말에는 다음 해 직접 확인). 실제 발표 수치/이전 수치 및 FOMC 자동 수집은 미구현(공식 링크). 최근 4시간 긴급 표현 후보만 제공하며 실제 긴급성 검증/푸시 아님.

- BLS ICS 연결 실패 시 공식 월별 목록으로 대체 수집 시도. 대체 경로는 현재 월 범위만 지원하며 다음 달 일정 누락 가능. BEA 연도 경로가 빈 표를 반환하는 문제를 현재 연도 전체 일정 페이지로 수정.

- v0.8: 연준 FOMC 공식 성명 직접 확인 및 목표금리 범위 추출, 제목 내 전망/발언 표현 분류, 주제별 공식 원문 링크. 언론 기사 본문 요약/번역 및 독립 사실검증은 아직 미구현. 연준 이용조건 https://www.federalreserve.gov/disclaimer.htm .
- v0.9: 일시 연결 오류 1회 재시도, 출처별 연속 실패/복구 표시, 데이터 형식·최신값·권한·날짜 검증 후 원자적 저장. 개별 장애는 이전 정상값 보존, 구조 오류는 게시 중단.
- v1.0: 기존 메뉴·PWA·관심종목·시장추세·뉴스·경제 일정 통합. 여섯 지수의 공개 재배포 허가 및 BLS 연결, 실제 휴대폰 설치, 언론 본문 검증은 별도 미완료 과제. 개인용 무료 정보 서비스이며 실시간 투자 서비스가 아님.

- v1.0.1 (데이터 스키마 1.0 유지): 홈에 5분 뉴스 브리핑 우선 표시, 손상된 중첩 JSON 및 자격증명 포함 URL 차단, 화면 생성 실패 시 이전 스냅샷 복구. PR에서 실제 Chromium 로컬 페이지 동작 검사 추가. 실기기 설치/오프라인 전환/공개 URL 시험은 별도 필요.

- v1.0.2 독립 감사 대응: 날짜 비교·손상 메모리 복구·일정 스냅샷 기준·차트 UTC 날짜·관측 유형 표시·캐시 상태 구분·복수 기사 후보 우선·쉼표 정규화·UTF-16 DTD 차단·중복 URL 방어. 일정 장애 시 7일 필터는 기존 구현에 이미 존재하여 회귀 테스트로 확인. 정상적인 부분 RSS 파싱도 기존 구현 유지. 동일 사건 미탐 및 공식 기사 검증 미완료. 기업 연결은 기존 TOP5 범위 유지.

- v1.1: BLS 공개 API v1(키 불필요)에서 CPI-U 비계절조정 전년비, 계절조정 실업률, 비농업 고용 전월 증감 세 가지를 독립 수집. 월별 관측값/이전 월 비교이며 뉴스 기사 검증·발표일 매핑·예상값 아님. 정확한 비교 월이 없으면 산출 금지, 기존 값 보존 및 기준 월 지연 표시. BLS 공공 데이터 저작권 정책 https://www.bls.gov/opub/copyright-information.htm 및 API https://www.bls.gov/developers/api_signature.htm .

- v1.2: 전용 속보 후보 수집 15분 간격(매시 07/22/37/52분 KST), 전체 갱신 4시간 유지. GitHub 스케줄은 지연/누락 가능. 8개 기존 피드 제목의 경제 사건 규칙, 전망 표현 제외, 동일 URL/동일 제목 중복 제거, 24시간 보존, 출처별 상태/45분 지연 경고, 홈 상단 관심 주제 필터. 웹 열려 있는 동안 1분마다 전용 피드 조회. 확정 속보/사실검증/실시간 푸시 아님. 단일 워크플로 동시 실행 제한으로 메인 데이터와 충돌 완화.

- v1.3: 월간 공식 통계 실제 관측값·이전 월·시장 예상치 미확보 명시, 인접 월만 차이 계산(%p/천 명), 최대 12개월 관측 이력(누락월 보간 없음), 동일 기준 월 저장값 정정 후보, 초보자 해설. 공식 발표 시점과 시장 컨센서스는 미연결. 미확보 통계가 정상화될 때 null 기준 월 비교 오류 수정. 속보·기존 앱 기능 유지.

- v1.4: 한국 연간 실질 GDP 성장률, 소비자물가 상승률, GDP 대비 상품·서비스 수출 비중. World Bank WDI 개별 지표 페이지에 CC BY 4.0 표시 확인(2026-12-12), 제공기관·조회일·원본 링크 명시. 연간 자료(월간/분기 발표·실시간 아님), 최대 10년 실제 관측 기록, 이전 연도 비교 및 실패 시 보존. 한국은행 ECOS/KOSIS/e-나라지표 공식 링크, 월간 API/주가지수 권한 미확보. OECD SDMX 직접 연결은 응답 및 제3자 이용조건 미확인으로 보류. https://www.worldbank.org/ext/en/legal/terms-conditions/datasets .

- v1.5: 핵심 뉴스의 8개 주제별 조건부 경제 영향 경로, 한국 경제, 반대 변수, 확인 사항 및 관련 정상 수집 관측값. 원자료의 값·기간·단위·출처를 같은 스냅샷에서 복사하고 게시 전 일치 검증. 기사의 실제 사건·원인·결과나 본문 요약이 아니며, 관련 지표가 기사 주장을 입증하지 않음. 미설정/지연/오류 지표는 연계에서 제외. 기사 원문 분석·독립 사실검증은 여전히 미완료.

- v1.6: 최근 7일 이내 기존 수집 제목의 검색 색인(출처당 150건, 전체 최대 1200건), 주제 및 제목 언급 지역 필터, 최근 24시간 정상 수집 필터, 20건씩 표시. 기기 로컬 기사 저장 최대 100건, 원문 저장/전문 검색 아님. 색인 출처와 스냅샷 일치 검증. 서버 추가 데이터 수집/비용 없음.

- v1.7: 8개 분야 104개 자체 작성 경제용어와 가상의 설명용 사례, 검색·분야 필터·뉴스별 최대 3개 용어 연결, 3지선다 퀴즈 및 용어별 학습 완료/정답 기록(기기 로컬 저장). 일반 경제교육이며 기사 본문 검증·투자 권고 아님. 5개 메뉴 유지. 별도 외부 API 없음.

- v1.7.1: 기존 104개 용어의 ID 유지, 『돈의 속성』 금융문해력 추천 목록을 공개 독후기에서 확인한 뒤 참고하여 필수 96개 및 전체 186개로 구성. 원저 책 본문과 직접 대조하지 않았으며 한국은행이 선정한 필수 목록도 아님. 정의와 사례는 자체 작성. 한국은행 2026-01-29 경제금융용어 800선 공식 링크, 필수 우선 학습/퀴즈와 전체 전환. 참고: https://naa0.tistory.com/409 ; https://rbphi.tistory.com/entry/%EA%B2%BD%EC%A0%9C%EA%B8%88%EC%9C%B5%EC%9A%A9%EC%96%B4-700%EC%84%A0-1 .

- v1.8 SCHOOL: v1.7.1 필수 96개·전체 186개 용어와 기존 ID/학습 기록을 그대로 유지. 필수 용어 우선 하루 5개, 뉴스 1건, 판단 문제 1개 학습 권장. 자체 상황 문제 8개(경제지표·금리/환율·기업 재무·정보 판단·위험·현금흐름), 오답 복습 및 로컬 기록, 한국은행 800선 공식 링크. 8단계 학습 로드맵은 전체 강의 완성이 아닌 기초 구현. 책·한국은행 자료 전문 복제 아님. 테마·백업 후속 과제.

- v1.8.1: 시스템/밝게/어둡게, 글자 3단계, 모바일 터치 영역 및 안전영역 개선. 관심종목·저장 기사·용어 학습/퀴즈·상황 문제 기록 JSON 내보내기와 기존 기록 보존 합치기(삭제/덮어쓰기 없음). 입력 형식·개수·URL 검증, 저장 실패 시 복구 시도. LocalStorage 다중 키의 완전한 원자성은 보장하지 않음. 복사·붙여넣기 및 브라우저 파일 기능, APK 파일 선택/저장 실기기 미검증. 속보 24시간 만료는 현재 시각도 반영. 별도 서버 전송 없음.

- v1.8.2: 실제 속보 수집 완료 영수증(최대 7일/1000개), 예약·코드 변경·수동 및 전체/전용 구분, 최근 최대 48시간 완료 구간의 관측 확인율(2개 이상 정상 출처, 매시 07/22/37/52분), 공백·최장 연속 공백·최근 유효 수집·실행 링크. 명목 예약 시각별 누락/지연이나 배포 성공률을 추정하지 않음. 수집 완료 후 배포 실패는 GitHub 실행 기록으로 별도 확인. PR과 운영 동시 실행 그룹 분리, 운영 큐 최대 100개 대기 및 실행 시점 main checkout으로 충돌 완화. 플랫폼 예약 지연/누락 자체는 통제 불가. 무인 48시간/7일 검증은 별도 필요. 기존 배포 경로 유지(설정 API 접근 미확인). 

- v1.8.2.1 UI: compact three-headline/four-market home, five primary destinations (홈/뉴스/시장/공부/더보기), news subviews and separate school, all 12 market rows with expandable source/trend, settings in slim header, responsive light/dark visual system, preserve open details and focused fields during changed snapshots, skip unchanged refresh. Existing data and backup keys unchanged. APK native toolbar/notifications not modified.

- v1.8.2.2: market subviews (시장지표/경제통계/국내 기업), first current breaking candidate preview with source/status, no duplicate news title in expanded analysis, live monitor panel refresh, theme-color synchronization and normal/XL light/dark layout checks at requested 360/412/1280 widths (actual browser viewport recorded). Underlying collection and local record keys unchanged. UI only; alert severity redesign remains separate.

- Layout verification uses exact-width 360px/412px same-origin frames because headless Chromium enforces a 500px minimum top-level viewport, plus 1280px desktop. Assert the measured viewport, not the requested window size; device hardware, Android WebView and visual taste still require manual verification.

- v1.8.2.3 투자 연구: local-only paste of tab-separated permitted securities data (1–5000 unique KOSPI/KOSDAQ rows), explicit 6-condition heuristic with positive profits/cash, exclusion of missing/stale/risk/financial-specialist rows, source and period shown; not a verified return model, no automatic full-market dataset or recommendations until licensing and data access validated. Real-estate official links and user-entered unit price, total investment, rental cash flow and +2%p rate stress calculator. No storage or transmission of inputs, no fabricated price. Keep navigation and other data unchanged.

- v1.8.2.4: optional MOLIT apartment/land/industrial reported sales pilot for five Ulsan districts (two months at least 30 days past month-end, daily attempt, bounded pagination, cancelled records excluded). Only regional aggregate counts and apartment median manwon/m² (>=5 valid samples, no invalid prices) published. No individual addresses/transactions or credentials. Official API access required for all three services; set decoded key in GitHub Actions secret JOAN_MOLIT_KEY (never in JS, JSON, commits or chats). Without key show unconfigured, no fake figures. On source failure keep only same period previous observation, flagged; no claim of final totals or price index. KRX listing/quote redistribution remains rights-gated (public portal license type 4); OpenDART access and whole-universe investment research still pending. Tests use synthetic XML, not proof of live API schema/credentials.

- v1.8.2.5: keyless national R-ONE public headline statistics, one fetch/day, 8 explicit survey/period/metric patterns, conflict and future-period checks, older/failed data flagged, source attribution and terms link. Separate from MOLIT district contract aggregates; no inference about individual asset prices. Live integration requires >=6 actual current observations before merge. DART source probe PR #26 verified 2026 Q3 archive names but the ZIP endpoint returned an HTML error page, including with a normal session cookie; no stock recommendation claims. Official API credentials or a verified bulk source are still required. No paid APIs.

- v1.8.2.6: official OpenDART periodic filing cohort (Y/K, standard calendar quarter, final reports, bounded 60-day search windows), batched major accounts up to 100 corp codes; exact receipt, currency, period, basis, cumulative current/previous period and duplicate checks; deterministic quality filter, not buy recommendation or current listing coverage. Requires a user-issued key in GitHub Actions secret JOAN_DART_KEY and confirmation of published derived-data use in repository variable JOAN_DART_PUBLICATION=confirmed; no key in client or logs. Up to 180 requests and 180s per collection attempt, once per 7 days or new period; insufficient coverage/failure no candidates. First authenticated live gate and independent source cross-check still required. Cash flow, current market status, prices, industry filters, full-market denominator and backtest NOT included. No fee.

- v1.8.2.7: authenticated sample corrected exact account labels 당기순이익(손실), 영업이익(손실); matching duplicate values allowed, conflicts excluded. Quarantine inconsistent receipt/date companies rather than abort entire discovery, without falling back to an older filing. Actual diagnostic run 48984946033: 10/10 firms parsed, 1 meets research filter. Not a full cohort test. Existing 180-second scan budget likely insufficient; publication remains gated and bulk production scanning requires separate design and authenticated validation. No secrets or company sample payload added to main.

- v1.8.2.8: isolate long-running DART scan from the shared news/market/breaking lock; daily 10:17 KST scheduled check plus manual dispatch, skip successful data <7 days, retry errors next day. Batches of 50, max two concurrent, shared 180-call/3900-second budget, 45-second per request timeout. Only short publish job uses shared main concurrency group; verifies compatible source, validates result, merges only dartScreen with fresh main, normal update preserves or clears approved result without fetching DART. Publication gate remains OFF unless repository owner verifies intended use and sets JOAN_DART_PUBLICATION=confirmed. No new private data published by PR. Require at least 50% evaluation within each market and 100 total evaluated; exact unrounded financial thresholds. Those are conservative engineering filters, not verified returns or whole listing coverage. Full authenticated cohort and isolated publish workflow remain unverified until actual runs complete. OpenDART terms https://opendart.fss.or.kr/intro/terms.do (articles 7, 10, 16, 19, 23); source attribution, no key sharing, derived public use subject to applicable terms/law, not blanket rights for underlying raw content.

- v1.8.2.9: retain ALL qualifying firms instead of market-specific first 20, schema v2 with exact row and per-market coverage counts, searchable by name/code, filter market, sort explicitly by individual ratios, paginate 10 rows; not a performance ranking. Version 1 cached snapshots remain readable by the new UI, while the server requests a fresh scan rather than reusing incomplete old results. DART workflow additionally triggers on main pushes affecting its collector/job/workflow only (no recursive data commits). Publication gate unchanged. Actual first approved scan must pass new unrounded and per-market gates. Prior isolated audit 2537 firms, 2377 evaluable, 350 qualified under previous criteria, not a production result. No new price or trading-status data, independent source cross-check still required.


- v1.9.0 reference-price pilot: uses latest valid same-complex/exact-area monthly median from up to 12 comparison months; if latest month lacks a median, clearly identifies prior month and age. If none, uses at least two distinct areas within 10% in the same exact complex, observed in the last three calendar comparison months, converted linearly by area. Range is the min/max of converted observations, NOT a calibrated prediction interval. No estimate if latest district month failed or evidence is insufficient. No raw small-sample publication, extra API, district-wide price extrapolation, floor adjustment, or current market forecast. Retrospective audit (2026-12-13 20:42 KST snapshot, 2025-11–2026-10, 2,490 groups): 66 latest valid medians, 398 older same-area references, 6 proxy references, 2,020 unavailable. Historical holdout months 2026-07–10 using earlier observations: recent same-area reference (1–5 months) 159 comparisons, MAPE 4.87%; older (6–11 months) 36 comparisons, MAPE 5.50%. Revised historical records, selected months with >=3 transactions, repeated groups; not a true vintage backtest or calibrated confidence rating. Same-complex proxy holdout only 1 case, insufficient to validate; no confidence claim. A district matched-group adjustment candidate with >=8 other complexes worsened development MAPE (3.63% to 3.78%, 195 comparable cases) and provided no eligible latest-month missing targets, so not adopted. Coverage improvement requires independently reviewed multi-month pooled aggregate collection; no weakening of minimum-sample policy.


- v1.9.1 pooled transaction reference pilot: exact same district, dong, lot, name, build year and declared area; shortest eligible trailing 3/6/12 completed comparison months with >=5 valid prices, >=2 transaction months, no invalid prices within the selected period. Computes the actual pooled median directly from transient API records, not a median/average of monthly medians. Cancellation excluded, no individual records written or logged. One aggregate per group, separate from current-market estimate; prefer latest monthly observed median, then pooled reference unless a newer same-area observation exists. Five districts refreshed weekly, failed districts retried after one day, 60 district-month queries maximum per batch (up to 300 pages; request-start deadline 120 s, in-flight requests may finish later). Failed region preserves same-period prior aggregate but UI excludes stale/failed data; no key means unavailable. Existing monthly collection stays intact. Actual 2026-12-13 22:12 snapshot counts imply 873 groups eligible (97/258/518 shortest 3/6/12 months), 425 newly covered, combined 895/2490 (35.9%), versus 470/2490 (18.9%). Eligibility only, not actual fetched pooled prices or deployment evidence; authenticated collection, API quota headroom, runtime and actual coverage still need verification. No new paid API. No predictive confidence or price-change inference from overlapping aggregate windows.
