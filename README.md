# JOAN ECONOMY v0.6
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
