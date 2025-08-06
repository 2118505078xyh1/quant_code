import pandas as pd
import numpy as np
from typing import Dict, Any, Protocol
import cpp_cerebro


class StrategyProtocal(Protocol):
    def __init__(self, df: pd.DataFrame, params: Dict[str, Any]): ...
    def generate_signal(self) -> pd.DataFrame: ...


class Cerebro_pyd:
    def __init__(self):
        self.init_cash = 0
        self.cash = 0
        self.buy_comm_rate = 0.0
        self.sell_comm_rate = 0.0
        self.init_df = None
        self.start_date = None
        self.end_date = None
        self.df = None

    def add_cash_and_comm(self, cash: int, buy_comm: float, sell_comm: float):
        self.init_cash = cash
        self.cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm

    def add_data(self, df: pd.DataFrame, start_date: str, end_date: str):
        self.init_df = df
        self.start_date = pd.to_datetime(start_date)
        self.end_date = pd.to_datetime(end_date)

    def _prepare_data(self):
        if self.init_df is None:
            raise ValueError("传入的pd.DataFrame为None")
        self.df = self.init_df.copy()
        self.df = self.df.loc[(self.df["date"] >= self.start_date) & (self.df["date"] <= self.end_date), :].copy().reset_index(drop=True)
        if self.df.empty:
            raise ValueError("选定时间范围内无有效数据")
        need_columns = ["date", "hfq_open", "hfq_close", "hfq_pre_close", "buy", "sell"]
        if not set(need_columns).issubset(self.df.columns):
            missing = set(need_columns) - set(self.df.columns)
            raise ValueError(f"缺少必需列: {missing}")
        cols = ["hfq_open", "hfq_close", "hfq_pre_close"]
        self.df[cols] = self.df[cols].astype(float).round(3)

    def run(self) -> pd.DataFrame:
        self._prepare_data()
        if self.df is None:
            raise ValueError("生成的pd.DataFrame为None")
        open_arr = self.df["hfq_open"].to_numpy()
        close_arr = self.df["hfq_close"].to_numpy()
        pre_close_arr = self.df["hfq_pre_close"].to_numpy()
        buy_arr = self.df["buy"].astype(bool).to_numpy()
        sell_arr = self.df["sell"].astype(bool).to_numpy()
        res = cpp_cerebro.run_backtest(open_arr, close_arr, pre_close_arr, buy_arr, sell_arr, self.init_cash, self.buy_comm_rate, self.sell_comm_rate)
        # (state_arr, hold_pos_arr, comm_arr, buy_cost_arr, hold_cost_arr, cash_arr, gross_pnl_arr, net_pnl_arr, hold_value_arr, total_value_arr)
        self.df["state_num"] = res.state_arr
        state_map = {0: "", 1: "Buy", 2: "Sell", 3: "Hold_last"}
        self.df["state"] = self.df["state_num"].map(state_map)
        # self.df["state"] = ""  # 先初始化
        # self.df.loc[self.df["state_num"] == 1, "state"] = "Buy"
        # self.df.loc[self.df["state_num"] == 2, "state"] = "Sell"
        # self.df.loc[self.df["state_num"] == 3, "state"] = "Hold_last"

        self.df["hold_position"] = res.hold_position_arr
        self.df["comm"] = res.comm_arr
        self.df["buy_cost"] = res.buy_cost_arr
        self.df["hold_cost"] = res.hold_cost_arr
        self.df["cash"] = res.cash_arr
        self.df["gross_pnl"] = res.gross_pnl_arr
        self.df["net_pnl"] = res.net_pnl_arr
        self.df["hold_value"] = res.hold_value_arr
        self.df["total_value"] = res.total_value_arr
        return self.df
