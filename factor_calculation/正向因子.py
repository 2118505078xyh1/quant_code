import numpy as np
import pandas as pd
from scipy.stats import zscore


def calculate_boll_down(df, window=20):
    """
    计算布林带下轨指标 boll_down
    df: 包含 ['date', 'close'] 的 DataFrame
    返回包含 [ 'date', 'boll_down_zscore'] 的 DataFrame
    """
    df = df.copy().reset_index(drop=True)
    # 计算滚动均值和标准差
    df["ma"] = df["close"].rolling(window).mean()
    df["std"] = df["close"].rolling(window).std()
    print(df.iloc[-20:]["close"].describe())

    # 计算布林线下轨指标：boll_down = (ma - 2*std) / close
    df["boll_down"] = (df["ma"] - 2 * df["std"]) / df["close"]
    s = df.iloc[-1]["boll_down"]
    print(f"{s:.6f}")
    print(
        f"{df.iloc[-1]['close']}\n{df.iloc[-1]['ma'],df.iloc[-1]['std']}\n{df.iloc[-1]['ma'] - 2 *df.iloc[-1]['std']}\n{df.iloc[-1]['ma']- 2 * round(df.iloc[-1]['std'],6)}\n{s:.6f}"
    )

    # 去极值：中位数 ± 3×std 范围外的替换为中位数
    median = df["boll_down"].median()
    std_val = df["boll_down"].std()
    df["boll_down"] = df["boll_down"].apply(
        lambda x: median if abs(x - median) > 2 * std_val else x
    )

    s = df.iloc[-1]["boll_down"]
    print(f"{s:.6f}")

    return f"{s:.6f}"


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
t0 = calculate_boll_down(df0)
t1 = calculate_boll_down(df1)
t2 = calculate_boll_down(df2)
t3 = calculate_boll_down(df3)
t4 = calculate_boll_down(df4)
print(t0, t1, t2, t3, t4)
path_stockpool2 = f"<data_root>/stock_chose/stockpool2.csv"
data_root = "<data_root>/stock_data_parquet/"
df_stockpool2 = pd.read_csv(path_stockpool2, dtype=str)["code"].to_list()
df_stockpool2 = ["002017", "601991"]
t_list = []
for x in df_stockpool2:
    load_columns = ["code", "date", "close"]
    stock_df = pd.read_parquet(
        data_root, engine="pyarrow", filters=[("code", "=", x)], columns=load_columns
    )
    stock_df = stock_df.sort_values(by="date")[-30:].reset_index(drop=True)
    print(stock_df)
    t_stock = calculate_boll_down(stock_df)
    t_list.append([x, str(t_stock)])
t_df = pd.DataFrame(t_list, columns=["code", "计算布林带下轨指标"]).sort_values(
    by="计算布林带下轨指标"
)
print(t_df)
