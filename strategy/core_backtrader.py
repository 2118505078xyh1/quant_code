import pandas as pd
from typing import Dict, Any, Protocol


class StrategyProtocal(Protocol):
    def __init__(self, df: pd.DataFrame, params: Dict[str, Any]): ...

    def generate_signal(self) -> pd.DataFrame: ...


class Cerebro:
    def __init__(self):
        # needed state
        self.buy_price_recent = 0
        self.hold_position = 0
        self.cash = 0
        self.results_history = []

    def add_cash_and_comm(self, cash: int, buy_comm: float, sell_comm: float):
        # cash & commission
        self.init_cash = cash
        self.cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm

    def add_data(self, df: pd.DataFrame, start_date: str, end_date: str):
        # data
        self.init_df = df
        self.start_date = pd.to_datetime(start_date)
        self.end_date = pd.to_datetime(end_date)

    def add_strategy(self, strategy_class: type[StrategyProtocal], strategy_params: Dict[str, Any]):
        # strategy
        self.strategy_class = strategy_class  # Strategy class, e.g., SimpleMAStrategy
        self.strategy_params = strategy_params  # Strategy parameters

    def _record_daily_list(self, date, close_price, state, comm, buy_cost, hold_cost, g_pnl, n_pnl, history_log):
        hold_value = self.hold_position * close_price
        total_value = self.cash + hold_value
        daily_record = {
            "date": date,
            "state": state,
            "hold_position": self.hold_position,
            "comm": comm,
            "buy_cost": buy_cost,
            "hold_cost": hold_cost,
            "cash": self.cash,
            "hold_value": hold_value,
            "gross_pnl": g_pnl,
            "net_pnl": n_pnl,
            "history_log": history_log,
            "total_value": total_value,
        }  # 13-3-2-1
        self.results_history.append(daily_record)

    def _prepare_data(self):
        if any(self.init_df["open"] <= 0) or any(self.init_df["close"] <= 0):
            raise ValueError("'open','close'列数据存在零或负数")
        strategy = self.strategy_class(self.init_df, self.strategy_params)
        self.df = strategy.generate_signal()
        self.df = self.df.loc[(self.df["date"] >= self.start_date) & (self.df["date"] <= self.end_date), :].copy().reset_index(drop=True)
        if self.df.empty:
            raise ValueError("对特定时间范围没有有效数据")
        need_columns = ["date", "open", "close", "pre_close", "buy", "sell"]
        if not set(need_columns).issubset(self.df.columns):
            missing = set(need_columns) - set(self.df.columns)
            raise ValueError(f"输入数据缺少必需的列: {missing}")

    def _execute_buy(self, buy_price, buy_size):
        comm = buy_price * buy_size * self.buy_comm_rate
        buy_cost = buy_price * buy_size
        if buy_size <= 0 or self.cash < buy_cost + comm:
            return "", 0, 0, 0, ""
        hold_cost = buy_cost + comm
        history_log = f"Buy {buy_size}股@ {buy_price:.2f}"
        self.cash -= hold_cost
        self.buy_price_recent = buy_price
        self.hold_position += buy_size
        return "Buy", comm, buy_cost, hold_cost, history_log

    def _execute_sell(self, sell_price):
        comm = self.hold_position * sell_price * self.sell_comm_rate
        self.cash = self.cash + (self.hold_position * sell_price - comm)
        g_pnl = (sell_price - self.buy_price_recent) * self.hold_position
        n_pnl = (sell_price - self.buy_price_recent) * self.hold_position - self.buy_price_recent * self.hold_position * self.buy_comm_rate - comm
        history_log = f"Sell {self.hold_position}股@ {sell_price:.2f}"
        self.hold_position = 0
        return "Sell", comm, g_pnl, n_pnl, history_log

    def run(self) -> pd.DataFrame:
        self._prepare_data()
        self.df[["open", "close", "pre_close"]] = self.df[["open", "close", "pre_close"]].apply(pd.to_numeric, errors="coerce").round(3)
        for row_tuple in self.df.itertuples():
            # row: TradeBar = cast(TradeBar, row_tuple)  # cast 是给类型检查器看的“注释型”类型转换。
            # print(row, type(row), row_tuple, type(row_tuple))
            state, comm, buy_cost, hold_cost, g_pnl, n_pnl, history_log = ("", 0, 0, 0, 0, 0, "")
            if row_tuple.buy and self.hold_position == 0:
                buy_price = row_tuple.open
                used_buy_price = float(str(row_tuple.pre_close))
                buy_size = int((self.cash * 0.98) / (used_buy_price * 100)) * 100
                state, comm, buy_cost, hold_cost, history_log = self._execute_buy(buy_price, buy_size)
            elif row_tuple.sell and self.hold_position > 0:
                sell_price = row_tuple.open
                state, comm, g_pnl, n_pnl, history_log = self._execute_sell(sell_price)
            # print(row_tuple.Index == len(self.df) - 1, (self.hold_position > 0), row_tuple.buy, (state == "Buy"))
            if (row_tuple.Index == len(self.df) - 1) and (self.hold_position > 0) and (state != "Buy"):
                close_last = float(str(row_tuple.close))
                n_pnl = (close_last - self.buy_price_recent) * self.hold_position
                g_pnl = n_pnl - self.buy_price_recent * self.hold_position * self.buy_comm_rate
                state = "Hold at last"
                history_log = f"Hold at last {self.hold_position}股@{row_tuple.close:.2f}"
            self._record_daily_list(row_tuple.date, row_tuple.close, state, comm, buy_cost, hold_cost, g_pnl, n_pnl, history_log)
        results_df = pd.DataFrame(self.results_history)
        results_df["date"] = pd.to_datetime(results_df["date"])
        first_buy = self.df["open"].iloc[0]
        results_df["bench_value"] = (self.df["close"] / first_buy) * self.init_cash
        big_df = pd.merge(self.df, results_df, on="date")
        return big_df
