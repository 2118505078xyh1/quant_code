import backtrader as bt
from datetime import datetime
import time
import backtrader as bt
import pandas as pd
import time
import os
import sys


# Single moving average strategy
class MyStrategy(bt.Strategy):
    params = dict(maperiod=2, do_print=False, print_path="", printopt_path="")  # 全局设定交易策略的参数, maperiod是 MA 均值的长度

    def __init__(self):
        self.data_close = self.datas[0].close  # 指定价格序列
        # 初始化交易指令、买卖价格和手续费
        self.order = None
        self.buy_price = None
        self.buy_comm = None
        self.size = None
        # 添加移动均线指标
        sma_kwgrgs = {"period": self.p.maperiod}
        self.sma1 = bt.indicators.MovingAverageSimple(**sma_kwgrgs)
        # 新加指标用于画图
        #       bt.indicators.ExponentialMovingAverage(self.datas[0], period=21)
        #       bt.indicators.WeightedMovingAverage(self.datas[0], period=21).subplot = True
        #        bt.indicators.StochasticSlow(self.datas[0])
        #        bt.indicators.MACDHisto(self.datas[0])
        #        rsi = bt.indicators.RSI(self.datas[0])
        #        bt.indicators.SmoothedMovingAverage(rsi, period=10)
        #        bt.indicators.ATR(self.datas[0]).plot = False
        self.his_list = []

    def next(self):
        if self.order:
            return
        if not self.position and self.data_close[0] > self.sma1[0]:
            cash = self.broker.get_cash()
            self.log("建立买单, @%.2f" % self.data_close[0])
            self.stock_size = int(0.98 * cash / self.data_close[0])
            self.size = self.data_close[0]
            self.order = self.buy(size=self.stock_size)
        elif self.data_close[0] < self.sma1[0] and self.position:
            self.log("建立卖单, @%.2f" % self.data_close[0])
            self.order = self.close()

    def log(self, txt, dt=None, do_print=False):
        """Logging 日志记录"""
        if self.p.do_print or do_print:
            dt = dt or self.datas[0].datetime.date(0)
            self.his_list.append("%s, %s" % (dt.isoformat(), txt))

    def notify_order(self, order):
        """记录交易执行情况"""
        if order.status in [order.Submitted, order.Accepted]:
            return
        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(f"买入 {self.stock_size}股@{order.executed.price}, 成本:{order.executed.value},手续费:{order.executed.comm:.2f}")
                self.buyprice = order.executed.price
                self.buycomm = order.executed.comm
            else:
                self.log(f"卖出 {self.stock_size}股@{order.executed.price},成本: {order.executed.value},手续费{order.executed.comm:.2f}")
            self.bar_executed = len(self)
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log("交易失败")
        self.order = None

    def notify_trade(self, trade):
        """记录交易收益情况"""
        if not trade.isclosed:
            return
        self.log(f"策略收益：毛收益 {trade.pnl:.2f}, 净收益 {trade.pnlcomm:.2f}")

    def stop(self):
        """回测结束后输出结果"""
        self.log("(MA均线: %d日) 期末总资金 %.2f" % (self.p.maperiod, self.broker.getvalue()), do_print=True)
        if self.p.printopt_path != "":
            f = open(self.p.printopt_path, "a", encoding="utf-8")
            f.write("(MA均线: %d日) 期末总资金 %.2f\n" % (self.p.maperiod, self.broker.getvalue()))
            f.flush()
            f.close()
        if self.p.print_path != "":
            f = open(self.p.print_path, "w", encoding="utf-8")
            f.flush()
            f.close()
            f = open(self.p.print_path, "a", encoding="utf-8")
            for _ in self.his_list:
                f.write(_ + "\n")
                f.flush()
        print(self.his_list[-1])


if __name__ == "__main__":
    t1 = time.time()
    file_path = __file__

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
    df = df.set_index("date").sort_index()

    file_dir = os.path.dirname(file_path)
    cerebro_args = {"stdstats": False}
    cerebro = bt.Cerebro(**cerebro_args)  # 初始化回测系统
    start_date = datetime(1990, 1, 1)
    end_date = datetime(2030, 1, 1)
    pandasdata_kwargs = {"dataname": df, "fromdate": start_date, "todate": end_date}
    data = bt.feeds.PandasData(**pandasdata_kwargs)  # 加载数据
    cerebro.adddata(data)  # 将数据传入回测系统
    cerebro.broker.setcash(1000000)  # 设置初始资本为 10000
    cerebro.broker.setcommission(commission=0.0003)  # 设置交易手续费为 0.03%
    start_cash = cerebro.broker.get_cash()

    maperiods_to_opt = [10, 20, 30, 50]
    maperiods_to_opt = range(20, 22)
    printopt_path = file_dir + "/2.1SMAoptn.txt"
    f = open(printopt_path, "w", encoding="utf-8")
    f.flush()
    f.close()
    cerebro.optstrategy(MyStrategy, maperiod=maperiods_to_opt, printopt_path=printopt_path)  # 将交易策略加载到回测系统中

    # maperiod=20
    # do_print=True
    # print_path=file_dir+'/2.1SMAopt1.txt'
    # cerebro.addstrategy(MyStrategy, maperiod=maperiod,print_path=print_path,do_print=do_print)

    results = cerebro.run(maxcpus=0)  # 运行回测系统并获取结果
    t2 = time.time()
