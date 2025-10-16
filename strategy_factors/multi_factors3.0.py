import pandas as pd
import numpy as np
import duckdb
import time
import sys
from pathlib import Path
import matplotlib.pyplot as plt
from collections import namedtuple
from typing import Tuple, List, Dict
from info_coefficient import calculate_movement, calculate_ma_factor, calculate_boll_down_factor, calculate_bbic_factor

project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path


# ========== 打分函数 (rank百分比法)==========
def score_stock_rank(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    """
    使用分位数归一化(rank百分比)对因子打分
    """
    df_score = pd.DataFrame({"code": df["code"]})
    # 基础过滤条件
    df_score["PE"] = df["PE"].where((df["PE"] >= 0) & (df["PE"] <= 70))
    df_score["PB"] = df["PB"]  # .where((df["PB"] <= 60))
    df_score["ROE_TTM"] = df["ROE_TTM"].where(df["ROE_TTM"] >= 0.05)
    df_score["GPM"] = df["GPM"].where(df["GPM"] >= 0.15)  # 毛利率
    df_score["DAR"] = df["DAR"].where(df["DAR"] <= 0.6)  # 资产负债率
    df_score["NP_YoY"] = df["NP_YoY"].where(df["NP_YoY"] >= -0.1)
    # df_score["Rev_YoY"] = df["Rev_YoY"].where(df["Rev_YoY"] >= -0.1)
    df_score["OCFPS"] = df["OCFPS"].where(df["OCFPS"] >= 0)  # 每股经营现金流
    df_score["EPS"] = df["EPS"].where(df["EPS"] >= 0)  # 每股收益
    df_score["CFP"] = df["CFP"].where(lambda x: x >= 0.5)  # 现金含量 = 每股经营现金流 / 每股收益
    df_score[["outstanding_market", "OCFPS", "turnover", "value", "volume", "ROE", "ma55", "bbic", "boll_down10", "MV30"]] = df[
        ["outstanding_market", "OCFPS", "turnover", "value", "volume", "ROE", "ma55", "bbic", "boll_down10", "MV30"]
    ]
    # series_mid = df_score["OCFPS"] / df_score["EPS"]
    # df_score["OCF/NI"] = series_mid.where(series_mid >= 0.5)  # 现金含量,一份利润多少转化为现金
    # 删除缺失值行（确保核心指标都有值）
    df_score = df_score.dropna()
    #  因子归一化打分（rank 分数 → 归一化到 0~1）
    # 打分：正向因子（越大越好）
    for col in ["ROE", "NP_YoY", "ma55", "bbic", "boll_down10", "OCFPS"]:
        df_score[f"{col}_s"] = df_score[col].rank(pct=True, ascending=True)
    # 打分：负向因子（越小越好）
    for col in ["outstanding_market", "PE", "PB", "MV30", "volume", "turnover", "value"]:
        df_score[f"{col}_s"] = df_score[col].rank(pct=True, ascending=False)
    # 综合得分（权重可调整）
    # df_score["score"] = (
    #     df_score["NP_YoY_s"] * 0.2
    #     + df_score[f"MV30_s"] * 0.3
    #     + df_score["PE_s"] * 0.15
    #     + df_score["PB_s"] * 0.2
    #     + df_score["outstanding_market_s"] * 0.2
    # )  # 170
    # df_score["liquidity_factor_s"] = df_score["value_s"] * 0.47 + df_score["volume_s"] * 0.32 + df_score["turnover_s"] * 0.29
    # df_score["score"] = (df_score["NP_YoY_s"] * 0.1
    #     + df_score["liquidity_factor_s"] * 0.3
    #     + df_score[f"MV30"] * 0.1
    #     + df_score["PB_s"] * 0.05
    #     + df_score["outstanding_market_s"] * 0.05
    # )  # 274
    # df_score["score"] = (
    #     df_score["ROE_s"] * 0.05
    #     + df_score["OCFPS_s"] * 0.05
    #     + df_score["NP_YoY_s"] * 0.15
    #     + df_score["value_s"] * 0.2
    #     + df_score["turnover_s"] * 0.1
    #     + df_score[f"MV30_s"] * 0.1
    #     + df_score["PE_s"] * 0.05
    #     + df_score["outstanding_market_s"] * 0.05
    #     + df_score["PB_s"] * 0.05
    # )
    # # print(df_score)
    dict = {"value_s": 0.15, "turnover": 0.1, "PB_s": 0.05, "PE_s": 0.05, "ROE_s": 0.1, "NP_YoY_s": 0.1}
    # dict={'value_s': 0.15,'volume':0.1,'turnover':0.1,'boll_down10_s': 0.05, 'bbic_s': 0.05,'MV30_s': 0.05, 'ma55_s': 0.05,'outstanding_market_s':0.05,"PB_s":0.05}#
    df_score["score"] = 0
    for col, n in dict.items():
        df_score["score"] += df_score[col] * n

    return df_score.sort_values(by=["score"]).reset_index(drop=True)


# ========== 打分函数（均值-标准差法） ==========
def score_stock_mean_std(df: pd.DataFrame) -> pd.DataFrame:
    """因子打分（标准化 Z-score），并加权计算总分"""
    df_score = pd.DataFrame({"code": df["code"]})
    # 基础过滤
    df_score["PE"] = df["PE"].where((df["PE"] >= 0) & (df["PE"] <= 50))
    df_score["PB"] = df["PB"].where((df["PB"].between(0.5, 5)))
    df_score["ROE_TTM"] = df["ROE_TTM"].where(df["ROE_TTM"] >= 0.1)
    df_score["GPM"] = df["GPM"].where(df["GPM"] >= 0.2)  # 毛利率
    df_score["NPM"] = df["NPM"].where(df["NPM"] >= 0.05)  # 毛利率
    df_score["DAR"] = df["DAR"].where(df["DAR"] <= 0.7)  # 资产负债率
    df_score["NI_YoY"] = df["NI_YoY"].where(df["NI_YoY"] >= -0.1)
    df_score["REV_YoY"] = df["REV_YoY"].where(df["REV_YoY"] >= -0.2)
    df_score["OCFPS"] = df["OCFPS"].where(df["OCFPS"] >= 0)  # 每股经营现金流
    df_score["EPS"] = df["EPS"].where(df["EPS"] >= 0)  # 每股收益
    series_mid = df_score["OCFPS"] / df_score["EPS"]
    df_score["OCF/NI"] = series_mid.where(series_mid >= 0.3)  # 现金含量,一份利润多少转化为现金
    # 删除缺失值行（确保核心指标都有值）
    df_score = df_score.dropna(subset=["PE", "PB", "ROE_TTM", "GPM", "NI_YoY", "DAR", "OCF/NI"])

    def _zscore(series, positive=True):
        """标准化 Z-score"""
        std = series.std() if series.std() != 0 else 1
        z = (series - series.mean()) / std
        return z if positive else -z

    # 正向因子
    df_score["ROE_TTM_s"] = _zscore(df_score["ROE_TTM"], True)  # 正向
    df_score["GPM_s"] = _zscore(df_score["GPM"], True)
    df_score["NI_YoY_s"] = _zscore(df_score["NP_YoY"], True)
    df_score["OCF/NI_s"] = _zscore(df_score["OCF/NI"], True)
    # 负向因子
    df_score["PE_s"] = _zscore(df_score["PE"], False)
    df_score["PB_s"] = _zscore(df_score["PB"], False)
    df_score["DAR_s"] = _zscore(df_score["DAR"], False)
    # 综合打分
    df_score["score"] = (
        df_score["ROE_TTM_s"] * 0.2
        + df_score["NI_YoY_s"] * 0.15
        + df_score["OCF/NI_s"] * 0.1
        + df_score["GPM_s"] * 0.1
        + df_score["PE_s"] * 0.15
        + df_score["PB_s"] * 0.1
        + df_score["DAR_s"] * 0.1
    )

    df_score = df_score.sort_values(by=["score"]).reset_index(drop=True)
    return df_score


Trade = namedtuple("Trade", ["date", "code", "action", "price", "size", "commission", "pnl"])


# ========== 回测引擎 ==========
class Engine:
    def __init__(self, record_trades: bool = True):
        self.trades: List[Trade] = []  # 记录每次交易
        self.current_hold: Dict[str, List[float]] = {}  # 当前持仓字典 code -> [buy_price, size, buy_commission]
        self.record_trades = record_trades  # 开关

    def _record_trade(self, *args):
        """统一记录交易"""
        if self.record_trades:
            # print(*args)
            self.trades.append(Trade(*args))

    def _calc_daily_value(self, di: int) -> Tuple[float, float]:
        """计算每日总资产"""
        hold_value = sum(self.close_pivot_fill[di, self.code_index[code]] * hold_size for code, (_, hold_size, _) in self.current_hold.items())
        return hold_value, self.cash + hold_value

    def add_cash_comm(self, cash: int, buy_comm: float, sell_comm: float, freq: int = 20):
        """初始化资金cash,手续费commission和调仓频率frequency"""
        self.init_cash = cash
        self.cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm
        self.frequency = freq

    def add_other_params(self, freq: int = 20):
        """初始化"""

    def add_dbpath_period(self, db_path: str, start_date: str, end_date: str, params: dict):
        """加载数据库数据并做基础预处理"""
        self.start_date = start_date
        self.end_date = end_date
        self.params = params
        self.stock_num = self.params["stock_num"]
        with duckdb.connect(db_path, read_only=True) as conn:
            query = f"""
                SELECT * FROM stocks_data_all
                WHERE date <= DATE'{self.end_date}'
                ORDER BY code, date
            """
            df = conn.execute(query).fetchdf().dropna(subset=["open", "close"])
        # 计算30日动量
        df = calculate_movement(df, 30)
        df = calculate_ma_factor(df, 55)
        df = calculate_bbic_factor(df)
        df = calculate_boll_down_factor(df, 10)

        # 只保留回测区间的数据
        self.big_df = df.loc[df["date"] >= self.start_date].copy()
        self.big_df["date"] = pd.to_datetime(self.big_df["date"])

    def _prepare_matrices(self):
        """根据DataFrame准备索引、pivot矩阵和分组缓存"""
        # 日期/代码索引
        self.dates = sorted(self.big_df["date"].unique())
        self.codes = sorted(self.big_df["code"].unique())
        self.code_index = {c: i for i, c in enumerate(self.codes)}
        # pivot → numpy 矩阵
        self.open_pivot = self.big_df.pivot(index="date", columns="code", values="open").sort_index().to_numpy(dtype=np.float32)
        self.close_pivot = self.big_df.pivot(index="date", columns="code", values="close").sort_index().to_numpy(dtype=np.float32)
        self.close_pivot_fill = self.big_df.pivot(index="date", columns="code", values="close").sort_index().ffill().to_numpy(dtype=np.float32)
        # 按日期分组，供因子打分使用
        self.date_groups = {d: subdf for d, subdf in self.big_df.groupby("date")}

    def _rebalance(self, date, di: int, target_codes: List[str]):
        """调仓逻辑：卖出不在池里的，买入新股票"""
        for code in list(self.current_hold.keys()):
            if code in target_codes:
                continue
            sell_price = self.open_pivot[di, self.code_index[code]]
            if np.isnan(sell_price):
                continue
            buy_price, size, buy_commission = self.current_hold.pop(code)
            sell_value = sell_price * size
            sell_commission = sell_value * self.sell_comm_rate
            sell_get = sell_value - sell_commission
            pnl = sell_get - buy_price * size - buy_commission
            self.cash += sell_get
            self._record_trade(date, code, "sell", sell_price, size, sell_commission, pnl)
        buy_list = list(set(target_codes) - self.current_hold.keys())  # 转列表便于动态操作
        while buy_list and self.cash > 0:
            part_cash = self.cash / len(buy_list)
            code = buy_list.pop(0)  # 弹出第一个买入标的
            buy_price = self.open_pivot[di, self.code_index[code]]
            if np.isnan(buy_price):
                continue
            buy_size = int((part_cash * 0.98) / (buy_price * 100)) * 100
            if buy_size == 0:
                continue
            buy_value = buy_price * buy_size
            buy_commission = buy_value * self.buy_comm_rate
            total_cost = buy_value + buy_commission
            if total_cost > self.cash:  # 资金不够跳过
                continue
            self.cash -= total_cost
            self.current_hold[code] = [buy_price, buy_size, buy_commission]
            self._record_trade(date, code, "buy", buy_price, buy_size, buy_commission, None)

    def run(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """运行回测"""
        self._prepare_matrices()
        value_list = []
        target_codes = []
        for di, date in enumerate(self.dates):
            if (di % self.frequency) == 0:  # 每隔self.frequency天调仓
                self._rebalance(date, di, target_codes)
                scored = score_stock_rank(self.date_groups[date], self.params)
                target_codes = list(scored["code"].to_numpy()[-self.stock_num :])
                if di == len(self.dates) - 1:
                    print(date, scored[["code", "score"]].to_numpy()[-self.stock_num :])
            value_list.append(self._calc_daily_value(di))
        if self.record_trades:
            last_date = self.dates[-1]  # 最后一天记录
            for code, (buy_price, size, buy_commission) in self.current_hold.items():
                close_price = self.close_pivot_fill[-1, self.code_index[code]]
                sell_value = close_price * size
                pnl = sell_value - buy_price * size - buy_commission
                self._record_trade(last_date, code, "final_hold", close_price, size, 0, pnl)
        return pd.DataFrame(value_list, columns=["hold_value", "strategy_value"], index=self.dates) / self.init_cash, pd.DataFrame(self.trades)


# ========== 主程序 ==========
if __name__ == "__main__":
    from strategy_report import plot_performance, generate_html_report, get_his_list, metrics_as_string
    from strategy_metrics import (
        calculate_performance_metrics,
        calculate_performance_metrics_pyc,
        calculate_performance_metrics_cupy,
        calculate_performance_metrics_multi,
    )

    start_date = "2015-01-01"
    end_date = "2025-08-25"
    initial_cash = 1000000
    buy_comm = 0.0003
    sell_comm = 0.0008
    freq = 20  # 6,8,12 1倍 9 1.1 倍
    params = {"stock_num": 20}
    print(f"买入手续费率{buy_comm},卖出手续费率{sell_comm},调仓频率{freq},持仓股票数量{params['stock_num']}")
    t0 = time.time()
    cerebro = Engine()
    cerebro.add_cash_comm(cash=initial_cash, buy_comm=buy_comm, sell_comm=sell_comm, freq=freq)
    cerebro.add_dbpath_period(db_path=str(stocks_database_path), start_date=start_date, end_date=end_date, params=params)
    t1 = time.time()
    print(f"数据加载预处理完成,用时{t1-t0:.2f}s")
    value_df, trade_df = cerebro.run()
    t2 = time.time()
    print(f"运行回测用时: {(t2-t1):.5f}s")

    def get_bench(name: str) -> pd.Series:
        bench_df = pd.read_csv(project_code / f"bench/{name}.csv", usecols=["日期", "开盘", "收盘"])
        bench_df["date"] = pd.to_datetime(bench_df["日期"])
        bench_df = bench_df.set_index("date").sort_index()
        bench_df = bench_df.loc[start_date:end_date]  # 截取回测区间
        return bench_df["收盘"] / bench_df["开盘"].iloc[0]  # 基准净值 = 收盘 / 首日开盘

    # 对齐回测结果
    value_df["hs300"] = get_bench("hs300").reindex(value_df.index, method="ffill")
    value_df["hs1000"] = get_bench("hs1000").reindex(value_df.index, method="ffill")
    r = value_df["hs300"].corr(value_df["strategy_value"], method="pearson")
    value_df["纳指100"] = get_bench("纳指100").reindex(value_df.index, method="ffill")
    value_df["红利低波"] = get_bench("红利低波").reindex(value_df.index, method="ffill")

    # plt.figure(figsize=(12, 8))
    # value_df.plot(title=f"策略与基准净值对比,pearson相关系数:{r:.3f}", ax=plt.gca())
    # plt.rcParams["font.sans-serif"] = "SimHei"
    # plt.rcParams["axes.unicode_minus"] = False
    # plt.tight_layout()
    # plt.show()
    dates = value_df.index.to_numpy()
    hold_values = value_df["hold_value"].to_numpy()
    strategy_values = value_df["strategy_value"].to_numpy()
    bench_values = value_df["hs300"].to_numpy()
    pnls = trade_df["pnl"].to_numpy()
    buy_values = trade_df.loc[trade_df["action"] == "buy", "price"] * trade_df["size"]
    print(buy_values.sum() / initial_cash)
    # 拓展功能
    strategy_name = f"多因子策略"
    results_dict = calculate_performance_metrics_multi(dates, hold_values, strategy_values, bench_values, pnls, initial_cash, strategy_name)
    results_str = metrics_as_string(results_dict)
    t3 = time.time()
    print(f"计算性能指标,性能字典转字符串用时: {(t3-t2):.5f}s")
    print(f"回测总用时: {(t3-t0):.5f}s")
    # print(trade_df)
    # print(value_df, r)
    print(results_str)
    is_csv = True
    is_html = True
    is_draw = True
    path_list = []
    # print(big_df)

    if is_csv:
        csv_path = Path(__file__).parent / f"{strategy_name}.csv"
        trade_df.to_csv(csv_path)
        print(f"回测记录已保存至csv文件,位置 {csv_path}")
        path_list.append(csv_path)
    if is_html:
        his_series = get_his_list(trade_df)
        html_path = Path(__file__).parent / f"{strategy_name}.html"
        generate_html_report(his_series, html_path, strategy_name, results_dict)
        path_list.append(html_path)
    t4 = time.time()
    print(f"生成html,csv用时: {(t4-t3):.5f}s")
    print(f"回测总用时: {(t4-t1):.5f}s")
    if is_draw:
        plot_path = Path(__file__).parent / f"{strategy_name}.png"  # png/jpg
        plot_performance(dates, strategy_values, bench_values, plot_path, strategy_name)
        path_list.append(plot_path)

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
