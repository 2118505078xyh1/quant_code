# IC（Information Coefficient，信息系数）
# 0.05：有效因子
# 0.1：非常强的因子
# ICIR（Information Coefficient Information Ratio，信息比率）
# 0.5：合格
# 1.0：优秀
# 2.0：非常稳定
import time
import duckdb
import pandas as pd
import numpy as np
from pathlib import Path
import sys
from typing import Optional

# ========= 路径设置 =========
project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path as path


# ========= 数据读取 =========
def get_data(db_path: str, start_date: str, end_date: str) -> pd.DataFrame:
    with duckdb.connect(db_path, read_only=True) as conn:
        query = f"""
            SELECT * FROM stocks_data_all
            WHERE date BETWEEN DATE '{start_date}' AND DATE '{end_date}'
        """
        return conn.execute(query).fetchdf()


# ========= 计算n日动量 =========
def get_movement(df: pd.DataFrame, period: int, past: bool = True) -> pd.DataFrame:
    """计算n日动量"""
    df = df.sort_values(["code", "date"])
    shift_val = period if past else -period
    df[f"MV{period}"] = df.groupby("code")["hfq_close"].pct_change(shift_val)
    return df[["date", "code", f"MV{period}"]]


# ========= 因子IC计算 =========
def _ic_series(df: pd.DataFrame, factor_col: str, freq: int = 20) -> pd.Series:
    """计算因子IC时间序列"""

    def _score_func(df: pd.DataFrame, factor_col: str) -> pd.DataFrame:
        """对某一天因子打分"""
        conds = {
            "PE": (df["PE"].between(0, 50)),
            "PB": (df["PB"].between(0.5, 5)),
            "ROE_TTM": df["ROE_TTM"] >= 0.1,
            "GPM": df["GPM"] >= 0.2,
            "NPM": df["NPM"] >= 0.05,
            "DAR": df["DAR"] <= 0.7,
            "CFP": df["CFP"] >= 0.3,
        }

        if factor_col in df.columns:
            df_score = df[["code", factor_col]].copy()
            if factor_col in conds:  # 如果 factor 在 conds 里，就过滤
                df_score = df_score.loc[conds[factor_col]]
        elif col == "multi":
            for c in conds.keys():  # 如果 factor 在 conds 里，就过滤
                df = df.loc[conds[c]]
            df["multi"] = df
            df_score = df[["code", "multi"]]
        else:
            raise ValueError(f"{col}不存在")

        df_score = df_score.dropna(subset=[factor_col])
        df_score.rename(columns={factor_col: "score"}, inplace=True)
        return df_score[["code", "score"]]

    dates = sorted(df["date"].unique())
    ic_list, date_list = [], []
    for i in range(0, len(dates) - freq, freq):
        d0, d1 = dates[i], dates[i + freq]
        df0 = df[df["date"] == d0]
        df1 = df[df["date"] == d1][["code", "hfq_close"]].rename(columns={"hfq_close": "hfq_next"})
        scored = _score_func(df0, factor_col)
        merged = df0.merge(scored, on="code").merge(df1, on="code")
        merged["ret_next"] = merged["hfq_next"] / merged["hfq_close"] - 1
        if merged["score"].nunique() > 1:
            rho = merged["score"].corr(merged["ret_next"], method="spearman")
            # 相关性矩阵 (Correlation Matrix)
            # 协方差矩阵 (Covariance Matrix)
            ic_list.append(rho)
            date_list.append(d1)
    return pd.Series(ic_list, index=date_list)


# ========= 因子打分 =========
def _ic_score(ic_mean: float, ic_ir: float) -> dict:
    """根据ic,对因子有效性,稳定性和方向打分"""
    eff = "无效"
    if abs(ic_mean) >= 0.1:
        eff = "强"
    elif abs(ic_mean) >= 0.05:
        eff = "有效"
    elif abs(ic_mean) >= 0.02:
        eff = "弱"
    stab = "不稳定"
    if abs(ic_ir) >= 1.0:
        stab = "优秀"
    elif abs(ic_ir) >= 0.5:
        stab = "稳定"
    elif abs(ic_ir) >= 0.3:
        stab = "较不稳定"
    pos = "没有方向"
    if ic_mean >= 0.02:
        pos = "正向"
    elif ic_mean <= -0.02:
        pos = "反向"
    return {"有效性": eff, "稳定性": stab, "方向": pos}


# ========= 主入口函数 =========
def calc_factor_ic(data: pd.DataFrame, factor_col: str, freq: int = 20, periods: Optional[list[tuple[str, str]]] = None, year_len: int = 0):
    """
    主入口函数
    计算因子整体/子区间 IC 及稳定性
    :param periods: 手动传入 [(start,end),...]，优先级高
    :param period_len: 自动切分（单位：年），如 1 = 每年切，2 = 每两年切
    """
    if periods is None:
        periods = []
    # 自动切分区间
    if not periods and year_len:
        years = sorted(pd.to_datetime(data["date"]).dt.year.unique())
        periods = [(f"{y}-01-01", f"{y+year_len-1}-12-31") for y in years[::year_len]]
    # 整体
    if not periods:
        ics = _ic_series(data, factor_col, freq)
        ic_mean, ic_std = ics.mean(), ics.std(ddof=1)
        ic_ir = ic_mean / ic_std if ic_std > 1e-12 else np.nan
        return {"factor": factor_col, "IC": ic_mean, "IC_std": ic_std, "IC_IR": ic_ir, **_ic_score(ic_mean, ic_ir)}
    # 子区间
    results = []
    for s, e in periods:
        sub = data[(data["date"] >= s) & (data["date"] <= e)]
        if sub.empty:
            continue
        ics = _ic_series(sub, factor_col, freq)
        ic_mean, ic_std = ics.mean(), ics.std(ddof=1)
        ic_ir = ic_mean / ic_std if ic_std > 1e-12 else np.nan
        results.append({"factor": factor_col, "start": s, "end": e, "IC": ic_mean, "IC_IR": ic_ir, **_ic_score(ic_mean, ic_ir)})
    return pd.DataFrame(results)


# ========= 主程序 =========
if __name__ == "__main__":
    s_date, e_date = "2015-01-01", "2025-07-25"
    data_all = get_data(str(path), s_date, e_date)
    # 计算32日动量（过去的）
    periods = [25, 30, 35, 40, 45, 50, 55, 60]
    # 5,10,15,20反向弱因子
    # 25,30,35,40,45,50,55,60,54,70反向有效因子较不稳定  大于0.06  28,30-35,37-45,54,55, 大于0.065 32,31,33,30,34,39
    # 75,80,90反向有效因子不稳定
    # 100,110-190反向弱因子
    # t1 = time.time()
    # for period in range(1, 10):
    #     data_all = data_all.merge(get_movement(data_all, period), on=["date", "code"], how="left")
    #     # ========= 计算一个因子IC =========
    #     col = f"MV{period}"
    #     print(col)
    #     # 整体 IC
    #     ic_series, stats = calc_factor_ic(data_all, factor_col=col, freq=20)
    #     print("整体因子IC：", stats)
    #     # # 子区间（每year_len年）IC
    #     # year_len = 1
    #     # df = calc_factor_ic(data_all, factor_col=col, freq=20, year_len=year_len)
    #     # print(f"子区间IC(每{year_len}年)：\n {df}")
    # t2 = time.time()
    # print("用时", t2 - t1)
    # ========= 计算多个因子IC =========
    # 反向弱因子PE,PB,outstangding_market
    # 反向有效因子较不稳定
    # 正向弱因子较不稳定 NP_YoY
    # 无效因子 "ROE_TTM", "GPM", "NPM", "DAR", "CFP"
    data_all = data_all.merge(get_movement(data_all, 32), on=["date", "code"], how="left")
    cols = ["PE", "PB", "NP_YoY", "Rev_YoY", "outstanding_market", "MV32"]  #
    for col in cols:
        print(col)
        # 整体 IC
        stats = calc_factor_ic(data_all, factor_col=col, freq=20)
        print("整体因子IC：", stats)
        # 自动生成：每n年一个区间
        year_len = 1
        df = calc_factor_ic(data_all, factor_col=col, freq=20, year_len=year_len)
        print(f"子区间IC(每{year_len}年)：\n {df}")

    # t3 = time.time()
    # print("用时", t3 - t2)
