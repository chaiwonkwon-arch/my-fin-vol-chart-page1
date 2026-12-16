# Barbell Macro Terminal v4.2 개발본
2026-12-17 | v3.1 운영본을 건드리지 않은 별도 개발 패키지.

## 즉시 확인
- ZIP을 풀고 index.html을 브라우저로 열면 인터넷 없이 첨부 v3 데이터(501거래일)를 이용한 제한 검증 화면이 열린다.
- `macro_data.json`과 `macro_data.js`는 같은 스냅샷이다. 후자는 file://에서도 작동하도록 제공한다.
- 현재 2024-12-16~2026-12-15 501거래일. 10년치 데이터는 **아직 수집하지 않음**. 사용자의 FRED API 키 미제공 및 실행 환경의 외부 통신 제한 때문.
- 날짜 / 1·3·5·10년·전체 선택 / 국면 색상 배경 / 개별 시계열 / 임계치 변경 시 전체 재계산 / 설정 JSON 저장·내보내기.
- 3·5·10년 버튼은 실제 확보 구간만 보여준다. 60거래일 이동평균 준비구간은 판정 보류.
- v3의 NAAIM·Put/Call·ERP 프록시는 제거. v3 혼합기준 순유동성은 참고 차트로만 유지. 일부 FRED 데이터에 2거래일 지연을 적용한 재현용 자료이며 실제 관측·발표일을 복원한 데이터가 아니다.

## GitHub Pages를 기존 계정에서 업데이트하는 방법
1. 기존 저장소의 파일을 백업(별도 브랜치 또는 ZIP 다운로드). 신규 테스트 저장소/브랜치에서 먼저 확인 권장.
2. ZIP 안의 최상위 파일들을 저장소 루트에 복사. `.github/workflows/daily-macro-update.yml` 포함. 기존 v3 워크플로가 다른 이름으로 있으면 테스트 후 중복 스케줄을 방지할 것.
3. Settings → Secrets and variables → Actions의 기존 FRED_API_KEY secret을 사용한다. 신규 저장소라면 키를 등록해야 한다. 키를 코드·JSON·공개 페이지에 넣지 않는다.
4. Settings → Pages에서 배포 브랜치/루트를 지정한다. Actions가 직접 커밋·푸시할 수 있도록 저장소 규칙을 확인한다.
5. Actions → Daily Macro Data Update → Run workflow → full=true 로 최초 실행. 성공 로그에서 거래일 수와 시작·끝 날짜, 수집 오류를 확인한다. 이후 평일 UTC 22:30 (KST 화~토 07:30) 자동 실행.
6. 참고: GitHub 자체 제한으로 GITHUB_TOKEN의 커밋이 Pages 배포를 트리거하지 않을 수 있다. 이를 위해 선택형 deploy job을 포함했다. Pages → Source를 GitHub Actions로 변경하고 Settings → Secrets and variables → Actions → Variables에서 PUBLISH_PAGES=true 를 등록하면 main 실행 성공 후 공개 파일 5개만 자동 배포한다. 권리 확인 후 활성화할 것. 현재 파일은 별도 확인 없이 운영 브랜치에 병합하지 않는다.
7. **재배포 권한**: ICE, Yahoo, CBOE, NAAIM 및 다른 공급자 데이터는 사이트 접근 가능 여부와 공개 재배포 권한이 다르다. 기존 공개 페이지의 권한을 확인하고 허용된 데이터만 공개한다. 유료/사용자 제공 CSV는 기본 수집에서 제외한다. 필요하면 비공개 로컬 연구용으로 운영한다.

로컬 실행:
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate / Linux: source .venv/bin/activate
pip install -r requirements.txt
# 안전한 환경변수 방식으로 FRED_API_KEY 등록
python fetch_macro.py --years 10 --full
python -m http.server 8000
# http://localhost:8000
```

## 자료 및 유효성
- FRED: WALCL, WDTGAL(수요일 잔액), RRPONTSYD(십억 달러 → 백만 달러), DGS10, DGS2, BAMLH0A0HYM2, T10YIE, NFCI, DFII10, SOFR, IORB.
- Yahoo Finance: ^GSPC, DX-Y.NYB, CL=F, ^VIX, ^MOVE (일별 Close; WTI 선물 연속 시계열 롤 효과 주의).
- 일별 FRED 자료는 2 영업일, RRP 1 영업일, NFCI 5 영업일의 보수적 예상 이용가능일, 수요일 순유동성은 2 영업일 후 적용. 휴일·예외적 발표 지연·수정치까지 복원한 point-in-time 데이터가 아님. 전략 검증 전 ALFRED vintages / 실제 발표 캘린더로 추가 검증 필요.
- 현재 US 거래일 제외. 각 지표별 관측일 및 추정 이용가능일 표시. 유효기간 초과 관측치는 null/누락. API 오류는 별도 기록하며 숫자를 기본값으로 생성하지 않음.
- 순유동성: 동일 수요일 WALCL-WDTGAL-RRPONTSYD*1000, 조 달러 변환. 수요일 RRP 없으면 해당 주 제외. 28일 전 같은 수요일을 비교.
- 장기 데이터 수집: 기본 10년 + 준비기간 400일 요청, raw cache가 있으면 최근 35일 중첩 수집 후 병합. 최종 JSON은 실제 확보된 거래일만 보관. 10년 완전성은 보장하지 않음.
- FRED HY OAS는 2026-04부터 3년 제한: https://fred.stlouisfed.org/series/BAMLH0A0HYM2 . 앞 구간은 NFCI를 대체 금융여건 지표로 사용할 수 있음(동일 OAS 값으로 변환하지 않음). NFCI와 OAS는 다른 지표이며 이력 비교 시 자료 상태 확인.
- FRED API: https://fred.stlouisfed.org/docs/api/fred/series_observations.html
- TGA 수요일 잔액: https://fred.stlouisfed.org/series/WDTGAL
- NAAIM 실제 주간 조사: https://naaim.org/programs/naaim-exposure-index/ (구독, 재배포 허용 여부 확인).
- CBOE 실제 일별 PCR: https://www.cboe.com/markets/us/options/market-statistics/daily (Total PCR 등 일관된 정의 사용).
- 선택 자료: inputs/README.md 참고. CBOE·NAAIM·선행 E/P 실제 값 자동 API 수집은 아직 미구현. CSV 날짜 기반 import 구현, VIX/주가 역산하지 않음.

## 판정 엔진
- Macro: 순유동성, 명목 장기금리, DXY, WTI, BEI, 신용(HY OAS 우선/NFCI 대체). 이 중 최소 4개, VIX, SP500 60일 준비기간 필요.
- 10Y-2Y 기울기는 문맥 지표로 분리. 10Y/2Y 금리 변동 확인 기능은 다음 개발 대상.
- Stress: VIX 및 MOVE. Heat: 실제 NAAIM, PCR, 선행 E/P−10Y 및 실측 20일 모멘텀/저 VIX. 기존 4개 실전 국면에 0(보류), 5(중립·혼재) 추가. 모멘텀과 VIX 역시 상관 가능하므로 독립 위험 요인 검증 필요.
- 방어/반전은 즉시 전이, 기타 전이는 2거래일 확인. 반전 진입은 직전 방어 판정, VIX 20일 고점 대비 15% 이상 하락, 이틀 전보다 낮은 VIX, 5일선 회복, 거시 경계/극단 수 증가 없음 확인. 5일 유지 조건은 별도. 장기 변동성이 남아 있다면 재방어 진입 가능.
- 252일 과거 분포에서 최소 120개 관측치가 있는 경우 백분위를 참고 표시. **자동 동적 임계치 적용은 미구현**. 주어진 임계치는 v3의 가설을 유지한 초깃값(검증되지 않음).
- 신용 대체 및 필수 지표 일부 결측 시 제한 모드이며, 불충분 시 판정 보류. 선택 지표 미확보로 과열 국면 탐지력이 약화될 수 있음.
- 비중은 기존 85/15 전략의 가설적 모델 목표값. 국면 0/5는 목표 배분 없음. 주문·세금·실제 거래·손익 이전·수익률 백테스트 구현 없음.
- UI는 이전 v3 화면을 재구성했으며 데이터 분리, 과거 재판정, 날짜별 조회 우선. 프리셋 시뮬레이션, 임계치별 설명문 자유편집, Chart.js 레이더는 이번 버전에 포함되지 않는다.

## 테스트
```bash
python -m unittest discover -s tests
node tests/test_regime.js
node --check dashboard.js
node tests/test_dashboard.js # 첨부 제한 스냅샷 전용 DOM 계약 테스트
# 선택: playwright + 설치된 chromium 필요
python tests/ui_smoke.py
```
검증 결과: Python 데이터 단위시험 4개 통과. JS 기존 501일 재현, 경계값, 미래 구간 제거 시 결과 동일, 결측 및 반전 전이 시험 통과.
로컬 브라우저 실행은 Chromium 바이너리 누락으로 차단됨. 따라서 스크린샷/실제 렌더링 검증 미완료. UI smoke test는 포함하였음. 브라우저 렌더링과 별도로 DOM 계약 테스트(초기화·선택 날짜·미확보 그래프 등)는 통과.
