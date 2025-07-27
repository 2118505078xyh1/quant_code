import pandas as pd


def get_his_list(big_df: pd.DataFrame) -> pd.Series:
    need_df = big_df[(big_df["state"] != "")].copy().reset_index()
    need_df["his"] = ""
    need_df.loc[need_df["state"] == "Buy", "his"] = (
        need_df["date"].astype(str)
        + ":"
        + "Buy "
        + need_df["hold_position"].astype(str)
        + "股@ "
        + need_df["hfq_open"].astype(str)
        + ",手续费 "
        + need_df["comm"].round(2).astype(str)
        + ",收盘后净值 "
        + need_df["total_value"].round(2).astype(str)
    )
    need_df.loc[need_df["state"] == "Sell", "his"] = (
        need_df["date"].astype(str)
        + ":"
        + need_df["state"]
        + " "
        + need_df["hold_position"].shift(1).round(0).astype(str)
        + " 股@ "
        + need_df["hfq_open"].astype(str)
        + ",手续费 "
        + need_df["comm"].round(2).astype(str)
        + ",清仓后净值 "
        + need_df["total_value"].round(2).astype(str)
        + ",净盈亏 "
        + need_df["net_pnl"].round(2).astype(str)
    )
    # need_df.loc[need_df["state"] == "", "his"] = (
    #     need_df["date"].astype(str)
    #     + ":Hold"
    #     + " "
    #     + need_df["hold_position"].astype(str)
    #     + " 股@ "
    #     + need_df["hfq_close"].astype(str)
    #     + ",期末总资金 "
    #     + need_df["total_value"].round(2).astype(str)
    #     + ",净盈亏 "
    #     + need_df["net_pnl"].round(2).astype(str)
    # )
    need_df.loc[need_df["state"] == "Hold_last", "his"] = (
        need_df["date"].astype(str)
        + ":Hold at lat"
        + " "
        + need_df["hold_position"].astype(str)
        + " 股@ "
        + need_df["hfq_close"].astype(str)
        + ",期末总资金 "
        + need_df["total_value"].round(2).astype(str)
        + ",净盈亏 "
        + need_df["net_pnl"].round(2).astype(str)
    )
    return need_df["his"]
