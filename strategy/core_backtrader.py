import pandas as pd


class Cerebro:
    def __init__(self, df, start_date, end_date, strategy_class, strategy_params={}, cash=1000000, buy_comm=0.0002, sell_comm=0.0002):
        # data
        self.init_df = df
        self.start_date = pd.to_datetime(start_date)
        self.end_date = pd.to_datetime(end_date)
        # strategy
        self.strategy_class = strategy_class  # Strategy class, e.g., SimpleMAStrategy
        self.strategy_params = strategy_params  # Strategy parameters
        # cash & commission
        self.init_cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm
        # needed state
        self.buy_price_recent = 0
        self.hold_position = 0
        self.cash = cash
        #
        self.results_history = []

    def _record_daily_list(self, date, close_price, state="", comm=0, buy_cost=0, hold_cost=0, g_pnl=0, n_pnl=0, history_log=""):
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

    def _execute_buy(self, buy_price, buy_size):
        comm = buy_price * buy_size * self.buy_comm_rate
        buy_cost = buy_price * buy_size
        if buy_size <= 0 or self.cash < buy_cost + comm:
            return "", 0, 0, 0, ""
        hold_cost = buy_cost + comm
        history_log = f"buy {buy_size}股@ {buy_price:.2f}"
        self.cash -= hold_cost
        self.buy_price_recent = buy_price
        self.hold_position += buy_size
        return "Buy", comm, buy_cost, hold_cost, history_log

    def _execute_sell(self, sell_price):
        comm = self.hold_position * sell_price * self.sell_comm_rate
        self.cash = self.cash + (self.hold_position * sell_price - comm)
        g_pnl = (sell_price - self.buy_price_recent) * self.hold_position
        n_pnl = (sell_price - self.buy_price_recent) * self.hold_position - self.buy_price_recent * self.hold_position * self.buy_comm_rate - comm
        history_log = f"sell {self.hold_position}股@ {sell_price:.2f}"
        self.hold_position = 0
        return "Sell", comm, g_pnl, n_pnl, history_log

    def run(self) -> pd.DataFrame:
        self._prepare_data()
        for row in self.df.itertuples():
            state, comm, buy_cost, hold_cost, g_pnl, n_pnl, history_log = ("", 0, 0, 0, 0, 0, "")
            if row.buy and self.hold_position == 0:
                buy_price = row.open
                buy_size = int((self.cash * 0.98) / (row.pre_close * 100)) * 100
                state, comm, buy_cost, hold_cost, history_log = self._execute_buy(buy_price, buy_size)
            elif row.sell and self.hold_position > 0:
                sell_price = row.open
                state, comm, g_pnl, n_pnl, history_log = self._execute_sell(sell_price)
            if row.Index == len(self.df) - 1 and self.hold_position > 0:
                g_pnl = (row.close - self.buy_price_recent) * self.hold_position - self.buy_price_recent * self.hold_position * self.buy_comm_rate
                n_pnl = g_pnl
                history_log = f"Hold {self.hold_position}股@{row.close:.2f}"
            self._record_daily_list(row.date.date(), row.close, state, comm, buy_cost, hold_cost, g_pnl, n_pnl, history_log)
        results_df = pd.DataFrame(self.results_history)
        results_df["date"] = pd.to_datetime(results_df["date"])
        first_buy = self.df["open"].iloc[0]
        results_df["bench_value"] = (self.df["close"] / first_buy) * self.init_cash
        big_df = pd.merge(self.df, results_df, on="date")
        return big_df
