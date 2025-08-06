import pandas as pd
import numpy as np
from typing import Dict, Any, Protocol, Tuple


class StrategyProtocal(Protocol):
    def __init__(self, df: pd.DataFrame, params: Dict[str, Any]): ...
    def generate_signal(self) -> pd.DataFrame: ...
def add_strategy(self, strategy_class: type[StrategyProtocal], strategy_params: Dict[str, Any]):
    # strategy
    self.strategy_class = strategy_class  # Strategy class, e.g., SimpleMAStrategy
    self.strategy_params = strategy_params  # Strategy parameters


class Cerebro:
    def __init__(self):
        # needed action
        self.buy_price_recent = 0
        self.hold_position = 0
        self.cash = 0
        self.trades = []
        self.values = []

    def add_cash_and_comm(self, cash: int, buy_comm: float, sell_comm: float):
        # cash & commission
        self.init_cash = cash
        self.cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm

    def add_data(self, df: pd.DataFrame, start_date: str, end_date: str):
        # data
        self.df = df.copy()
        self.start_date = pd.to_datetime(start_date)
        self.end_date = pd.to_datetime(end_date)

    def _record_daily_list(self, date, action, price, comm, pnl):

        daily_record = {
            "date": date,
            "action": action,
            "price": price,
            "size": self.hold_position,
            "commission": comm,
            "cash": self.cash,
            "pnl": pnl,
        }  # 13-3-2-1

        self.trades.append(daily_record)

    def _prepare_data(self):
        self.df = self.df.loc[(self.df["date"] >= self.start_date) & (self.df["date"] <= self.end_date), :].copy().reset_index(drop=True)
        if self.df.empty:
            raise ValueError("对特定时间范围没有有效数据")
        need_columns = ["date", "hfq_open", "hfq_close", "hfq_pre_close", "buy", "sell"]
        if not set(need_columns).issubset(self.df.columns):
            missing = set(need_columns) - set(self.df.columns)
            raise ValueError(f"输入数据缺少必需的列: {missing}")
        cols = ["hfq_open", "hfq_close", "hfq_pre_close"]
        self.df[cols] = self.df[cols].astype(float).round(3)
        # self.df[["open", "close", "pre_close"]] = self.df[["open", "close", "pre_close"]].apply(pd.to_numeric, errors="coerce").round(3)

    def _execute_buy(self, buy_price, buy_size):
        comm = buy_price * buy_size * self.buy_comm_rate
        buy_cost = buy_price * buy_size
        if buy_size <= 0 or self.cash < buy_cost + comm:
            return "", 0
        hold_cost = buy_cost + comm
        self.cash -= hold_cost
        self.buy_price_recent = buy_price
        self.hold_position += buy_size
        return "buy", comm

    def _execute_sell(self, sell_price):
        comm = self.hold_position * sell_price * self.sell_comm_rate
        self.cash = self.cash + (self.hold_position * sell_price - comm)
        pnl = (sell_price - self.buy_price_recent) * self.hold_position - self.buy_price_recent * self.hold_position * self.buy_comm_rate - comm
        return "sell", comm, pnl

    def run(self) -> Tuple[pd.DataFrame, np.array]:
        self._prepare_data()
        for row_tuple in self.df.itertuples():
            action, comm, pnl = ("", 0, 0)
            open_price = row_tuple.hfq_open
            close_price = row_tuple.hfq_close
            date = row_tuple.date
            if row_tuple.buy and self.hold_position == 0:
                used_buy_price = float(str(row_tuple.hfq_pre_close))
                buy_size = int((self.cash * 0.98) / (used_buy_price * 100)) * 100
                action, comm = self._execute_buy(open_price, buy_size)
                self._record_daily_list(row_tuple.date, action, open_price, comm, pnl)
            elif row_tuple.sell and self.hold_position > 0:
                action, comm, pnl = self._execute_sell(open_price)
                self._record_daily_list(row_tuple.date, action, open_price, comm, pnl)
                self.hold_position = 0
            # print(row_tuple.Index == len(self.df) - 1, (self.hold_position > 0), row_tuple.buy, (action == "Buy"))
            if (row_tuple.Index == len(self.df) - 1) and (self.hold_position > 0) and (action != "buy"):
                close_last = float(str(row_tuple.hfq_close))
                pnl = (close_last - self.buy_price_recent) * self.hold_position - self.buy_price_recent * self.hold_position * self.buy_comm_rate
                action = "final_hold"
                self._record_daily_list(row_tuple.date, action, open_price, comm, pnl)
            total_value = self.cash + self.hold_position * float(str(close_price))
            self.values.append([date, total_value])
        trades_df = pd.DataFrame(self.trades)
        trades_df["date"] = pd.to_datetime(trades_df["date"])
        values_df = pd.DataFrame(self.values, columns=["date", "strategy_value"]).set_index("date") / self.init_cash
        return values_df, trades_df
