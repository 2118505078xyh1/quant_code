# 2025/7/15 xyh
import pandas as pd
import numpy as np
import time
import os
import sys


# --- 策略类 ---
class SimpleMAStrategy:

    def __init__(self, df: pd.DataFrame, params: dict):
        """策略类的构造函数。"""
        need_columns = {"date", "open", "close"}
        if not need_columns.issubset(df.columns):
            missing = need_columns - set(df.columns)
            raise ValueError(f"输入数据缺少必需的列: {missing}")
        self.df = df[["date", "open", "close"]].copy()
        self.ma_params = params

    def generate_signal(self) -> pd.DataFrame:
        """生成交易信号。这是策略的核心逻辑。所有计算逻辑都在此方法中。"""
        ma_period = self.ma_params.get("maperiod", 30)  # 默认值为30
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


class SimpleMAStrategy2:

    def __init__(self, df: pd.DataFrame, params: dict):
        """策略类的构造函数。"""
        need_columns = {"date", "open", "close"}
        if not need_columns.issubset(df.columns):
            missing = need_columns - set(df.columns)
            raise ValueError(f"输入数据缺少必需的列: {missing}")
        self.df = df[["date", "open", "close"]].copy()
        self.ma_params = params

    def generate_signal(self) -> pd.DataFrame:
        """生成交易信号。这是策略的核心逻辑。所有计算逻辑都在此方法中。"""
        ma_period = self.ma_params.get("maperiod", 30)  # 默认值为30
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


class SimpleMAStrategy3:

    def __init__(self, df: pd.DataFrame, params: dict):
        """策略类的构造函数。"""
        need_columns = {"date", "open", "close"}
        if not need_columns.issubset(df.columns):
            missing = need_columns - set(df.columns)
            raise ValueError(f"输入数据缺少必需的列: {missing}")
        self.df = df[["date", "open", "close"]].copy()
        self.ma_params = params

    def generate_signal(self) -> pd.DataFrame:
        """生成交易信号。这是策略的核心逻辑。所有计算逻辑都在此方法中。"""
        ma_period = self.ma_params.get("maperiod", 30)  # 默认值为30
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


# --- 主程序入口 ---
if __name__ == "__main__":
    # csv_path = './股指/上证指数-19901219-20250609.csv'
    # csv_path = './股指/纳斯达克-19910812-20250606.csv'
    # csv_path = './stock/601898.csv'
    # df = pd.read_csv(csv_path, parse_dates=['date'], index_col='date')
    # DATA_ROOT = '<data_root>/stock_data_parquet/'
    # df = pd.read_parquet(DATA_ROOT,engine='pyarrow',filters=[('code', '==', '601898')],)

    import duckdb

    dir = os.path.dirname(os.path.abspath(__file__))
    dir1 = os.path.dirname(dir)
    dir2 = os.path.dirname(dir1)
    sys.path.append(dir1)
    sys.path.append(dir2)
    from path_local import stocks_database_path

    database_path = stocks_database_path
    con = duckdb.connect(f"{database_path}")  # 建议用 .duckdb 文件，方便持久化
    stocks_name1 = "stocks_data"
    df = con.execute(f"SELECT * FROM {stocks_name1} where code = '601898' ;").fetchdf()
    df = df.set_index("date").sort_index().reset_index()

    start_date = "2015-04-07"
    end_date = "2030-01-01"

    initial_cash = 1000000
    commission_rate = 0.0003

    # *定义策略参数字典
    # 向 Cerebro 传递策略类和参数字典
    from core_backtrader import Cerebro

    strategy_params = {"maperiod": 60}
    time_init = time.time()
    cerebro = Cerebro(
        df,
        start_date,
        end_date,
        strategy_class=SimpleMAStrategy3,
        strategy_params=strategy_params,
        cash=initial_cash,
        buy_comm=commission_rate,
        sell_comm=commission_rate,
    )
    t1 = time.time()
    big_df = cerebro.run()
    t2 = time.time()
    print(f"回测用时: {(t2-t1):.2f}s")
    big_df.to_csv("strategy/sma.csv")
    df2 = big_df[["date", "state", "hold_position", "comm", "buy_cost", "total_value", "gross_pnl", "net_pnl"]]
    # 拓展功能
    from expand import plot_performance, generate_html_report, print_results, score_strategy

    strategy_name = f"SMA(MA={strategy_params.get('maperiod', 30)})"
    is_draw = False
    is_html = False
    if is_draw:
        title_str = f"策略资产净值曲线 {strategy_name}"
        plot_path = os.path.join(dir, f"{strategy_name}.png")  # png/jpg
        df = big_df[["date", "total_value", "bench_value"]].copy()
        df["total_value"] = df["total_value"] / initial_cash
        df["bench_value"] = df["bench_value"] / initial_cash
        plot_performance(df, title_str, plot_path)
    title_str = strategy_name
    dict_all = print_results(big_df[["date", "total_value", "bench_value", "state", "hold_position", "net_pnl"]], initial_cash, title_str)
    if is_html:
        html_path = os.path.join(dir, f"{strategy_name}.html")
        generate_html_report(html_path, big_df[["date", "history_log"]], dict_all)
    score = score_strategy(dict_all)
    t3 = time.time()
    print(t3 - t1)
    # ma_list = [5, 10, 20, 30, 50, 60,100,120,200,250]
    # ma_list=[ 25,30,35,40,45,50]
    # ma_list=[x for x in range(35,48)]
    # ma_list=list(range(35,48,2))
    # t1=time.time()
    # for period in ma_list: # 循环测试不同的均线周期
    #     strategy_params = {'maperiod': period}
    #     cerebro = Cerebro(df,start_date,end_date,log_path,html_path,t1,
    #                     strategy_class=SimpleMAStrategy,
    #                     strategy_params=strategy_params,
    #                     isdraw=isdraw,
    #                     cash=initial_cash,
    #                 commission=commission_rate,)
    #     cerebro.run()

    # from joblib import Parallel, delayed

    # def run_period(period):
    #     strategy_params = {'maperiod': period}
    #     cerebro = Cerebro(df, start_date, end_date, '', '', time.time(),
    #                     strategy_class=SimpleMAStrategy,
    #                     strategy_params=strategy_params,
    #                     isdraw=False,
    #                     cash=initial_cash,
    #                     commission=commission_rate)
    #     cerebro.run()
    #     return {'period': period, 'score': cerebro.score_strategy()[0], 'CAGR': cerebro.cagr}

    # periods = [5, 10, 20, 30, 60, 100]
    # results = Parallel(n_jobs=-1)(delayed(run_period)(p) for p in periods)
    # result_df = pd.DataFrame(results)
    # print(result_df)
