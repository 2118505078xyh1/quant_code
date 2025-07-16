from datetime import datetime
import backtrader as bt
import matplotlib.pyplot as plt
import pandas as pd
import time


# Double moving average strategy
class MyStrategy(bt.Strategy):
    params = dict(
        maperiod=(10, 20), print_path="", printopt_path="", do_print=True
    )  # 全局设定交易策略的参数, maperiod是(短期均线周期,长期均线周期)

    def __init__(self):
        self.data_close = self.datas[0].close  # 指定价格序列
        # 初始化交易指令、买卖价格和手续费
        self.order = None
        self.buy_price = None
        self.buy_comm = None
        self.size = None
        self.loglist = []
        # 添加均线指标
        self.sma1 = bt.indicators.SimpleMovingAverage(
            self.datas[0], period=self.params.maperiod[0]
        )
        self.sma2 = bt.indicators.SimpleMovingAverage(
            self.datas[0], period=self.params.maperiod[1]
        )
        # self.crossover = bt.ind.CrossOver(self.sma1, self.sma2)
        # ExponentialMovingAverage,WeightedMovingAverage
        # 新加指标用于画图
        #        bt.indicators.StochasticSlow(self.datas[0])
        #        bt.indicators.MACDHisto(self.datas[0])
        #        rsi = bt.indicators.RSI(self.datas[0])
        #        bt.indicators.SmoothedMovingAverage(rsi, period=10)
        #        bt.indicators.ATR(self.datas[0]).plot = False
        self.value_init = self.broker.getvalue()

    def next(self):
        if self.order:
            return
        indicator = round(self.sma1[0] - self.sma2[0], 5)
        if not self.position and indicator > 0:
            self.log("建立买单,价格%.2f" % self.data_close[0])
            close_price = self.data_close[0]
            self.stock_size = int(
                0.98 * self.broker.getvalue() / close_price
            )  # 0.98,考虑到佣金已及滑点
            self.order = self.buy(size=self.stock_size)
        elif indicator < 0 and self.position:
            self.log("建立卖单, 价格%.2f" % self.data_close[0])
            self.order = self.sell(size=self.stock_size)

    def log(self, txt, date=None, do_print=False):
        """Logging 日志记录"""
        if self.params.do_print or do_print:
            date = date or self.datas[0].datetime.date(0)
            self.loglist.append("%s:%s" % (date.isoformat(), txt))

    def notify_order(self, order):
        """记录交易执行情况"""
        if order.status in [order.Submitted, order.Accepted]:
            return
        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(
                    f"buy {self.stock_size}股@{order.executed.price:.2f}, 成本:{order.executed.value:.2f}, 手续费:{order.executed.comm:.2f}"
                )
                self.buyprice = order.executed.price
                self.buycomm = order.executed.comm
            else:
                self.log(
                    f"sell {self.stock_size}股@{order.executed.price:.2f}, 成本: {order.executed.value:.2f}, 手续费{order.executed.comm:.2f}"
                )
            self.bar_executed = len(self)
        elif order.status in [order.Canceled, order.Rejected]:
            self.log(f"交易失败,订单被取消或拒绝{order.Status[order.status]}")
        elif order.status in [
            order.Margin,
        ]:
            self.log(
                f"交易失败,订单资金或保证金不足{order.Status[order.status]},当前现金: {self.broker.get_cash()}, 订单金额: {(1+0.0003)*self.datas[0].open[0] * order.created.size}"
            )
        self.order = None

    def notify_trade(self, trade):
        """记录交易收益情况"""
        if not trade.isclosed:
            return
        self.log(f"策略收益：毛收益 {trade.pnl:.2f}, 净收益 {trade.pnlcomm:.2f}")

    def stop(self):
        """回测结束后输出结果"""
        # self.log("(MA均线: %2d日) 期末总资金 %.2f" % (self.params.maperiod, self.broker.getvalue()), do_print=True)
        self.log(
            "(MA双均线:快线%d日,慢线%d日),期末总资金 %.2f"
            % (
                self.params.maperiod[0],
                self.params.maperiod[1],
                self.broker.getvalue(),
            ),
            do_print=True,
        )
        print(
            "(MA双均线:快线%d日,慢线%d日),期末总资金 %.2f"
            % (self.params.maperiod[0], self.params.maperiod[1], self.broker.getvalue())
        )
        if self.params.printopt_path != "":
            with open(self.params.printopt_path, "a", encoding="utf-8") as f:
                f.write(
                    f"(MA双均线:快线{self.params.maperiod[0]:d}日,慢线{ self.params.maperiod[1]:d}日),期间涨幅 {((self.broker.getvalue()/self.value_init)-1):.2%}\n"
                )
                f.close()
        if self.params.print_path != "":
            with open(self.params.print_path, "w", encoding="utf-8") as f:
                f.write("")
                f.close()
            with open(self.params.print_path, "a", encoding="utf-8") as f:
                for _ in self.loglist:
                    f.write(f"{_}\n")
                f.close()


def get_stock_df(txt):
    stock_df = pd.read_csv(txt)
    stock_df = stock_df.iloc[:, :7]  # 获取前 7 列
    del stock_df["code"]  # 处理字段命名，以符合 Backtrader 的要求
    stock_df.columns = [
        "date",
        "open",
        "close",
        "high",
        "low",
        "volume",
    ]
    stock_df.index = pd.to_datetime(
        stock_df["date"],
    )
    return stock_df


def get_index_df(txt):
    stock_df = pd.read_csv(txt)
    stock_df = stock_df.iloc[:, :6]
    stock_df.columns = [
        "date",
        "open",
        "close",
        "high",
        "low",
        "volume",
    ]
    stock_df.index = pd.to_datetime(
        stock_df["date"],
    )
    return stock_df


class MyBuySell(bt.observers.BuySell):
    plotlines = dict(
        # buy=dict(marker='$\u21E7$', markersize=12.0),  sell=dict(marker='$\u21E9$', markersize=12.0)
        # buy=dict(marker='$++$', markersize=12.0),sell=dict(marker='$--$', markersize=12.0)
        buy=dict(marker="$✔$", markersize=8.0),
        sell=dict(marker="$✘$", markersize=8.0),
    )
    plotinfo = dict(plot=True, subplot=True, plotlinelabels=True)


bt.observers.BuySell = MyBuySell


def analyze_print(results, istraw):
    t2 = time.time()
    strategy = results[0]  # 取第一个策略实例
    print(
        f"———————————————————回测结果与策略分析———————————————————",
    )
    end_value = cerebro.broker.getvalue()  # 获取回测结束后的总资金
    pnl = end_value - start_cash  # 盈亏统计
    pl = (end_value / start_cash - 1) * 100
    print(f"初始总资金: {round(start_cash, 2)}\t\t期末总资金: {round(end_value, 2)}")
    print(f"回测净收益: {round(pnl, 2)}\t\t回测收益率: {round(pl, 2)}%")
    print(
        f"回测用时:{round(t2-t1,2)}s",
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
    if isdraw:
        cerebro.plot(style="candle", voloverlay=False)  # 画图'candlestick'


if __name__ == "__main__":
    t1 = time.time()
    cerebro = bt.Cerebro(stdstats=False)  # 初始化回测系统
    DATA_ROOT = "<data_root>/stock_data_parquet/"
    stock_df = get_stock_df("./stock/601898.csv")
    index_df = get_index_df("sh000300.csv")
    csv_file = "./股指/纳斯达克-19910812-20250606.csv"
    csv_file = "./股指/上证指数-19901219-20250609.csv"
    df = get_index_df(csv_file)
    df = pd.read_parquet(
        DATA_ROOT,
        engine="pyarrow",
        filters=[("code", "==", "601898")],
    )
    df.set_index("date", inplace=True)
    df.sort_index(inplace=True)
    import os

    file_dir = os.path.dirname(__file__)
    print_path = file_dir + "/2.2DMAlogbt.txt"
    data = bt.feeds.PandasData(
        dataname=df, fromdate=datetime(2015, 1, 12), todate=datetime(2030, 1, 1)
    )  # 加载数据
    cerebro.adddata(data)
    cerebro.addobserver(bt.observers.Broker)  # 可用资金(cash)与总资产(value)
    cerebro.addobserver(bt.observers.Trades)  # 每次盈亏
    cerebro.addobserver(bt.observers.BuySell)  # 买入卖出信号
    cerebro.addobserver(
        bt.observers.Benchmark, data=data, timeframe=bt.TimeFrame.NoTimeFrame
    )  # 来对比基准累计收益(蓝色)与策略累计收益(红色)
    # cerebro.addobserver(bt.observers.Value) # 累计净值 bt.observers.Cash
    # cerebro.addobserver(bt.observers.DrawDown) # 每日回撤
    # cerebro.addobserver(bt.observers.TimeReturn) # 每日收益率
    # cerebro.addobserver(bt.observers.Benchmark) # 每日收益率(红色)与业绩基准收益率(蓝色)
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe")
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
    cerebro.addanalyzer(bt.analyzers.Returns, _name="returns")
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trades")
    start_cash = 1000000
    cerebro.broker.setcash(start_cash)
    cerebro.broker.setcommission(commission=0.0003, margin=0)

    # time_tuple=[]
    # for i in [2,]:
    #     for j in range(16,27,):
    #         time_tuple.append(tuple([i,j]))
    # #time_tuple=[(5, 10), (5, 20), (5,30), (5, 40), (5, 50),(10, 20), (10, 30), (10,40), (10, 50), (20, 30),(20, 100), (2, 10)]
    # printopt_path=file_dir+'/2.2DMAopt.txt'
    # with open(printopt_path,'w', encoding='utf-8') as f:
    #     f.write("")
    #     f.close()
    # cerebro.optstrategy(MyStrategy, maperiod=time_tuple,printopt_path=printopt_path)
    # results=cerebro.run()

    cerebro.addstrategy(
        MyStrategy, maperiod=(2, 23), print_path=print_path
    )  # 将交易策略加载到回测系统中
    results = cerebro.run()
    isdraw = False
    analyze_print(results, isdraw)
