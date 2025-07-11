# config.py

# 默认图表参数
from test import DATA_ROOT


DEFAULT_CHART_PARAMS = {
    'sma_periods': [1, 5, 20],
    'boll_period': 20,
    'donchian_period': 20,
    'macd_params': {'fast': 12, 'slow': 26, 'signal': 9},
    'rsi_params': {'n': 14},
    'kdj_params': {'n': 9, 'k_period': 3, 'd_period': 3},
    'cci_params': {'n': 14},
    'atr_params': {'n': 14},
}

# 默认主图/副图指标名称
MAIN_INDICATOR_NAMES = ['SMA均线', '布林带(Boll)', '唐奇安通道']
SUB_INDICATOR_NAMES = ['SMA差', '成交量', 'MACD', 'RSI', 'KDJ', 'CCI', 'ATR', 'BBW']

# 默认回测参数
DEFAULT_BACKTEST_PARAMS = {
    'initial_cash': 1000000,
    'commission_rate': 0.0003,
}
