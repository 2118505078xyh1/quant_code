# core/data_handler.py

import pandas as pd
import numpy as np


def standardize_dataframe(df):
    """标准化DataFrame列名。"""
    rename_map = {
        "date": "Date",
        "open": "Open",
        "high": "High",
        "low": "Low",
        "close": "Close",
        "volume": "Volume",
    }
    df = df.rename(columns=rename_map)
    required_cols = ["Date", "Open", "High", "Low", "Close", "Volume"]
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"错误：DataFrame缺少必需列: {col}")
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values(by="Date").reset_index(drop=True)
    return df


def calculate_indicators(df, params):
    """计算所有需要的技术指标并返回新的DataFrame。"""
    df = df.copy()

    # SMA
    for period in params.get("sma_periods", []):
        df[f"sma_{period}"] = df["Close"].rolling(window=period).mean()

    # Boll
    boll_period = params.get("boll_period", 20)
    df["boll_mid"] = df["Close"].rolling(window=boll_period).mean()
    std_dev = df["Close"].rolling(window=boll_period).std()
    df["boll_upper"] = df["boll_mid"] + 2 * std_dev
    df["boll_lower"] = df["boll_mid"] - 2 * std_dev
    df["bbw"] = (df["boll_upper"] - df["boll_lower"]) / df["boll_mid"]

    # Donchian
    don_period = params.get("donchian_period", 20)
    df["donchian_upper"] = df["High"].rolling(window=don_period).max()
    df["donchian_lower"] = df["Low"].rolling(window=don_period).min()
    df["donchian_mid"] = (df["donchian_upper"] + df["donchian_lower"]) / 2

    # MACD
    macd_p = params.get("macd_params", {})
    ema_fast = df["Close"].ewm(span=macd_p.get("fast", 12), adjust=False).mean()
    ema_slow = df["Close"].ewm(span=macd_p.get("slow", 26), adjust=False).mean()
    df["macd"] = ema_fast - ema_slow
    df["signal"] = df["macd"].ewm(span=macd_p.get("signal", 9), adjust=False).mean()
    df["hist"] = df["macd"] - df["signal"]

    # RSI
    rsi_n = params.get("rsi_params", {}).get("n", 14)
    delta = df["Close"].diff()
    gain = delta.where(delta > 0, 0).ewm(alpha=1 / rsi_n, adjust=False).mean()
    loss = -delta.where(delta < 0, 0).ewm(alpha=1 / rsi_n, adjust=False).mean()
    rs = gain / loss
    df["rsi"] = 100 - (100 / (1 + rs))

    # KDJ
    kdj_p = params.get("kdj_params", {})
    n, k_p, d_p = kdj_p.get("n", 9), kdj_p.get("k_period", 3), kdj_p.get("d_period", 3)
    low_n = df["Low"].rolling(window=n).min()
    high_n = df["High"].rolling(window=n).max()
    rsv = (df["Close"] - low_n) / (high_n - low_n).replace(0, np.nan) * 100
    df["kdj_k"] = rsv.ewm(com=k_p - 1, adjust=False).mean()
    df["kdj_d"] = df["kdj_k"].ewm(com=d_p - 1, adjust=False).mean()
    df["kdj_j"] = 3 * df["kdj_k"] - 2 * df["kdj_d"]

    # SMA差
    try:
        p1, p2 = params.get("sma_periods", [5, 20])[:2]
        df["sma_diff"] = df[f"sma_{p1}"] - df[f"sma_{p2}"]
    except (KeyError, IndexError):
        df["sma_diff"] = 0

    return df


def find_macd_cross(macd, signal):
    """寻找MACD金叉和死叉点。"""
    if (
        macd is None
        or not isinstance(macd, pd.Series)
        or signal is None
        or not isinstance(signal, pd.Series)
    ):
        return np.array([]), np.array([])
    diff = macd - signal
    buy_signals = np.where((diff.shift(1) < 0) & (diff >= 0))[0]
    sell_signals = np.where((diff.shift(1) > 0) & (diff <= 0))[0]
    return buy_signals, sell_signals
