from datetime import datetime
import backtrader as bt
import matplotlib.pyplot as plt
import pandas as pd


class MyStrategy(bt.Strategy):
    """
    主策略程序
    """

    params = (
        ("maperiod", 21),
        ("printlog", True),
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
        # 添加均线指标
        self.sma1 = bt.indicators.SimpleMovingAverage(
            self.datas[0], period=self.params.maperiod
        )
        self.sma2 = bt.indicators.SimpleMovingAverage(self.datas[0], period=5)
        # ExponentialMovingAverage,WeightedMovingAverage

        # 新加指标用于画图
        bt.indicators.SimpleMovingAverage(self.datas[0] * 0.99, period=3)
        bt.indicators.SimpleMovingAverage(self.datas[0] * 1.01, period=3)

    #        bt.indicators.StochasticSlow(self.datas[0])
    #        bt.indicators.MACDHisto(self.datas[0])
    #        rsi = bt.indicators.RSI(self.datas[0])
    #        bt.indicators.SmoothedMovingAverage(rsi, period=10)
    #        bt.indicators.ATR(self.datas[0])

    def next(self):
        """
        主逻辑
        """
        # self.log(f'收盘价, {data_close[0]}')  # 记录收盘价
        if self.order:  # 检查是否有指令等待执行,
            return
        # 检查是否持仓
        if not self.position:  # 没有持仓
            # 执行买入条件判断：收盘价格上涨突破15日均线
            if self.sma2[0] > self.sma1[0]:
                self.log(
                    "建立买单,\
                         价格%.2f"
                    % self.data_close[0]
                )
                # 执行买入
                self.size = self.data_close[0]
                self.order = self.buy(size=100)
        else:
            # 执行卖出条件判断：收盘价格跌破15日均线
            if self.sma2[0] < self.sma1[0]:
                self.log(
                    "建立卖单,\
                         价格%.2f"
                    % self.data_close[0]
                )
                # 执行卖出
                self.order = self.sell(size=100)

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
        # 如果 order 为 submitted/accepted,返回空
        if order.status in [order.Submitted, order.Accepted]:
            return
        # 如果order为buy/sell executed,报告价格结果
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
        """
        回测结束后输出结果
        """
        self.log(
            "(MA均线: %2d日) 期末总资金 %.2f"
            % (self.params.maperiod, self.broker.getvalue()),
            do_print=True,
        )


def get_stock_df(txt):
    """
    获取股票数据
    """
    stock_df = pd.read_csv(txt)
    stock_df = stock_df.iloc[:, :7]  # 获取前 7 列
    del stock_df["股票代码"]  # 处理字段命名，以符合 Backtrader 的要求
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
    """
    获取股票指数数据
    """
    stock_df = pd.read_csv(txt)
    stock_df = stock_df.iloc[:, :6]
    # 把 date 作为日期索引，以符合 Backtrader 的要求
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

if __name__ == "__main__":
    index_df = get_index_df("sh000300.csv")
    stock_df = get_stock_df("./股票/601898.csv")
    #    print(stock_df,index_df)
    cerebro = bt.Cerebro(stdstats=False)  # 初始化回测系统
    cerebro.addobserver(bt.observers.Broker)  # 可用资金(cash)与总资产(value)
    cerebro.addobserver(bt.observers.Trades)  # 每次盈亏
    cerebro.addobserver(bt.observers.BuySell)  # 买入卖出信号

    start_date = datetime(2025, 1, 1)  # 回测开始时间
    end_date = datetime(2030, 1, 1)  # 回测结束时间
    data = bt.feeds.PandasData(
        dataname=stock_df, fromdate=start_date, todate=end_date
    )  # 加载数据
    cerebro.adddata(data)  # 将数据传入回测系统

    cerebro.addstrategy(MyStrategy)  # 将交易策略加载到回测系统中
    start_cash = 10000
    cerebro.broker.setcash(start_cash)  # 设置初始资本为 10000
    cerebro.broker.setcommission(commission=0.0002)  # 设置交易手续费为 0.02%
    cerebro.run()  # 运行回测系统

    port_value = cerebro.broker.getvalue()  # 获取回测结束后的总资金
    pnl = port_value - start_cash  # 盈亏统计
    print(
        f"初始资金: {start_cash}\n回测期间：{start_date.strftime('%Y%m%d')}:{end_date.strftime('%Y%m%d')}"
    )
    print(f"总资金: {round(port_value, 2)}")
    print(f"净收益: {round(pnl, 2)}")

    plt.rcParams["font.sans-serif"] = ["SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    cerebro.plot(style="candle", voloverlay=False)  # 画图'line'candlestick'ohlc'bar'
