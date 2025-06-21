# technical_indicators.py

import pandas as pd
import numpy as np

def process_stock_data(df, params):
    """
    计算所有需要的技术指标并添加到DataFrame中。
    
    Args:
        df (pd.DataFrame): 包含'Open', 'High', 'Low', 'Close', 'Volume'列的原始数据。
        params (dict): 包含所有指标所需参数的字典。

    Returns:
        pd.DataFrame: 增加了所有指标列的DataFrame。
    """
    # 确保有 'Close' 列
    if 'Close' not in df.columns:
        raise ValueError("DataFrame中缺少 'Close' 列")

    # 1. 计算 SMA (Simple Moving Average) 均线
    for period in params.get('sma_periods', []):
        df[f'sma_{period}'] = df['Close'].rolling(window=period).mean()

    # 2. 计算布林带 (Bollinger Bands)
    boll_period = params.get('boll_period', 20)
    df['boll_mid'] = df['Close'].rolling(window=boll_period).mean()
    std_dev = df['Close'].rolling(window=boll_period).std()
    df['boll_upper'] = df['boll_mid'] + 2 * std_dev
    df['boll_lower'] = df['boll_mid'] - 2 * std_dev

    # 3. 计算唐奇安通道 (Donchian Channel)
    don_period = params.get('donchian_period', 20)
    df['donchian_upper'] = df['High'].rolling(window=don_period).max()
    df['donchian_lower'] = df['Low'].rolling(window=don_period).min()
    df['donchian_mid'] = (df['donchian_upper'] + df['donchian_lower']) / 2

    # 4. 计算 MACD (Moving Average Convergence Divergence)
    macd_p = params.get('macd_params', {'fast': 12, 'slow': 26, 'signal': 9})
    ema_fast = df['Close'].ewm(span=macd_p['fast'], adjust=False).mean()
    ema_slow = df['Close'].ewm(span=macd_p['slow'], adjust=False).mean()
    df['macd'] = ema_fast - ema_slow
    df['signal'] = df['macd'].ewm(span=macd_p['signal'], adjust=False).mean()
    df['hist'] = 2*(df['macd'] - df['signal'])

    # 5. 计算 RSI (Relative Strength Index)
    rsi_p = params.get('rsi_params', {'n': 14})
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=rsi_p['n']).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=rsi_p['n']).mean()
    rs = gain / loss
    df['rsi'] = 100 - (100 / (1 + rs))

    # 6. 计算 KDJ
    kdj_p = params.get('kdj_params', {'n': 9, 'k_period': 3, 'd_period': 3})
    low_n = df['Low'].rolling(window=kdj_p['n']).min()
    high_n = df['High'].rolling(window=kdj_p['n']).max()
    rsv = (df['Close'] - low_n) / (high_n - low_n) * 100
    df['kdj_k'] = rsv.ewm(com=kdj_p['k_period'] - 1, adjust=False).mean()
    df['kdj_d'] = df['kdj_k'].ewm(com=kdj_p['d_period'] - 1, adjust=False).mean()
    df['kdj_j'] = 3 * df['kdj_k'] - 2 * df['kdj_d']

    # 7. 计算 CCI (Commodity Channel Index)
    cci_p = params.get('cci_params', {'n': 14})
    tp = (df['High'] + df['Low'] + df['Close']) / 3
    ma_tp = tp.rolling(window=cci_p['n']).mean()
    md_tp = (tp - ma_tp).abs().rolling(window=cci_p['n']).mean()
    df['cci'] = (tp - ma_tp) / (0.015 * md_tp)

    # 8. 计算 ATR (Average True Range)
    atr_p = params.get('atr_params', {'n': 14})
    h_l = df['High'] - df['Low']
    h_pc = (df['High'] - df['Close'].shift(1)).abs()
    l_pc = (df['Low'] - df['Close'].shift(1)).abs()
    tr = pd.concat([h_l, h_pc, l_pc], axis=1).max(axis=1)
    df['atr'] = tr.rolling(window=atr_p['n']).mean()
    
    # 9. 计算 BBW (Bollinger Bands Width)
    df['bbw'] = (df['boll_upper'] - df['boll_lower']) / df['boll_mid']

    return df

def find_macd_cross(macd, signal):
    """
    寻找MACD金叉和死叉点。
    
    Args:
        macd (pd.Series): MACD线。
        signal (pd.Series): 信号线。

    Returns:
        tuple: (金叉索引列表, 死叉索引列表)。
    """
    # 计算差值
    diff = macd - signal
    
    # 寻找穿越零轴的点
    # 金叉：前一天diff < 0，当天diff >= 0
    buy_signals = np.where((diff.shift(1) < 0) & (diff >= 0))[0]
    
    # 死叉：前一天diff > 0，当天diff <= 0
    sell_signals = np.where((diff.shift(1) > 0) & (diff <= 0))[0]
    
    return buy_signals, sell_signals