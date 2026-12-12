# JOAN ECONOMY v0.2
개인 비영리 경제정보 PWA. 무료 소스, Python 표준 라이브러리.

- 기존 5개 탭, 5분마다 화면 새로고침, 4시간마다 서버 수집(기존 일정) 유지.
- 12개 지표 슬롯. 기본 수집: FRED 정부 통계 5개, 한국주식데이터 2개(비영리), XAU Daily 금 선물 1개. S&P500/NASDAQ/Nikkei는 권리 확보 후 Repository variable JOAN_LICENSED_FRED에 허용된 시리즈 코드(SP500,NASDAQCOM,NIKKEI225)를 설정. 상하이종합은 배포 허용 HTTPS CSV(date,close) 출처를 secret JOAN_SHANGHAI_CSV로 설정. 승인되지 않은 데이터는 수집하지 않음. 실시간 아님. 데이터 출처 및 이용조건 확인: https://fred.stlouisfed.org/legal/ , https://aikstockdata.com/en , https://xaudaily.com/en/data/ .
- 뉴스 제목/링크만 수집, 최신 기사 우선 및 동일 최신도에서 한국어 제목 우선. 기존 영문 원문 보존. 유사 제목 및 수치 일치 후보는 출처별 링크 제공하며 사실검증·독립취재 완료로 표시하지 않음. RSS 권리는 출처별 조건 준수(개인 비영리 전용, 상업 이용 금지). 번역/AI 분석 미구현.
- 장애 시 종전 값과 기준일 유지, 출처별 오류/지연 표시. 뉴스 최대 7일 보존.
- 실데이터 검증: PR의 live-smoke 작업은 임시 파일만 생성하고 실제 출처별 결과와 기준일을 기록한다. 배포 및 운영 데이터 수정 없음. 미설정 4개는 공식 링크로 직접 조회 가능.
- 테스트: python3 -m unittest discover -s tests -v. 배포 시 PNG 아이콘 생성. Chrome 홈 화면 추가 / 설치.
