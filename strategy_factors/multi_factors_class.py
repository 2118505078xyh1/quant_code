import pandas as pd
import numpy as np
import duckdb
import time
import sys
from pathlib import Path
import matplotlib.pyplot as plt
from collections import namedtuple
from typing import Tuple

project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path


# ========== 打分函数 (rank百分比法)==========
def score_stock_rank(df: pd.DataFrame) -> pd.DataFrame:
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
    df_score["outstanding_market"] = df["outstanding_market"]

    df_score["MV32"] = df["MV32"]

    # series_mid = df_score["OCFPS"] / df_score["EPS"]
    # df_score["OCF/NI"] = series_mid.where(series_mid >= 0.5)  # 现金含量,一份利润多少转化为现金
    # 删除缺失值行（确保核心指标都有值）
    df_score = df_score.dropna()
    #  因子归一化打分（rank 分数 → 归一化到 0~1）
    # 打分：正向因子（越大越好）
    for col in ["NP_YoY"]:
        df_score[f"{col}_s"] = df_score[col].rank(pct=True, ascending=True)
    # 打分：负向因子（越小越好）
    for col in ["PE", "PB", "outstanding_market", "MV32", "DAR"]:
        df_score[f"{col}_s"] = df_score[col].rank(pct=True, ascending=False)
    # 综合得分（权重可调整）
    df_score["score"] = (
        df_score["NP_YoY_s"] * 0.2
        + df_score["outstanding_market_s"] * 0.2
        + df_score["MV32_s"] * 0.3
        + df_score["PE_s"] * 0.15
        + df_score["PB_s"] * 0.2
    )
    # df_score["score"] = df_score["DAR_s"]
    # print(df_score)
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
        self.hold_list = []  # 当前持仓股票列表
        self.trades = []  # 记录每次交易
        self.hold_history = []  # 每期持仓快照
        self.record_trades = record_trades  # 开关

    def add_cash_comm(self, cash: int, buy_comm: float, sell_comm: float, freq: int):
        # period & cash & commission
        """初始化资金和手续费,调仓频率"""
        self.init_cash = cash
        self.cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm
        self.frequency = freq

    def add_dbpath_period(self, db_path: str, start_date: str, end_date: str):
        # db_path & period
        """加载数据库数据"""
        self.start_date = start_date
        self.end_date = end_date
        with duckdb.connect(db_path, read_only=True) as conn:
            query = f"""
                SELECT * FROM stocks_data_all
                WHERE date <=DATE'{self.end_date}'
            """
            df = conn.execute(query).fetchdf()
        # 计算32日动量
        period = 32
        df = df.sort_values(["code", "date"])
        df[f"MV{period}"] = df.groupby("code")["hfq_close"].pct_change(period)
        # 只保留回测区间的数据
        df = df.loc[df["date"] >= f"{self.start_date}"]
        df["date"] = pd.to_datetime(df["date"])
        # 日期/代码索引
        self.dates = sorted(df["date"].unique())
        self.codes = sorted(df["code"].unique())
        self.date_index = {d: i for i, d in enumerate(self.dates)}
        self.code_index = {c: i for i, c in enumerate(self.codes)}
        # pivot → numpy 矩阵
        self.open_pivot = df.pivot(index="date", columns="code", values="open").sort_index().to_numpy(np.float32)
        self.close_pivot_fill = df.pivot(index="date", columns="code", values="close").sort_index().ffill().to_numpy(np.float32)
        # 按日期分组，供因子打分使用
        self.date_groups = {d: subdf for d, subdf in df.groupby("date")}

    def _record_trade(self, *args):
        """统一记录交易"""
        if self.record_trades:
            self.trades.append(Trade(*args))

    def _rebalance(self, date, di: int):
        """调仓逻辑：卖出不在池里的，买入新股票"""
        scored = score_stock_rank(self.date_groups[date])
        target_codes = set(scored["code"].to_numpy()[-20:])
        # print(target_codes)
        current = set(self.hold_list)
        keep_set = current & target_codes
        sell_set = current - target_codes
        # 卖出
        hold_record = {}
        if keep_set or sell_set:
            hold_recent = self.hold_history[-1]
            # 记录保留股票
            for code in keep_set:
                hold_record[code] = hold_recent[code]
            for code in sell_set:
                last = hold_recent[code]
                sell_price = self.open_pivot[di, self.code_index[code]]
                if not np.isnan(sell_price):
                    sell_value = sell_price * last[1]
                    commission = sell_value * self.sell_comm_rate
                    pnl = sell_value - last[0] * last[1] - commission - last[2]
                    self.cash += sell_value - commission
                    self._record_trade(date, code, "sell", sell_price, last[1], commission, pnl)
                    self.hold_list.remove(code)
                else:
                    hold_record[code] = last
        # 买入
        buy_set = target_codes - set(self.hold_list)
        N = len(target_codes) - len(self.hold_list)
        part_cash = self.cash / N if N > 0 else self.cash
        for code in sorted(buy_set):
            if N == 0:
                break
            # print("买入", code)
            buy_price = self.open_pivot[di, self.code_index[code]]
            if not np.isnan(buy_price):
                buy_size = int((part_cash * 0.98) / (buy_price * 100)) * 100
                if buy_size == 0:
                    continue
                buy_cost = buy_price * buy_size
                buy_commission = buy_cost * self.buy_comm_rate
                self.cash -= buy_cost + buy_commission
                hold_record[code] = [buy_price, buy_size, buy_commission]
                self.hold_list.append(code)
                self._record_trade(date, code, "buy", buy_price, buy_size, buy_commission, None)
                N -= 1
                part_cash = self.cash / N if N != 0 else self.cash
        # 更新持仓快照
        self.hold_history.append(hold_record)

    def _calc_daily_value(self, di: int) -> float:
        """计算每日净值"""
        value = self.cash
        hold_recent = self.hold_history[-1]
        for code in self.hold_list:
            close_price = self.close_pivot_fill[di, self.code_index[code]]
            hold_size = hold_recent[code][1]
            value += close_price * hold_size
        return value

    def run(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """运行回测"""
        value_list = []
        if not self.dates:
            raise ValueError("日期列表为None")
        # 主循环
        for i, date in enumerate(self.dates):
            # if i % 100 == 0:  # 每隔100天打印日期
            #     print(date)
            di = self.date_index[date]
            if (i % self.frequency) == 0:  # 每隔20天调仓
                self._rebalance(date, di)
            value_list.append(self._calc_daily_value(di))
        # 最后一天记录
        if self.record_trades:
            last_date = self.dates[-1]
            di = self.date_index[last_date]
            hold_recent = self.hold_history[-1]
            for code, (buy_price, size, buy_commission) in hold_recent.items():
                close_price = self.close_pivot_fill[di, self.code_index[code]]
                sell_value = close_price * size
                pnl = sell_value - buy_price * size - buy_commission
                self._record_trade(last_date, code, "final_hold", close_price, size, 0, pnl)
        # 生成净值序列
        value_df = pd.DataFrame({"strategy_value": value_list}, index=self.dates) / self.init_cash
        return value_df, pd.DataFrame(self.trades)


# ========== 主程序 ==========
if __name__ == "__main__":

    from strategy_evaluation import format_metrics_as_string
    from strategy_report import plot_performance, generate_html_report, get_his_list
    from strategy_metrics import (
        calculate_performance_metrics,
        calculate_performance_metrics_pyc,
        calculate_performance_metrics_cupy,
        calculate_performance_metrics_multi,
    )

    start_date = "2021-01-01"
    end_date = "2025-07-25"
    initial_cash = 1000000
    buy_commission = 0.0003
    sell_commission = 0.0008

    path = str(stocks_database_path)
    cerebro = Engine()
    cerebro.add_cash_comm(cash=initial_cash, buy_comm=buy_commission, sell_comm=sell_commission, freq=20)
    cerebro.add_dbpath_period(db_path=path, start_date=start_date, end_date=end_date)
    t1 = time.time()
    value_df, trade_df = cerebro.run()
    t2 = time.time()
    print(f"回测用时: {(t2-t1):.5f}s")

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

    print(value_df, r)

    # plt.figure(figsize=(12, 8))
    # value_df.plot(title=f"策略与基准净值对比,pearson相关系数:{r:.3f}", ax=plt.gca())
    # plt.rcParams["font.sans-serif"] = "SimHei"
    # plt.rcParams["axes.unicode_minus"] = False
    # plt.tight_layout()
    # plt.show()
    dates = value_df.index.to_numpy()
    strategy_values = value_df["strategy_value"].to_numpy()
    bench_values = value_df["hs300"].to_numpy()
    pnls = trade_df["pnl"].to_numpy()
    # 拓展功能
    strategy_name = f"多因子"
    results_dict = calculate_performance_metrics_multi(dates, strategy_values, bench_values, pnls, initial_cash, strategy_name)
    results_str = format_metrics_as_string(results_dict)
    t3 = time.time()
    print(f"计算性能指标,性能字典转字符串用时: {(t3-t2):.5f}s")
    print(f"回测总用时: {(t3-t1):.5f}s")
    print(results_str)
    is_csv = True
    is_html = True
    is_draw = True
    path_list = []
    # print(big_df)
    from strategy_report import plot_performance, generate_html_report, get_his_list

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
    if is_draw:
        plot_path = Path(__file__).parent / f"{strategy_name}.png"  # png/jpg
        plot_performance(dates, strategy_values, bench_values, plot_path, strategy_name)
        path_list.append(plot_path)
    t4 = time.time()
    print(f"生成html,csv用时: {(t4-t3):.5f}s")
    print(f"回测总用时: {(t4-t1):.5f}s")
    time.sleep(5)
    for _ in path_list:
        if _.exists() and _.is_file():
            _.unlink()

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
