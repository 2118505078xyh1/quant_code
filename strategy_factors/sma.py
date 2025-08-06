import pandas as pd
import numpy as np
import duckdb
import time
import sys
from pathlib import Path
from collections import namedtuple
import matplotlib.pyplot as plt

project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path


Trade = namedtuple("Trade", ["date", "code", "action", "price", "size", "commission", "pnl"])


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

    def add_dbpath_period(self, db_path: str, start_date: str, end_date: str, ma_window: int = 20):
        """加载数据，并计算均线"""
        self.ma_window = ma_window
        self.start_date = start_date
        self.end_date = end_date
        with duckdb.connect(db_path, read_only=True) as conn:
            query = f"""
                SELECT date, code, close, open 
                FROM stocks_data_all
                WHERE date <= DATE'{end_date}'
            """
            df = conn.execute(query).fetchdf()
        # 计算均线
        df[f"MA{ma_window}"] = df.groupby("code")["close"].transform(lambda x: x.rolling(ma_window).mean())
        # 只保留回测区间的数据
        df = df.loc[df["date"] >= f"{self.start_date}"]
        df["date"] = pd.to_datetime(df["date"])
        # 日期/代码索引
        self.dates = sorted(df["date"].unique())
        self.codes = sorted(df["code"].unique())
        self.date_index = {d: i for i, d in enumerate(self.dates)}
        self.code_index = {c: i for i, c in enumerate(self.codes)}
        # pivot → numpy 矩阵
        self.close_pivot_fill = df.pivot(index="date", columns="code", values="close").sort_index().ffill().to_numpy(dtype=np.float32)
        self.open_pivot = df.pivot(index="date", columns="code", values="open").sort_index().to_numpy(dtype=np.float32)
        self.ma_pivot = df.pivot(index="date", columns="code", values=f"MA{ma_window}").sort_index().to_numpy(dtype=np.float32)
        # 按日期分组，供因子打分使用
        self.date_groups = {d: subdf for d, subdf in df.groupby("date")}

    def _record_trade(self, *args):
        """统一记录交易"""
        if self.record_trades:
            self.trades.append(Trade(*args))

    def _rebalance(self, date, di):
        """均线策略调仓：收盘价 > 均线则买入，收盘价 < 均线则卖出"""
        hold_record = {}
        for code in self.codes:
            ci = self.code_index[code]
            price = self.close_pivot_fill[di, ci]
            ma = self.ma_pivot[di, ci]
            if np.isnan(price) or np.isnan(ma):
                continue
            if code in self.hold_list:
                # 卖出条件：收盘 < 均线
                if price < ma:
                    sell_price = self.open_pivot[di, ci]
                    size = self.hold_history[-1][code][1]
                    sell_value = sell_price * (1 - self.sell_comm_rate) * size
                    self.cash += sell_value
                    self.hold_list.remove(code)
                    self.trades.append([date, "sell", {code: [sell_price, size]}, self.cash])
                else:
                    hold_record[code] = self.hold_history[-1][2][code]
            else:
                # 买入条件：收盘 > 均线
                if price > ma:
                    buy_price = self.open_pivot[di, ci]
                    size = int((self.cash * 0.98) / (buy_price * 100)) * 100
                    if size > 0:
                        buy_commission = buy_price * size * self.buy_comm_rate
                        buy_cost = buy_price * size + buy_commission
                        self.cash -= buy_cost
                        hold_record[code] = [buy_price, size]
                        self.hold_list.append(code)
                        self._record_trade(date, code, "buy", buy_price, size, buy_commission, None)

        self.hold_history.append([date, "hold", hold_record, self.cash])

    def _calc_daily_value(self, di: int) -> float:
        """计算每日净值"""
        value = self.cash
        hold_recent = self.hold_history[-1]
        for code in self.hold_list:
            close_price = self.close_pivot_fill[di, self.code_index[code]]
            hold_size = hold_recent[code][1]
            value += close_price * hold_size
        return value

    def run(self) -> pd.DataFrame:
        """运行回测"""
        value_list = []
        if self.dates is None:
            raise ValueError("日期为None")
        for i, date in enumerate(self.dates):
            di = self.date_index[date]
            if i == 0:
                # 初始化空仓
                self.hold_history.append([date, "hold", {}, self.cash])
            else:
                self._rebalance(date, di)
            value = self._calc_daily_value(date)
            value_list.append(value)
        value_df = pd.DataFrame({"strategy_value": value_list}, index=self.dates)
        value_df["strategy_value"] /= self.init_cash
        return value_df


if __name__ == "__main__":
    print(1)
    start_date = "2021-01-01"
    end_date = "2025-07-25"
    initial_cash = 1000000

    path = str(stocks_database_path)
    cerebro = Engine()
    cerebro.add_cash_comm(cash=initial_cash, buy_comm=0.0003, sell_comm=0.0008, freq=20)
    cerebro.add_dbpath_period(db_path=path, start_date=start_date, end_date=end_date, ma_window=20)

    value_df = cerebro.run()
    print(value_df.head())
