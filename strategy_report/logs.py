import pandas as pd
import numpy as np


def get_his_list(trade_df: pd.DataFrame) -> pd.Series:
    """根据交易pd.DataFrame生成交易pd.Series"""
    con1 = trade_df["action"] == "buy"
    con2 = trade_df["action"] == "sell"

    str1 = (
        trade_df["date"].astype(str)
        + ":"
        + trade_df["action"]
        + trade_df["code"]
        + ","
        + trade_df["size"].astype(str)
        + "股@"
        + trade_df["price"].astype(str)
        + ",手续费 "
        + trade_df["commission"].round(2).astype(str)
    )
    str2 = (
        trade_df["date"].astype(str)
        + ":"
        + trade_df["action"]
        + trade_df["code"]
        + ","
        + trade_df["size"].astype(str)
        + "股@"
        + trade_df["price"].astype(str)
        + ",手续费 "
        + trade_df["commission"].round(2).astype(str)
        + ",盈亏"
        + trade_df["pnl"].round(2).astype(str)
    )
    str3 = (
        trade_df["date"].astype(str)
        + ":"
        + trade_df["action"]
        + trade_df["code"]
        + ","
        + trade_df["size"].astype(str)
        + "股@"
        + trade_df["price"].astype(str)
        + ",盈亏"
        + trade_df["pnl"].round(2).astype(str)
    )
    trade_df["his"] = np.where(con1, str1, np.where(con2, str2, str3))

    return trade_df["his"]
