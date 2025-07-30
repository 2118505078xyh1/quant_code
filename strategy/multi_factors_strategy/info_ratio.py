import duckdb
from numpy import stack
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

project_code = Path(__file__).parent.parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path as path


# ========== 打分函数 (rank百分比法)==========
def score_stock_rank(df: pd.DataFrame) -> pd.DataFrame:
    """
    使用分位数归一化(rank百分比)对因子打分
    """
    df_score = pd.DataFrame({"code": df["code"]})
    # 基础过滤条件
    df_score["PE"] = df["PE"].where((df["PE"] >= 0) & (df["PE"] <= 70))  # -0.47
    df_score["PB"] = df["PB"]  # .where((df["PB"] <= 60)) #-0.60
    df_score["ROE_TTM"] = df["ROE_TTM"].where(df["ROE_TTM"] >= 0.05)
    df_score["GPM"] = df["GPM"].where(df["GPM"] >= 0.2)  # 毛利率
    df_score["NPM"] = df["NPM"].where(df["NPM"] >= 0.08)
    df_score["DAR"] = df["DAR"].where(df["DAR"] <= 0.8)  # 资产负债率 辅助筛选因子，不适合作为alpha
    df_score["NI_YoY"] = df["NI_YoY"].where(df["NI_YoY"] >= -0.1)
    df_score["OCFPS"] = df["OCFPS"].where(df["OCFPS"] >= 0)  # 每股经营现金流
    df_score["EPS"] = df["EPS"].where(df["EPS"] >= 0)  # 每股收益
    df_score["OCF/NI"] = (df_score["OCFPS"] / df_score["EPS"]).where(lambda x: x >= 0.5)  # +0.84 现金含量 = 每股经营现金流 / 每股收益
    # series_mid = df_score["OCFPS"] / df_score["EPS"]
    # df_score["OCF/NI"] = series_mid.where(series_mid >= 0.5)  # 现金含量,一份利润多少转化为现金
    # 删除缺失值行（确保核心指标都有值）
    df_score = df_score.dropna(subset=["PE", "PB", "ROE_TTM", "GPM", "DAR", "OCF/NI"])
    #  因子归一化打分（rank 分数 → 归一化到 0~1）
    # 打分：正向因子（越大越好）
    for col in ["ROE_TTM", "GPM", "NI_YoY", "OCF/NI"]:
        df_score[f"{col}_s"] = df_score[col].rank(pct=True, ascending=True)
    # 打分：负向因子（越小越好）
    for col in ["PE", "PB"]:
        df_score[f"{col}_s"] = df_score[col].rank(pct=True, ascending=False)
    # 综合得分（权重可调整）
    # df_score["score"] = (
    #     df_score["ROE_TTM_s"] * 0.2 + df_score["NI_YoY_s"] * 0.15 + df_score["OCF/NI_s"] * 0.1 + df_score["GPM_s"] * 0.1 + df_score["PE_s"] * 0.15 + df_score["PB_s"] * 0.1 + df_score["DAR_s"] * 0.1
    # )
    df_score["score"] = df_score["GPM_s"]

    return df_score.sort_values(by=["score"]).reset_index(drop=True)


class EngineGroup:
    def __init__(self, n_groups=3):
        self.n_groups = n_groups
        self.groups = {i: {"cash": 0, "hold_list": [], "results_history": []} for i in range(n_groups)}
        self.init_cash = 0
        self.buy_comm_rate = 0
        self.sell_comm_rate = 0

    def add_cash_comm(self, cash: int, buy_comm: float, sell_comm: float, freq: int):
        """初始化资金和手续费,调仓频率"""
        self.init_cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm
        self.frequency = freq
        # 每组平均分现金
        init_per_group = cash / self.n_groups
        for g in self.groups.values():
            g["cash"] = init_per_group

    def add_dbpath_period(self, db_path: str, start_date: str, end_date: str):
        with duckdb.connect(db_path, read_only=True) as conn:
            query = f"""
                SELECT * FROM stocks_data_all
                WHERE date BETWEEN DATE '{start_date}' AND DATE '{end_date}'
            """
            self.data_all = conn.execute(query).fetchdf()

        self.data_all["date"] = pd.to_datetime(self.data_all["date"])
        self.dates = sorted(self.data_all["date"].unique())
        self.codes = sorted(self.data_all["code"].unique())
        # 完整网格 + ffill
        multi_index = pd.MultiIndex.from_product([self.dates, self.codes], names=["date", "code"])
        data_aligned = self.data_all.drop_duplicates(subset=["date", "code"]).set_index(["date", "code"])
        data_full_grid = data_aligned.reindex(multi_index)
        self.data_all_fill = data_full_grid.groupby(level="code").ffill().reset_index()

    # def _rebalance_one_group(self, args):
    #     gi, codes, g, data_today, buy_comm_rate, sell_comm_rate = args
    #     hold_record = {}
    #     # 卖出
    #     if g["results_history"]:
    #         last_dic = g["results_history"][-1][2]
    #         for code, (buy_price, size) in last_dic.items():
    #             df_code = data_today[data_today["code"] == code]
    #             if df_code.empty:  # 停牌
    #                 continue
    #             sell_price = float(df_code["open"].iloc[0])
    #             sell_value = sell_price * (1 - sell_comm_rate) * size
    #             g["cash"] += sell_value
    #     # 买入
    #     N = len(codes)
    #     if N > 0:
    #         part_cash = g["cash"] / N
    #         for code in codes:
    #             df_code = data_today[data_today["code"] == code]
    #             if df_code.empty:
    #                 continue
    #             buy_price = float(df_code["open"].iloc[0])
    #             buy_size = int((part_cash * 0.98) / (buy_price * 100)) * 100
    #             buy_cost = buy_price * buy_size * (1 + buy_comm_rate)
    #             g["cash"] -= buy_cost
    #             hold_record[code] = [buy_price, buy_size]
    #     g["hold_list"] =list( hold_record.keys())
    #     g["results_history"].append([data_today["date"].iloc[0], "hold", hold_record, g["cash"]])
    #     return gi, g

    # def _rebalance_groups(self, date, data_today):
    #     scored = score_stock_rank(data_today).sort_values("score").reset_index(drop=True)
    #     indices = np.array_split(scored.index, self.n_groups)
    #     group_codes = [scored.loc[idx, "code"].tolist() for idx in indices]
    #     # 多进程并行
    #     tasks = [(gi, codes, self.groups[gi], data_today, self.buy_comm_rate, self.sell_comm_rate) for gi, codes in enumerate(group_codes)]
    #     new_groups = {}
    #     with ProcessPoolExecutor() as executor:
    #         futures = [executor.submit(self._rebalance_one_group, t) for t in tasks]
    #         for f in as_completed(futures):
    #             gi, g = f.result()
    #             new_groups[gi] = g
    #     # 更新 self.groups 所有结果拿到后统一更新
    #     for gi, g in new_groups.items():
    #         self.groups[gi] = g

    def _rebalance_groups(self, date, data_today):
        scored = score_stock_rank(data_today)
        scored = scored.sort_values("score").reset_index(drop=True)
        # 按照分组均分股票
        # group_size = len(scored) // self.n_groups
        # group_codes = [scored.iloc[i * group_size : (i + 1) * group_size]["code"].tolist() for i in range(self.n_groups)]
        indices = np.array_split(scored.index, self.n_groups)
        group_codes = [scored.loc[idx, "code"].tolist() for idx in indices]
        for gi, codes in enumerate(group_codes):
            g = self.groups[gi]
            # {"cash": 0, "hold_list": [], "results_history": []}
            hold_record = {}
            # 全部卖出
            if g["results_history"]:
                last_dic = g["results_history"][-1][2]
                for code, (buy_price, size) in last_dic.items():
                    df_code = data_today[data_today["code"] == code]
                    if df_code.empty:  # 停牌
                        continue
                    sell_price = float(df_code["open"].iloc[0])
                    sell_value = sell_price * (1 - self.sell_comm_rate) * size
                    g["cash"] += sell_value
            # 重新均分资金买入
            N = len(codes)
            if N > 0:
                part_cash = g["cash"] / N
                for code in codes:
                    df_code = data_today[data_today["code"] == code]
                    if df_code.empty:
                        continue
                    buy_price = float(df_code["open"].iloc[0])
                    buy_size = int((part_cash * 0.98) / (buy_price * 100)) * 100
                    buy_cost = buy_price * buy_size * (1 + self.buy_comm_rate)
                    g["cash"] -= buy_cost
                    hold_record[code] = [buy_price, buy_size]
            g["hold_list"] = list(hold_record.keys())
            g["results_history"].append([date, "hold", hold_record, g["cash"]])

    def _calc_daily_value(self, date: str, data_today_fill: pd.DataFrame, g):
        """计算某一组每日净值"""
        value = g["cash"]
        if not g["results_history"]:
            return value
        dic = g["results_history"][-1][2]
        for code, (buy_price, size) in dic.items():
            df_code = data_today_fill[data_today_fill["code"] == code]
            if not df_code.empty:
                close_price = float(df_code["close"].iloc[0])
                value += close_price * size
        return value

    def run(self):
        value_dict = {i: [] for i in range(self.n_groups)}
        for i, date in enumerate(self.dates):
            if i % self.frequency == 0:
                print(date)
                data_today = self.data_all[self.data_all["date"] == date]
                self._rebalance_groups(date, data_today)
            data_today_fill = self.data_all_fill[self.data_all_fill["date"] == date]
            for gi, g in self.groups.items():
                value = self._calc_daily_value(date, data_today_fill, g)
                value_dict[gi].append(value / (self.init_cash / self.n_groups))
        # 返回 DataFrame，包含每组净值
        value_df = pd.DataFrame(value_dict, index=self.dates)
        value_df.columns = [f"group_{i+1}" for i in range(self.n_groups)]
        return value_df


def calc_information_ratio(value_df: pd.DataFrame, bench_df: pd.Series):
    # 每日收益
    returns = value_df.pct_change().dropna()
    bench_returns = bench_df.pct_change().reindex(returns.index).dropna()
    # 对齐索引
    returns, bench_returns = returns.align(bench_returns, join="inner", axis=0)
    # 超额收益
    excess = returns.sub(bench_returns, axis=0)
    # 年化
    ann_excess_ret = excess.mean() * 252
    ann_excess_vol = excess.std() * (252**0.5)
    info_ratio = ann_excess_ret / ann_excess_vol
    return info_ratio, ann_excess_ret


# 公募基金经理的 IR 一般 0.2 ~ 0.5 就算不错。
# >'0.5' 在实盘很难做到，说明策略有较强的稳定性。
# >1 的策略几乎可以认为是非常优秀、极少见的。
# 5-10周频，20左右月频
if __name__ == "__main__":
    cerebro = EngineGroup(n_groups=5)
    cerebro.add_cash_comm(cash=10000000, buy_comm=0.0003, sell_comm=0.0003, freq=30)
    s_date = "2020-01-01"
    e_date = "2025-07-25"
    cerebro.add_dbpath_period(db_path=str(path), start_date=s_date, end_date=e_date)
    t1 = time.time()
    value_df = cerebro.run()
    t2 = time.time()
    print(f"用时{t2-t1}")

    # 假设 value_df 有 group_1 ~ group_5 净值
    # bench_df 是一个 DataFrame，包含基准净值列 "bench"
    bench_df = pd.read_csv(project_code / "bench/hs500.csv", usecols=["日期", "开盘", "收盘"])
    bench_df["date"] = pd.to_datetime(bench_df["日期"])
    bench_df = bench_df.set_index("date").sort_index()
    # 截取回测区间
    bench_df = bench_df.loc[s_date:e_date]
    # 基准净值 = 收盘 / 首日开盘
    bench_df["bench_value"] = bench_df["收盘"] / bench_df["开盘"].iloc[0]
    # 对齐回测结果
    bench_df = bench_df.reindex(value_df.index, method="ffill")
    print(value_df)
    print(bench_df["bench_value"])
    info_ratios, ann_excess_ret = calc_information_ratio(value_df, bench_df["bench_value"])
    print(info_ratios, ann_excess_ret)
    # 画出每组净值曲线
    value_df["bench"] = bench_df["bench_value"]
    value_df.plot(figsize=(10, 4), title="Group Net Values")
    plt.show()
