import duckdb
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import sys, time

project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path as path


# ========== 打分函数 (rank百分比法)==========
def score_stock_rank(df: pd.DataFrame) -> pd.DataFrame:
    """使用分位数归一化(rank百分比)对因子打分"""
    
    #pe,pb过滤
    # quantile_pe75 = df.groupby('date')['PE'].transform(lambda x: x.quantile(0.75))
    # quantile_pb55=df.groupby('date')['PB'].transform(lambda x: x.quantile(0.55))
    # mask = (df['PE'].notna()) & (df['PE'] < quantile_pe75)&(df['PB'].notna()) & (df['PB'] < quantile_pb55)
    # df = df[mask]

    df_score = df[["code",'PE','PB',"ROE_TTM", "GPM", "DAR", "CFP","NP_YoY", ]].copy()
    # 基础过滤条件
    # filters = {
    #     "ROE_TTM": (df["ROE_TTM"].notna() ),
    #     "GPM": (df["GPM"] >= 0.2),
    #     "NPM": (df["NPM"] >= 0.08),
    #     "DAR": (df["DAR"] <= 0.8),
    #     "NP_YoY": (df["NP_YoY"] >= -0.1),
    #     "OCFPS": (df["OCFPS"] >= 0),
    #     "EPS": (df["EPS"] >= 0),
    #     "CFP": (df["CFP"] >= 0.5),
    # }
    

    # for col, cond in filters.items():
    #     df_score[col] = df[col].where(cond)
    # PE -0.85, PB -0.96
    # ROE_TTM -0.89
    # GPM毛利率 # -0.73
    # NPM     # -0.54
    # DAR   资产负债率 辅助筛选因子，不适合作为alpha
    # NP_YoY         #+0.56
    # OCFPS 每股经营现金流
    # EPS   每股收益
    # CFP   现金含量 = 每股经营现金流 / 每股收益 #+0.63
    # 删除缺失值行（确保核心指标都有值）
    df_score = df_score.dropna(subset=["PE", "PB", "ROE_TTM", "GPM", "DAR", "NP_YoY","CFP"])
    # 打分：正向因子（越大越好）
    for col in ["PE", "PB", "ROE_TTM", "GPM","NP_YoY", "CFP",]:
        df_score[f"{col}_s"] = df_score[col].rank(pct=True).to_numpy(dtype=np.float32)
    # 打分：负向因子（越小越好）
    # for col in ["PE", "PB"]:
    #     df_score[f"{col}_s"] = df_score[col].rank(pct=True, ascending=False).to_numpy(dtype=np.float32)
    # 综合得分（权重可调整）
    # df_score["score"] = (
    #     df_score["NP_YoY_s"] * 0.2
    #     + df_score["CFP_s"] * 0.2
    #     + df_score["ROE_TTM_s"] * 0.2
    #     + df_score["GPM_s"] * 0.2
    #     + df_score["PE_s"] * 0.1
    #     + df_score["PB_s"] * 0.1
    # )
    df_score["score"] = df_score["NP_YoY_s"] #PB <0.55 PE <0.75
    # df_score["score"] = df_score["CFP"].to_numpy(dtype=np.float32)
    df_score=df_score.sort_values(by=["score"]).reset_index(drop=True)
    print(df_score)
    return df_score

class EngineGroup:
    def __init__(self, n_groups: int = 3, freq: int = 20):
        """分组个数调仓频率"""
        self.n_groups = n_groups
        self.frequency = freq
        self.groups = {i: {"date": "", "cash": 0, "hold": {}} for i in range(n_groups)}

    def add_cash_comm(self, cash: int, buy_comm: float, sell_comm: float):
        """初始化资金和手续费"""
        self.init_cash = cash
        self.buy_comm_rate = buy_comm
        self.sell_comm_rate = sell_comm
        # 每组平均分现金
        init_per_cash = cash / self.n_groups
        for g in self.groups.values():
            g["cash"] = init_per_cash

    def add_dbpath_period(self, db_path: str, start_date: str, end_date: str):
        with duckdb.connect(db_path, read_only=True) as conn:
            query = f"""
                SELECT * FROM stocks_data_all
                WHERE date BETWEEN DATE '{start_date}' AND DATE '{end_date}'
            """
            df = conn.execute(query).fetchdf()
        df["date"] = pd.to_datetime(df["date"])
        self.dates = sorted(df["date"].unique())
        self.codes = sorted(df["code"].unique())
        # pivot → numpy 矩阵 (加速计算)
        self.open_pivot = df.pivot(index="date", columns="code", values="open").sort_index().to_numpy(dtype=np.float32)
        self.close_pivot_fill = df.pivot(index="date", columns="code", values="close").sort_index().ffill().to_numpy(dtype=np.float32)
        # 保存索引映射，方便快速定位
        self.date_index = {d: i for i, d in enumerate(self.dates)}
        self.code_index = {c: i for i, c in enumerate(self.codes)}
        self.date_groups = dict(tuple(df.groupby("date")))

    def _rebalance_groups(self, date, data_today):
        scored = score_stock_rank(data_today)
        group_indices = np.array_split(scored.index, self.n_groups)
        di = self.date_index[date]
        for gi, idx in enumerate(group_indices):
            g = self.groups[gi]
            # ---------- 卖出旧持仓 ----------
            remain_hold = {}
            if g["hold"]:
                codes = np.array(list(g["hold"].keys()))
                sizes = np.array(list(g["hold"].values()))
                ci = [self.code_index[c] for c in codes]
                sell_prices = self.open_pivot[di, ci]
                # mask 出可交易的股票（非 NaN）
                tradable_mask = ~np.isnan(sell_prices)
                # 卖出有价格的部分
                if tradable_mask.any():
                    g["cash"] += np.sum(sell_prices[tradable_mask] * sizes[tradable_mask]) * (1 - self.sell_comm_rate)
                # 保留停牌（NaN）的持仓
                for c, s, tradable in zip(codes, sizes, tradable_mask):
                    if not tradable:  # 停牌
                        remain_hold[c] = s
            # ---------- 买入新持仓 ----------
            codes = scored.loc[idx, "code"].to_numpy()
            if codes.size > 0:
                ci = [self.code_index[c] for c in codes]
                buy_prices = self.open_pivot[di, ci]
                # 只买能交易的股票
                tradable_mask = ~np.isnan(buy_prices)
                tradable_codes = codes[tradable_mask]
                tradable_prices = buy_prices[tradable_mask]
                if tradable_codes.size > 0:
                    part_cash = g["cash"] / tradable_codes.size
                    sizes = np.floor((part_cash * 0.98) / (tradable_prices * 100)) * 100
                    g["cash"] -= np.sum(tradable_prices * sizes) * (1 + self.buy_comm_rate)
                    # 更新持仓：保留停牌股 + 新买入股
                    for c, s in zip(tradable_codes, sizes):
                        if s > 0:
                            remain_hold[c] = s
            g["hold"] = remain_hold
            g["date"] = date

    def _calc_daily_value(self, value_arr: np.array, t: int):
        """计算每日净值"""
        for gi, g in self.groups.items():
            value = g["cash"]
            if g["hold"]:
                codes = np.array(list(g["hold"].keys()))
                sizes = np.array(list(g["hold"].values()))
                ci = [self.code_index[c] for c in codes]
                close_prices = self.close_pivot_fill[t, ci]
                value += np.sum(close_prices * sizes)
            value_arr[t, gi] = value / (self.init_cash / self.n_groups)

    def run(self):
        T = len(self.dates)
        value_arr = np.zeros((T, self.n_groups), dtype=np.float32)
        for i, date in enumerate(self.dates):
            if i % 50 == 0:
                print(f"progress: {i}/{len(self.dates)} {date}")
            if i % self.frequency == 0:
                data_today = self.date_groups[date]
                self._rebalance_groups(date, data_today)
            self._calc_daily_value(value_arr, i)
        # 返回 DataFrame，包含每组净值
        value_df = pd.DataFrame(value_arr, index=self.dates)
        value_df.columns = [f"group_{i+1}" for i in range(self.n_groups)]
        return value_df


def calc_information_ratio(value_df: pd.DataFrame, bench_df: pd.Series):
    # 每日收益
    returns = value_df.pct_change().to_numpy()[1:]
    bench_returns = bench_df.pct_change().to_numpy()[1:]
    # 超额收益
    excess = returns - bench_returns[:, None]
    # 年化
    ann_excess_ret = excess.mean(axis=0) * 252
    ann_excess_vol = excess.std(axis=0, ddof=1) * np.sqrt(252)
    return ann_excess_ret / ann_excess_vol, ann_excess_ret


# 公募基金经理的 IR 一般 0.2 ~ 0.5 就算不错。
# >'0.5' 在实盘很难做到，说明策略有较强的稳定性。
# >1 的策略几乎可以认为是非常优秀、极少见的。

# 5-10周频，20左右月频
if __name__ == "__main__":
    t1 = time.time()
    cerebro = EngineGroup(n_groups=20, freq=20)
    cerebro.add_cash_comm(cash=10000000, buy_comm=0.0003, sell_comm=0.0008)
    s_date = "2015-01-01"
    e_date = "2025-07-25"
    cerebro.add_dbpath_period(str(path), s_date, e_date)
    value_df = cerebro.run()
    t2 = time.time()
    print(f"运行耗时: {time.time()-t1:.2f}s")
    print(value_df.tail())

    # 基准
    bench_df = pd.read_csv(project_code / "bench/hs300.csv", usecols=["日期", "开盘", "收盘"])
    bench_df["date"] = pd.to_datetime(bench_df["日期"])
    bench_df = bench_df.set_index("date").loc[s_date:e_date]
    bench_df["bench_value"] = bench_df["收盘"] / bench_df["开盘"].iloc[0]
    bench_df = bench_df.reindex(value_df.index, method="ffill")

    info_ratios, ann_excess_ret = calc_information_ratio(value_df, bench_df["bench_value"])
    print("信息比率:\n", info_ratios)
    print("年化超额收益:\n", ann_excess_ret)

    # value_df["bench"] = bench_df["bench_value"]
    # value_df.plot(figsize=(10, 5), title="Group Net Values vs Bench")
    # plt.show()
