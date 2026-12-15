# 매크로 유동성·재귀성 바벨 전략 상황판 (Barbell Macro Terminal)

거시 유동성(Macro Tide)과 시장 수급·심리 재귀성(Reflexivity Wave) 지표를 실시간으로 추적하고, 사용자 정의 다단계 임계치(0\~3단계)에 따라 **Core(85%) + Satellite(15%) 바벨 포트폴리오**의 자산배분 및 실행 프로토콜을 산출하는 정적 웹 대시보드입니다.

* **Live Dashboard:** https://chaiwonkwon-arch.github.io/my-fin-vol-chart-page1/

\---

## 1\. 시스템 아키텍처 및 자동화 파이프라인

별도의 백엔드 서버나 데이터베이스 없이 **GitHub Actions + GitHub Pages**만으로 일별 데이터 수집·시계열 누적·시각화가 완결되는 서버리스 구조로 설계되었습니다.

```text
\[FRED API] \& \[yfinance]
       │
       ▼  (매주 화\~토 07:30 KST / UTC 22:30 자동 실행)
  fetch\_macro.py  ──▶  macro\_data.json (최신 단면 지표 + 최근 약 3년 일별 시계열 병합)
                             │
                             ▼  (GitHub Pages 정적 서빙)
                        index.html
                         ├─ 12대 지표 4단계 임계치 평가 \& 레짐 판정 엔진
                         ├─ Chart.js (유동성 추이 · 위험 단계 레이더 · 목표 비중)
                         └─ TradingView Lightweight Charts (지표별 역사적 시계열 \& S\&P 500 비교)



\---



\## 2. 디렉토리 및 파일 구성



| 파일명 | 역할 및 주요 기능 |

| --- | --- |

| `index.html` | 메인 대시보드 UI, 4단계 레짐 판정 엔진, 임계치·근거 커스텀 모달(`localStorage` 영구 저장), Chart.js 및 TradingView Lightweight Charts 렌더링 |

| `fetch\_macro.py` | FRED API 및 `yfinance`에서 거시·시장 데이터를 수집하여 순유동성(`WALCL - TGA - RRP`) 및 파생 지표를 계산하고 `macro\_data.json`의 일별 시계열(`timeseries`)을 누적·갱신하는 Python 스크립트 |

| `macro\_data.json` | 대시보드 프론트엔드가 참조하는 정적 데이터 저장소 (`indicators`, `extra`, 12주 요약 `history`, 일별 누적 `timeseries` 포함) |

| `requirements.txt` | Python 데이터 수집 파이프라인 의존성 목록 (`requests`, `pandas`, `yfinance`) |

| `.github/workflows/daily-macro-update.yml` | 미국 장 마감 직후(화\~토 KST 07:30) `fetch\_macro.py`를 자동 실행하고 변경된 `macro\_data.json`을 저장소에 자동 커밋·푸시하는 GitHub Actions 워크플로우 |



\---



\## 3. 모니터링 지표 체계 (12대 핵심 지표)



\### Tier 1 · Macro Tide (7대 거시 유동성·금리·신용·환율·실물 조류)



\* \*\*연준 순유동성 4주 변화율 (`netLiquidity`)\*\*: `Fed 총자산(WALCL) - 재무부 일반계정(WTREGEN) - 역레포(RRPONTSYD)` 기준 본원 유동성 증감률

\* \*\*미 국채 10년물 금리 (`ust10y`)\*\*: 글로벌 무위험 할인율 및 국채 담보 가치 척도 (`DGS10`)

\* \*\*국채 10Y-2Y 스프레드 (`curve10y2y`)\*\*: 장단기 금리차 및 커브 스티프닝 추적 (`T10Y2Y`)

\* \*\*하이일드 스프레드 (`hySpread`)\*\*: 투기등급 기업채 가산금리 (`BAMLH0A0HYM2`)

\* \*\*달러 인덱스 (`dxy`)\*\*: 글로벌 달러 유동성 흡수 및 신흥국 외환 압력 지표 (`DX-Y.NYB`)

\* \*\*WTI 국제 유가 (`wti`)\*\*: 실물 에너지 인플레이션 및 소비 여력 압박 지표 (`CL=F`)

\* \*\*10년 기대인플레이션 (`bei10y`)\*\*: 명목 10Y 국채금리와 TIPS 실질금리 스프레드 (`T10YIE`)



\### Tier 2 · Reflexivity Wave (5대 수급·심리·밸류에이션 파고)



\* \*\*VIX 지수 (`vix`)\*\*: S\&P 500 옵션 내재변동성 및 변동성 타겟팅 펀드 디레버리징 트리거 (`^VIX`)

\* \*\*MOVE 지수 (`move`)\*\*: 미 국채 옵션 내재변동성 및 글로벌 담보 안정성 척도 (`^MOVE`)

\* \*\*NAAIM 액티브 노출지수 프록시 (`naaim`)\*\*: S\&P 500 20일 모멘텀 및 VIX 기반 액티브 매니저 편입 비중 추정치

\* \*\*5일 평균 Put/Call 비율 프록시 (`putCall`)\*\*: 옵션 시장의 투기적 콜 쏠림 및 하방 헤지 수요 균형 추정치

\* \*\*주식위험프리미엄 (`erp`)\*\*: S\&P 500 선행 이익수익률(`E/P`) 대비 미 국채 10년물 초과수익률



\---



\## 4. 주요 대시보드 기능



1\. \*\*4단계 다중 임계치·근거 커스텀 엔진\*\*:

\* 각 지표 카드를 클릭하면 `0단계(안정) \~ 3단계(극단/위기)` 진입 기준 숫자와 단계별 경제적·수급적 해석을 직접 수정할 수 있으며, 수정 내용은 브라우저 `localStorage`에 영구 보존됩니다.

\* JSON 설정 내보내기/불러오기 기능을 통해 백업 및 환경 이전을 지원합니다.





2\. \*\*동적 레짐 스위칭 및 바벨 실행 프로토콜\*\*:

\* \*\*국면 1 (유동성 확장 + 추세 형성)\*\*: Satellite `지수 70% / 미국채 20% / 현금 10%` · Core `1.0x 정기 적립`

\* \*\*국면 2 (재귀적 과열 정점)\*\*: Satellite `지수 20% / 미국채 40% / 현금 40%` · 추세 물량 익절 및 초과수익 50% Core 영구 이전(`Profit Skimming`)

\* \*\*국면 3 (유동성 수축 + 알고리즘 투매)\*\*: Satellite `지수 0% / 미국채 30% / 현금 70%` · 신규 매수 전면 금지(`Dry Powder`)

\* \*\*국면 4 (투매 클라이맥스 + 반전 확인)\*\*: Satellite `지수 60% / 미국채 30% / 현금 10%` · 역발상 분할 진입 및 Core 배당 재투자 `2.0x` 가속





3\. \*\*역사적 시계열 비교 차트 (TradingView Lightweight Charts)\*\*:

\* 13개 지표(순유동성 절대규모 포함)의 일별 과거 시계열과 사용자 정의 임계치 수평선을 조회하고, 우측 축 `S\&P 500` 지수를 오버레이하여 국면별 상관관계를 복기할 수 있습니다 (`1M / 3M / 6M / 1Y / ALL` 기간 필터 및 다크/라이트 테마 연동).







\---



\## 5. 설치 및 설정 방법 (GitHub 배포)



1\. \*\*FRED API 키 등록\*\*:

\* GitHub 저장소의 \*\*Settings → Secrets and variables → Actions\*\*로 이동합니다.

\* `New repository secret`을 클릭하고 Name에 `FRED\_API\_KEY`, Value에 발급받은 FRED API 키를 등록합니다.





2\. \*\*GitHub Pages 활성화\*\*:

\* \*\*Settings → Pages\*\*에서 Source를 `Deploy from a branch`, Branch를 `main`(`/ (root)`)으로 설정합니다.





3\. \*\*초기 데이터 수집 실행\*\*:

\* \*\*Actions → Daily Macro Data Update → Run workflow\*\*를 수동으로 1회 실행하면 `macro\_data.json`이 최신 데이터와 시계열로 갱신됩니다.







```



```

