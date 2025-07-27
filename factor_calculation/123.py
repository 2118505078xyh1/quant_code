def calculate_indicators(df, params):
    """计算所有需要的技术指标并返回新的DataFrame。"""
    df = df.copy()

    # SMA   close
    for period in params.get("sma_periods", []):
        df[f"sma_{period}"] = df["close"].rolling(window=period).mean()

    # Boll         close
    boll_period = params.get("boll_period", 20)
    df["boll_mid"] = df["close"].rolling(window=boll_period).mean()
    std_dev = df["close"].rolling(window=boll_period).std()
    df["boll_upper"] = df["boll_mid"] + 2 * std_dev
    df["boll_lower"] = df["boll_mid"] - 2 * std_dev
    df["bbw"] = (df["boll_upper"] - df["boll_lower"]) / df["boll_mid"]

    # Donchian     high,low
    don_period = params.get("donchian_period", 20)
    df["donchian_upper"] = df["high"].rolling(window=don_period).max()
    df["donchian_lower"] = df["low"].rolling(window=don_period).min()
    df["donchian_mid"] = (df["donchian_upper"] + df["donchian_lower"]) / 2

    # MACD          close
    macd_p = params.get("macd_params", {})
    ema_fast = df["close"].ewm(span=macd_p.get("fast", 12), adjust=False).mean()
    ema_slow = df["close"].ewm(span=macd_p.get("slow", 26), adjust=False).mean()
    df["macd"] = ema_fast - ema_slow
    df["signal"] = df["macd"].ewm(span=macd_p.get("signal", 9), adjust=False).mean()
    df["hist"] = df["macd"] - df["signal"]

    # RSI   close
    rsi_n = params.get("rsi_params", {}).get("n", 14)
    delta = df["close"].diff()
    gain = delta.where(delta > 0, 0).ewm(alpha=1 / rsi_n, adjust=False).mean()
    loss = -delta.where(delta < 0, 0).ewm(alpha=1 / rsi_n, adjust=False).mean()
    rs = gain / loss
    df["rsi"] = 100 - (100 / (1 + rs))

    # KDJ   high,low,close
    kdj_p = params.get("kdj_params", {})
    n, k_p, d_p = kdj_p.get("n", 9), kdj_p.get("k_period", 3), kdj_p.get("d_period", 3)
    low_n = df["low"].rolling(window=n).min()
    high_n = df["high"].rolling(window=n).max()
    rsv = (df["close"] - low_n) / (high_n - low_n).replace(0, np.nan) * 100
    df["kdj_k"] = rsv.ewm(com=k_p - 1, adjust=False).mean()
    df["kdj_d"] = df["kdj_k"].ewm(com=d_p - 1, adjust=False).mean()
    df["kdj_j"] = 3 * df["kdj_k"] - 2 * df["kdj_d"]

    # SMA差   close
    try:
        p1, p2 = params.get("sma_periods", [5, 20])[:2]
        df["sma_diff"] = df[f"sma_{p1}"] - df[f"sma_{p2}"]
    except (KeyError, IndexError):
        df["sma_diff"] = 0

    return df
