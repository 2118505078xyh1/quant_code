import pandas as pd
import numpy as np
from typing import Dict, Any, Protocol
from numba import njit

# Numba 是单线程加速单任务表现较好


class StrategyProtocal(Protocol):
    def __init__(self, df: pd.DataFrame, params: Dict[str, Any]): ...
    def generate_signal(self) -> pd.DataFrame: ...
@njit
def run_backtest(open_arr, close_arr, pre_close_arr, buy_arr, sell_arr, init_cash, buy_comm, sell_comm):
    n = len(open_arr)
    cash = init_cash
    hold_pos = 0
    buy_price_recent = 0.0
    last_buy_comm = 0.0
    hold_cost = 0
    buy_cost = 0
    state_arr = np.zeros(n, dtype=np.int8)  # 0=无, 1=买, 2=卖, 3=持有末尾
    hold_position_arr = np.zeros(n)
    comm_arr = np.zeros(n)
    buy_cost_arr = np.zeros(n)
    hold_cost_arr = np.zeros(n)
    cash_arr = np.zeros(n)
    hold_value_arr = np.zeros(n)
    gross_pnl_arr = np.zeros(n)
    net_pnl_arr = np.zeros(n)
    total_value_arr = np.zeros(n)
    for i in range(n):
        comm = 0.0
        gross_pnl = 0.0
        net_pnl = 0.0
        state = 0
        if buy_arr[i] and hold_pos == 0:
            used_buy_price = pre_close_arr[i]
            buy_price = open_arr[i]
            buy_size = int((cash * 0.98) / (used_buy_price * 100)) * 100
            comm = buy_price * buy_size * buy_comm
            buy_cost = buy_price * buy_size
            hold_cost = buy_cost + comm
            if buy_size > 0 and cash >= hold_cost:
                cash -= hold_cost
                hold_pos += buy_size
                buy_price_recent = buy_price
                last_buy_comm = comm
                state = 1  # 买入
            else:
                comm = 0
                buy_cost = 0
                hold_cost = 0
        elif sell_arr[i] and hold_pos > 0:
            sell_price = open_arr[i]
            comm = hold_pos * sell_price * sell_comm
            cash += hold_pos * sell_price - comm
            gross_pnl = (sell_price - buy_price_recent) * hold_pos
            net_pnl = gross_pnl - last_buy_comm - comm
            hold_pos = 0
            state = 2  # 卖出
            last_buy_comm = 0.0
        elif i == n - 1 and hold_pos > 0:
            # 最后一天结算
            close_last = close_arr[i]
            gross_pnl = (close_last - buy_price_recent) * hold_pos
            net_pnl = gross_pnl - buy_price_recent * hold_pos * buy_comm
            state = 3  # 持仓至末尾
        hold_value = hold_pos * close_arr[i]
        total_value = cash + hold_value
        state_arr[i] = state
        hold_position_arr[i] = hold_pos
        comm_arr[i] = comm
        buy_cost_arr[i] = buy_cost
        hold_cost_arr[i] = hold_cost
        cash_arr[i] = cash
        gross_pnl_arr[i] = gross_pnl
        net_pnl_arr[i] = net_pnl
        hold_value_arr[i] = hold_value
        total_value_arr[i] = total_value
    return (
        state_arr,
        hold_position_arr,
        comm_arr,
        buy_cost_arr,
        hold_cost_arr,
        cash_arr,
        gross_pnl_arr,
        net_pnl_arr,
        hold_value_arr,
        total_value_arr,
    )


class Cerebro_numba:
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
        (state_arr, hold_pos_arr, comm_arr, buy_cost_arr, hold_cost_arr, cash_arr, gross_pnl_arr, net_pnl_arr, hold_value_arr, total_value_arr) = (
            run_backtest(open_arr, close_arr, pre_close_arr, buy_arr, sell_arr, self.init_cash, self.buy_comm_rate, self.sell_comm_rate)
        )
        self.df["state_num"] = state_arr
        state_map = {0: "", 1: "Buy", 2: "Sell", 3: "Hold_last"}
        self.df["state"] = self.df["state_num"].map(state_map)
        # self.df["state"] = ""  # 先初始化
        # self.df.loc[self.df["state_num"] == 1, "state"] = "Buy"
        # self.df.loc[self.df["state_num"] == 2, "state"] = "Sell"
        # self.df.loc[self.df["state_num"] == 3, "state"] = "Hold_last"
        self.df["hold_position"] = hold_pos_arr
        self.df["comm"] = comm_arr
        self.df["buy_cost"] = buy_cost_arr
        self.df["hold_cost"] = hold_cost_arr
        self.df["cash"] = cash_arr
        self.df["gross_pnl"] = gross_pnl_arr
        self.df["net_pnl"] = net_pnl_arr
        self.df["hold_value"] = hold_value_arr
        self.df["total_value"] = total_value_arr
        return self.df
