import numpy as np
import pandas as pd
from scipy.stats import zscore


def calculate_vol5(df, window=5):  # 5/10
    """
    计算 5 日平均换手率因子
    df: DataFrame，包含 'Volume'（成交量）和 'Circulation'（流通股本）
    """
    # 计算每日换手率: 换手率 = 成交量 / 流通股本
    df["换手率"] = df["Volume"] / df["Circulation"]

    # 计算过去5日的平均换手率
    df["VOL5"] = df["换手率"].rolling(window=window).mean()

    # 进行中位数去极值处理
    median = df["VOL5"].median()
    df["VOL5"] = df["VOL5"].apply(
        lambda x: median if abs(x - median) > 2 * df["VOL5"].std() else x
    )

    # 行业市值对数中性化
    # 假设有一个 'industry_market_cap' 列，表示所属行业的市值
    df["industry_market_cap_log"] = np.log(df["industry_market_cap"] + 1)
    df["VOL5"] = df.groupby("industry_market_cap_log")["VOL5"].apply(
        lambda x: x - np.mean(x)
    )

    # z-score 标准化
    df["VOL5_zscore"] = zscore(df["VOL5"].dropna())

    return df


def calculate_turnover_volatility(df, window=20):
    """
    计算换手率相对波动率因子
    df: DataFrame，包含 'Volume'（成交量）和 'Circulation'（流通股本）
    """
    # 计算每日换手率: 换手率 = 成交量 / 流通股本
    df["换手率"] = df["Volume"] / df["Circulation"]

    # 计算过去20日的换手率标准差
    df["turnover_volatility"] = df["换手率"].rolling(window=window).std()

    # 进行中位数去极值处理
    median = df["turnover_volatility"].median()
    df["turnover_volatility"] = df["turnover_volatility"].apply(
        lambda x: median if abs(x - median) > 2 * df["turnover_volatility"].std() else x
    )

    # 行业市值对数中性化
    # 假设有一个 'industry_market_cap' 列，表示所属行业的市值
    df["industry_market_cap_log"] = np.log(df["industry_market_cap"] + 1)
    df["turnover_volatility"] = df.groupby("industry_market_cap_log")[
        "turnover_volatility"
    ].apply(lambda x: x - np.mean(x))

    # z-score 标准化
    df["turnover_volatility_zscore"] = zscore(df["turnover_volatility"].dropna())

    return df


def calculate_daily_std(df):
    """
    计算日收益率标准差 daily_standard_deviation
    输入：close_prices 为 Series，长度为252，最新在最后一个
    输出：daily_standard_deviation 值
    """
    close_prices = df["close"]

    # 计算对数收益率
    returns = np.log(close_prices / close_prices.shift(1)).dropna()
    if len(returns) < 242:
        returns = returns
    else:
        returns = returns[-242:]

    # 权重计算：半衰期为 42，对应 λ
    halflife = 42
    lambda_ = 0.5 ** (1 / halflife)
    weights = np.array([lambda_ ** (len(returns) - 1 - i) for i in range(len(returns))])
    weights /= weights.sum()  # 归一化

    # 加权平均收益率
    weighted_mean = np.sum(weights * returns)

    # 加权标准差
    weighted_var = np.sum(weights * (returns - weighted_mean) ** 2)
    weighted_std = np.sqrt(weighted_var)
    return weighted_std


import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
import statsmodels.api as sm


def compute_res_vol_single(df: pd.DataFrame, market_ret: pd.Series) -> float:
    df = df.sort_values("date").copy()
    df.set_index("date", inplace=True)

    # 自动补 return 列
    if "return" not in df.columns:
        df["return"] = df["close"].pct_change()

    # 对齐市场收益率
    df["mkt_ret"] = market_ret.reindex(df.index)

    # === 1. 计算 DASTD ===
    df["DASTD"] = df["return"].rolling(60).std()

    # === 2. 计算 CMRA ===
    monthly_price = df["close"].resample("M").last()
    monthly_returns = monthly_price.pct_change().dropna()
    if len(monthly_returns) < 12:
        cmra = np.nan
    else:
        cumulative = (1 + monthly_returns[-12:]).cumprod()
        cmra = np.log(cumulative.max()) - np.log(cumulative.min())
    df["CMRA"] = cmra

    # === 3. 计算 HSIGMA ===
    ret = df["return"].dropna()
    mkt = df["mkt_ret"].dropna()
    aligned = ret.index.intersection(mkt.index)
    if len(aligned) < 20:
        hsigma = np.nan
    else:
        X = mkt.loc[aligned].values.reshape(-1, 1)
        y = ret.loc[aligned].values
        model = LinearRegression().fit(X, y)
        residual = y - model.predict(X)
        hsigma = np.std(residual)
    df["HSIGMA"] = hsigma

    # === 4. 线性组合 ===
    df["res_vol_raw"] = 0.74 * df["DASTD"] + 0.16 * df["CMRA"] + 0.10 * df["HSIGMA"]

    # === 5. 回归剔除 beta、log 市值影响（只用最后一行数据） ===
    latest = df.dropna(subset=["res_vol_raw", "beta", "market_cap"]).iloc[-1]
    X = pd.DataFrame(
        {"beta": [latest["beta"]], "log_mkt_cap": [np.log(latest["market_cap"])]}
    )
    X = sm.add_constant(X)
    y = [latest["res_vol_raw"]]
    model = sm.OLS(y, X).fit()
    res_vol = model.resid[0]

    return res_vol


path0 = f"<data_root>/etf/510050上证50.csv"
path1 = f"<data_root>/etf/510300沪深300.csv"
path2 = f"<data_root>/etf/510500中证500.csv"
path3 = f"<data_root>/etf/512100中证1000.csv"
path4 = f"<data_root>/etf/563300中证2000.csv"
df0 = (
    pd.read_csv(path0)
    .iloc[-420:]
    .rename(
        columns={
            "开盘": "open",
            "收盘": "close",
        },
    )
)
df1 = (
    pd.read_csv(path1)
    .iloc[-420:]
    .rename(
        columns={
            "开盘": "open",
            "收盘": "close",
        },
    )
)
df2 = (
    pd.read_csv(path2)
    .iloc[-420:]
    .rename(
        columns={
            "开盘": "open",
            "收盘": "close",
        },
    )
)
df3 = (
    pd.read_csv(path3)
    .iloc[-420:]
    .rename(
        columns={
            "开盘": "open",
            "收盘": "close",
        },
    )
)
df4 = (
    pd.read_csv(path4)
    .iloc[-420:]
    .rename(
        columns={
            "开盘": "open",
            "收盘": "close",
        },
    )
)
t0 = calculate_daily_std(df0)
t1 = calculate_daily_std(df1)
t2 = calculate_daily_std(df2)
t3 = calculate_daily_std(df3)
t4 = calculate_daily_std(df4)
print(t0, t1, t2, t3, t4)
path_stockpool2 = f"<data_root>/stock_chose/stockpool2.csv"
data_root = "<data_root>/stock_data_parquet/"
df_stockpool2 = pd.read_csv(path_stockpool2, dtype=str)["code"].to_list()
t_list = []
for x in df_stockpool2:
    load_columns = ["code", "date", "close"]
    stock_df = pd.read_parquet(
        data_root, engine="pyarrow", filters=[("code", "=", x)], columns=load_columns
    )
    stock_df = stock_df.sort_values(by="date")[-420:].reset_index(drop=True)
    daily_std = calculate_daily_std(stock_df)
    t_list.append([x, str(round(daily_std * 100, 6))])
t_df = pd.DataFrame(t_list, columns=["code", "日收益率标准差"]).sort_values(
    by="日收益率标准差"
)
print(df_stockpool2, "\n", t_df)
