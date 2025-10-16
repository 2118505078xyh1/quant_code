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
            ORDER BY code, date
        """
        return conn.execute(query).fetchdf()


# ========= 计算n日动量 =========
def calculate_movement(df: pd.DataFrame, period: int, past: bool = True) -> pd.DataFrame:
    """计算n日动量"""
    shift_val = period if past else -period
    df[f"MV{period}"] = df.groupby("code")["close"].pct_change(shift_val, fill_method=None)
    return df
def calculate_bbic_factor(df: pd.DataFrame, periods: tuple = (3, 6, 12, 24)) -> pd.DataFrame:
    """
    为整个包含多只股票的DataFrame计算“BBI多空均线偏离度”因子。

    Args:
        df (pd.DataFrame): 必须包含 'code' 和 'close' 列，且已按 code, date 排序。
        periods (tuple, optional): 用于计算BBI的移动平均线周期元组。默认为 (3, 6, 12, 24).

    Returns:
        pd.DataFrame: 带有新因子列 'bbic' 的原始DataFrame。
    """

    def _calc_bbi_for_group(group: pd.DataFrame) -> pd.DataFrame:
        """为单只股票计算BBI相关指标"""
        # 1. 分别计算各个周期的移动平均线(MA)
        ma_list = []
        for p in periods:
            ma = group['close'].rolling(window=p, min_periods=p).mean()
            ma_list.append(ma)
        
        # 2. 计算 BBI 指标
        #    将所有MA Series放入一个DataFrame，然后按行求平均值
        #    .sum(axis=1) 会自动处理NaN，只有当一行所有MA都有值时，结果才有效
        bbi = pd.concat(ma_list, axis=1).sum(axis=1) / len(periods)

        # 3. 计算最终的因子值：BBI / 收盘价
        #    为了避免除以0，当收盘价为0时，结果设为NaN
        group['bbic'] = bbi / group['close'].replace(0, np.nan)
        
        return group
    # 使用 groupby().apply() 对每只股票独立进行计算
    # 加入 include_groups=False 来修复 DeprecationWarning
    df['bbic'] = df.groupby('code').apply(_calc_bbi_for_group,include_groups=False).reset_index(drop=True).set_index(df.index)['bbic']
    return df
def calculate_boll_down_factor(df: pd.DataFrame,M: int = 20 ) -> pd.DataFrame:
    """
    为整个包含多只股票的DataFrame计算“布林线下轨线偏离度”因子。

    Args:
        df (pd.DataFrame): 必须包含 'code' 和 'close' 列，且已按 code, date 排序。
        M (int, optional): 布林线的时间窗口，默认为 20.

    Returns:
        pd.DataFrame: 带有新因子列 'boll_down_ratio' 的原始DataFrame。
    """
    def _calc_boll_for_group(group: pd.DataFrame) -> pd.DataFrame:
        """为单只股票计算布林线相关指标"""
        # 1. 计算中轨线 (Moving Average)
        ma = group['close'].rolling(window=M, min_periods=M).mean()
        # 2. 计算标准差 (Standard Deviation)
        std = group['close'].rolling(window=M, min_periods=M).std()
        # 3. 计算下轨线
        boll_down = ma - 2 * std
        # 4. 计算最终的因子值：下轨 / 收盘价
        #    为了避免除以0，当收盘价为0时，结果设为NaN
        group[f'boll_down{M}'] = boll_down / group['close'].replace(0, np.nan)
        return group
    # 使用 groupby().apply() 对每只股票独立进行计算
    df[f'boll_down{M}']  = df.groupby('code').apply(_calc_boll_for_group, include_groups=False).reset_index(drop=True).set_index(df.index)[f'boll_down{M}']
    return df
def calculate_ma_factor(df: pd.DataFrame, M: int = 10) -> pd.DataFrame:
    """
    为整个包含多只股票的DataFrame计算“N日移动均线偏离度”因子。

    Args:
        df (pd.DataFrame): 必须包含 'code' 和 'close' 列，且已按 code, date 排序。
        M (int, optional): 移动均线的时间窗口，默认为 10.

    Returns:
        pd.DataFrame: 带有新因子列 'ma_ratio_M' 的原始DataFrame。
    """
    def _calc_ma_for_group(group: pd.DataFrame) -> pd.DataFrame:
        """为单只股票计算移动均线相关指标"""
        # 1. 计算M日移动均线 (Moving Average)
        ma = group['close'].rolling(window=M, min_periods=M).mean()
        # 2. 计算最终的因子值：M日均线 / 收盘价
        #    为了避免除以0，当收盘价为0时，结果设为NaN
        group[f'ma{M}'] = ma / group['close'].replace(0, np.nan)
        return group
    df[f'ma{M}'] = df.groupby('code').apply(_calc_ma_for_group,include_groups=False ).reset_index(drop=True).set_index(df.index)[f'ma{M}']
    return df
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
    return {"方向": pos, "有效性": eff, "稳定性": stab}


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
    s_date, e_date = "2010-01-01", "2025-08-25"
    data_all = get_data(str(path), s_date, e_date)
    # 计算32日动量（过去的）
    periods = [25, 30, 35, 40, 45, 50, 55, 60]
    ## freq=20'方向': '反向', '有效性': '弱', '稳定性': '不稳定' MV10-35,50-95'方向': '反向', '有效性': '有效', '稳定性': '较不稳定'MV40,45
    # freq=5  MV30表现最好 '方向': '反向', '有效性': '弱', '稳定性': '不稳定'MV5-MV95,
    ## freq=5 boll_down10表现最好 '方向': '正向', '有效性': '弱', '稳定性': '不稳定' boll_down15-boll_down95
    # '方向': '正向', '有效性': '弱', '稳定性': '较不稳定' boll_down5,boll_down10,
    ## freq=5 ma55 表现最好'方向': '正向', '有效性': '弱', '稳定性': '不稳定'ma5-
    t1 = time.time()
    # for period in range(0,100,5):
        # data_all = calculate_movement(data_all, period)
        # col = f"MV{period}"
        # data_all=calculate_boll_down_factor(data_all,period)
        # col = f"boll_down{period}"
        # data_all=calculate_ma_factor(data_all,period)
        # col = f"ma{period}"
        # # ========= 计算一个因子IC =========
        # print(col)
        # # 整体 IC
        # stats = calc_factor_ic(data_all, factor_col=col, freq=5)
        # print("整体因子IC：", stats)
        # # 子区间（每year_len年）IC
        # year_len = 1
        # df = calc_factor_ic(data_all, factor_col=col, freq=20, year_len=year_len)
        # print(f"子区间IC(每{year_len}年)：\n {df}")
    t2 = time.time()
    # print("用时", t2 - t1)
    # ========= 计算多个因子IC =========
    # 2010-2025/20天
    # 有效性': '弱', '稳定性': '不稳定', '方向': '正向'   1+0
    # '有效性': '弱', '稳定性': '较不稳定', '方向': ' 正向' 1+1
    # '方向': '反向', '有效性': '弱', '稳定性': '不稳定' 1+0 'outstanding_market','PB',
    # '方向': '反向', '有效性': '有效', '稳定性': '不稳定' 2+0 "MV32",
    # '方向': '反向', '有效性': '有效', '稳定性': '较不稳定'2+1 'volume',"turnover",
    # '方向': '反向', '有效性': '有效', '稳定性': '稳定'2+2 "value", 
    # 2010-2025/10
    # '方向': '反向', '有效性': '弱', '稳定性': '不稳定'1+0 "MV32",其他不变
    # 2010-2025/5 
    # '方向': '反向', '有效性': '弱', '稳定性': '不稳定' 1+0"MV32"
    # '方向': '反向', '有效性': '有效', '稳定性': '较不稳定'2+1value
    # PB 无效因子,其他不变
    # 2010-2025/30
    # '方向': '反向', '有效性': '强', '稳定性': '稳定'3+2'value',
    # '方向': '反向', '有效性': '弱', '稳定性': '不稳定' 1+0"MV32",
    # '方向': '正向', '有效性': '弱', '稳定性': '不稳定' 1+0 'NP_YoY',
    # 2010-2025/50
    # '方向': '反向', '有效性': '强', '稳定性': '稳定'3+2value
    # '方向': '反向', '有效性': '弱', '稳定性': '不稳定'1+0 outstanding_shares
    # '方向': '反向', '有效性': '有效', ' 稳定性': '较不稳定'2+1 outstanding_market
    # 方向': '反向', '有效性': '有效', '稳定性': '较不稳定'"MV32"

    data_all = calculate_movement(data_all,30)
    data_all=calculate_ma_factor(data_all,55)
    data_all=calculate_bbic_factor(data_all)
    data_all=calculate_boll_down_factor(data_all,10)
    print(data_all.columns)
    # cols = ['MV32','ma20', 'bbic','boll_down20',]  #
    cols = ['MV30','ma55', 'bbic','boll_down10','outstanding_market','PB','volume',"turnover","value", 'NP_YoY', ]  #
    for col in cols:
        print(col)
        # 整体 IC
        stats = calc_factor_ic(data_all, factor_col=col, freq=20)
        print("整体因子IC：", stats)
        # # 自动生成：每n年一个区间
        # year_len = 1
        # df = calc_factor_ic(data_all, factor_col=col, freq=20, year_len=year_len)
        # print(f"子区间IC(每{year_len}年)：\n {df}")

    t3 = time.time()
    print("用时", t3 - t1)
