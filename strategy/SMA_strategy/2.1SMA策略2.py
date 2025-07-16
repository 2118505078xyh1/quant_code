# 2025/7/15 xyh
import pandas as pd
import numpy as np
import time
import os
import sys


class Cerebro:

    def __init__(
        self,
        df,
        start_date,
        end_date,
        strategy_class,
        strategy_params={},
        cash=1000000,
        buy_comm=0.0002,
        sell_comm=0.0002,
    ):
        # data
        self.init_df = df
        self.start_date = start_date
        self.end_date = end_date
        # strategy
        self.strategy_class = strategy_class  # 存储策略类，例如 SimpleMAStrategy
        self.strategy_params = (
            strategy_params  # 存储策略参数字典，例如 {'maperiod': 30}
        )
        # cash & commission
        self.cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm
        # needed list
        self.date_list1 = []
        self.state_list2 = []
        self.hold_position_list3 = []
        self.comm_list4 = []
        self.buy_cost_list5 = []
        self.hold_cost_list6 = []
        self.cash_list7 = []
        self.hold_value_list8 = []
        self.gross_pnl_list9 = []
        self.net_pnl_list10 = []
        self.history_list11 = []
        self.tot_value_list12 = []
        self.bench_value_list13 = []

    def _record_daily_list(
        self,
    ):
        self.date_list1.append(self.date_i)
        self.state_list2.append(self.state)
        self.hold_position_list3.append(self.hold_position)
        self.comm_list4.append(self.comm)
        self.buy_cost_list5.append(self.buy_cost)
        self.hold_cost_list6.append(self.hold_cost)
        self.cash_list7.append(self.cash)
        self.hold_value_list8.append(self.hold_value)
        self.gross_pnl_list9.append(self.gross_pnl)
        self.net_pnl_list10.append(self.net_pnl)
        self.history_list11.append(self.history)
        self.tot_value_list12.append(self.tot_value)
        self.bench_value_list13.append(self.bench_value)

    def _prepare_data(self):
        strategy = self.strategy_class(self.init_df, self.strategy_params)
        self.df = strategy.generate_signal()

        if any(self.df["open"] <= 0) or any(self.df["close"] <= 0):
            raise ValueError("'open','close'列数据存在零或负数")
        self.start_date = pd.to_datetime(self.start_date)
        self.end_date = pd.to_datetime(self.end_date)
        self.df = self.df.loc[
            (self.df["date"] >= self.start_date) & (self.df["date"] <= self.end_date), :
        ]
        self.date_i = self.df.iloc[0]["date"].date()
        self.state = ""
        self.hold_position = 0
        self.comm = 0
        self.buy_cost = 0
        self.hold_cost = 0
        self.hold_value = 0
        self.gross_pnl = 0
        self.net_pnl = 0
        self.history = ""
        self.tot_value = self.cash
        self.bench_value = self.cash
        self._record_daily_list()

    def _execute_buy(self, buy_size):
        self.buy_price = self.open_i
        comm = self.buy_price * buy_size * self.buy_comm_rate
        buy_cost = self.buy_price * buy_size
        if buy_size <= 0 or self.cash < buy_cost + comm:
            self.state = ""
            return
        self.buy_cost = buy_cost
        self.comm = comm
        self.hold_cost = self.buy_cost + self.comm
        self.buy_price_recent = self.buy_price
        self.cash -= self.hold_cost
        self.value = self.close_i * buy_size + self.cash
        self.hold_position += buy_size
        self.history = f"{self.date_i}: buy {self.hold_position}股@ {self.buy_price:.2f}价格, comm {self.comm:.2f}, 收盘后净值 {self.value:.2f}"
        self.state = "Buy"
        self.gross_pnl = 0
        self.net_pnl = 0

    def _execute_sell(self):
        sell_price = self.open_i
        self.comm = self.hold_position * sell_price * self.sell_comm_rate
        self.cash = self.cash + (self.hold_position * sell_price - self.comm)
        self.gross_pnl = (sell_price - self.buy_price) * self.hold_position
        self.net_pnl = (
            (sell_price - self.buy_price) * self.hold_position
            - self.buy_price * self.hold_position * self.buy_comm_rate
            - self.comm
        )
        self.value = self.cash
        self.hold_cost = 0
        self.buy_cost = 0
        self.history = (
            f"{self.date_i}: sell {self.hold_position}股@ {sell_price:.2f}价格, comm {self.comm:.2f}, 清仓后净值 {self.value:.2f}\n"
            f"{self.date_i}: g_pnl {self.gross_pnl:.2f},n_pnl {self.net_pnl:.2f}"
        )
        self.hold_position = 0
        self.state = "Sell"

    def run(self):
        self._prepare_data()
        for i in range(len(self.df)):
            self.row_i = self.df.iloc[i]
            self.pre_close_i = self.row_i["pre_close"]
            self.date_i = self.row_i["date"].date()
            self.close_i = self.row_i["close"]
            self.open_i = self.row_i["open"]
            if self.row_i["buy"] and self.hold_position == 0:
                buy_size = int((self.cash * 0.98) / (self.pre_close_i * 100)) * 100
                self._execute_buy(buy_size)
            elif self.row_i["sell"] and self.hold_position > 0:
                self._execute_sell()
            else:
                self.state = ""
                self.history = ""
                self.comm = 0
                self.gross_pnl = 0
                self.net_pnl = 0
            if i == 0:
                self.first_cash = self.cash
                self.first_hold_position = self.hold_position
            self.hold_value = self.hold_position * self.row_i["close"]
            self.tot_value = self.cash + self.hold_value
            self.bench_value = (
                self.first_cash + self.first_hold_position * self.row_i["close"]
            )
            if i == len(self.df) - 1 and self.hold_position > 0:
                self.gross_pnl = (
                    (self.row_i["close"] - self.buy_price) * self.hold_position
                    - self.buy_price * self.hold_position * self.buy_comm_rate
                )
                self.net_pnl = self.gross_pnl
                self.history = (
                    f"{self.date_i}: 持有 {self.hold_position}股@{self.row_i['close']:.2f}价格,"
                    f"n_pnl {self.net_pnl:.2f} 期末总资金 {self.tot_value:.2f}"
                )
            self._record_daily_list()
        out_df = pd.DataFrame(
            {
                "date": self.date_list1,
                "state": self.state_list2,
                "hold_position": self.hold_position_list3,
                "comm": self.comm_list4,
                "buy_cost": self.buy_cost_list5,
                "hold_cost": self.hold_cost_list6,
                "cash": self.cash_list7,
                "hold_value": self.hold_value_list8,
                "gross_pnl": self.gross_pnl_list9,
                "net_pnl": self.net_pnl_list10,
                "value": self.tot_value_list12,
                "bench_value": self.bench_value_list13,
            }
        )
        out_df["date"] = pd.to_datetime(out_df["date"])
        df_log = pd.DataFrame(
            {
                "history": self.history_list11,
            }
        )
        big_df = pd.merge(self.df, out_df, on="date")
        df2 = big_df[
            [
                "date",
                "open",
                "close",
                "state",
                "hold_position",
                "comm",
                "buy_cost",
                "value",
                "gross_pnl",
                "net_pnl",
            ]
        ]
        big_df.to_csv("strategy/sma.csv")
        return big_df, self.history_list11


# --- 策略类 ---
class SimpleMAStrategy:

    def __init__(self, df, params):
        need_columns = {
            "date",
            "open",
            "close",
        }
        if need_columns <= set(df.columns):
            df["pre_close"] = df["close"].shift(1)
            self.df = df[["date", "open", "close", "pre_close"]].copy()
        else:
            raise ValueError(f"输入数据没有列{need_columns}")
        self.ma_params = params

    def generate_signal(self):
        ma_period = self.ma_params.get("maperiod", 30)  # 默认值为30
        self.df[f"ma{ma_period}"] = (
            self.df["pre_close"].rolling(window=ma_period).mean()
        )
        self.df["buy"] = (self.df["pre_close"] - self.df[f"ma{ma_period}"]) >= 1e-4
        self.df["sell"] = (self.df["pre_close"] - self.df[f"ma{ma_period}"]) <= 1e-4
        self.start_index = self.df[f"ma{ma_period}"].first_valid_index() or 0
        return self.df[self.start_index :].reset_index()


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
    # log_path=dir+'/2.1SMAlog2.txt'
    # html_path=dir+'/2.1SMAlog2.html'
    log_path = ""
    html_path = ""
    initial_cash = 1000000
    commission_rate = 0.0003
    isdraw = False
    # *定义策略参数字典
    # 向 Cerebro 传递策略类和参数字典
    strategy_params = {"maperiod": 60}
    time_init = time.time()
    cerebro = Cerebro(
        df,
        start_date,
        end_date,
        strategy_class=SimpleMAStrategy,
        strategy_params=strategy_params,
        cash=initial_cash,
        buy_comm=commission_rate,
        sell_comm=commission_rate,
    )
    t1 = time.time()
    big_df, logs = cerebro.run()
    t2 = time.time()
    print(f"回测用时: {(t2-t1):.2f}s")
    from expand import print_results, plot_results, generate_html_report, score_strategy

    title_str = f"SMA{strategy_params.get('maperiod',)}"
    dict_all = print_results(
        big_df[["date", "value", "bench_value", "state", "net_pnl"]], title_str
    )
    if isdraw:
        title_str = f"策略资产净值曲线 (MA={strategy_params.get('maperiod', 30)})"
        plot_results(
            big_df[["date", "value", "bench_value", "state", "net_pnl"]], title_str
        )
    if html_path:
        generate_html_report(html_path, logs, dict_all)
    score = score_strategy(dict_all)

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
