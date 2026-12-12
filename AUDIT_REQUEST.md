# JOAN ECONOMY v1.0.1 — 독립 AI 감사 의뢰서
기준: 2026-12-12 13:48 KST / 원본 웹 커밋 ff83a4025cebd23c139d134e18e909beb04389b6
목적: 세계경제를 중학생도 이해할 수 있도록 제공하는 개인 비영리 경제정보 앱. 추가 지출 0원, 유료 API 금지, Work 모드 금지. 기존 정상 기능 보호. 독립 검증 우선.

## 검증된 상태와 미완료
- 웹 v1.0.1 실제 배포 성공 (Actions 48932741032), 데이터 스키마 1.0.
- 76 Python 테스트, Node DOM 모형 및 로컬 Chromium 테스트 통과 (48932630253). 실제 스마트폰 설치·장기 운영은 미검증.
- 시장 12개 슬롯 중 6개 수집, 384 과거 관측점. 나머지 6개 지수는 권리/출처 미설정. 실시간 시세 아님.
- 뉴스 8/8 출처 연결, 핵심 기사 최대 5건. 제목 기반 순위·주제 설명·용어 사전 8개. 원문 전체 요약/번역이나 독립 사실검증 아님.
- 사건 후보 60개, 실제 복수 기사 묶음 0개. 같은 주제와 같은 사건 구분. 긴급 표현은 푸시나 실제 긴급성 확인이 아님.
- 경제 일정 15건, BOK/BEA 수집, BLS 연결 오류. 실제값/이전값/예상값 비교 미구현.
- 국내 교육용 기업 7개, 조건부 영향 경로. 추천·주가 예측 아님. 관심종목 로컬 저장.
- FOMC 공식 성명 2개, 정책금리 목표범위 추출. 언론 기사 검증과 별개.
- Android는 HTTPS 웹앱을 보여주는 네이티브 WebView 래퍼. 웹 업데이트 자동 반영. 서버에서 데이터 수집, 앱은 자체 수집하지 않음. Android 오프라인/실기기/장기 동작 미검증. 테스트 서명은 장래 업데이트 호환 보장 없음.

## 독립 감사 요청 (칭찬/기능 수치보다 근거)
1. 소스 전체 및 테스트를 읽고 P0(오정보·보안·데이터 손실), P1(핵심 기능), P2(편의성)으로 분류. 파일·행·재현 조건·수정안 제시.
2. 실제 데이터 원천 및 날짜, 단위, 재배포 허용 여부, 지표 정의(FRED/ECB/EIA/금) 재검증. 무료 조회와 공개 재배포를 구분. 합법적 대안 조사.
3. 뉴스 RSS 이용조건, 유사도 오탐/미탐, 동일 통신사 전재, 전망/사실 구분, 쉬운 한국어 원문 요약의 현실적 무비용 방법 검토.
4. 장애·빈 응답·낡은 자료·부분 성공·정정·중복·미래 날짜·DST·연말 일정·동시 갱신에서 보존/복구 및 게시 차단 검증.
5. quality.py, update.py, calendar_data.py, evidence.py, stories.py, trends.py, index.html, sw.js, GitHub Actions 및 Android WebView 보안/서명/권한 점검.
6. 자동 테스트가 실제 문제를 검출하는지 반례를 만들어 검증. 테스트 통과만으로 품질 보증 금지. 새 데이터와 기존 데이터 비교.
7. 외부 확인 불가능한 사항은 미확인으로 표시하고, 추측 금지. 출처 및 재현 로그 첨부.
8. 개선 사항은 기존 정상 동작을 보존하며 우선순위·실행 비용·수정 난이도·검증 조건과 함께 제안. 직접 변경하지 말고 감사 보고서 제출.
9. 종합 판정: 운영 유지 / 조건부 유지 / 중단 중 선택. 0원 제약에서 당장 해야 할 개선 3개 우선 선정.
실행: python3 -m unittest discover -s tests -v ; node tests/ui_smoke.js ; python3 tests/browser_smoke.py (Chromium 필요).
실제 수집 테스트는 임시 파일에서 수행: cp data/latest.json /tmp/joan-audit.json; JOAN_OUTPUT_PATH=/tmp/joan-audit.json python3 scripts/update.py; python3 scripts/live_smoke.py /tmp/joan-audit.json.
원본 저장소: https://github.com/dancer8504-maker/joan-economy
웹 배포: https://dancer8504-maker.github.io/joan-economy/
