# backtesting_engine.py

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import time
import os


# =============================================================================
# 策略类定义
# =============================================================================
class SingleMAStrategy:
    """单均线策略"""

    def next(self, current_position, diff, prev_close, current_close):
        """
        价格上穿均线买入，下穿卖出
        - diff: 是上一根K线的 (收盘价 - 均线值)
        - current_close > prev_close: 辅助判断趋势，避免震荡
        """
        # 价格从均线下方穿越到上方 (diff从负到正的过程)
        if current_position == 0 and diff < 0 and (current_close - prev_close) > 0:
            return "buy"
        # 价格从均线上方穿越到下方 (diff从正到负的过程)
        elif current_position > 0 and diff > 0 and (current_close - prev_close) < 0:
            return "sell"
        return None


class DoubleMAStrategy:
    """双均线策略 (金叉/死叉)"""

    def next(self, current_position, diff, *args):
        """
        金叉买入，死叉卖出
        - diff: 是 (短期均线 - 长期均线) 的值
        """
        if current_position == 0 and diff > 0:
            return "buy"
        elif current_position > 0 and diff < 0:
            return "sell"
        return None


# =============================================================================
# 回测核心类
# =============================================================================
class Cerebro:
    """
    核心回测引擎类.
    不包含任何GUI依赖, 纯粹进行数据处理, 策略回测和结果计算.
    """

    def __init__(
        self,
        csv_path,
        start_date,
        end_date,
        logtxt_path,
        html_path,
        time_init,
        strategy_class,
        strategy_params={},
        isdraw=True,
        cash=1000000,
        commission=0.0002,
    ):
        self.csv_path = csv_path
        self.start_date = start_date
        self.end_date = end_date
        self.log_path = logtxt_path
        self.html_path = html_path
        self.init_time = time_init
        self.strategy_class = strategy_class
        self.strategy_params = strategy_params
        self.isdraw = isdraw
        self.init_cash = cash
        self.init_comm = commission
        self.cash = cash
        self.position = 0
        self.first_position = 0
        self.first_cash = 0
        self.pl_list = []
        self.history = []
        self.value_curve = []
        self.buy_price = 0

    def _prepare_data(self):
        """准备数据和计算指标"""
        self.df = pd.read_csv(self.csv_path, parse_dates=["date"], index_col="date")
        self.df = self.df[
            (self.df.index >= self.start_date) & (self.df.index <= self.end_date)
        ]

        strategy_name = self.strategy_class.__name__
        if strategy_name == "DoubleMAStrategy":
            short_maperiod = self.strategy_params.get("short_maperiod", 5)
            long_maperiod = self.strategy_params.get("long_maperiod", 20)
            self.df["short_ma"] = self.df["close"].rolling(window=short_maperiod).mean()
            self.df["long_ma"] = self.df["close"].rolling(window=long_maperiod).mean()
            self.df["indicator"] = self.df["short_ma"] - self.df["long_ma"]
        elif strategy_name == "SingleMAStrategy":
            maperiod = self.strategy_params.get("maperiod", 20)
            self.df["ma"] = self.df["close"].rolling(window=maperiod).mean()
            self.df["indicator"] = self.df["close"] - self.df["ma"]

        self.df["pre_close"] = self.df["close"].shift(1)
        self.df["indicator"] = self.df["indicator"].shift(1)  # 使用上一期的指标值做决策
        self.df.reset_index(inplace=True)
        self.dates = self.df["date"].values
        self.opens = self.df["open"].values
        self.closes = self.df["close"].values
        self.pre_closes = self.df["pre_close"].values
        self.indicators = self.df["indicator"].values
        self.start_index = self.df["indicator"].first_valid_index() or 0

    def _execute_buy(self, i, buy_size):
        """执行买入操作"""
        date = pd.to_datetime(self.dates[i]).date()
        close = self.closes[i]
        buy_price = self.opens[i]  # 以开盘价买入
        buy_comm = buy_price * buy_size * self.init_comm
        cost = buy_price * buy_size + buy_comm
        if close <= 0 or buy_price <= 0 or buy_size <= 0:
            return
        if self.cash < cost:
            self.history.append(
                f"{date}: 交易失败, 现金{self.cash:.2f}不足,少于交易金额 {cost:.2f}"
            )
            return
        self.buy_price = buy_price
        self.cash -= cost
        self.position += buy_size

        # 记录首次交易后的现金和头寸，用于基准计算
        if self.first_position == 0 and self.position > 0:
            self.first_position = self.position
            self.first_cash = self.cash

        current_value = self.cash + self.position * close
        self.history.append(
            f"{date}: buy {buy_size}股 @ {self.buy_price:.2f}, 手续费 {buy_comm:.2f}, 收盘后净值 {current_value:.2f}"
        )

    def _execute_sell(self, i):
        """执行卖出操作"""
        date = pd.to_datetime(self.dates[i]).date()
        sell_price = self.opens[i]  # 以开盘价卖出
        if self.position == 0 or sell_price <= 0:
            return

        sell_comm = self.position * sell_price * self.init_comm
        self.cash += self.position * sell_price - sell_comm
        pnl = (sell_price - self.buy_price) * self.position
        # 假设买入和卖出都有手续费
        pnlcomm = pnl - (self.buy_price * self.position * self.init_comm) - sell_comm
        self.pl_list.append(pnlcomm)
        self.history.append(
            f"{date}: sell {self.position}股 @ {sell_price:.2f}, 手续费 {sell_comm:.2f}, 清仓后净值 {self.cash:.2f}\n{date}: 毛盈亏 {pnl:.2f}, 净盈亏 {pnlcomm:.2f}"
        )
        self.position = 0

    def run(self):
        """运行回测主循环"""
        self._prepare_data()
        strategy = self.strategy_class()
        for i in range(self.start_index, len(self.df)):
            indicator_val = self.indicators[i]
            signal = strategy.next(
                self.position, indicator_val, self.pre_closes[i], self.closes[i]
            )

            if signal == "buy":
                buy_size = (
                    int((self.cash * 0.98) / self.opens[i]) if self.opens[i] > 0 else 0
                )
                self._execute_buy(i, buy_size)
            elif signal == "sell":
                self._execute_sell(i)

            # 记录净值曲线，仅在首次买入后开始
            if self.first_position > 0:
                bench_value = self.first_cash + self.first_position * self.closes[i]
                current_value = self.cash + self.position * self.closes[i]
                self.value_curve.append((self.dates[i], current_value, bench_value))

            # 期末处理
            if i == len(self.df) - 1 and self.position > 0:
                date = pd.to_datetime(self.dates[i]).date()
                pnlcomm_last = (
                    self.closes[i] - self.buy_price
                ) * self.position - self.buy_price * self.position * self.init_comm
                self.pl_list.append(pnlcomm_last)
                current_value = self.cash + self.position * self.closes[i]
                self.history.append(
                    f"{date}: [期末持仓] {self.position}股 @ {self.closes[i]:.2f}, 浮动净盈亏 {pnlcomm_last:.2f}, 期末总资金 {current_value:.2f}"
                )

        self.print_results()
        if self.isdraw:
            self.plot_results()
        if self.log_path:
            with open(self.log_path, "w", encoding="utf-8") as f:
                for record in self.history:
                    f.write(record + "\n")

    def print_results(self):
        """打印最终的回测结果和性能指标"""
        if not self.value_curve:
            print("没有产生交易或净值数据，无法生成报告。")
            return
        value_df = pd.DataFrame(
            self.value_curve, columns=["date", "value", "bench_value"]
        )
        value_df.set_index("date", inplace=True)
        end_value = value_df["value"].iloc[-1]
        end_bench_value = value_df["bench_value"].iloc[-1]
        pnl_comm = end_value - self.init_cash
        num_days = (value_df.index[-1] - value_df.index[0]).days
        num_years = num_days / 365.25
        total_return = (end_value / self.init_cash) - 1
        self.cagr = (
            ((1 + total_return) ** (1 / num_years)) - 1
            if num_years > 0 and total_return > -1
            else 0
        )
        bench_total_return = (end_bench_value / self.init_cash) - 1
        bench_cagr = (
            ((1 + bench_total_return) ** (1 / num_years)) - 1
            if num_years > 0 and bench_total_return > -1
            else 0
        )
        excess_cagr = self.cagr - bench_cagr
        rolling_max = value_df["value"].cummax()
        drawdown = (value_df["value"] - rolling_max) / rolling_max
        self.max_dd = drawdown.min()
        daily_returns = value_df["value"].pct_change().dropna()
        self.sharpe = (
            (daily_returns.mean() / daily_returns.std()) * np.sqrt(252)
            if daily_returns.std() != 0
            else 0
        )
        self.calmar = -self.cagr / self.max_dd if self.max_dd != 0 else 0
        trades_time = len(self.pl_list)
        p_list = [p for p in self.pl_list if p > 0]
        l_list = [l for l in self.pl_list if l < 0]
        self.win_ratio = len(p_list) / trades_time if trades_time != 0 else 0
        average_l = -sum(l_list) / len(l_list) if len(l_list) != 0 else 0
        self.pl_ratio = (
            ((sum(p_list) / len(p_list) if len(p_list) != 0 else 0) / average_l)
            if average_l != 0
            else 0
        )
        trade_frequency = trades_time / num_years if num_years > 0 else 0
        diff_t = time.time() - self.init_time

        print(f"\n{'='*20} 回测结果及分析 {'='*20}")
        strategy_name = self.strategy_class.__name__
        params_str = ", ".join([f"{k}={v}" for k, v in self.strategy_params.items()])
        print(f"策略: {strategy_name} ({params_str})")
        print(
            f"回测周期: {value_df.index[0].strftime('%Y-%m-%d')} --- {value_df.index[-1].strftime('%Y-%m-%d')}"
        )
        print(f"初始总资金: {self.init_cash:,.2f}\t最终总资金: {end_value:,.2f}")
        print(f"净盈亏: {pnl_comm:,.2f}\t\t回测用时: {diff_t:.2f}s")
        print("-" * 50)
        print(f"总收益率: {total_return:.2%}\t\t年化复合增长率(CAGR): {self.cagr:.2%}")
        print(
            f"基准总收益率: {bench_total_return:.2%}\t基准年化复合增长率: {bench_cagr:.2%}"
        )
        print(f"超额年化收益率: {excess_cagr:.2%}\t最大回撤(Max DD): {self.max_dd:.2%}")
        print("-" * 50)
        print(
            f"年化夏普比率(Sharpe): {self.sharpe:.2f}\t卡玛比率(Calmar): {self.calmar:.2f}"
        )
        print(
            f"盈亏比(P/L Ratio): {self.pl_ratio:.2f}\t胜率(Win Ratio): {self.win_ratio:.2%}"
        )
        print(f"交易次数: {trades_time}\t\t年化交易频率: {trade_frequency:.2f}次")
        print("=" * 50)

    def plot_results(self):
        """使用matplotlib绘制净值曲线和回撤图"""
        if not self.value_curve:
            return
        plt.style.use("seaborn-v0_8-whitegrid")
        try:
            plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei"]
        except:
            pass
        plt.rcParams["axes.unicode_minus"] = False
        value_df = pd.DataFrame(
            self.value_curve, columns=["date", "value", "bench_value"]
        )
        value_df.set_index(pd.to_datetime(value_df["date"]), inplace=True)
        rolling_max = value_df["value"].cummax()
        drawdown = (value_df["value"] - rolling_max) / rolling_max
        fig, (ax1, ax2) = plt.subplots(
            2, 1, sharex=True, figsize=(12, 8), gridspec_kw={"height_ratios": [3, 1]}
        )
        ax1.plot(
            value_df.index,
            value_df["value"],
            label="策略净值",
            color="red",
            linewidth=1.5,
        )
        ax1.plot(
            value_df.index,
            value_df["bench_value"],
            label="基准净值",
            color="blue",
            linestyle="--",
            linewidth=1.0,
        )
        params_str = ", ".join([f"{k}={v}" for k, v in self.strategy_params.items()])
        ax1.set_title(
            f"策略资产净值曲线 ({self.strategy_class.__name__}: {params_str})",
            fontsize=14,
        )
        ax1.set_ylabel("资产净值")
        ax1.legend()
        ax2.fill_between(drawdown.index, drawdown, 0, color="indianred", alpha=0.5)
        ax2.set_ylabel("回撤比例")
        ax2.set_xlabel("日期")
        ax2.yaxis.set_major_formatter(plt.FuncFormatter("{:.0%}".format))
        plt.tight_layout()
        plt.show()
