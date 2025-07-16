# core/backtesting.py

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import time
from .strategies import BaseStrategy


class Cerebro:
    def __init__(
        self,
        data,
        strategy_class,
        strategy_params,
        cash,
        commission,
        start_date,
        end_date,
    ):
        if not issubclass(strategy_class, BaseStrategy):
            raise TypeError("strategy_class必须是BaseStrategy的子类")

        self.df = data[(data["Date"] >= start_date) & (data["Date"] <= end_date)].copy()
        self.strategy = strategy_class(strategy_params)
        self.init_cash = cash
        self.cash = cash
        self.commission = commission
        self.position = 0
        self.buy_price = 0
        self.history = []
        self.value_curve = []

    def _prepare_data_for_strategy(self):
        """为特定策略计算所需的上一期指标值"""
        params = self.strategy.params
        if self.strategy.__class__.__name__ == "DoubleMAStrategy":
            self.df[f'prev_sma_{params.get("short_maperiod")}'] = self.df[
                f'sma_{params.get("short_maperiod")}'
            ].shift(1)
            self.df[f'prev_sma_{params.get("long_maperiod")}'] = self.df[
                f'sma_{params.get("long_maperiod")}'
            ].shift(1)
        if self.strategy.__class__.__name__ == "SingleMAStrategy":
            self.df[f'prev_sma_{params.get("maperiod")}'] = self.df[
                f'sma_{params.get("maperiod")}'
            ].shift(1)
            self.df["prev_close"] = self.df["Close"].shift(1)

    def run(self):
        start_time = time.time()
        self._prepare_data_for_strategy()

        first_trade_date = None

        for i in range(1, len(self.df)):
            data_row = self.df.iloc[i]
            date_str = data_row["Date"].strftime("%Y-%m-%d")
            signal = self.strategy.next(self.position, data_row)

            if self.position == 0 and signal == "buy":
                self._execute_buy(data_row, date_str)
            elif self.position > 0 and signal == "sell":
                self._execute_sell(data_row, date_str)

            current_value = self.cash + self.position * data_row["Close"]
            if first_trade_date is None and self.position > 0:
                first_trade_date = data_row["Date"]

            if first_trade_date is not None:
                self.value_curve.append(
                    {"date": data_row["Date"], "value": current_value}
                )

        if self.position > 0:
            last_data = self.df.iloc[-1]
            self._execute_sell(
                last_data,
                last_data["Date"].strftime("%Y-%m-%d"),
                is_final_liquidation=True,
            )

        self.elapsed_time = time.time() - start_time
        return self.generate_report()

    def _execute_buy(self, data, date_str):
        buy_price = data["Open"]
        if pd.isna(buy_price) or buy_price <= 0:
            return
        buy_size = int((self.cash * 0.98) / buy_price)
        if buy_size <= 0:
            return

        cost = buy_size * buy_price * (1 + self.commission)
        if self.cash < cost:
            return

        self.cash -= cost
        self.position += buy_size
        self.buy_price = buy_price
        self.history.append(f"{date_str}: buy {buy_size}股 @ {buy_price:.2f}")

    def _execute_sell(self, data, date_str, is_final_liquidation=False):
        sell_price = data["Close"] if is_final_liquidation else data["Open"]
        if pd.isna(sell_price) or sell_price <= 0:
            return

        proceeds = self.position * sell_price * (1 - self.commission)
        pnl = (sell_price - self.buy_price) * self.position
        self.history.append(
            f"{date_str}: sell {self.position}股 @ {sell_price:.2f}, PnL: {pnl:.2f}"
        )

        self.cash += proceeds
        self.position = 0
        self.buy_price = 0

    def generate_report(self):
        if not self.value_curve:
            return "没有产生交易或净值数据，无法生成报告。", None

        value_df = pd.DataFrame(self.value_curve).set_index("date")
        bench_start_price = self.df[self.df["Date"] == value_df.index[0]]["Close"].iloc[
            0
        ]
        bench_df = self.df[self.df["Date"] >= value_df.index[0]]["Close"]
        value_df["bench_value"] = self.init_cash * (bench_df / bench_start_price)

        end_val, start_val = value_df["value"].iloc[-1], self.init_cash
        total_return = (end_val / start_val) - 1
        num_years = (value_df.index[-1] - value_df.index[0]).days / 365.25
        cagr = (
            ((1 + total_return) ** (1 / num_years)) - 1
            if num_years > 0 and total_return > -1
            else 0
        )

        rolling_max = value_df["value"].cummax()
        drawdown = (value_df["value"] - rolling_max) / rolling_max
        max_dd = drawdown.min()

        daily_returns = value_df["value"].pct_change().dropna()
        sharpe = (
            (daily_returns.mean() / daily_returns.std()) * np.sqrt(252)
            if daily_returns.std() != 0
            else 0
        )

        report_text = (
            f"{'='*20} 回测结果及分析 {'='*20}\n"
            f"回测周期: {value_df.index[0].strftime('%Y-%m-%d')} to {value_df.index[-1].strftime('%Y-%m-%d')}\n"
            f"回测用时: {self.elapsed_time:.2f}s\n"
            f"{'-'*50}\n"
            f"初始资金: {self.init_cash:,.2f}\n"
            f"最终资金: {end_val:,.2f}\n"
            f"总收益率: {total_return:.2%}\n"
            f"年化收益率 (CAGR): {cagr:.2%}\n"
            f"最大回撤 (Max DD): {max_dd:.2%}\n"
            f"夏普比率 (Sharpe): {sharpe:.2f}\n"
            f"{'='*50}\n"
        )
        return report_text, value_df

    def plot_results(self, value_df):
        if value_df is None:
            return
        plt.style.use("seaborn-v0_8-whitegrid")
        try:
            plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei"]
        except:
            pass
        plt.rcParams["axes.unicode_minus"] = False
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(value_df.index, value_df["value"], label="策略净值", color="red")
        ax.plot(
            value_df.index,
            value_df["bench_value"],
            label="基准净值",
            color="blue",
            linestyle="--",
        )
        ax.set_title("策略净值曲线", fontsize=16)
        ax.set_ylabel("资产净值")
        ax.legend()
        plt.tight_layout()
        plt.show()
