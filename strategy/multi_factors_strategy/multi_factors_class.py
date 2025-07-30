import pandas as pd
import duckdb
import time
import sys
from pathlib import Path
import matplotlib.pyplot as plt


# ========== 打分函数 (rank百分比法)==========
def score_stock_rank(df: pd.DataFrame) -> pd.DataFrame:
    """
    使用分位数归一化(rank百分比)对因子打分
    """
    df_score = pd.DataFrame({"code": df["code"]})
    # 基础过滤条件
    df_score["PE"] = df["PE"].where((df["PE"] >= 0) & (df["PE"] <= 70))
    df_score["PB"] = df["PB"]  # .where((df["PB"] <= 60))
    df_score["ROE_TTM"] = df["ROE_TTM"].where(df["ROE_TTM"] >= 0.05)
    df_score["GPM"] = df["GPM"].where(df["GPM"] >= 0.15)  # 毛利率
    df_score["DAR"] = df["DAR"].where(df["DAR"] <= 0.6)  # 资产负债率
    df_score["NI_YoY"] = df["NI_YoY"].where(df["NI_YoY"] >= -0.1)
    df_score["OCFPS"] = df["OCFPS"].where(df["OCFPS"] >= 0)  # 每股经营现金流
    df_score["EPS"] = df["EPS"].where(df["EPS"] >= 0)  # 每股收益
    # 现金含量 = 每股经营现金流 / 每股收益
    df_score["OCF/NI"] = (df_score["OCFPS"] / df_score["EPS"]).where(lambda x: x >= 0.5)
    # series_mid = df_score["OCFPS"] / df_score["EPS"]
    # df_score["OCF/NI"] = series_mid.where(series_mid >= 0.5)  # 现金含量,一份利润多少转化为现金
    # 删除缺失值行（确保核心指标都有值）
    df_score = df_score.dropna(subset=["PE", "PB", "ROE_TTM", "GPM", "DAR", "OCF/NI"])
    #  因子归一化打分（rank 分数 → 归一化到 0~1）
    # 打分：正向因子（越大越好）
    for col in ["ROE_TTM", "GPM", "NI_YoY", "OCF/NI", "PB", "DAR"]:
        df_score[f"{col}_s"] = df_score[col].rank(pct=True, ascending=True)
    # 打分：负向因子（越小越好）
    for col in ["PE"]:
        df_score[f"{col}_s"] = df_score[col].rank(pct=True, ascending=False)
    # 综合得分（权重可调整）
    # df_score["score"] = (
    #     df_score["ROE_TTM_s"] * 0.2 + df_score["NI_YoY_s"] * 0.15 + df_score["OCF/NI_s"] * 0.1 + df_score["GPM_s"] * 0.1 + df_score["PE_s"] * 0.15 + df_score["PB_s"] * 0.1 + df_score["DAR_s"] * 0.1
    # )
    df_score["score"] = df_score["DAR_s"]

    return df_score.sort_values(by=["score"]).reset_index(drop=True)


# ========== 打分函数（均值-标准差法） ==========
def score_stock_mean_std(df: pd.DataFrame) -> pd.DataFrame:
    """因子打分（标准化 Z-score），并加权计算总分"""
    df_score = pd.DataFrame({"code": df["code"]})
    # 基础过滤
    df_score["PE"] = df["PE"].where((df["PE"] >= 0) & (df["PE"] <= 70))
    df_score["PB"] = df["PB"]  # .where((df["PB"] <= 60))
    df_score["ROE_TTM"] = df["ROE_TTM"].where(df["ROE_TTM"] >= 0.05)
    df_score["GPM"] = df["GPM"].where(df["GPM"] >= 0.15)  # 毛利率
    df_score["DAR"] = df["DAR"].where(df["DAR"] <= 0.6)  # 资产负债率
    df_score["NI_YoY"] = df["NI_YoY"].where(df["NI_YoY"] >= -0.1)
    df_score["OCFPS"] = df["OCFPS"].where(df["OCFPS"] >= 0)  # 每股经营现金流
    df_score["EPS"] = df["EPS"].where(df["EPS"] >= 0)  # 每股收益
    series_mid = df_score["OCFPS"] / df_score["EPS"]
    df_score["OCF/NI"] = series_mid.where(series_mid >= 0.5)  # 现金含量,一份利润多少转化为现金
    # 删除缺失值行（确保核心指标都有值）
    df_score = df_score.dropna(subset=["PE", "PB", "ROE_TTM", "GPM", "NI_YoY", "DAR", "OCF/NI"])

    def _zscore(series, positive=True):
        """标准化 Z-score"""
        std = series.std() if series.std() != 0 else 1
        z = (series - series.mean()) / std
        return z if positive else -z

    # 正向因子
    df_score["ROE_TTM_s"] = _zscore(df_score["ROE_TTM"], True)  # 正向
    df_score["GPM_s"] = _zscore(df_score["GPM"], True)
    df_score["NI_YoY_s"] = _zscore(df_score["NI_YoY"], True)
    df_score["OCF/NI_s"] = _zscore(df_score["OCF/NI"], True)
    # 负向因子
    df_score["PE_s"] = _zscore(df_score["PE"], False)
    df_score["PB_s"] = _zscore(df_score["PB"], False)
    df_score["DAR_s"] = _zscore(df_score["DAR"], False)
    # 综合打分
    df_score["score"] = (
        df_score["ROE_TTM_s"] * 0.2 + df_score["NI_YoY_s"] * 0.15 + df_score["OCF/NI_s"] * 0.1 + df_score["GPM_s"] * 0.1 + df_score["PE_s"] * 0.15 + df_score["PB_s"] * 0.1 + df_score["DAR_s"] * 0.1
    )
    df_score = df_score.sort_values(by=["score"]).reset_index(drop=True)
    return df_score


# ========== 回测引擎 ==========
class Engine:
    def __init__(self):
        self.cash = 0
        self.init_cash = 0
        self.buy_comm_rate = 0
        self.sell_comm_rate = 0

        self.hold_list = []  # 当前持仓股票列表
        self.trades_history = []  # 交易历史
        self.results_history = []  # 每期持仓快照

        self.data_all = None  # 全量数据（内存）
        self.dates = None  # 交易日期序列

    def add_cash_comm(self, cash: int, buy_comm: float, sell_comm: float, freq: int):
        # period & cash & commission
        """初始化资金和手续费,调仓频率"""
        self.init_cash = cash
        self.cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm
        self.frequency = freq

    def add_dbpath_period(self, db_path: str, start_date: str, end_date: str):
        # db_path & period
        """读取交易日期序列"""
        self.dbpath = db_path
        self.start_date = start_date
        self.end_date = end_date
        with duckdb.connect(self.dbpath, read_only=True) as conn:
            query = f"""
                SELECT * FROM stocks_data_all
                WHERE date BETWEEN DATE '{self.start_date}' AND DATE '{self.end_date}'
            """
            self.data_all = conn.execute(query).fetchdf()
        # 转换日期
        self.data_all["date"] = pd.to_datetime(self.data_all["date"])
        self.dates = sorted(self.data_all["date"].unique())
        self.codes = sorted(self.data_all["code"].unique())
        # 对每只股票做前向填充,解决停牌无数据
        # 创建完整的索引网格
        multi_index = pd.MultiIndex.from_product([self.dates, self.codes], names=["date", "code"])
        # 将原始数据设置为多重索引并扩展到完整网格
        data_aligned = self.data_all.set_index(["date", "code"])
        data_full_grid = data_aligned.reindex(multi_index)
        #  按实体代码分组，进行前向填充
        self.data_all_fill = data_full_grid.groupby(level="code").ffill().reset_index()
        #  对每只股票做前向填充,解决停牌无价
        # self.data_all = self.data_all.sort_values(["code", "date"]).groupby("code").apply(lambda g: g.ffill()).reset_index(drop=True)

    def _rebalance(self, date, data_today):
        """调仓逻辑：卖出不在池里的，买入新股票"""
        # print(i,p)
        print(date)
        scored = score_stock_rank(data_today)
        target_codes = scored["code"].to_numpy()[-15:]  # 选10只
        keep_set = set(self.hold_list) & set(target_codes)
        sell_set = set(self.hold_list) - set(target_codes)
        hold_record = {}
        # 记录保留股票
        for code in keep_set:
            hold_record[code] = self.results_history[-1][2][code][0:2]
        # 卖出
        sell_record = {}
        for code in sell_set:
            last = self.results_history[-1][2][code]
            df_code = data_today[data_today["code"] == code]
            if df_code.empty:
                hold_record[code] = self.results_history[-1][2][code][0:2]
                self.p += 1
                continue
            sell_price = float(df_code["open"].iloc[0])
            sell_value = sell_price * (1 - self.sell_comm_rate) * last[1]
            pnl = sell_value - last[0] * (1 + self.buy_comm_rate) * last[1]
            sell_record[code] = [sell_price, 0, pnl]
            self.cash += sell_value
            self.hold_list.remove(code)
        if sell_record:
            self.trades_history.append([date, "sell", sell_record, self.cash])
        # 买入
        buy_set = set(target_codes) - set(self.hold_list)
        N = len(target_codes) - len(self.hold_list)
        buy_record = {}
        part_cash = self.cash / N if N != 0 else self.cash
        for code in sorted(buy_set):
            if N == 0:
                break
            # print("买入", code)
            df_code = data_today[data_today["code"] == code]
            buy_price = float(df_code["open"].values[0])
            buy_size = int((part_cash * 0.98) / (buy_price * 100)) * 100
            buy_cost = buy_price * buy_size * (1 + self.buy_comm_rate)
            self.cash -= buy_cost
            buy_record[code] = [buy_price, buy_size, 0]
            hold_record[code] = [buy_price, buy_size]
            N -= 1
            part_cash = self.cash / N if N != 0 else self.cash
            self.hold_list.append(code)
        if buy_record:
            self.trades_history.append([date, "buy", buy_record, self.cash])
        # print(self.trades_history)
        # 更新持仓快照
        self.results_history.append([date, "hold", hold_record, self.cash])
        # print(hold_record)
        # print(self.results_history)

    def _calc_daily_value(self, date: str, data_today_fill: pd.DataFrame) -> float:
        """计算每日净值"""
        value = self.cash
        dic = self.results_history[-1][2]
        for code in self.hold_list:
            df_code = data_today_fill[data_today_fill["code"] == code]
            close_price = float(df_code["close"].iloc[0])  # 获取该股票的收盘价
            hold_size = dic[code][1]
            value += close_price * hold_size
        return value

    # date ,code, hold_position ,buy_price /sell_price,  cash pnl}
    def run(self) -> pd.DataFrame:
        """运行回测"""
        value_list = []
        self.p = 0  # 卖出时遇到停牌股票，第二天卖出
        if not self.dates:
            raise ValueError("日期列表为None")
        if self.data_all is None:
            raise ValueError("全部数据为None")
        for i, date in enumerate(self.dates):
            # 每隔20天调仓
            if (i - self.p) % self.frequency == 0:
                data_today = self.data_all[self.data_all["date"] == date]
                self._rebalance(date, data_today)
            data_today_fill = self.data_all_fill[self.data_all_fill["date"] == date]
            value = self._calc_daily_value(date, data_today_fill)
            # print(value)
            value_list.append(value)
        # 生成净值序列
        value_df = pd.DataFrame({"value": value_list}, index=self.dates)
        value_df["value"] /= self.init_cash
        # print(value_df, self.results_history)
        return value_df


# ========== 主程序 ==========
if __name__ == "__main__":

    project_code = Path(__file__).parent.parent.parent
    sys.path.append(str(project_code))
    from path_all import stocks_database_path
    from strategy_evaluation import format_metrics_as_string
    from strategy_report import plot_performance, generate_html_report, get_his_list
    from performance_metrics import calculate_performance_metrics, calculate_performance_metrics_pyc, calculate_performance_metrics_cupy

    start_date = "2015-01-01"
    end_date = "2025-07-25"
    initial_cash = 1000000
    commission_rate = 0.0003

    path = str(stocks_database_path)
    cerebro = Engine()
    cerebro.add_cash_comm(cash=initial_cash, buy_comm=commission_rate, sell_comm=commission_rate, freq=20)
    cerebro.add_dbpath_period(db_path=path, start_date=start_date, end_date=end_date)
    t1 = time.time()
    value_df = cerebro.run()
    t2 = time.time()
    print(f"回测用时: {(t2-t1):.5f}s")

    bench_df = pd.read_csv(project_code / "bench/hs300.csv", usecols=["日期", "开盘", "收盘"])
    bench_df["date"] = pd.to_datetime(bench_df["日期"])
    bench_df = bench_df.set_index("date").sort_index()
    # 截取回测区间
    bench_df = bench_df.loc[start_date:end_date]
    # 基准净值 = 收盘 / 首日开盘
    bench_df["bench_value"] = bench_df["收盘"] / bench_df["开盘"].iloc[0]
    # 对齐回测结果
    value_df["bench_value"] = bench_df["bench_value"].reindex(value_df.index, method="ffill")

    r = value_df["bench_value"].corr(value_df["value"], method="pearson")
    print(value_df, r)

    plt.figure(figsize=(12, 8))
    value_df.plot(y=["value", "bench_value"], title=f"DAR,pearson:{r}", ax=plt.gca())
    plt.tight_layout()
    plt.show()

    # 拓展功能
    # strategy_name = f"SMA({strategy_params.get('period', 'NAN')})"
    # results_dict = calculate_performance_metrics(code, big_df, initial_cash, strategy_name, strategy_params)
    # results_str = format_metrics_as_string(results_dict)
    # t3 = time.time()
    # print(f"计算性能指标,性能字典转字符串用时: {(t3-t2):.5f}s")
    # print(f"回测总用时: {(t3-t0):.5f}s")
    # print(results_dict, results_str)
    # is_csv = False
    # is_html = False
    # is_draw = False
    # path_list = []
    # if is_csv:
    #     csv_path = Path(__file__).parent / f"{strategy_name}.csv"
    #     big_df.to_csv(csv_path)
    #     print(f"回测结果已保存至csv文件,位置 {csv_path}")
    #     path_list.append(csv_path)
    # if is_html:
    #     his_series = get_his_list(big_df)
    #     # for x in his_series:
    #     #     print(x)
    #     html_path = Path(__file__).parent / f"{strategy_name}.html"
    #     generate_html_report(big_df, his_series, html_path, strategy_name, results_dict)
    #     path_list.append(html_path)
    # if is_draw:
    #     plot_path = Path(__file__).parent / f"{strategy_name}.png"  # png/jpg
    #     plot_performance(big_df, plot_path, strategy_name)
    #     path_list.append(plot_path)
    # t4 = time.time()
    # print(f"生成html,csv用时: {(t4-t3):.5f}s")
    # print(f"回测总用时: {(t4-t0):.5f}s")
    # time.sleep(5)
    # for _ in path_list:
    #     if _.exists() and _.is_file():
    #         _.unlink()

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

    # from joblib import Parallel, delayed

    # def run_period(period):
    #     strategy_params = {'maperiod': period}
    #     cerebro = Cerebro(df, start_date, end_date, '', '', time.time(),
    #                     strategy_class=SimpleMAStrategy,
    #                     strategy_params=strategy_params,
    #                     isdraw=False,
    #                     cash=initial_cash,
    #                     commission=commission_rate)
    #     cerebro.run()
    #     return {'period': period, 'score': cerebro.score_strategy()[0], 'CAGR': cerebro.cagr}

    # periods = [5, 10, 20, 30, 60, 100]
    # results = Parallel(n_jobs=-1)(delayed(run_period)(p) for p in periods)
    # result_df = pd.DataFrame(results)
    # print(result_df)
