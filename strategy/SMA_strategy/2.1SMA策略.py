import pandas as pd
import matplotlib.pyplot as plt


class DataFeed:
    def __init__(self, df):
        self.df = df.reset_index(drop=True)  # 重置索引
        self.current_index = 0

    def next(self):
        self.current_index += 1
        return not self.is_finished()

    def is_finished(self):
        return self.current_index >= len(self.df)

    def get_close(self):
        return self.df.loc[self.current_index, "close"]

    def get_open(self):
        return self.df.loc[self.current_index, "open"]

    def get_date(self):
        return self.df.loc[self.current_index, "date"]


class Broker:
    def __init__(self, cash, commission):
        self.init_cash = cash  # 初始资金
        self.init_comm = commission
        self.cash = cash  # 当前现金
        self.value = 0  # 账户净值
        self.exe_value = 0  # 资产本身价值
        self.buy_price = 0  # 买入前账户净值
        self.sell_price = 0
        self.position = 0  # 当前持仓股数
        self.history = []  # 交易历史记录（买入/卖出）

    def buy(self, date, open, close, size):
        # size=int(0.98*self.cash/open)
        buy_comm = open * size * self.init_comm
        cost = open * size + buy_comm
        str_his = ""
        if self.cash >= cost:
            self.exe_value = open * size
            self.buy_price = open
            self.cash -= cost
            self.position += size
            self.value = self.get_value(close)
            str_his += (
                date
                + f":buy {self.position}股@ {open}价格, 手续费 {buy_comm:.2f}, 成本 {self.exe_value:.2f}, 收盘后净值 {self.value:.2f}"
            )
        return str_his

    def sell(
        self,
        date,
        open,
        size=1,
    ):
        sell_comm = open * size * self.init_comm
        str_his = ""
        if self.position >= size:
            self.cash = self.cash + open * size - self.sell_comm
            self.position -= size
            self.value = self.get_value(close=0)
            str_his += (
                date
                + f":sell {self.position}股@ {open}价格, 手续费 {sell_comm:.2f}, 清仓后净值 {self.value:.2f}"
            )
        return str_his

    def close(
        self,
        date,
        open,
    ):
        sell_comm = open * self.position * self.init_comm
        self.cash = self.cash + open * self.position - sell_comm
        self.value = self.cash
        self.sell_price = open
        str_his = (
            date
            + f":sell {self.position}股@ {open}价格, 手续费 {sell_comm:.2f}, 成本 {self.exe_value:.2f}, 清仓后净值 {self.value:.2f}"
        )
        return str_his

    def get_value(self, close):
        """当前账户净值 = 现金 + 当前持仓市值"""
        return self.cash + self.position * close

    def get_pnl(self, date):
        """每次买卖收益Profit and Loss"""
        pnl = (self.sell_price - self.buy_price) * self.position
        pnlcomm = (
            pnl - (self.sell_price + self.buy_price) * self.position * self.init_comm
        )
        self.position = 0
        str_his = str(date) + f":策略收益：毛收益 {pnl:.2f}, 净收益 {pnlcomm:.2f}"
        return str_his


class Strategy:
    params = dict(printlog=False)

    def __init__(self, data, broker, ma):
        self.data = data
        self.broker = broker
        self.values = []  # 存储每日净值
        self.init_size_stock = 0
        self.init_comm = 0
        self.init_cash = 0
        self.ma = ma
        self.prev_close = 0
        self.list_his = []

    def next(self):
        """每根K线调用一次,策略逻辑写在这里"""
        date = self.data.get_date()
        open = self.data.get_open()
        close = self.data.get_close()
        str_his = ""
        str_pnlhis = ""
        # 价格高于过去n天均值就买入，低于就卖出
        if self.data.current_index >= self.ma:
            prev = self.data.df.loc[
                self.data.current_index - self.ma : self.data.current_index - 1, "close"
            ]
            prev_ma = prev.mean()
            prev_indicator = round(self.prev_close - prev_ma, 5)
            if not self.broker.position and prev_indicator > 0:
                if not self.values:
                    self.init_size_stock = int(
                        0.98 * self.broker.init_cash / self.prev_close
                    )
                    self.init_comm = self.broker.init_comm * self.init_size_stock * open
                    self.init_cash = (
                        self.broker.init_cash
                        - self.init_size_stock * open
                        - self.init_comm
                    )
                buy_size = int(
                    0.98 * self.broker.cash / self.prev_close
                )  # 前一天收盘价确定买入份额，0.98考虑滑点及prev_close与open价差
                log = self.broker.buy(date, open, close, buy_size)
                str_his += log
            elif prev_indicator < 0 and self.broker.position:
                log = self.broker.close(
                    date,
                    open,
                )
                str_his += log
                log_pnl = self.broker.get_pnl(date)
                str_pnlhis += log_pnl
            benchmark_value = (
                self.init_size_stock * close - self.init_comm + self.init_cash
            )
            value = self.broker.get_value(close)
            self.values.append([date, value, benchmark_value])
        self.prev_close = close
        if str_his:
            self.list_his.append(str_his)
            if str_pnlhis:
                self.list_his.append(str_pnlhis)

    def run(self):
        while not self.data.is_finished():
            date = self.data.get_date()
            close = self.data.get_close()
            self.next()
            self.data.next()
        value = self.broker.position * close + self.broker.cash
        str_his = (
            str(date)
            + f":持有 {self.broker.position}股@价格 {close}, 收盘后净值 {value:.2f}"
        )
        self.list_his.append(str_his)


# 回测主函数
def run_backtest(
    csv_file, isdraw=True, ma=30, cash=10000, commission=0.0002, print_path="SMAlog.txt"
):
    df = pd.read_csv(csv_file)  # 加载CSV数据，要求有 date, close，open 字段
    data = DataFeed(df)
    broker = Broker(cash, commission)
    strategy = Strategy(data, broker, ma)
    strategy.run()
    # 打印交易历史到backlog.txt
    with open(print_path, "w", encoding="utf-8") as f:
        f.write("")
        f.close()
    for _ in strategy.list_his:
        with open(print_path, "a", encoding="utf-8") as f:
            f.write(str(_) + "\n")
    dates, values, benchmark_values = zip(*strategy.values)
    print(f"最终总资产: {values[-1]:.2f}")
    plt.rcParams["font.sans-serif"] = ["SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.figure(figsize=(8, 5))
    if len(dates) < 1000:
        plt.plot(dates, values, label="策略收益", color="red")
        plt.plot(dates, benchmark_values, label="基准收益", color="blue")
    else:
        plt.plot(values, label="策略收益", color="red")
        plt.plot(benchmark_values, label="基准收益", color="blue")
    plt.legend()
    plt.title("资产净值")
    plt.xlabel(f"Date:{dates[0]}-----{dates[-1]}")
    plt.ylabel("总资产")
    plt.grid()
    plt.xticks(rotation=45)
    plt.tight_layout()
    if isdraw:
        plt.show()


if __name__ == "__main__":
    csv_file = "./股指/纳斯达克-19910812-20250606.csv"
    cash = 1000000
    commission = 0.0003
    isdraw = True
    ma = 20
    file_path = __file__
    import os

    file_dir = os.path.dirname(file_path)
    print_path = file_dir + "/2.1SMAlog.txt"
    run_backtest(csv_file, isdraw, ma, cash, commission, print_path)
