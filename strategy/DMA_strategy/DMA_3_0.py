# version3.0
from typing import Tuple, Dict, List
import pandas as pd
import numpy as np
import duckdb
import time
import sys
from pathlib import Path
from collections import namedtuple
import matplotlib.pyplot as plt

project_code = Path(__file__).parent.parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path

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

    def add_cash_comm(self, cash: int, buy_comm: float, sell_comm: float, freq: int = 1):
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
        self.code_list = params.get("code_list", [])
        with duckdb.connect(db_path, read_only=True) as conn:
            code_str = ",".join(f"'{code}'" for code in self.code_list)
            query = f"""
                SELECT * FROM stocks_data_all
                WHERE date <= DATE'{self.end_date}'
                AND code IN ({code_str})
                ORDER BY code, date
            """
            df = conn.execute(query).fetchdf().dropna(subset=["open", "close"])
        df["pre_close"] = df.groupby("code")["close"].shift(1)
        # 计算均线
        ma1 = params.get("ma1_period", None)
        if ma1:
            df[f"MA{ma1}"] = df.groupby("code")["pre_close"].transform(lambda x: x.rolling(ma1).mean())
        ma2 = params.get("ma2_period", None)
        if ma2:
            df[f"MA{ma2}"] = df.groupby("code")["pre_close"].transform(lambda x: x.rolling(ma2).mean())
        # 只保留回测区间的数据
        self.big_df = df.loc[df["date"] >= f"{self.start_date}"].copy()  # .dropna()
        self.big_df["date"] = pd.to_datetime(self.big_df["date"])

    def _prepare_matrices(self):
        """根据DataFrame准备索引、pivot矩阵和分组缓存"""
        # 日期/代码索引
        self.dates = sorted(self.big_df["date"].unique())
        self.codes = sorted(self.big_df["code"].unique())
        self.code_index = {c: i for i, c in enumerate(self.codes)}
        # pivot → numpy 矩阵
        self.open_pivot = self.big_df.pivot(index="date", columns="code", values="open").sort_index().to_numpy(dtype=np.float32)
        self.close_pivot_fill = self.big_df.pivot(index="date", columns="code", values="close").sort_index().ffill().to_numpy(dtype=np.float32)
        self.pre_close_pivot = self.big_df.pivot(index="date", columns="code", values="pre_close").sort_index().to_numpy(dtype=np.float32)
        # 按日期分组，供因子打分使用
        self.date_groups = {d: subdf for d, subdf in self.big_df.groupby("date")}
        # 股票代码列表及其他透视表
        ma1 = self.params.get("ma1_period", None)
        ma_pivot1 = self.big_df.pivot(index="date", columns="code", values=f"MA{ma1}").sort_index().to_numpy(dtype=np.float32)
        ma2 = params.get("ma2_period", None)
        ma_pivot2 = self.big_df.pivot(index="date", columns="code", values=f"MA{ma2}").sort_index().to_numpy(dtype=np.float32)
        self.signal_pivot = ma_pivot1 - ma_pivot2

    def _rebalance(self, date, di):
        """均线策略调仓：收盘价 > 均线则买入，收盘价 < 均线则卖出"""
        held_codes = set(self.current_hold.keys())
        buy_candidates, sell_candidates = [], []

        for code in self.code_list:
            ci = self.code_index[code]
            signal = self.signal_pivot[di, ci]
            today_open = self.open_pivot[di, ci]
            if np.isnan(signal) or np.isnan(today_open):
                continue
            if code in held_codes:
                if signal < 0:
                    sell_candidates.append(code)
            else:
                if signal > 0:
                    buy_candidates.append(code)
        for code in sell_candidates:
            ci = self.code_index[code]
            sell_price = self.open_pivot[di, ci]
            buy_price, size, _ = self.current_hold.pop(code)  # 卖出时从持仓删除
            sell_commission = sell_price * self.sell_comm_rate * size
            sell_value = sell_price * size - sell_commission
            pnl = sell_value - buy_price * size * (1 + self.buy_comm_rate)
            self.cash += sell_value
            self._record_trade(date, code, "sell", sell_price, size, sell_commission, pnl)
        # 买入动态分配资金
        n = len(buy_candidates)
        for i, code in enumerate(buy_candidates):
            part_cash = self.cash / (n - i)
            ci = self.code_index[code]
            buy_price = self.open_pivot[di, ci]
            yesterday_close = self.pre_close_pivot[di, ci]
            size = int((part_cash * 0.98) / (yesterday_close * 100)) * 100
            if size == 0:
                self._record_trade(date, code, "insufficient cash", 0, 0, 0, None)
                continue
            buy_commission = buy_price * size * self.buy_comm_rate
            buy_cost = buy_price * size + buy_commission
            if self.cash >= buy_cost:
                self.cash -= buy_cost
                self.current_hold[code] = [buy_price, size, buy_commission]
                self._record_trade(date, code, "buy", buy_price, size, buy_commission, None)
            else:
                self._record_trade(date, code, "insufficient cash", 0, 0, 0, None)

    # def _rebalance(self, date, di):
    #     """均线策略调仓：收盘价 > 均线则买入，收盘价 < 均线则卖出"""
    #     for code in self.code_list:
    #         ci = self.code_index[code]
    #         yesterday_close = self.pre_close_pivot[di, ci]
    #         signal = self.signal_pivot[di, ci]
    #         if np.isnan(signal) or np.isnan(yesterday_close):
    #             continue
    #         if code in self.current_hold.keys():
    #             # 卖出条件：收盘 < 均线
    #             if signal < 0:
    #                 sell_price = self.open_pivot[di, ci]
    #                 buy_price, size, _ = self.current_hold.pop(code)
    #                 sell_commission = sell_price * self.sell_comm_rate * size
    #                 sell_value = sell_price * size - sell_commission
    #                 pnl = sell_value - buy_price * size * (1 + self.buy_comm_rate)
    #                 self.cash += sell_value
    #                 self._record_trade(date, code, "sell", sell_price, size, sell_commission, pnl)
    #         else:
    #             # 买入条件：收盘 > 均线
    #             if signal > 0:
    #                 size = int((self.cash * 0.98) / (yesterday_close * 100)) * 100
    #                 buy_price = self.open_pivot[di, ci]
    #                 buy_commission = buy_price * size * self.buy_comm_rate
    #                 buy_cost = buy_price * size + buy_commission
    #                 if self.cash >= buy_cost:
    #                     self.cash -= buy_cost
    #                     self.current_hold[code] = [buy_price, size, buy_commission]
    #                     self._record_trade(date, code, "buy", buy_price, size, buy_commission, None)
    #                 else:
    #                     self._record_trade(date, code, "insufficient cash", 0, 0, 0, None)

    def run(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """运行回测"""
        self._prepare_matrices()
        value_list = []
        for di, date in enumerate(self.dates):
            if (di % self.frequency) == 0:  # 每隔self.frequency天调仓
                self._rebalance(date, di)
            value_list.append(self._calc_daily_value(di))
        if self.record_trades:
            last_date = self.dates[-1]  # 最后一天记录
            for code, (buy_price, size, buy_commission) in self.current_hold.items():
                close_price = self.close_pivot_fill[-1, self.code_index[code]]
                sell_value = close_price * size
                pnl = sell_value - buy_price * size - buy_commission
                self._record_trade(last_date, code, "final_hold", close_price, size, 0, pnl)
        return pd.DataFrame(value_list, columns=["hold_value", "strategy_value"], index=self.dates) / self.init_cash, pd.DataFrame(self.trades)


if __name__ == "__main__":
    start_date = "2000-01-01"
    end_date = "2026-07-25"
    initial_cash = 1000000
    buy_comm = 0.0003
    sell_comm = 0.0003
    freq = 1
    code = "601898"
    params = {"ma1_period": 2, "ma2_period": 23, "code_list": [code]}
    print(f"买入手续费率{buy_comm},卖出手续费率{sell_comm},调仓频率{freq},持仓股票{params['code_list']}")
    t0 = time.time()
    cerebro = Engine()
    cerebro.add_cash_comm(cash=initial_cash, buy_comm=buy_comm, sell_comm=sell_comm, freq=freq)
    cerebro.add_dbpath_period(db_path=str(stocks_database_path), start_date=start_date, end_date=end_date, params=params)
    t1 = time.time()
    print(f"数据加载预处理完成,用时{t1-t0:.2f}s")
    value_df, trade_df = cerebro.run()
    t2 = time.time()
    print(f"运行回测用时: {(t2-t1):.5f}s")
    # print(value_df)
    # print(trade_df)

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
    with duckdb.connect(str(stocks_database_path), read_only=True) as conn:
        query = f"""
                SELECT date,open,close FROM stocks_data_all
                WHERE date BETWEEN DATE '{start_date}' AND DATE'{end_date}' AND code=={code}
                ORDER  BY date
            """
        bench_df = conn.execute(query).fetchdf().set_index("date").ffill().reindex(value_df.index, method="bfill")
    value_df["bench_value"] = bench_df["close"] / bench_df["open"].iloc[0]
    # print(bench_df)

    # plt.figure(figsize=(12, 8))
    # value_df.plot(title=f"策略与基准净值对比,pearson相关系数:{r:.3f}", ax=plt.gca())
    # plt.rcParams["font.sans-serif"] = "SimHei"
    # plt.rcParams["axes.unicode_minus"] = False
    # plt.tight_layout()
    # plt.show()
    dates = value_df.index.to_numpy()
    hold_values = value_df["hold_value"].to_numpy()
    strategy_values = value_df["strategy_value"].to_numpy()
    bench_values = value_df["bench_value"].to_numpy()
    pnls = trade_df["pnl"].to_numpy()
    # 拓展功能
    from strategy_report import plot_performance, generate_html_report, get_his_list, metrics_as_string
    from strategy_metrics import calculate_performance_metrics, calculate_performance_metrics_pyc, calculate_performance_metrics_multi

    strategy_name = f"DMA3.0(params={params.get('ma1_period', None),params.get('ma2_period', None)})@{code}"
    results_dict = calculate_performance_metrics_multi(dates, hold_values, strategy_values, bench_values, pnls, initial_cash, strategy_name)
    results_str = metrics_as_string(results_dict)
    t3 = time.time()
    print(f"计算性能指标,性能字典转字符串用时: {(t3-t2):.5f}s")
    print(f"回测总用时: {(t3-t0):.5f}s")
    print(results_str)
    # print(results_dict)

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
    t4 = time.time()
    print(f"生成html,csv用时: {(t4-t3):.5f}s")
    print(f"回测总用时: {(t4-t0):.5f}s")
    if is_draw:
        plot_path = Path(__file__).parent / f"{strategy_name}.png"  # png/jpg
        plot_performance(dates, strategy_values, bench_values, plot_path, strategy_name)
        path_list.append(plot_path)
