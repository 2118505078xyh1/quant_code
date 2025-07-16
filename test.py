# 最高均价回落卖出
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import time


class Cerebro:
    def __init__(
        self,
        df,
        start_date,
        end_date,
        logtxt_path,
        html_path,
        time_init,
        strategy_params={},
        isdraw=True,
        cash=1000000,
        commission=0.0002,
    ):
        self.init_df = df
        self.start_date = start_date
        self.end_date = end_date
        self.log_path = logtxt_path
        self.html_path = html_path
        self.init_time = time_init
        self.strategy_params = (
            strategy_params  # 存储策略参数字典，例如 {'maperiod': 30}
        )
        self.isdraw = isdraw
        self.init_cash = cash
        self.init_comm = commission
        self.cash = cash
        self.position = 0
        self.first_position = 0
        self.first_cash = 0
        self.high_last = 0
        self.value = 0
        self.history = []
        self.value_curve = []
        self.pl_list = []

    def _prepare_data(self):
        """回测前，使用外部传入的参数计算指标。"""
        # 从参数字典中获取均线周期
        ma_period = self.strategy_params.get("maperiod", 30)  # 默认值为30
        self.diff2_std = self.strategy_params.get("param2", 0.05)
        # 使用 rolling 是 Pandas 中最高效的计算移动平均线的方法
        self.df = self.init_df
        self.df[f"ma{ma_period}"] = self.df["close"].rolling(window=ma_period).mean()
        self.df["pre_close"] = self.df["close"].shift(1)
        self.df["indicator"] = (self.df["close"] - self.df[f"ma{ma_period}"]).shift(1)
        self.df = self.df[self.start_date : self.end_date].copy()
        self.df.reset_index(inplace=True)
        self.df["date"] = pd.to_datetime(self.df["date"])
        self.dates = self.df["date"].tolist()
        self.opens = self.df["open"].to_numpy()
        self.closes = self.df["close"].to_numpy()
        self.pre_closes = self.df["pre_close"].to_numpy()  # 重命名以避免混淆
        self.highs = self.df["high"].to_numpy()
        self.mas = self.df[f"ma{ma_period}"].to_numpy()
        self.indicators = self.df["indicator"].to_numpy()
        self.start_index = self.df["indicator"].first_valid_index() or 0

    def _execute_buy(self, i, buy_size):
        date = self.dates[i].date()
        close = self.closes[i]
        buy_price = self.opens[i]
        buy_comm = buy_price * buy_size * self.init_comm
        cost = buy_price * buy_size + buy_comm
        if close <= 0 or buy_price <= 0 or buy_size <= 0 or self.cash < cost:
            return  # 避免错误
        self.buy_price = buy_price
        self.cash -= cost
        self.value = close * buy_size + self.cash
        self.position += buy_size
        if self.first_position == 0:
            self.first_position = self.position
            self.first_cash = round(self.cash, 5)
        self.history.append(
            f"{date}: buy {self.position}股@ { self.buy_price:.2f}价格, 手续费 {buy_comm:.2f}, 收盘后净值 {self.value:.2f}"
        )

    def _execute_sell(self, i):
        date = self.dates[i].date()
        sell_price = self.opens[i]
        if self.position == 0 or sell_price <= 0:
            return  # 避免错误
        sell_comm = self.position * sell_price * self.init_comm
        self.cash += self.position * sell_price - sell_comm
        pnl = (sell_price - self.buy_price) * self.position
        pnlcomm = (sell_price - self.buy_price) * self.position - (
            self.buy_price + sell_price
        ) * self.position * self.init_comm
        self.pl_list.append(pnlcomm)
        self.value = self.cash
        self.history.append(
            f"{date}: sell {self.position}股@ {sell_price:.2f}价格, 手续费 {sell_comm:.2f}, 清仓后净值 {self.value:.2f}\n{date}: 毛盈亏 {pnl:.2f},净盈亏 {pnlcomm:.2f}"
        )
        self.position = 0

    def run(self):
        self._prepare_data()
        pnlcomm_last = 0
        for i in range(self.start_index, len(self.df)):
            prev_close = self.pre_closes[i]
            diff1 = self.indicators[i]
            if self.position == 0 and diff1 > 0:
                buy_size = int((self.cash * 0.98) / prev_close)
                self._execute_buy(i, buy_size)
            elif self.position > 0:
                diff2 = (self.high_last - prev_close) / self.high_last
                if diff2 > self.diff2_std:
                    self._execute_sell(i)
                    self.high_last = 0
            if self.position:
                self.high_last = (
                    self.mas[0] if self.mas[0] > self.high_last else self.high_last
                )
            bench_value = self.first_cash + self.first_position * self.closes[i]
            current_value = self.cash + self.position * self.closes[i]
            self.value_curve.append((self.dates[i], current_value, bench_value))
            if i == len(self.df) - 1:
                date = self.dates[i]
                date = pd.to_datetime(date).to_pydatetime().date()
                pnlcomm_last = (
                    self.closes[i] - self.buy_price
                ) * self.position - self.buy_price * self.position * self.init_comm
                self.history.append(
                    f"{date}: 持有 {self.position}股@{self.closes[i]:.2f}价格, 净盈亏 {pnlcomm_last:.2f} 期末总资金 {current_value:.2f}"
                )
        self.pl_list.append(pnlcomm_last)
        self.print_results()
        self.plot_results()
        self.generate_html_report()

    def print_results(self):
        """打印最终的回测结果和性能指标"""
        value_df = pd.DataFrame(
            self.value_curve, columns=["date", "value", "bench_value"]
        )
        value_df.set_index("date", inplace=True)
        end_value = value_df["value"].iloc[-1]
        end_bench_value = value_df["bench_value"].iloc[-1]
        pnl_comm = end_value - self.init_cash  # 净盈亏
        num_days = (value_df.index[-1] - value_df.index[0]).days
        num_years = num_days / 365.25
        total_return = (end_value / self.init_cash) - 1
        self.cagr = (
            ((1 + total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0
        )  # Compound Annual Growth Rate 复合年增长率,年化收益率
        bench_total_return = (end_bench_value / self.init_cash) - 1
        bench_cagr = (
            ((1 + bench_total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0
        )
        excess_cagr = self.cagr - bench_cagr
        rolling_max = value_df["value"].cummax()
        drawdown = (value_df["value"] - rolling_max) / rolling_max
        self.max_drawdown = drawdown.min()
        daily_returns = value_df["value"].pct_change().dropna()
        self.sharpe_ratio = (
            (daily_returns.mean() / daily_returns.std(ddof=1)) * np.sqrt(252)
            if daily_returns.std() != 0
            else 0
        )
        self.calmar_ratio = (
            -self.cagr / self.max_drawdown if self.max_drawdown != 0 else 0
        )
        trades_time = len(self.pl_list)
        p_list = []
        l_list = []
        for _ in self.pl_list:
            if _ > 0:
                p_list.append(_)
            elif _ < 0:
                l_list.append(_)
        self.win_ratio = len(p_list) / trades_time if trades_time != 0 else 0
        average_l = -sum(l_list) / len(l_list) if len(l_list) != 0 else 0
        self.pl_ratio = (
            ((sum(p_list) / len(p_list) if len(p_list) != 0 else 0) / average_l)
            if average_l != 0
            else 0
        )
        trade_frequency = trades_time / num_years  # 交易频率(Trade Frequency)
        score = self.score_strategy()
        diff_t = time.time() - self.init_time
        if not self.value_curve or not self.log_path:
            return
        print(f"\n{'='*20}回测结果及分析{'='*20}")
        print(
            f"策略名字: {self.strategy_params.get('maperiod', 'N/A'),self.diff2_std}日SMA均线"
        )
        print(
            f"回测周期: {value_df.index[0].strftime('%Y-%m-%d')} --- {value_df.index[-1].strftime('%Y-%m-%d')}"
        )
        print(f"初始总资金: {self.init_cash:.2f}\t\t最终总资金: {end_value:.2f}")
        print(f"净盈亏: {pnl_comm:.2f}\t\t回测用时: {diff_t:.2f}s")
        print(f"总收益率: {total_return:.2%}\t\t年化收益率(CAGR): {self.cagr:.2%}")
        print(
            f"基准总收益率: {bench_total_return:.2%}\t\t基准年化收益率: {bench_cagr:.2%}"
        )
        print(
            f"超额年化收益率: {excess_cagr:.2%}\t\t最大回撤(max_dd): {self.max_drawdown:.2%}"
        )
        print(
            f"夏普比率(sharpe): {self.sharpe_ratio:.2f}\t\t卡玛比率(calmar): {self.calmar_ratio:.2f}"
        )
        print(
            f"盈亏比(pl_ratio): {self.pl_ratio:.2f}\t\t胜率(win_ratio): {self.win_ratio:.2%}"
        )
        print(f"交易次数: {trades_time}\t\t\t交易频率: {trade_frequency:.2f}次")
        print(f"策略得分: {score}分")
        with open(self.log_path, "w", encoding="utf-8") as f:
            f.write("\n".join(self.history))
        # print(f"交易历史已保存至 {self.log_path}")

    def plot_results(self):
        """绘制净值曲线和回撤"""
        if not self.isdraw:
            return
        if not self.value_curve:
            return
        plt.style.use("seaborn-v0_8-whitegrid")
        try:
            plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
        except:
            plt.rcParams["font.sans-serif"] = ["SimHei"]
        plt.rcParams["axes.unicode_minus"] = False
        value_df = pd.DataFrame(
            self.value_curve, columns=["date", "value", "bench_value"]
        )
        value_df["date"] = pd.to_datetime(value_df["date"])
        value_df.set_index("date", inplace=True)
        rolling_max = value_df["value"].cummax()
        drawdown = (value_df["value"] - rolling_max) / rolling_max
        fig, (ax1, ax2) = plt.subplots(
            2, 1, sharex=True, figsize=(10, 6), gridspec_kw={"height_ratios": [5, 1]}
        )
        ax1.plot(value_df.index, value_df["value"], label="策略净值", color="red")
        ax1.plot(value_df.index, value_df["bench_value"], label="基准净值", color="b")
        ax1.set_title(
            f"策略资产净值曲线 (MA={self.strategy_params.get('maperiod', 'N/A')})",
            fontsize=16,
        )
        ax1.set_ylabel("资产净值")
        ax1.legend()
        ax2.fill_between(drawdown.index, drawdown, 0, color="indianred", alpha=0.5)
        ax2.set_title("回撤曲线", fontsize=16)
        ax2.set_ylabel("回撤比例")
        ax2.set_xlabel("日期")
        ax2.yaxis.set_major_formatter(plt.FuncFormatter("{:.0%}".format))
        plt.tight_layout()
        plt.show()

    def generate_html_report(self):
        if not self.html_path:
            return
        logs = self.history
        html_content = f"""
        <html>
        <head>
            <meta charset="UTF-8">
            <title>回测报告</title>
            <style>
                body {{ font-family: Arial, sans-serif; padding: 20px; }}
                h1 {{ color: #2c3e50; }}
                table {{ border-collapse: collapse; width: 60%; margin-bottom: 30px; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: center; }}
                th {{ background-color: #3498db; color: white; }}
                .log {{ white-space: pre-wrap; background: #f5f5f5; padding: 10px; border: 1px solid #ddd; max-height: 300px; overflow-y: scroll; }}
            </style>
        </head>
        <body>
            <h1>策略回测报告</h1>
            <table>
                <tr><th>指标</th><th>数值</th></tr>
                <tr><td>年化收益率(CAGR)</td><td>{self.cagr:.2%}</td></tr>
                <tr><td>最大回撤(Max Drawdown)</td><td>{self.max_drawdown:.2%}</td></tr>    
                <tr><td>夏普比率(Sharpe)</td><td>{self.sharpe_ratio:.2f}</td></tr>
                <tr><td>卡玛比率(Calmar)</td><td>{self.calmar_ratio:.2f}</td></tr>
                <tr><td>盈亏比</td><td>{self.pl_ratio:.2f}</td></tr>  
                <tr><td>胜率</td><td>{self.win_ratio:.2%}</td></tr>
            </table>
            <h2>交易日志</h2>
            <div class="log">{'<br>'.join(logs)}</div>
        </body>
        </html>
        """
        with open(self.html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        # print(f"回测报告已保存到: {self.html_path}")

    def score_strategy(self):
        cagr = self.cagr
        sharpe = self.sharpe_ratio
        calmar = self.calmar_ratio
        max_dd = abs(self.max_drawdown)
        # 各项分数计算（大于满分线时设为满分）
        cagr_score = round(min(cagr / 0.2, 1.0) * 100, 2)
        sharpe_score = round(min(sharpe / 2, 1.0) * 100, 2)
        calmar_score = round(min(calmar / 3, 1.0) * 100, 2)
        maxdd_score = round(max(0, 1 - abs(max_dd)) * 100, 2)
        total_score = round(cagr_score + sharpe_score + calmar_score + maxdd_score, 2)
        return [total_score, cagr_score, sharpe_score + calmar_score, maxdd_score]


# --- 主程序入口 ---
if __name__ == "__main__":
    csv_path = "./股指/上证指数-19901219-20250609.csv"
    csv_path = "./股指/纳斯达克-19910812-20250606.csv"
    csv_path = "./stock/601898.csv"
    df = pd.read_csv(csv_path, parse_dates=["date"], index_col="date")
    DATA_ROOT = "<data_root>/stock_data_parquet/"
    df = pd.read_parquet(
        DATA_ROOT,
        engine="pyarrow",
        filters=[("code", "==", "601898")],
    )
    df.set_index("date", inplace=True)
    df.sort_index(inplace=True)
    start_date = "2015-01-01"
    end_date = "2027-01-01"
    file_path = __file__
    import os

    file_dir = os.path.dirname(file_path)
    log_path = file_dir + "/2.1SMAlog2.txt"
    html_path = file_dir + "/2.1SMAlog2.html"
    # log_path=''
    # html_path=''
    initial_cash = 1000000
    commission_rate = 0.0003
    isdraw = True
    # *定义策略参数字典
    # 向 Cerebro 传递策略类和参数字典
    strategy_params = {"maperiod": 5, "diff2_std": 0.05}
    time_init = time.time()
    cerebro = Cerebro(
        df,
        start_date,
        end_date,
        log_path,
        html_path,
        time_init,
        strategy_params=strategy_params,
        isdraw=isdraw,
        cash=initial_cash,
        commission=commission_rate,
    )
    cerebro.run()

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

    from joblib import Parallel, delayed

    time_init2 = time.time()

    def run_period(period, param2):
        strategy_params = {"maperiod": period, "param2": param2}
        cerebro = Cerebro(
            df,
            start_date,
            end_date,
            "",
            "",
            time.time(),
            strategy_params=strategy_params,
            isdraw=False,
            cash=initial_cash,
            commission=commission_rate,
        )
        cerebro.run()
        return {
            "period": period,
            "param2": cerebro.diff2_std,
            "score": cerebro.score_strategy()[0],
            "CAGR": f"{cerebro.cagr*100:.2f}%",
            "sharp": cerebro.sharpe_ratio,
        }

    periods = [5, 10, 15, 20, 25, 30, 40, 50, 60, 100]
    params2 = [0.2, 0.1, 0.05, 0.03]
    results = Parallel(n_jobs=-1)(
        delayed(run_period)(p1, p2) for p1 in periods for p2 in params2
    )
    result_df = pd.DataFrame(results)
    print(result_df, "\n", f"用时:{time.time()-time_init2:.2f}s")
