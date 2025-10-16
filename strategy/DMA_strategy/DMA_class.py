# version2.0
import pandas as pd
import numpy as np
import time
import sys
from pathlib import Path
from typing import Dict


# --- 策略类 ---
class DoubleMAStrategy:

    def __init__(self, df: pd.DataFrame, params: Dict[str, int]):
        """策略类的构造函数。"""
        need_columns = {"date", "open", "close"}
        if not need_columns.issubset(df.columns):
            missing = need_columns - set(df.columns)
            raise ValueError(f"输入数据缺少必需的列: {missing}")
        self.df = df[list(need_columns)].copy()
        self.ma_params = params

    def generate_signal(self) -> pd.DataFrame:
        """生成交易信号。这是策略的核心逻辑。所有计算逻辑都在此方法中。"""
        ma_period = self.ma_params.get("maperiod", "NAN")  # 默认值为 "NAN"
        ma_col_name = f"ma{ma_period}"
        # 1. 准备用于计算的数据
        self.df["pre_close"] = self.df["close"].shift(1)
        # 2. 计算技术指标 (Moving Average)
        self.df[ma_col_name] = self.df["pre_close"].rolling(window=ma_period).mean()
        self.df.dropna(subset=[ma_col_name], inplace=True)
        if self.df.empty:
            return self.df
        # 3. 生成交易信号 (Signal Generation)
        tolerance = 1e-5
        is_close = np.isclose(self.df["pre_close"], self.df[ma_col_name], rtol=tolerance)
        is_strictly_above = self.df["pre_close"] > self.df[ma_col_name]
        # 状态1: 明确在上方 (在上方且不处于close状态)
        state_above = is_strictly_above & (~is_close)
        # 状态2: 明确在下方 (不在上方且不处于close状态)
        state_below = (~is_strictly_above) & (~is_close)
        conditions = [state_above, state_below]
        choices = [1, -1]
        state_series = pd.Series(np.select(conditions, choices, default=np.nan), index=self.df.index)
        state_series_filled = state_series.ffill().fillna(0)
        self.df["buy"] = (state_series_filled == 1) & (state_series_filled.shift(1) == -1)
        self.df["sell"] = (state_series_filled == -1) & (state_series_filled.shift(1) == 1)
        # 4. 返回包含信号的DataFrame
        return self.df.reset_index(drop=True)


class DoubleMAStrategy2:

    def __init__(self, df: pd.DataFrame, params: dict[str, int]):
        """策略类的构造函数。"""
        need_columns = {"date", "open", "close"}
        if not need_columns.issubset(df.columns):
            missing = need_columns - set(df.columns)
            raise ValueError(f"输入数据缺少必需的列: {missing}")
        self.df = df[list(need_columns)].copy()
        self.ma_params = params

    def generate_signal(self) -> pd.DataFrame:
        """生成交易信号。这是策略的核心逻辑。所有计算逻辑都在此方法中。"""
        ma_period = self.ma_params.get("maperiod", "NAN")  # 默认值为 "NAN"
        ma_col_name = f"ma{ma_period}"
        # 1. 准备用于计算的数据
        self.df["pre_close"] = self.df["close"].shift(1)
        # 2. 计算技术指标 (Moving Average)
        self.df[ma_col_name] = self.df["pre_close"].rolling(window=ma_period).mean()
        self.df.dropna(subset=[ma_col_name], inplace=True)
        if self.df.empty:
            return self.df
        # 3. 生成交易信号 (Signal Generation)
        tolerance = 1e-5
        is_close = np.isclose(self.df["pre_close"], self.df[ma_col_name], rtol=tolerance)
        is_strictly_above = self.df["pre_close"] > self.df[ma_col_name]
        # 状态1: 明确在上方 (在上方且不处于close状态)
        state_above = is_strictly_above & (~is_close)
        # 状态2: 明确在下方 (不在上方且不处于close状态)
        state_below = (~is_strictly_above) & (~is_close)
        conditions = [state_above, state_below]
        choices = [1, -1]
        state_series = pd.Series(np.select(conditions, choices, default=np.nan), index=self.df.index)
        self.df["buy"] = state_series == 1
        self.df["sell"] = state_series == -1
        # 4. 返回包含信号的DataFrame
        return self.df.reset_index(drop=True)


class DoubleMAStrategy3:
    """params_name:short_period,long_period"""

    def __init__(self, df: pd.DataFrame, params: dict[str, int]):
        """策略类的构造函数。"""
        need_columns = {"date", "open", "close", "hfq_close", "hfq_open"}
        if not need_columns.issubset(df.columns):
            missing = need_columns - set(df.columns)
            raise ValueError(f"输入数据缺少必需的列: {missing}")
        self.df = df[list(need_columns)].copy()
        self.ma_params = params

    def generate_signal(self) -> pd.DataFrame:
        """生成交易信号。这是策略的核心逻辑。所有计算逻辑都在此方法中。"""
        short_period = self.ma_params.get("short_period", "NAN")
        ma_short_col_name = f"ma{short_period}"
        long_period = self.ma_params.get("long_period", "NAN")
        ma_long_col_name = f"ma{long_period}"
        # 1. 准备用于计算的数据
        self.df["pre_close"] = self.df["close"].shift(1)
        # self.df["hfq_pre_close"] = self.df["hfq_close"].shift(1)
        # 2. 计算技术指标 (Moving Average)
        signal_by_col = "pre_close"
        self.df[ma_short_col_name] = self.df[signal_by_col].rolling(window=short_period).mean()
        self.df[ma_long_col_name] = self.df[signal_by_col].rolling(window=long_period).mean()
        self.df.dropna(subset=[ma_long_col_name], inplace=True)
        if self.df.empty:
            return self.df
        # 3. 生成交易信号 (Signal Generation)
        tolerance = 1e-5
        is_close = np.isclose(self.df[ma_short_col_name], self.df[ma_long_col_name], rtol=tolerance)
        is_strictly_above = self.df[ma_short_col_name] > self.df[ma_long_col_name]
        # 状态1: 明确在上方 (在上方且不处于close状态)
        state_above = is_strictly_above & (~is_close)
        # 状态2: 明确在下方 (不在上方且不处于close状态)
        state_below = (~is_strictly_above) & (~is_close)
        conditions = [state_above, state_below]
        choices = [1, -1]
        state_series = pd.Series(np.select(conditions, choices, default=np.nan), index=self.df.index)
        self.df["buy"] = state_series == 1
        self.df["sell"] = state_series == -1
        # 4. 返回包含信号的DataFrame
        return self.df.reset_index(drop=True)


# --- 主程序入口 ---
if __name__ == "__main__":
    # csv_path = './股指/上证指数-19901219-20250609.csv'
    # csv_path = './股指/纳斯达克-19910812-20250606.csv'
    # csv_path = './stock/601898.csv'
    # df = pd.read_csv(csv_path, parse_dates=['date'], index_col='date')
    # DATA_ROOT = '<data_root>/stock_data_parquet/'
    # df = pd.read_parquet(DATA_ROOT,engine='pyarrow',filters=[('code', '==', '601898')],)
    project_code = Path(__file__).parent.parent.parent
    sys.path.append(str(project_code))
    from get_data import get_data_from_db
    from strategy_engine import Cerebro, Cerebro_pyd
    from strategy_report import plot_performance, generate_html_report, get_his_list, metrics_as_string
    from strategy_metrics import calculate_performance_metrics, calculate_performance_metrics_pyc, calculate_performance_metrics_multi

    t0 = time.time()
    code = "601898"
    df = get_data_from_db(code)[code]
    strategy_params = {"short_period": 2, "long_period": 23}
    strategy_name = f"DMA(params={strategy_params.get('short_period', 'NAN'),strategy_params.get('long_period', 'NAN')})@{code}"
    strategy = DoubleMAStrategy3(df, strategy_params)
    sig_df = strategy.generate_signal()
    t1 = time.time()
    print(f"生成信号用时: {(t1-t0):.5f}s")
    cerebro = Cerebro()
    start_date = "2000-01-01"
    end_date = "2030-01-01"
    cerebro.add_data(df=sig_df, start_date=start_date, end_date=end_date)
    initial_cash = 1000000
    commission_rate = 0.0003
    cerebro.add_cash_and_comm(cash=initial_cash, buy_comm=commission_rate, sell_comm=commission_rate)
    value_df, trade_df = cerebro.run()
    t2 = time.time()
    print(f"回测用时: {(t2-t1):.5f}s")

    # 拓展功能
    bench_df = df.loc[(df["date"] >= start_date) & (df["date"] <= end_date), ["date", "close", "open"]].set_index("date")
    bench_values = bench_df["close"].to_numpy() / bench_df["open"].iloc[0]
    trade_df["code"] = code
    value_df = value_df.reindex(bench_df.index, method="bfill")
    dates = value_df.index.to_numpy()
    strategy_values = value_df["strategy_value"].to_numpy()
    hold_values = value_df["hold_value"].to_numpy()
    mask = trade_df["action"].isin(["sell", "final_hold"])
    pnls = trade_df.loc[mask, "pnl"].to_numpy()  # series直接操作 转成 ndarray
    results_dict = calculate_performance_metrics_multi(dates, hold_values, strategy_values, bench_values, pnls, initial_cash, strategy_name)
    results_str = metrics_as_string(results_dict)
    t3 = time.time()
    print(f"计算性能指标,性能字典转字符串用时: {(t3-t2):.5f}s")
    print(f"回测总用时: {(t3-t0):.5f}s")
    print(results_str)
    # print(bench_df)

    is_csv = True
    is_html = True
    is_draw = False
    path_list = []
    if is_csv:
        csv_path = Path(__file__).parent / f"{strategy_name}.csv"
        trade_df.to_csv(csv_path)
        print(f"回测结果已保存至csv文件,位置 {csv_path}")
        path_list.append(csv_path)
    if is_html:
        trade_df = trade_df.loc[trade_df["action"] != ""]
        his_series = get_his_list(trade_df)
        html_path = Path(__file__).parent / f"{strategy_name}.html"
        generate_html_report(his_series, html_path, strategy_name, results_dict)
        path_list.append(html_path)
    if is_draw:
        plot_path = Path(__file__).parent / f"{strategy_name}.png"  # png/jpg
        plot_performance(dates, strategy_values, bench_values, plot_path, strategy_name)
        path_list.append(plot_path)
    t4 = time.time()
    print(f"生成html,csv用时: {(t4-t3):.5f}s")
    print(f"回测总用时: {(t4-t0):.5f}s")

# ============================== 回测结果及分析 ==============================
# Strategy: DMA(params=(2, 23))@601898
# Period: 2008-02-01 ~ 2025-08-08 (17.52 years)
# Start Value: 1,000,000.00 | End Value: 1,651,168.93
# ----------------------------------------------------------------------
# Returns:        |       Strategy |      Benchmark |         Excess
# Total Return    |         65.12% |        -48.58% |        113.70% |
# CAGR            |          2.90% |         -3.73% |          6.63% |
# ----------------------------------------------------------------------
# Risk Metrics:
# Volatility      |         27.79% |         40.10% |         28.41% |
# Max Drawdown    |        -45.30% |        -84.89% |        -78.54% |
# Calmar Ratio    |           0.06 |          -0.04 |           0.08 |
# Sharpe Ratio    |           0.14 |           0.04 |           0.08 |
# Sortino:   0.21 |Alpha:     0.03 |Beta:      0.49 |
# ----------------------------------------------------------------------
# Trading Statistics:
# Total Trades:   162 |Profit Trades:        48 |Loss Trades:    114 |
# Win Rate:    29.63% |Daily Win Rate:   23.82% |
# P/L Ratio:     2.66 |Trade Freq(/year):  9.25 |
# ======================================================================
