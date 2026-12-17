# Barbell Macro Terminal v4.2 (Phase 1 통합판)

**유동성·심리·수급 기반 시장 국면 판별 및 마이크로 버블 탐지 시스템**

이 프로젝트는 기존 서버리스 매크로 상황판(`my-fin-vol-chart-page1`)의 파이프라인을 v4.2 아키텍처(날짜 정합성 검증, 증분 캐싱, 자동 테스트)로 고도화하고, Phase 1의 신규 4대 정량 지표와 대체 추정치(프록시) 보완 로직을 통합한 연구·모니터링 대시보드입니다.

---

## 1. 이론적 프레임워크 및 운용 원칙

* **이중과정 이론 (Daniel Kahneman):** 시장 참가자의 집단 행동을 **System 1**(즉각적·감정적·모방적 반응에 의한 비이성적 Herding/패닉)과 **System 2**(거시경제·금리·신용·실적 기반의 합리적 리스크 회피)로 정량적으로 분리 판별합니다.
* **금융불안정성 가설 (Hyman Minsky):** 저변동성 고착과 유동성 확장이 변동성 타기팅(Vol-Targeting) 펀드 및 추세추종 알고리즘(CTA)의 레버리지를 증폭시켜 마이크로 버블과 연쇄 청산을 유발하는 피드백 루프를 모델링합니다.
* **바벨 전략 (Barbell Strategy):**
  * **Core (85%):** 장기 배당성장 복리 자산 고정.
  * **Satellite (15%):** 국면 판별 결과에 따른 동적 자산 배분(지수 / 미국채 / 초단기채 현금).
  * 거시 유동성이 건재한 상태에서의 **System 1 단기 투매**는 역추세 관점으로 점검하고, 거시·신용이 동반 악화되는 **System 2 구조적 리스크 회피** 국면에서는 방어 및 현금 비중을 유지합니다.

---

## 2. 시스템 아키텍처 및 파일 구성

```text
FRED API + yfinance (+ Optional CSV)
        │
        ▼
  fetch_macro.py  (data_cache/ 증분 캐싱, datetime64[ns] 정합성 통일)
        │
        ├──▶ macro_data.json  (Fetch API용 스냅샷)
        └──▶ macro_data.js    (오프라인 / file:// 환경 호환용)
        │
        ▼
  regime.js       (미래 참조 차단 순차 규칙 엔진, 252일 롤링 백분위, System 1/2 분기)
        │
        ▼
  dashboard.js + index.html  (자체 Canvas 기반 Historical Regime Map & 독립 기간 차트)
```

| 파일명 | 역할 |
| :--- | :--- |
| `fetch_macro.py` | 10년 치 일별 시계열 수집, 주간 지표 지연 정렬(`align`), 신규 4대 지표 및 프록시 추정치 계산, `macro_data.json` / `macro_data.js` 원자적 출력 |
| `regime.js` | 결정론적(Deterministic) 순차 국면 판별 엔진 (국면 0~5), 4단계(0~3) 임계치 검증 및 System 1/2 보조 태그(`panicType`) 산출 |
| `dashboard.js` | 상단 Historical Regime Map, 지표별 카드, 직전 최신치 폴백 표시, 하단 독립 기간(`1Y/3Y/5Y/10Y/ALL`) 시계열 차트 렌더링 |
| `index.html` | 외부 CDN 의존 없는 경량 단일 UI (다크/라이트 테마, 임계치 편집 `<dialog>`, JSON 내보내기/불러오기) |
| `tests/test_data.py` | 발표 지연(lag), 만료(maxage), `build()` 스키마 및 추정치 정합성, 미래 데이터 누수 차단 단위 테스트 |
| `tests/test_regime.js` | 임계치 순서 검증, 미래 참조 차단(no future leakage), 국면 전환 시나리오 테스트 |
| `tests/test_dashboard.js` | DOM 계약 스모크 테스트 |
| `tests/ui_smoke.py` | Playwright 기반 로컬 브라우저 UI 스모크 테스트 (선택 사항) |
| `.github/workflows/daily-macro-update.yml` | 매주 화~토 UTC 22:30 (KST 07:30) 자동 수집, 테스트 실행, 데이터 커밋 및 Pages 배포 |

---

## 3. 수집 지표 및 산출 명세

### 3.1 기존 거시·시장·신용 지표 (FRED & yfinance)
* **유동성:** 연준 순유동성 규모 및 4주 변화율 (`WALCL - WDTGAL - RRPONTSYD`, 주간 발행: 수요일 잔액 기준 목~금 반영, 공휴일·발표 지연 대비 `MAXAGE = 21일` 적용)
* **금리·신용·인플레이션:** 미 국채 10년물(`DGS10`), 2년물(`DGS2`), 장단기 금리차(`10Y-2Y`), 실질금리(`DFII10`), 하이일드 스프레드(`BAMLH0A0HYM2`), 10년 기대인플레이션(`T10YIE`), 시카고 연은 금융여건지수(`NFCI`), `SOFR - IORB`
* **시장·변동성:** `S&P 500 (^GSPC)`, 달러 인덱스(`DX-Y.NYB`), `WTI (CL=F)`, `^VIX`, `^MOVE`, S&P 500 20일 모멘텀

### 3.2 Phase 1 신규 4대 정량 지표 (OHLCV 기반)
| 지표 키 | 지표명 | 데이터 소스 및 산출 수식 | 포착 영역 |
| :--- | :--- | :--- | :--- |
| `vtsRatio` | **변동성 기간구조(VTS)** | `^VIX / ^VIX3M` | System 1 단기 급성 패닉(백워데이션, `1.05` 이상) |
| `csad` | **섹터 CSAD** | 미국 11개 SPDR 섹터 ETF(`XL*`) 일간 수익률 기반 $\text{CSAD}_t = \frac{1}{N}\sum_{i=1}^N \lvert R_{i,t} - R_{m,t} \rvert$ | System 1 군중심리 및 전 종목 동조화 쏠림 |
| `amihudIlliq` | **Amihud 비유동성** | `SPY` 기반 $\frac{\lvert R_t \rvert}{P_t \times V_t} \times 10^{12}$ (20영업일 이동평균) | 호가 공백(Liquidity Vacuum) 및 버블 취약도 |
| `volTargetLev` / `ema50Dist` | **Vol-Target 레버리지 & EMA50 이격도** | `^GSPC` 20일 실현변동성 기반 $W_t = \min(2.0, \frac{0.10}{\hat{\sigma}_{20d,t}})$ 및 50일 EMA 대비 괴리율(%) | 알고리즘 포지션 쏠림 및 CTA 청산 임계점 |

### 3.3 선택형 지표 대체 추정치 (Proxy Fallback)
실제 라이선스 CSV(`inputs/naaim.csv`, `inputs/put_call.csv`, `inputs/forward_earnings_yield.csv`)가 제공되지 않은 경우에만 자동 추정치로 보완하며, `sources` 및 UI 설명에 `(추정)`을 명시합니다.
* **`naaim`:** S&P 500 20일 모멘텀 및 `VIX` 레벨 기반 프록시 (`15 ~ 100%`)
* **`putCall`:** `VIX` 레벨 및 `VTS` 기간구조 기반 프록시 (`0.55 ~ 1.35`)
* **`erp`:** `SPY` 선행/후행 P/E 역산 이익수익률($E/P$) − 미 국채 10년물 금리

---

## 4. 주요 개선 이력 (트러블슈팅 요약)

1. **`pandas.errors.MergeError` 해결:** 최신 `pandas` 환경에서 `yfinance`·`FRED`·`BDay` 간 날짜 해상도 불일치(`datetime64[us]` vs `datetime64[s]`) 문제를 `clean()`과 `align()`에서 `datetime64[ns]`로 통일해 해결했습니다.
2. **주간 지표 미확보 표시 개선:** 연준 순유동성 등 주간 발행 지표의 `MAXAGE`를 `21`일로 완화하고, `dashboard.js`에서 선택일 값이 비어 있을 경우 직전 유효 관측치를 자동 탐색해 `(직전 최신치 표시)`로 안내하도록 개선했습니다.
3. **하단 차트 기간 독립화:** `dashboard.js`에 `detailYears` 상태를 분리하여 상단 `Historical Regime Map`과 별개로 하단 `지표별 역사적 추이` 차트의 기간(`1Y / 3Y / 5Y / 10Y / ALL`)을 전환할 수 있습니다.
4. **단위 테스트 갱신:** `tests/test_data.py`의 `test_build()`를 `naaim` 프록시 보완 정책에 맞춰 갱신하고, `DatetimeIndex.weekday` 경고를 `day_of_week`로 정리했습니다.

---

## 5. 로컬 실행 및 검증 방법

### 5.1 의존성 설치 및 데이터 수집
```bash
pip install -r requirements.txt
export FRED_API_KEY="YOUR_FRED_API_KEY"

# 최근 10년 치 전체 재수집 (최초 1회 권장)
python fetch_macro.py --years 10 --full

# 이후 증분 업데이트
python fetch_macro.py --years 10
```

### 5.2 테스트 실행
```bash
python -m unittest discover -s tests
node tests/test_regime.js
node tests/test_dashboard.js
```

### 5.3 GitHub Actions 자동화
* **Secrets 설정:** 저장소 `Settings → Secrets and variables → Actions`에 `FRED_API_KEY` 등록.
* **수동 실행:** `Actions → Daily Macro Data Update → Run workflow` (`full` 체크 시 전체 히스토리 재구축).
* **자동 실행:** 매주 화~토 `07:30 KST` (`cron: '30 22 * * 1-5'`) 자동 실행 및 `macro_data.json` / `macro_data.js` 커밋.

---

## 6. 주의사항 및 면책 조항

* 본 프로젝트는 연구 및 시장 구조 모니터링을 위한 규칙 기반 분류 도구이며, 수익률 검증이나 자동 거래 실행 기능은 포함하지 않습니다.
* FRED 데이터의 이용가능일(`available`)은 실제 당시의 빈티지(ALFRED) 데이터가 아닌 보수적 영업일 지연(lag) 추정치입니다.
* 프록시 추정치로 표시되는 `naaim`, `putCall`, `erp`는 실제 시장 조사·옵션 거래 원천 데이터와 차이가 있을 수 있으므로 해석에 유의해야 합니다.