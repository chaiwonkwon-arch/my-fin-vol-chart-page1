import os
import json
import math
from datetime import datetime, timezone, timedelta
import requests
import pandas as pd
import yfinance as yf

FRED_API_KEY = os.environ.get("FRED_API_KEY", "").strip()
OUTPUT_FILE = "macro_data.json"


def load_existing_json():
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def fetch_fred_series(series_id: str, limit: int = 40) -> pd.Series:
    """FRED API에서 최근 관측치를 조회하여 날짜 인덱스 Series로 반환"""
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
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    obs = resp.json().get("observations", [])
    records = {}
    for row in obs:
        val_str = row.get("value", ".")
        if val_str != "." and val_str is not None:
            try:
                records[pd.to_datetime(row["date"])] = float(val_str)
            except ValueError:
                continue
    s = pd.Series(records).sort_index()
    return s


def fetch_yf_close(ticker: str, period: str = "6mo") -> pd.Series:
    """yfinance에서 종가 시계열 조회"""
    df = yf.download(ticker, period=period, interval="1d", progress=False, auto_adjust=True)
    if df.empty:
        return pd.Series(dtype=float)
    if isinstance(df.columns, pd.MultiIndex):
        close = df["Close"][ticker].dropna()
    else:
        close = df["Close"].dropna()
    return close


def safe_round(val, decimals=2, fallback=None):
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return fallback
    return round(float(val), decimals)


def main():
    prev_data = load_existing_json()
    prev_ind = prev_data.get("indicators", {})

    # 1. 연준 순유동성 (WALCL [백만$] - WTREGEN [백만$] - RRPONTSYD [십억$ -> 백만$ 변환])
    walcl = fetch_fred_series("WALCL", limit=30)         # Millions of Dollars (주간)
    tga = fetch_fred_series("WTREGEN", limit=30)         # Millions of Dollars (주간)
    rrp = fetch_fred_series("RRPONTSYD", limit=90) * 1000.0  # Billions -> Millions 변환

    # 주간 기준 리샘플링 및 결합
    df_liq = pd.DataFrame({"walcl": walcl, "tga": tga}).ffill().dropna()
    rrp_weekly = rrp.resample("W-WED").last().ffill()
    df_liq["rrp"] = rrp_weekly.reindex(df_liq.index, method="ffill")
    df_liq = df_liq.dropna()
    df_liq["net_liq_t"] = (df_liq["walcl"] - df_liq["tga"] - df_liq["rrp"]) / 1_000_000.0  # 조 달러($T)

    if len(df_liq) >= 5:
        latest_liq = df_liq["net_liq_t"].iloc[-1]
        prev4w_liq = df_liq["net_liq_t"].iloc[-5]
        net_liq_4w_pct = safe_round(((latest_liq - prev4w_liq) / abs(prev4w_liq)) * 100.0, 2, 1.45)
        net_liq_abs = safe_round(latest_liq, 2, 6.18)
    else:
        net_liq_4w_pct = prev_ind.get("netLiquidity", 1.45)
        net_liq_abs = prev_data.get("extra", {}).get("netLiquidityAbs", 6.18)

    # 2. 금리·신용·기대인플레이션 (FRED)
    dgs10 = fetch_fred_series("DGS10", limit=15)
    t10y2y = fetch_fred_series("T10Y2Y", limit=15)
    hy_oas = fetch_fred_series("BAMLH0A0HYM2", limit=15)
    t10yie = fetch_fred_series("T10YIE", limit=15)

    ust10y_val = safe_round(dgs10.iloc[-1], 2, prev_ind.get("ust10y", 4.18))
    curve10y2y_val = int(round(t10y2y.iloc[-1] * 100)) if len(t10y2y) > 0 else prev_ind.get("curve10y2y", 28)
    hy_val = safe_round(hy_oas.iloc[-1], 2, prev_ind.get("hySpread", 3.12))
    bei_val = safe_round(t10yie.iloc[-1], 2, prev_ind.get("bei10y", 2.28))

    # 3. 달러(DXY), WTI 유가, VIX, MOVE, S&P500 (yfinance)
    dxy_s = fetch_yf_close("DX-Y.NYB", period="3mo")
    wti_s = fetch_yf_close("CL=F", period="3mo")
    vix_s = fetch_yf_close("^VIX", period="3mo")
    move_s = fetch_yf_close("^MOVE", period="3mo")
    sp500_s = fetch_yf_close("^GSPC", period="6mo")

    dxy_val = safe_round(dxy_s.iloc[-1] if len(dxy_s) else None, 2, prev_ind.get("dxy", 103.65))
    wti_val = safe_round(wti_s.iloc[-1] if len(wti_s) else None, 1, prev_ind.get("wti", 69.8))

    if len(vix_s) >= 2:
        vix_val = safe_round(vix_s.iloc[-1], 1, 16.4)
        vix_velocity = safe_round(vix_s.iloc[-1] - vix_s.iloc[-2], 1, 0.0)
    else:
        vix_val = prev_ind.get("vix", 16.4)
        vix_velocity = 0.0

    move_val = safe_round(move_s.iloc[-1] if len(move_s) else None, 1, prev_ind.get("move", 94.5))
    sp500_latest = int(round(sp500_s.iloc[-1])) if len(sp500_s) else prev_data.get("extra", {}).get("sp500", 6045)

    # 4. NAAIM / Put-Call / ERP (무료 API 제한 지표: 시장 추세/변동성 기반 프록시 계산 또는 직전값 유지)
    # SPY 20일 모멘텀과 VIX 수준을 결합한 액티브 노출 프록시 (수동 수정 시 localStorage에서 관리 가능)
    if len(sp500_s) >= 21:
        ret_20d = (sp500_s.iloc[-1] / sp500_s.iloc[-21] - 1.0) * 100.0
        naaim_proxy = max(15.0, min(100.0, 75.0 + ret_20d * 2.5 - (vix_val - 16.0) * 1.2))
        naaim_val = safe_round(naaim_proxy, 1, prev_ind.get("naaim", 78.5))
    else:
        naaim_val = prev_ind.get("naaim", 78.5)

    # Put/Call 프록시 (VIX 상관 기반 추정, 직전 수동값 존재 시 참고)
    put_call_proxy = max(0.55, min(1.35, 0.62 + (vix_val / 35.0) * 0.45))
    put_call_val = safe_round(put_call_proxy, 2, prev_ind.get("putCall", 0.82))

    # ERP = S&P500 Forward E/P (yfinance trailing/forward PE 역수 활용) - 10Y 금리
    try:
        spy_info = yf.Ticker("SPY").info
        fwd_pe = spy_info.get("forwardPE") or spy_info.get("trailingPE") or 22.0
        earnings_yield = (1.0 / float(fwd_pe)) * 100.0
        erp_val = safe_round(earnings_yield - ust10y_val, 2, prev_ind.get("erp", 1.45))
    except Exception:
        erp_val = prev_ind.get("erp", 1.45)

    # 5. 최근 12주 순유동성 vs S&P500 시계열 구성
    recent_liq = df_liq["net_liq_t"].tail(12)
    hist_labels = [dt.strftime("%m/%d") for dt in recent_liq.index]
    hist_liq = [safe_round(v, 2, 6.0) for v in recent_liq.values]

    hist_sp500 = []
    for dt in recent_liq.index:
        sub_sp = sp500_s[sp500_s.index <= dt]
        hist_sp500.append(int(round(sub_sp.iloc[-1])) if len(sub_sp) else sp500_latest)

    kst = timezone(timedelta(hours=9))
    now_kst = datetime.now(kst).isoformat()

    payload = {
        "lastUpdated": now_kst,
        "source": "GitHub Actions (FRED + yfinance)",
        "vixVelocity": vix_velocity,
        "indicators": {
            "netLiquidity": net_liq_4w_pct,
            "ust10y": ust10y_val,
            "curve10y2y": curve10y2y_val,
            "hySpread": hy_val,
            "dxy": dxy_val,
            "wti": wti_val,
            "bei10y": bei_val,
            "vix": vix_val,
            "move": move_val,
            "naaim": naaim_val,
            "putCall": put_call_val,
            "erp": erp_val,
        },
        "extra": {
            "netLiquidityAbs": net_liq_abs,
            "sp500": sp500_latest,
        },
        "history": {
            "labels": hist_labels,
            "liquidity": hist_liq,
            "sp500": hist_sp500,
        },
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"[{now_kst}] macro_data.json 업데이트 완료: {payload['indicators']}")


if __name__ == "__main__":
    main()