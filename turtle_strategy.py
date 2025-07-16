import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


class TurtleStrategy:
    def __init__(
        self,
        csv_file,
        cash=1000000,  # 初始资金
        comm=0.0003,
        risk_percent=0.01,  # 每笔交易风险占总资金的比例
        atr_period=20,  # ATR计算周期
        ma_period=5,  # 均线周期（趋势过滤器）
        stop_loss_n=2,  # 止损距离：N倍ATR
        entry_period=20,  # 入场突破周期（唐奇安通道上轨）
        exit_period=10,  # 出场突破周期（唐奇安通道下轨）
        contract_value=1,  # 每单位合约价值
        start_date="1990-01-01",  # 回测开始日期
        end_date="2025-12-31",
    ):  # 回测结束日期
        # 参数赋值
        self.cash = cash
        self.init_cash = cash
        self.comm = comm
        self.risk_percent = risk_percent
        self.atr_period = atr_period
        self.ma_period = ma_period
        self.stop_loss_n = stop_loss_n
        self.entry_period = entry_period
        self.exit_period = exit_period
        self.contract_value = contract_value
        self.start_date = start_date
        self.end_date = end_date
        self.csv_file = csv_file
        self.his = []

    def load_data(self):
        # 读取CSV文件，并按时间过滤
        df = pd.read_csv(self.csv_file, parse_dates=["date"], index_col="date")
        df = df.loc[self.start_date : self.end_date]
        df["pre_close"] = df["close"].shift(1)  # 计算真实波动范围TR（用于ATR）
        df["TR"] = (
            df[["high", "low", "pre_close"]]
            .copy()
            .apply(
                lambda row: max(
                    row["high"] - row["low"],
                    abs(row["high"] - row["pre_close"]),
                    abs(row["low"] - row["pre_close"]),
                ),
                axis=1,
            )
        )
        df[f"ATR{self.atr_period}"] = (
            df["TR"].rolling(self.atr_period).mean().shift(1)
        )  # 计算ATR
        # 唐奇安通道（入场与出场信号线）
        df[f"donchian_H{self.entry_period}"] = (
            df["high"].rolling(self.entry_period).max().shift(1)
        )  # 入场上轨
        df[f"donchian_L{self.entry_period}"] = (
            df["low"].rolling(self.entry_period).min().shift(1)
        )  # 入场下轨
        df[f"donchian_H{self.exit_period}"] = (
            df["high"].rolling(self.exit_period).max().shift(1)
        )  # 出场上轨
        df[f"donchian_L{self.exit_period}"] = (
            df["low"].rolling(self.exit_period).min().shift(1)
        )  # 出场下轨
        # 计算长期趋势均线
        df[f"SMA{self.ma_period}"] = df["close"].rolling(self.ma_period).mean().shift(1)
        # 删除空值
        self.df = df.dropna()

    def run_backtest(self):
        df = self.df
        position = 0  # 当前持仓（0为无持仓，正数为持有多头合约数量）
        entry_price = 0  # 入场价格
        stop_loss = 0  # 当前止损位
        equity = []  # 记录每一天的账户净值
        trades = []  # 记录交易记录
        for date, row in df.iterrows():
            pre_close = row["pre_close"]
            price = row["open"]
            close = row["close"]
            atr = row[f"ATR{self.atr_period}"]
            sma = row[f"SMA{self.ma_period}"]
            if position == 0:
                # # 计算每笔交易最多亏损金额
                # risk_per_trade = self.cash * self.risk_percent
                # # 根据ATR和止损距离，计算可持仓单位
                # unit = risk_per_trade // (atr * self.contract_value * self.stop_loss_n)
                unit = 0.98 * self.cash // pre_close
                if unit == 0:
                    equity.append(self.cash)
                    continue
                # 满足入场条件：突破上轨且位于长期均线之上（趋势过滤）
                if (
                    pre_close >= row[f"donchian_H{self.entry_period}"]
                    and pre_close > sma
                ):
                    position = unit
                    entry_price = price
                    stop_loss = entry_price - self.stop_loss_n * atr
                    trades.append(
                        (date, "Long", entry_price, 0)
                    )  # 记录交易（日期、方向、价格、收益）
                    self.his.append(f"{date}: buy {position}股@ {price}价格,")
                    self.his.append(
                        f"{pre_close,row[f'donchian_H{self.entry_period}'], sma}"
                    )
            else:
                # 出场条件：跌破下轨 or 跌破止损
                if (
                    pre_close <= row[f"donchian_L{self.exit_period}"]
                    or row["low"] <= stop_loss
                ):
                    pnl = (price - entry_price) * position * self.contract_value - (
                        price + entry_price
                    ) * position * self.comm
                    self.cash += pnl
                    trades[-1] = trades[-1][:3] + (pnl,)  # 更新最后一笔交易的收益
                    self.his.append(
                        f"{date}: sell {position}股@ {price:.2f}价格,\n{date}:毛盈亏 {pnl:.2f}"
                    )
                    position = 0
                    entry_price = 0
            # 记录每日净值
            net_value = (
                self.cash
                if position == 0
                else self.cash + (price - entry_price) * position
            )
            equity.append(net_value)
        # 保存净值曲线与交易记录
        self.equity_curve = pd.Series(equity, index=df.index)
        self.trades = trades
        with open("turtlelog.txt", "w", encoding="utf-8") as f:
            for record in self.his:
                f.write(record + "\n")

    def evaluate(self):
        # 回测结果评估
        eq = self.equity_curve
        returns = eq.pct_change().dropna()
        # 年化收益率
        cagr = (eq.iloc[-1] / self.init_cash) ** (252 / len(eq)) - 1
        # 波动率（年化）
        volatility = returns.std() * np.sqrt(252)
        # 夏普比率（无风险利率=0）
        sharpe = cagr / volatility if volatility != 0 else 0
        # 最大回撤
        max_dd = ((eq / eq.cummax()) - 1).min()
        # 胜率
        win_rate = (
            sum(1 for t in self.trades if t[3] > 0) / len(self.trades)
            if self.trades
            else 0
        )
        print(f"CAGR: {cagr:.2%}")
        print(f"Sharpe Ratio: {sharpe:.2f}")
        print(f"Max Drawdown: {max_dd:.2%}")
        print(f"Win Rate: {win_rate:.2%}")
        print(f"Total Trades: {len(self.trades)}")

    def plot(self):
        # 绘制净值曲线
        self.equity_curve.plot(figsize=(12, 6), title="海龟策略净值曲线")
        plt.rcParams["font.sans-serif"] = ["SimHei"]
        plt.rcParams["axes.unicode_minus"] = False
        plt.ylabel("资产")
        plt.grid()
        # plt.show()


# ============ 主程序入口 ============
if __name__ == "__main__":
    strategy = TurtleStrategy(
        csv_file="./股指/上证指数-19901219-20250609.csv",  # 你的K线CSV路径
        cash=1000000,
        entry_period=20,
        exit_period=10,
        atr_period=20,
        ma_period=200,
        stop_loss_n=2,
        start_date="1990-01-01",
        end_date="2027-12-31",
    )
    strategy.load_data()
    strategy.run_backtest()
    strategy.evaluate()
    strategy.plot()
