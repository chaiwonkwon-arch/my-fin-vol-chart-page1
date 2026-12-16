# Barbell Macro Terminal v4.2

**글로벌 유동성·금융여건 기반 자산배분 국면 분석 시스템**  
최종 업데이트: 2026-12-17 | 운영 상태: GitHub Pages 공개 운영 중

- 운영 페이지: https://chaiwonkwon-arch.github.io/my-fin-vol-chart-page1/
- 저장소: https://github.com/chaiwonkwon-arch/my-fin-vol-chart-page1
- 개발 목적: 글로벌 유동성, 금리, 신용, 시장 스트레스 및 투자심리 지표를 통합하여 미국 주식시장의 위험 국면을 판정하고 Barbell 자산배분 전략의 연구를 지원한다.
- 본 시스템의 순유동성 지표는 미국 연준 중심의 달러 유동성 대용지표이며, 세계 주요 중앙은행의 총유동성을 합산한 글로벌 유동성 지표는 아니다.

## 1. 개발 경과 및 현재 운영 상태

| 구분 | 기존 v3.1 | v4.2 개선·운영 결과 |
|---|---|---|
| 분석 기간 | 약 2년 | 약 10년 거래일 이력 확보 |
| 시계열 국면 판정 | 제한적 | S&P 500 지수와 일별 국면 색상 병기 |
| 순유동성 | 혼합 관측일 산식 | 동일 수요일 잔액 기준, 4주 변화율 계산 |
| 금융여건 | HY OAS 중심 | Chicago Fed NFCI 대체 사용 가능 |
| 심리·밸류에이션 | 일부 프록시 | 실제 자료 우선, 미확보 시 결측 처리 |
| 데이터 관리 | 제한적 | 10년 수집, 캐시, 증분 갱신, 자료별 유효성 확인 |
| 국면 엔진 | 4개 실전 국면 | 판정 보류·중립 혼재를 포함한 6개 상태 |
| 운영 | 정적 대시보드 | GitHub Actions 및 Pages 자동 갱신 구조 |

### 운영 검증 (2026-12-17)

- 공개 페이지에서 2016-12-15~2026-12-15, 총 2,513거래일의 장기 이력 표시를 확인.
- 5년 및 10년 선택, S&P 500 시계열과 국면 색상 배경, 개별 지표 그래프 및 날짜 선택 기능 확인.
- 10년치 거래일 축 확보는 모든 지표가 10년간 완전하게 확보되었다는 뜻이 아니다.
- 초기 배포 패키지에 포함한 2024-12-16~2026-12-15의 501거래일 스냅샷은 오프라인 개발 검증용이며, 현재 공개 페이지의 장기 데이터와 구별한다.
- 아래 자료공백 및 연구상 한계가 남아 있으므로 현 단계는 **운영 가능한 연구용 대시보드**이며, 검증 완료된 투자전략은 아니다.

### 지표별 데이터 확보 상태

| 지표 | 출처/산식 | 현재 상태 |
|---|---|---|
| S&P 500 | Yahoo Finance ^GSPC | 장기 이력 확보 |
| 연준 총자산 | FRED WALCL | 장기 이력 확보 |
| 재무부 일반계정(TGA) | FRED WDTGAL | 장기 이력 확보 |
| 역레포(RRP) | FRED RRPONTSYD | 장기 이력 확보, 휴일 결측 주의 |
| 순유동성 및 4주 변화율 | WALCL − TGA − RRP | 산식 구현·이력 확보, 일부 주 결측 |
| 10년·2년 국채금리 및 금리차 | FRED DGS10, DGS2 | 장기 이력 확보 |
| DXY | Yahoo Finance DX-Y.NYB | 장기 이력 확보 |
| WTI | Yahoo Finance CL=F | 장기 이력 확보 |
| 10년 기대인플레이션(BEI) | FRED T10YIE | 장기 이력 확보 |
| 실질금리 | FRED DFII10 | 장기 이력 확보 |
| HY OAS | FRED BAMLH0A0HYM2 | 부분 확보(공개 이력 제한) |
| Chicago Fed NFCI | FRED NFCI | 장기 이력 확보, 신용·금융여건 대체 |
| VIX·MOVE | Yahoo Finance ^VIX, ^MOVE | 확보된 이력 사용 |
| SOFR−IORB | FRED SOFR, IORB | 부분 확보(원시 지표 시작일 차이) |
| NAAIM 실제 노출도 | NAAIM 주간 조사 | 미확보; 선택 CSV 입력 |
| 실제 Put/Call 5일 평균 | CBOE 일별 PCR | 미확보; 선택 CSV 입력 |
| 선행 E/P−10Y | 선행 EPS 수익률 − 10년 국채금리 | 미확보; 선택 CSV 입력 |

확보는 운영 페이지 기준의 정성적 상태이며, 개별 시계열의 실제 관측일·유효일·결측률을 모두 의미하지 않는다.

## 2. 시스템 구성

    FRED API / Yahoo Finance / 선택 CSV
                     |
                     v
           Python 수집 · 정제 · 검증
                     |
                     v
        macro_data.json / macro_data.js
                     |
                     v
          JavaScript 국면 판정 엔진
                     |
                     v
        GitHub Pages 시계열 대시보드

| 파일 | 주요 기능 |
|---|---|
| index.html | 대시보드 UI |
| dashboard.js | 차트, 날짜 선택, 설정, 데이터 표시 |
| regime.js | 지표별 점수, 국면 및 목표 비중 계산 |
| fetch_macro.py | 데이터 수집, 정제, 정렬, 결측 및 캐시 처리 |
| macro_data.json | 수집된 시계열 및 자료 상태 |
| macro_data.js | 로컬 파일 실행용 동일 데이터 스냅샷 |
| requirements.txt | Python 의존성 |
| inputs/ | 선택적 사용자 제공 실제 지표 CSV |
| tests/ | 수집·판정·UI 검증 코드 |
| .github/workflows/daily-macro-update.yml | 자동 수집 및 선택적 Pages 배포 |
| seed.py | 초기 개발용 제한 스냅샷 생성 |

### 주요 화면

- 최신 지표, 국면 및 가설적 모델 목표 비중
- S&P 500 가격과 일별 국면 이력, 1·3·5·10년 및 전체 기간 선택
- 개별 지표 시계열, 관측일·자료 상태, 날짜별 판정
- 임계값 수정 시 전체 이력 재판정, 설정 내보내기
- 첨부 패키지를 압축 해제하고 index.html을 열면 로컬 스냅샷을 볼 수 있으며, 운영 페이지에서는 실제 갱신된 자료를 사용한다.

## 3. GitHub Pages 운영 및 재설치 방법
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

## 4. 자료 및 유효성
- FRED: WALCL, WDTGAL(수요일 잔액), RRPONTSYD(십억 달러 → 백만 달러), DGS10, DGS2, BAMLH0A0HYM2, T10YIE, NFCI, DFII10, SOFR, IORB.
- Yahoo Finance: ^GSPC, DX-Y.NYB, CL=F, ^VIX, ^MOVE (일별 Close; WTI 선물 연속 시계열 롤 효과 주의).
- 일별 FRED 자료는 2 영업일, RRP 1 영업일, NFCI 5 영업일의 보수적 예상 이용가능일, 수요일 순유동성은 2 영업일 후 적용. 휴일·예외적 발표 지연·수정치까지 복원한 point-in-time 데이터가 아님. 전략 검증 전 ALFRED vintages / 실제 발표 캘린더로 추가 검증 필요.
- S&P 500 거래일을 기준으로 정렬하고 미완료 당일 자료는 사용하지 않음. 각 지표별 관측일 및 추정 이용가능일 표시. 유효기간 초과 관측치는 null/누락. API 오류는 별도 기록하며 숫자를 기본값으로 생성하지 않음.
- 순유동성: 동일 수요일 WALCL-WDTGAL-RRPONTSYD*1000, 조 달러 변환. 수요일 RRP 없으면 해당 주 제외. 28일 전 같은 수요일을 비교.
- 장기 데이터 수집: 기본 10년 + 준비기간 400일 요청, raw cache가 있으면 최근 35일 중첩 수집 후 병합. 최종 JSON은 실제 확보된 거래일만 보관. 10년 완전성은 보장하지 않음.
- FRED HY OAS는 2026-04부터 3년 제한: https://fred.stlouisfed.org/series/BAMLH0A0HYM2 . 앞 구간은 NFCI를 대체 금융여건 지표로 사용할 수 있음(동일 OAS 값으로 변환하지 않음). NFCI와 OAS는 다른 지표이며 이력 비교 시 자료 상태 확인.
- FRED API: https://fred.stlouisfed.org/docs/api/fred/series_observations.html
- TGA 수요일 잔액: https://fred.stlouisfed.org/series/WDTGAL
- NAAIM 실제 주간 조사: https://naaim.org/programs/naaim-exposure-index/ (구독, 재배포 허용 여부 확인).
- CBOE 실제 일별 PCR: https://www.cboe.com/markets/us/options/market-statistics/daily (Total PCR 등 일관된 정의 사용).
- 선택 자료: inputs/README.md 참고. CBOE·NAAIM·선행 E/P 실제 값 자동 API 수집은 아직 미구현. CSV 날짜 기반 import 구현, VIX/주가 역산하지 않음.

## 5. 판정 엔진
- Macro: 순유동성, 명목 장기금리, DXY, WTI, BEI, 신용(HY OAS 우선/NFCI 대체). 이 중 최소 4개, VIX, SP500 60일 준비기간 필요.
- 10Y-2Y 기울기는 문맥 지표로 분리. 10Y/2Y 금리 변동 확인 기능은 다음 개발 대상.
- Stress: VIX 및 MOVE. Heat: 실제 NAAIM, PCR, 선행 E/P−10Y 및 실측 20일 모멘텀/저 VIX. 기존 4개 실전 국면에 0(보류), 5(중립·혼재) 추가. 모멘텀과 VIX 역시 상관 가능하므로 독립 위험 요인 검증 필요.
- 방어/반전은 즉시 전이, 기타 전이는 2거래일 확인. 반전 진입은 직전 방어 판정, VIX 20일 고점 대비 15% 이상 하락, 이틀 전보다 낮은 VIX, 5일선 회복, 거시 경계/극단 수 증가 없음 확인. 5일 유지 조건은 별도. 장기 변동성이 남아 있다면 재방어 진입 가능.
- 252일 과거 분포에서 최소 120개 관측치가 있는 경우 백분위를 참고 표시. **자동 동적 임계치 적용은 미구현**. 주어진 임계치는 v3의 가설을 유지한 초깃값(검증되지 않음).
- 신용 대체 및 필수 지표 일부 결측 시 제한 모드이며, 불충분 시 판정 보류. 선택 지표 미확보로 과열 국면 탐지력이 약화될 수 있음.
- 비중은 기존 85/15 전략의 가설적 모델 목표값. 국면 0/5는 목표 배분 없음. 주문·세금·실제 거래·손익 이전·수익률 백테스트 구현 없음.
- UI는 이전 v3 화면을 재구성했으며 데이터 분리, 과거 재판정, 날짜별 조회 우선. 프리셋 시뮬레이션, 임계치별 설명문 자유편집, Chart.js 레이더는 이번 버전에 포함되지 않는다.

## 6. 테스트 및 검증
```bash
python -m unittest discover -s tests
node tests/test_regime.js
node --check dashboard.js
node tests/test_dashboard.js # 첨부 제한 스냅샷 전용 DOM 계약 테스트
# 선택: playwright + 설치된 chromium 필요
python tests/ui_smoke.py
```
검증 결과: Python 데이터 단위시험 4개 통과. JS 기존 501일 재현, 경계값, 미래 구간 제거 시 결과 동일, 결측 및 반전 전이 시험 통과.
로컬 브라우저 실행은 Chromium 바이너리 누락으로 차단됨. 로컬 자동화 렌더링 검증은 미완료이나, 이후 실제 공개 GitHub Pages에서 브라우저 동작과 장기 이력 표시를 확인함. UI smoke test는 포함하였음. 브라우저 렌더링과 별도로 DOM 계약 테스트(초기화·선택 날짜·미확보 그래프 등)는 통과.


### 국면별 운영 이력 (장기 데이터 표시 검증 시점)

| 국면 코드 | 거래일 수 |
|---|---:|
| 0 | 59 |
| 1 | 653 |
| 2 | 4 |
| 3 | 877 |
| 4 | 409 |
| 5 | 511 |
| 합계 | 2,513 |

이는 당시 기본 설정의 국면 분류 결과이며, 투자수익률 또는 전략 우수성을 증명하지 않는다. 특히 2번 국면의 빈도가 매우 낮으므로 향후 임계값 민감도 및 선택지표 누락의 영향을 점검해야 한다.

## 7. 미해결 과제 및 후속 개발

| 우선순위 | 과제 | 개선 방향 |
|---|---|---|
| P1 | 순유동성 4주 변화율 일부 결측 | 휴일 수요일 RRP 결측 시 직전 유효 관측의 사용 여부와 허용 시차를 정의하고, 관측일 및 품질 플래그 표시 |
| P1 | HY OAS 10년 미확보 | 적법한 장기 ICE/BofA 자료 확보 검토; 불가능한 경우 NFCI 대체임을 명확하게 표시 |
| P1 | SOFR−IORB 부분 확보 | SOFR는 2018년, IORB는 2021년 시작. 이전 IOER 연결의 제도적 정합성 검토; SOFR 이전 구간은 별도 지표로 구분 |
| P2 | NAAIM 실제 노출도 | 공식 주간 자료 및 구독·사용권 검토; 실제 발표일 반영 |
| P2 | 실제 Put/Call 5일 평균 | CBOE 원본 이력 확보, Total 또는 Equity PCR 정의 고정 및 5거래일 평균 계산 |
| P2 | 선행 E/P−10Y | 해당 시점의 선행 12개월 EPS 컨센서스 이력과 지수 가격을 이용한 산출, 단위 %p 통일 |
| P2 | 데이터 신뢰성 모니터링 | 지표별 확보 기간, 관측률, 최근 갱신일, 결측 원인, 대체 여부 및 API 실패 기록 |
| P3 | 시점 일관성 | ALFRED 빈티지 및 실제 발표 캘린더 활용, 사후 수정치·미래 정보 편향 방지 |
| P3 | 전략 실증 검증 | 거래비용, 리밸런싱, 배당, 기준 전략과 수익률·MDD·Sharpe 비교; 학습·검증 기간 분리 |
| P3 | 국면 모델 개선 | 국면별 빈도·지속기간·전이 분석, 임계값·지표 가중치 민감도, 과최적화 방지 |

특이사항: 검증 당시 순유동성 4주 변화율은 2026-11-11 휴일에 해당하는 RRP 관측치 누락으로 2026-12-09 비교값을 계산하지 못한 사례가 있었다. 숫자를 임의 보간하기보다는 시점 일치 원칙과 결측 처리 규칙을 먼저 확정한다. 위 표는 후속 개발안이며 이번 README 갱신만으로 코드가 변경되거나 미확보 데이터가 추가되는 것은 아니다.

## 8. 사용상 유의사항

- 금융시장 모니터링 및 연구를 위한 시스템으로 투자 권유 또는 자동 주문 프로그램이 아니다.
- 임계치와 비중은 연구 가설이며, 실제 운용 성과는 별도의 백테스트 및 전진검증을 거쳐야 한다.
- S&P 500 가격지수의 시계열 그래프는 배당을 재투자한 총수익률 시계열과 다르다.
- 사용 가능한 데이터가 부족하거나 대체 지표를 사용할 경우, 당시 국면 판정의 신뢰도를 낮게 해석한다.
- 외부 데이터 제공자의 이용약관과 재배포 권한을 준수한다. API 키와 유료 데이터는 공개 저장소에 노출하지 않는다.
- 본 README는 v4.2 개발 패키지 및 2026-12-17 운영 확인 결과를 통합한 문서이며, 이후 변경 시 갱신한다.
