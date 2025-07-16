# core/strategies.py

import pandas as pd


class BaseStrategy:
    """策略基类"""

    def __init__(self, params={}):
        self.params = params

    def next(self, position, data_row):
        raise NotImplementedError


class SingleMAStrategy(BaseStrategy):
    """单均线策略"""

    def next(self, position, data_row):
        maperiod = self.params.get("maperiod", 20)
        ma_col = f"sma_{maperiod}"

        if pd.isna(data_row[ma_col]) or pd.isna(data_row["prev_close"]):
            return None

        is_cross_up = (
            data_row["prev_close"] < data_row[f"prev_{ma_col}"]
            and data_row["Close"] > data_row[ma_col]
        )
        is_cross_down = (
            data_row["prev_close"] > data_row[f"prev_{ma_col}"]
            and data_row["Close"] < data_row[ma_col]
        )

        if position == 0 and is_cross_up:
            return "buy"
        elif position > 0 and is_cross_down:
            return "sell"
        return None


class DoubleMAStrategy(BaseStrategy):
    """双均线策略 (金叉/死叉)"""

    def next(self, position, data_row):
        short_p = self.params.get("short_maperiod", 5)
        long_p = self.params.get("long_maperiod", 20)

        short_ma_col = f"sma_{short_p}"
        long_ma_col = f"sma_{long_p}"

        if (
            pd.isna(data_row[short_ma_col])
            or pd.isna(data_row[long_ma_col])
            or pd.isna(data_row[f"prev_{short_ma_col}"])
            or pd.isna(data_row[f"prev_{long_ma_col}"])
        ):
            return None

        is_golden_cross = (
            data_row[f"prev_{short_ma_col}"] <= data_row[f"prev_{long_ma_col}"]
            and data_row[short_ma_col] > data_row[long_ma_col]
        )

        is_death_cross = (
            data_row[f"prev_{short_ma_col}"] >= data_row[f"prev_{long_ma_col}"]
            and data_row[short_ma_col] < data_row[long_ma_col]
        )

        if position == 0 and is_golden_cross:
            return "buy"
        elif position > 0 and is_death_cross:
            return "sell"
        return None
