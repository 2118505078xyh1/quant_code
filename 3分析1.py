from datetime import datetime
import backtrader as bt
import matplotlib.pyplot as plt
import pandas as pd
import time


class MyStrategy(bt.Strategy):
    params = dict(
        maperiod=2, printlog=False, size0=100
    )  # 全局设定交易策略的参数, maperiod是 MA 均值的长度

    def __init__(self):
        """
        初始化函数
        """
        self.data_close = self.datas[0].close  # 指定价格序列
        # 初始化交易指令、买卖价格和手续费
        self.order = None
        self.buy_price = None
        self.buy_comm = None
        self.size = None
        self.pnl = []  # 每日净值
        self.pnl0 = []

        # 添加移动均线指标
        self.sma1 = bt.indicators.SimpleMovingAverage(
            self.datas[0], period=self.params.maperiod
        )
        # 新加指标用于画图

    #       bt.indicators.ExponentialMovingAverage(self.datas[0], period=21)
    #       bt.indicators.WeightedMovingAverage(self.datas[0], period=21).subplot = True
    #        bt.indicators.StochasticSlow(self.datas[0])
    #        bt.indicators.MACDHisto(self.datas[0])
    #        rsi = bt.indicators.RSI(self.datas[0])
    #        bt.indicators.SmoothedMovingAverage(rsi, period=10)
    #        bt.indicators.ATR(self.datas[0]).plot = False

    def next(self):
        """
        主逻辑
        """
        # self.log(f'收盘价, {data_close[0]}')  # 记录收盘价
        self.pnl.append(self.broker.get_value())
        self.pnl0.append(self.data_close[0] * self.params.size0)
        if self.order:  # 检查是否有指令等待执行,
            return
        # 检查是否持仓
        if not self.position:  # 没有持仓
            cash = self.broker.get_cash()
            price = self.data_close[0]
            # 执行买入条件判断：收盘价格上涨突破15日均线
            self.cash_size = int(cash / price)
            if self.data_close[0] > self.sma1[0]:
                self.log(
                    "建立买单,\
                         价格%.2f"
                    % self.data_close[0]
                )
                # 执行买入
                self.size = self.data_close[0]
                self.order = self.buy(size=self.cash_size)
        else:
            # 执行卖出条件判断：收盘价格跌破15日均线
            if self.data_close[0] < self.sma1[0]:
                self.log(
                    "建立卖单,\
                         价格%.2f"
                    % self.data_close[0]
                )
                # 执行卖出
                self.order = self.sell(size=self.cash_size)

    def log(self, txt, dt=None, do_print=False):
        """
        Logging 日志记录
        """
        if self.params.printlog or do_print:
            dt = dt or self.datas[0].datetime.date(0)
            print("%s, %s" % (dt.isoformat(), txt))

    def notify_order(self, order):
        """
        记录交易执行情况
        """
        if order.status in [order.Submitted, order.Accepted]:
            return
        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(
                    f"买入,\
                价格:{order.executed.price},\
                成本:{order.executed.value},\
                手续费:{order.executed.comm}"
                )
                self.buyprice = order.executed.price
                self.buycomm = order.executed.comm
            else:
                self.log(
                    f"卖出,\
                价格：{order.executed.price},\
                成本: {order.executed.value},\
                手续费{order.executed.comm}"
                )
            self.bar_executed = len(self)
            # 如果指令取消/交易失败, 报告结果
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log("交易失败")
        self.order = None

    def notify_trade(self, trade):
        """
        记录交易收益情况
        """
        if not trade.isclosed:
            return
        self.log(
            f"策略收益：\
        毛收益 {trade.pnl:.2f}, 净收益 {trade.pnlcomm:.2f}"
        )

    def stop(self):

        #    print(self.pnl,self.pnl0)
        plt.rcParams["font.sans-serif"] = ["SimHei"]
        plt.rcParams["axes.unicode_minus"] = False
        plt.plot(self.pnl, label="策略收益")
        plt.plot(self.pnl0, label="基准收益")
        plt.legend()
        plt.grid()
        plt.show()
        f = open("2.1单均线.txt", "a", encoding="utf-8")
        f.write(
            "(MA均线: %d日) 期末总资金 %.2f\n"
            % (self.params.maperiod, self.broker.getvalue())
        )
        f.flush()
        f.close()
        self.log(
            "(MA均线: %d日) 期末总资金 %.2f"
            % (self.params.maperiod, self.broker.getvalue()),
            do_print=True,
        )


class OverUnderMovAv(bt.Indicator):
    lines = ("overunder",)
    params = dict(period=20, movav=bt.indicators.MovAv.Simple)
    plotinfo = dict(
        # 在 1 和 -1 之上和之下添加额外的边距
        plotymargin=0.15,
        # 绘制参考水平线在 1.0 和 -1.0
        plothlines=[1.0, -1.0],
        # 简化 y 轴刻度为 1.0 和 -1.0
        plotyticks=[1.0, -1.0],
    )
    # 使用虚线样式绘制 "overunder" 线（唯一的一个）
    # ls 代表线条样式，并直接传递给 matplotlib
    plotlines = dict(overunder=dict(ls="--"))

    def _plotlabel(self):
        # 此方法返回将在绘图上显示的标签列表
        # 在指标名称之后
        # 周期必须始终存在
        plabels = [self.p.period]
        # 如果不是默认移动平均线，只放移动平均线
        plabels += [self.p.movav] * self.p.notdefault("movav")
        return plabels

    def __init__(self):
        movav = self.p.movav(self.data, period=self.p.period)
        self.l.overunder = bt.Cmp(movav, self.data)


def get_stock_df(txt):
    stock_df = pd.read_csv(txt)
    stock_df = stock_df.iloc[:, :6]  # 获取前 7 列
    # del stock_df['股票代码']  # 处理字段命名，以符合 Backtrader 的要求
    stock_df.columns = [
        "date",
        "open",
        "close",
        "high",
        "low",
        "volume",
    ]
    # 把 date 作为日期索引，以符合 Backtrader 的要求
    stock_df.index = pd.to_datetime(
        stock_df["date"],
    )
    return stock_df


def get_index_df(txt):
    stock_df = pd.read_csv(txt)
    stock_df = stock_df.iloc[:, :6]
    # 把 date 作为日期索引，以符合 Backtrader 的要求
    stock_df.index = pd.to_datetime(
        stock_df["date"],
    )
    return stock_df


def get_index_df1(txt):
    stock_df = pd.read_csv(txt)
    stock_df = stock_df.iloc[:, :8]
    del stock_df["代码"]
    del stock_df["名称"]
    stock_df.columns = [
        "date",
        "open",
        "close",
        "high",
        "low",
        "volume",
    ]
    # 把 date 作为日期索引，以符合 Backtrader 的要求
    stock_df.index = pd.to_datetime(
        stock_df["date"],
    )
    return stock_df


if __name__ == "__main__":
    cerebro = bt.Cerebro(stdstats=False)  # 初始化回测系统

    cerebro.addobserver(bt.observers.Broker)  # 可用资金(cash)与总资产(value)
    #    cerebro.addobserver(bt.observers.Value)
    cerebro.addobserver(bt.observers.Trades)  # 每次盈亏
    cerebro.addobserver(bt.observers.BuySell)  # 买入卖出信号
    #    cerebro.addobserver(bt.observers.DrawDown) # 回撤
    #    cerebro.addobserver(bt.observers.TimeReturn) # 收益
    #    cerebro.addobserver(bt.observers.Benchmark) # 业绩基准的收益

    index_df1 = get_index_df1("./股指/1纳斯达克1991-202506.csv")
    index_df2 = get_index_df1("./股指/2上证指数1990-202506.csv")
    stock_df = get_stock_df("./stock/601898.csv")
    index_df = get_index_df("sh000300.csv")
    start_date = datetime(2020, 1, 2)
    end_date = datetime(2030, 1, 1)
    data = bt.feeds.PandasData(
        dataname=index_df1, fromdate=start_date, todate=end_date
    )  # 加载数据
    cerebro.adddata(data)  # 将数据传入回测系统

    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe")
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
    cerebro.addanalyzer(bt.analyzers.Returns, _name="returns")
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trades")

    # cerebro.addindicator(OverUnderMovAv)

    cerebro.broker.setcash(1000000)  # 设置初始资本为 10000
    cerebro.broker.setcommission(commission=0.0002)  # 设置交易手续费为 0.02%
    start_cash = cerebro.broker.get_cash()
    print(start_cash)
    price0 = index_df2.loc[start_date]["close"]
    cash_size0 = int(start_cash / price0) - 1
    # cerebro.optstrategy(MyStrategy, maperiod=range(2,101),)
    cerebro.addstrategy(
        MyStrategy, maperiod=53, size0=cash_size0
    )  # 将交易策略加载到回测系统中
    f = open("2.1单均线.txt", "w", encoding="utf-8")
    f.write("")
    f.flush()
    f.close()
    t1 = time.time()
    results = cerebro.run(maxcpus=1)  # 运行回测系统并获取结果
    t2 = time.time()
    strategy = results[0]  # 取第一个策略实例
    print(
        f"———————————————————回测结果分析———————————————————",
    )
    port_value = cerebro.broker.getvalue()  # 获取回测结束后的总资金
    pnl = port_value - start_cash  # 盈亏统计
    pl = (port_value / start_cash - 1) * 100
    print(f"初始总资金: {round(start_cash, 2)}\t\t期末总资金: {round(port_value, 2)}")
    print(f"回测净收益: {round(pnl, 2)}\t\t回测收益率: {round(pl, 2)}%")
    print(
        f"回测用时:{round(t2-t1,2)}s",
    )
    print(
        f"———————————————————策略分析———————————————————————",
    )
    cagr = strategy.analyzers.returns.get_analysis()["rnorm100"]
    max_dd = strategy.analyzers.drawdown.get_analysis()["max"]["drawdown"]
    calmar = cagr / max_dd if max_dd != 0 else float("inf")
    print("年化收益率:%.2f%%" % (cagr))  # >15%
    print(f"总收益率:{100*strategy.analyzers.returns.get_analysis()['rtot']:.2f}%")
    print("最大回撤:%.2f%%" % (max_dd))  # <10%
    print(
        "夏普比率:%.2f" % (strategy.analyzers.sharpe.get_analysis().get("sharperatio"))
    )  # >1.5  单位风险所赚的超额收益,收益的稳定性
    print("卡玛比率:%.2f" % (calmar))  # >1.5  单位风险所赚的超额收益,收益的极端风险性
    print(
        "交易次数:%.0f" % (strategy.analyzers.trades.get_analysis()["total"]["total"])
    )
    if strategy.analyzers.trades.get_analysis()["total"]["total"] > 0:
        win_rate = (
            strategy.analyzers.trades.get_analysis()["won"]["total"]
            / strategy.analyzers.trades.get_analysis()["total"]["total"]
        )
        print(f"胜率:{round(100*win_rate,2)}%")  # >50%
    # print(strategy.analyzers.sharpe.get_analysis(),'\n',strategy.analyzers.returns.get_analysis(),'\n',\
    #    strategy.analyzers.drawdown.get_analysis(),'\n',strategy.analyzers.trades.get_analysis())
    plt.rcParams["font.sans-serif"] = ["SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    # cerebro.plot(style='candle',voloverlay=False,)  # 画图'candlestick'
