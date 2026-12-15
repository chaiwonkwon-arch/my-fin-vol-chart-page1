import os
import json
import math
from datetime import datetime, timezone, timedelta
import requests
import pandas as pd
import yfinance as yf

FRED_API_KEY = os.environ.get("FRED_API_KEY", "").strip()
OUTPUT_FILE = "macro_data.json"
MAX_HISTORY_DAYS = 750  # 최근 약 3년 치 영업일 보관


def load_existing_json():
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def fetch_fred_series(series_id: str, limit: int = 600) -> pd.Series:
    """FRED API에서 관측치를 조회하여 날짜 인덱스 Series로 반환"""
    if not FRED_API_KEY:
        raise RuntimeError("FRED_API_KEY 환경변수가 설정되지 않았습니다.")
    url = "https://api.stlouisfed.org/fred/series/observations"
    params = {
        "series_id": series_id,
        "api_key": FRED_API_KEY,
        "file_type": "json",
        "sort_order": "desc",
        "limit": limit,
    }
    resp = requests.get(url, params=params, timeout=20)
    resp.raise_for_status()
    obs = resp.json().get("observations", [])
    records = {}
    for row in obs:
        val_str = row.get("value", ".")
        if val_str != "." and val_str is not None:
            try:
                records[pd.to_datetime(row["date"]).tz_localize(None)] = float(val_str)
            except ValueError:
                continue
    return pd.Series(records).sort_index()


def fetch_yf_close(ticker: str, period: str = "2y") -> pd.Series:
    """yfinance에서 일별 종가 시계열 조회 (timezone 제거)"""
    df = yf.download(ticker, period=period, interval="1d", progress=False, auto_adjust=True)
    if df.empty:
        return pd.Series(dtype=float)
    if isinstance(df.columns, pd.MultiIndex):
        close = df["Close"][ticker].dropna()
    else:
        close = df["Close"].dropna()
    close.index = pd.to_datetime(close.index).tz_localize(None)
    return close.sort_index()


def safe_round(val, decimals=2, fallback=None):
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return fallback
    return round(float(val), decimals)


def series_to_lwc(series: pd.Series, decimals: int = 2) -> list:
    """pandas Series를 Lightweight Charts 포맷 [{'time': 'YYYY-MM-DD', 'value': float}]로 변환"""
    result = []
    for dt, val in series.dropna().items():
        if math.isnan(val) or math.isinf(val):
            continue
        result.append({
            "time": dt.strftime("%Y-%m-%d"),
            "value": round(float(val), decimals)
        })
    return result


def merge_lwc_series(old_list: list, new_list: list, max_len: int = MAX_HISTORY_DAYS) -> list:
    """기존 시계열과 신규 시계열을 날짜 기준으로 병합 및 정렬"""
    merged = {item["time"]: item["value"] for item in (old_list or [])}
    for item in new_list:
        merged[item["time"]] = item["value"]
    sorted_items = [{"time": k, "value": merged[k]} for k in sorted(merged.keys())]
    return sorted_items[-max_len:]


def main():
    prev_data = load_existing_json()
    prev_ind = prev_data.get("indicators", {})
    prev_ts = prev_data.get("timeseries", {})

    # 1. 연준 순유동성 (2년 치 시계열 계산)
    walcl = fetch_fred_series("WALCL", limit=150)          # Millions $ (주간)
    tga = fetch_fred_series("WTREGEN", limit=150)          # Millions $ (주간)
    rrp = fetch_fred_series("RRPONTSYD", limit=600) * 1000.0  # Billions -> Millions $

    # 2. 금리·신용·기대인플레이션 (FRED, 일별)
    dgs10 = fetch_fred_series("DGS10", limit=600)
    t10y2y = fetch_fred_series("T10Y2Y", limit=600) * 100.0  # % -> bp 변환
    hy_oas = fetch_fred_series("BAMLH0A0HYM2", limit=600)
    t10yie = fetch_fred_series("T10YIE", limit=600)

    # 3. 시장 지표 (yfinance, 2년 일별)
    dxy_s = fetch_yf_close("DX-Y.NYB", period="2y")
    wti_s = fetch_yf_close("CL=F", period="2y")
    vix_s = fetch_yf_close("^VIX", period="2y")
    move_s = fetch_yf_close("^MOVE", period="2y")
    sp500_s = fetch_yf_close("^GSPC", period="2y")

    # 공통 영업일 인덱스 생성 (S&P500 거래일 기준)
    master_idx = sp500_s.index if len(sp500_s) > 0 else dgs10.index
    df_all = pd.DataFrame(index=master_idx)

    # 순유동성 일별 매핑 및 4주(20영업일) 변화율 계산
    df_liq_raw = pd.DataFrame({"walcl": walcl, "tga": tga}).ffill().dropna()
    df_liq_raw["rrp"] = rrp.reindex(df_liq_raw.index, method="ffill")
    df_liq_raw["net_liq_t"] = (df_liq_raw["walcl"] - df_liq_raw["tga"] - df_liq_raw["rrp"]) / 1_000_000.0

    df_all["netLiquidityAbs"] = df_liq_raw["net_liq_t"].reindex(master_idx, method="ffill")
    df_all["netLiquidity"] = df_all["netLiquidityAbs"].pct_change(periods=20) * 100.0

    df_all["ust10y"] = dgs10.reindex(master_idx, method="ffill")
    df_all["curve10y2y"] = t10y2y.reindex(master_idx, method="ffill")
    df_all["hySpread"] = hy_oas.reindex(master_idx, method="ffill")
    df_all["bei10y"] = t10yie.reindex(master_idx, method="ffill")
    df_all["dxy"] = dxy_s.reindex(master_idx, method="ffill")
    df_all["wti"] = wti_s.reindex(master_idx, method="ffill")
    df_all["vix"] = vix_s.reindex(master_idx, method="ffill")
    df_all["move"] = move_s.reindex(master_idx, method="ffill")
    df_all["sp500"] = sp500_s

    # 파생 시계열: NAAIM 프록시 & Put/Call 프록시
    ret_20d = (df_all["sp500"] / df_all["sp500"].shift(20) - 1.0) * 100.0
    df_all["naaim"] = (75.0 + ret_20d * 2.5 - (df_all["vix"] - 16.0) * 1.2).clip(15.0, 100.0)
    df_all["putCall"] = (0.62 + (df_all["vix"] / 35.0) * 0.45).clip(0.55, 1.35)

    # ERP 현재값 및 시계열 (현재 Forward E/P 기준 역산 추세 또는 스프레드)
    try:
        spy_info = yf.Ticker("SPY").info
        fwd_pe = spy_info.get("forwardPE") or spy_info.get("trailingPE") or 22.0
        earnings_yield = (1.0 / float(fwd_pe)) * 100.0
        erp_val = safe_round(earnings_yield - df_all["ust10y"].iloc[-1], 2, prev_ind.get("erp", 1.45))
        # 과거 시계열은 S&P500 가격 변동분을 반영한 근사 E/P - 10Y 금리로 산출
        latest_sp = df_all["sp500"].iloc[-1]
        est_ey_series = earnings_yield * (latest_sp / df_all["sp500"])
        df_all["erp"] = est_ey_series - df_all["ust10y"]
    except Exception:
        erp_val = prev_ind.get("erp", 1.45)
        df_all["erp"] = erp_val

    # 최신 단면 값 추출
    latest = df_all.iloc[-1]
    vix_velocity = safe_round(df_all["vix"].iloc[-1] - df_all["vix"].iloc[-2], 1, 0.0) if len(df_all) >= 2 else 0.0

    # 각 지표별 반올림 자릿수 매핑
    decimals_map = {
        "netLiquidity": 2,
        "netLiquidityAbs": 2,
        "ust10y": 2,
        "curve10y2y": 0,
        "hySpread": 2,
        "dxy": 2,
        "wti": 1,
        "bei10y": 2,
        "vix": 1,
        "move": 1,
        "naaim": 1,
        "putCall": 2,
        "erp": 2,
        "sp500": 0,
    }

    new_timeseries = {}
    for col, dec in decimals_map.items():
        if col in df_all.columns:
            lwc_list = series_to_lwc(df_all[col], decimals=dec)
            new_timeseries[col] = merge_lwc_series(prev_ts.get(col, []), lwc_list)

    # 기존 12주 요약 history 호환성 유지
    recent_liq = df_liq_raw["net_liq_t"].dropna().tail(12)
    hist_labels = [dt.strftime("%m/%d") for dt in recent_liq.index]
    hist_liq = [safe_round(v, 2, 6.0) for v in recent_liq.values]
    hist_sp500 = [
        int(round(sp500_s[sp500_s.index <= dt].iloc[-1])) if len(sp500_s[sp500_s.index <= dt]) else int(round(latest["sp500"]))
        for dt in recent_liq.index
    ]

    kst = timezone(timedelta(hours=9))
    now_kst = datetime.now(kst).isoformat()

    payload = {
        "lastUpdated": now_kst,
        "source": "GitHub Actions (FRED + yfinance)",
        "vixVelocity": vix_velocity,
        "indicators": {
            "netLiquidity": safe_round(latest["netLiquidity"], 2, prev_ind.get("netLiquidity", 1.45)),
            "ust10y": safe_round(latest["ust10y"], 2, prev_ind.get("ust10y", 4.18)),
            "curve10y2y": int(round(latest["curve10y2y"])) if not math.isnan(latest["curve10y2y"]) else prev_ind.get("curve10y2y", 28),
            "hySpread": safe_round(latest["hySpread"], 2, prev_ind.get("hySpread", 3.12)),
            "dxy": safe_round(latest["dxy"], 2, prev_ind.get("dxy", 103.65)),
            "wti": safe_round(latest["wti"], 1, prev_ind.get("wti", 69.8)),
            "bei10y": safe_round(latest["bei10y"], 2, prev_ind.get("bei10y", 2.28)),
            "vix": safe_round(latest["vix"], 1, prev_ind.get("vix", 16.4)),
            "move": safe_round(latest["move"], 1, prev_ind.get("move", 94.5)),
            "naaim": safe_round(latest["naaim"], 1, prev_ind.get("naaim", 78.5)),
            "putCall": safe_round(latest["putCall"], 2, prev_ind.get("putCall", 0.82)),
            "erp": erp_val,
        },
        "extra": {
            "netLiquidityAbs": safe_round(latest["netLiquidityAbs"], 2, prev_data.get("extra", {}).get("netLiquidityAbs", 6.18)),
            "sp500": int(round(latest["sp500"])) if not math.isnan(latest["sp500"]) else prev_data.get("extra", {}).get("sp500", 6045),
        },
        "history": {
            "labels": hist_labels,
            "liquidity": hist_liq,
            "sp500": hist_sp500,
        },
        "timeseries": new_timeseries,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"[{now_kst}] macro_data.json 업데이트 완료 (시계열 길이: {len(new_timeseries.get('vix', []))}일)")


if __name__ == "__main__":
    main()