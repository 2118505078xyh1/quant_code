import datetime
import backtrader as bt
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import time
import sys
import os


class MyStrategy(bt.Strategy):
    params = (("maperiod", 5), ("print_path", "2.1SMAlog.txt"), ("do_print", True))

    def __init__(self):
        self.data_close = self.datas[0].close
        self.data_open = self.datas[0].open
        self.init_cash = self.broker.getvalue()
        self.init_comm = self.broker.getcommissioninfo(self.data).p.commission
        self.first_buy_date = None
        self.last_date = None
        self.first_position = 0
        self.first_cash = 0
        self.is_first = 0
        self.order = None
        sma_params = {"period": self.p.maperiod}
        self.sma1 = bt.indicators.MovingAverageSimple(**sma_params)
        self.daily_value = []
        self.daily_return = []
        self.daily_bench_value = []
        self.daily_date = []
        self.pl_list = []
        self.loglist = []
        self.num_position = 0

    def next(self):
        if self.order:
            return
        date = self.datas[0].datetime.date(0)
        open_price = self.data_open[0]
        close_price = self.data_close[0]
        if not self.first_buy_date and self.is_first:
            self.first_buy_date = date
            self.first_cash = round(self.init_cash - self.first_position * open_price * (1 + self.init_comm), 5)
            self.first_day_price = open_price
        if self.is_first:
            bench_value = self.init_cash * close_price / self.first_day_price
            self.daily_value.append(self.broker.getvalue())
            self.daily_bench_value.append(bench_value)
            self.daily_date.append(date)

        if len(self.daily_value) > 1:
            ret = self.daily_value[-1] / self.daily_value[-2] - 1
            self.daily_return.append(ret)
        self.indicator = round(close_price - self.sma1[0], 5)
        # if self.datas[0].datetime.date(0) < pd.to_datetime("2021-08-20").date():
        #     print(self.datas[0].datetime.date(0), close_price, self.sma1[0])
        if self.indicator > 0 and not self.position:
            self.num_position = int(0.98 * self.broker.getvalue() / (100 * close_price)) * 100  # 0.98,考虑到佣金已及滑点
            self.order = self.buy(size=self.num_position)
            if self.first_buy_date is None:
                self.is_first = 1
                self.first_position = self.num_position
        elif self.indicator < 0 and self.position:
            self.order = self.close()

    def log(self, txt, date=None, do_print=True):
        if self.p.do_print and do_print:
            date = date or self.datas[0].datetime.date(0)
            self.loglist.append("%s:%s" % (date.isoformat(), txt))

    def notify_order(self, order):
        if order.status in [order.Submitted, order.Accepted, order.Partial]:
            if order.status == order.Partial:
                self.log(f"ORDER PARTIALLY FILLED: " f"Filled {order.executed.size} of {order.created.size} " f"@ {order.executed.price:.2f}")
            return

        if order.status in [order.Completed]:
            if order.isbuy():
                now_value = self.broker.get_value()
                log1 = f"buy {self.num_position}股@ {order.executed.price:.2f}价格,手续费 {order.executed.comm:.8f}, 成本(不含手续费) {order.executed.value:.2f}, 收盘后 {now_value:.2f}"
                self.log(log1)
                # print(self.datas[0].datetime.date(0), log1)
                # 成本(不含佣金) {order.executed.value:.2f}, 手续费 {order.executed.comm:.2f},
                self.buy_price = order.executed.price
            else:
                now_value = self.broker.get_value()
                log2 = f"sell {self.num_position}股@ {order.executed.price:.2f}价格,手续费 {order.executed.comm:.2f}, 成本（不含手续费 {order.executed.value:.2f}, 收盘后 {now_value:.2f}"
                self.log(log2)
                # print(self.datas[0].datetime.date(0), log2)
                self.num_position = 0
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log("交易失败")
        self.order = None

    def notify_trade(self, trade):
        if not trade.isclosed:
            return
        log1 = f"策略收益：毛收益 {trade.pnl:.2f}, 净收益 {trade.pnlcomm:.2f}"
        self.log(log1)
        # print(self.datas[0].datetime.date(0), log1)
        self.pl_list.append(trade.pnlcomm)

    def stop(self):
        self.last_date = self.datas[0].datetime.date(0)
        last_plcomm = (self.data_close[0] - self.buy_price) * self.num_position - self.buy_price * self.num_position * self.init_comm
        self.pl_list.append(last_plcomm)
        self.log(f"{self.p.maperiod}日MA均线策略, 期末总资金 {self.broker.getvalue():.2f}", do_print=True)
        if not self.first_buy_date:
            print("回测结束，期间无买入交易")
        with open(self.p.print_path, "w", encoding="utf-8") as f:
            f.write("")
            f.close()
        with open(self.p.print_path, "a", encoding="utf-8") as f:
            for _ in self.loglist:
                f.write(f"{_}\n")


def get_index_df(txt):
    stock_df = pd.read_csv(txt)
    stock_df = stock_df.iloc[:, :6]
    stock_df.columns = ["date", "open", "close", "high", "low", "volume"]
    stock_df["date"] = pd.to_datetime(stock_df["date"])
    stock_df = stock_df.set_index("date")
    return stock_df


def score_strategy(cagr, sharpe, calmar, max_dd):
    cagr = min(cagr, 50)
    sharpe = min(sharpe, 5)
    calmar = min(calmar, 10)
    max_dd = min(max_dd, 100)
    cagr_weight = 0.35
    sharpe_weight = 0.25
    calmar_weight = 0.25
    maxdd_weight = 0.15
    cagr_score = (cagr / 50) * 100 * cagr_weight
    sharpe_score = (sharpe / 5) * 100 * sharpe_weight
    calmar_score = (calmar / 10) * 100 * calmar_weight
    maxdd_score = ((100 - max_dd) / 100) * 100 * maxdd_weight
    total_score = cagr_score + sharpe_score + calmar_score + maxdd_score
    return round(total_score, 2)


def run_backtest(data, maperiod, start_cash=1000000, commission=0.0002, print_path="2.1SMAlog.txt", do_print=True, draw=True):
    cerebro_kwargs = {"stdstats": False}
    cerebro = bt.Cerebro(**cerebro_kwargs)
    cerebro.broker.setcash(start_cash)
    cerebro.broker.setcommission(commission=commission)
    start_cash = cerebro.broker.get_cash()
    cerebro.adddata(data)
    cerebro.addobserver(bt.observers.Broker)
    cerebro.addobserver(bt.observers.Trades)
    cerebro.addobserver(bt.observers.BuySell)  # 买卖信号，比基准与策略收益对比(真实买卖点)晚一天
    # 获取 TimeFrame 对象
    timeframe_obj = bt.TimeFrame
    # 使用 getattr 动态获取 NoTimeFrame 属性
    no_timeframe = getattr(timeframe_obj, "NoTimeFrame")
    cerebro.addobserver(bt.observers.Benchmark, data=data, timeframe=no_timeframe)  # 来对比基准累计收益(蓝色)与策略累计收益(红色)
    # cerebro.addobserver(bt.observers.Value) # 累计净值 bt.observers.Cash
    cerebro.addobserver(bt.observers.DrawDown)  # 每日回撤
    # cerebro.addobserver(bt.observers.TimeReturn) # 每日收益率
    # cerebro.addobserver(bt.observers.Benchmark) # 每日收益率(红色)与业绩基准收益率(蓝色)
    # cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trades")
    cerebro.addstrategy(MyStrategy, maperiod=maperiod, print_path=print_path, do_print=do_print)  # 5，10，20/30，50，60/120，200
    t1 = time.time()
    results = cerebro.run(maxcpus=0)
    t2 = time.time()
    str_separate1 = f"\n{'='*20}{maperiod}日均线策略回测结果及分析{'='*20}"
    strategy = results[0]
    first_buy_datetime = datetime.datetime.combine(strategy.first_buy_date, datetime.time())
    last_datetime = datetime.datetime.combine(strategy.last_date, datetime.time())
    end_value = cerebro.broker.getvalue()
    pnl = end_value - start_cash
    str_date = f"回测时间: {strategy.first_buy_date} —— {strategy.last_date}"
    str_cash = f"初始总资金: {round(start_cash, 2)}\t\t最终总资金: {round(end_value, 2)}"
    str_gains = f"回测净收益: {pnl:.2f}\t回测用时:{t2-t1:.2f}s"
    print(str_separate1, "\n", str_date, "\n", str_cash, "\n", str_gains)
    drawdown_analysis = strategy.analyzers.drawdown.get_analysis()
    num_years = (last_datetime - first_buy_datetime).days / 365.25
    tot_returns = (end_value / start_cash - 1) * 100
    comu_cagr = (end_value / start_cash) ** (1 / num_years) - 1
    max_dd = drawdown_analysis.get("max", {}).get("drawdown", 0.0) / 100
    calmar = comu_cagr / max_dd if max_dd != 0 else float("inf")
    returns = pd.Series(strategy.daily_return)
    # print(returns)
    sharpe = (returns.mean() / returns.std(ddof=1)) * np.sqrt(252) if returns.std(ddof=1) else 0
    trades_time = len(strategy.pl_list)
    p_list = []
    l_list = []
    for _ in strategy.pl_list:
        if _ > 0:
            p_list.append(_)
        elif _ < 0:
            l_list.append(_)
    win_ratio = len(p_list) / trades_time if trades_time != 0 else 0
    pl_ratio = (sum(p_list) / len(p_list)) / (-sum(l_list) / len(l_list))
    trade_frequency = trades_time / num_years  # 交易频率(Trade Frequency)
    end_bench_value = strategy.daily_bench_value[-1]
    bench_return = end_bench_value / start_cash - 1
    bench_cagr = (bench_return + 1) ** (1 / num_years) - 1
    excess_cagr = comu_cagr - bench_cagr
    str_return = f" 总收益率: {tot_returns:.2f}%\t\t年化收益率(CAGR): {comu_cagr:.2%}"
    str_benchmark = f"基准总收益率: {bench_return:.2%}\t\t基准年化收益率: {bench_cagr:.2%}"
    str_excess_cagr = f"超额年化收益率: {excess_cagr:.2%}"
    str_max_dd = f"最大回撤(max_dd): {max_dd:.2%}"
    str_rate = f"夏普比率(sharpe): {sharpe:.2f}\t\t卡玛比率(calmar): {calmar:.2f}"
    str_ratio = f"盈亏比(pl_ratio): {pl_ratio:.2f}\t\t胜率(win_ratio): {win_ratio:.2%}"
    str_trades = f"交易次数: {trades_time}\t\t\t交易频率: {trade_frequency:.2f}次"
    score = score_strategy(comu_cagr, sharpe, calmar, max_dd)
    print(str_return, "\n", str_benchmark, "\n", str_excess_cagr + "\t\t" + str_max_dd, "\n", str_rate, "\n", str_ratio, "\n", str_trades)
    print(f"---{maperiod}日均线策略评分:{score}---")
    plt.rcParams["font.sans-serif"] = ["SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    if draw == True:
        cerebro.plot(style="candle", voloverlay=False)


if __name__ == "__main__":

    file_path = __file__
    file_dir = os.path.dirname(file_path)
    print_path = file_dir + "/2.1SMAlogbt.txt"
    start_date = datetime.datetime(2015, 8, 12)
    end_date = datetime.datetime(2025, 6, 13)
    period = 60  # 5,10,20,/30,50,60,/100,120,200
    start_cash = 1000000
    commission = 0.0003
    do_print = True

    import duckdb

    dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.append(os.path.dirname(dir))
    dir1 = os.path.dirname(dir)
    sys.path.append(os.path.dirname(dir1))
    from path_all import stocks_database_path

    database_path = stocks_database_path
    con = duckdb.connect(f"{database_path}")  # 建议用 .duckdb 文件，方便持久化
    stocks_name1 = "stocks_data"
    df = con.execute(f"SELECT * FROM {stocks_name1} where code = '601898' ;").fetchdf()
    df = df.set_index("date").sort_index()

    start_date = "2015-01-01"
    end_date = "2030-01-01"
    start_date = pd.to_datetime(start_date).date()
    end_date = pd.to_datetime(end_date).date()
    pandasdata_args = {"dataname": df, "fromdate": start_date, "todate": end_date}
    data = bt.feeds.PandasData(**pandasdata_args)
    t1 = time.time()
    run_backtest(data, period, start_cash, commission, print_path, do_print, draw=False)
    a = datetime.time()
    print("bt总用时", time.time() - t1)
    # for t in [5,10,20,30,50,60,100,120,200]:
    #      run_backtest(data,t)
    # import matplotlib.pyplot as plt

    # # 1. 获取策略净值历史
    # # cerebro.run() 后，策略对象已存有 broker 的账户价值
    # # 这里创建一个新的 Cerebro 来抓取每日的净值
    # def run_and_get_equity_curve(period):
    #     cerebro_eq = bt.Cerebro()
    #     cerebro_eq.addstrategy(MyStrategy, maperiod=period)
    #     cerebro_eq.broker.setcash(1000000.0)
    #     cerebro_eq.broker.setcommission(commission=0.0002)
    #     cerebro_eq.adddata(data)
    #     cerebro_eq.addobserver(bt.observers.Value)  # 关键
    #     result = cerebro_eq.run()[0]
    #     value_lines = result.daily_value
    #     equity_curve = [value_lines[i] for i in range(len(value_lines))]
    #     return equity_curve

    # # 2. 获取策略净值序列
    # equity_curve = run_and_get_equity_curve(period)

    # dates = index_df.loc[(index_df.index >= start_date) & (index_df.index <= end_date)].index[:len(equity_curve)]#first_buy_datetime
    # equity_series = pd.Series(equity_curve, index=dates)
    # equity_series /= equity_series.iloc[0]  # 归一化到1

    # # 3. 获取基准价格序列
    # benchmark_series = index_df['close'].loc[start_date:end_date]
    # benchmark_series = benchmark_series[:len(equity_series)]  # 保持长度一致
    # benchmark_series /= benchmark_series.iloc[0]  # 归一化到1
    # #print(len(dates),len(equity_curve),len(benchmark_series))

    # # 4. 画图
    # plt.figure(figsize=(12, 6))
    # plt.plot(equity_series, label='策略收益净值', color='red')
    # plt.plot(benchmark_series, label='基准收益净值', color='blue')
    # plt.title('策略 vs 基准收益净值曲线')
    # plt.xlabel('日期')
    # plt.ylabel('归一化净值')
    # plt.legend()
    # plt.grid(True)
    # plt.tight_layout()
    # #plt.show()
