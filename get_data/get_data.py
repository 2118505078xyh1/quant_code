from pathlib import Path
from typing import Union, Tuple, Dict
import duckdb
import pandas as pd
import numpy as np
import sys

project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path


def _get_recent_financial_dates(dates_daily: pd.Series, dates_report: pd.Series) -> pd.Series:
    idx = np.searchsorted(dates_report.to_numpy(), dates_daily.to_numpy(), side="right") - 1
    recent = np.full(len(idx), np.datetime64("NaT"), dtype="datetime64[ns]")
    valid = idx >= 0
    recent[valid] = dates_report.to_numpy()[idx[valid]]
    return pd.Series(recent, index=dates_daily.index)


# def _calc_ttm(df: pd.DataFrame) -> pd.DataFrame:
#     df = df.sort_values("report_date").copy()
#     df["month"] = df["report_date"].dt.month
#     df["pre_NI"] = df["NI"].shift(4)
#     df["pre_EPS"] = df["EPS"].shift(4)

#     year_end = df["month"] == 12
#     df["last_year_NI"] = df["NI"].where(year_end).shift(1).ffill()
#     df["last_year_EPS"] = df["EPS"].where(year_end).shift(1).ffill()


#     df["NI_TTM"] = df["NI"] + df["last_year_NI"] - df["pre_NI"]
#     df["EPS_TTM"] = df["EPS"] + df["last_year_EPS"] - df["pre_EPS"]
#     return df
def _calc_ttm(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values("report_date").copy()
    df["month"] = df["report_date"].dt.month
    df["pre_NI"] = df["NI"].shift(4)
    df["pre_EPS"] = df["EPS"].shift(4)
    df["last_year_NI"] = df.loc[df["month"] == 12, "NI"].shift(1)
    df["last_year_NI"] = df["last_year_NI"].ffill()
    df["last_year_EPS"] = df.loc[df["month"] == 12, "EPS"].shift(1)
    df["last_year_EPS"] = df["last_year_EPS"].ffill()
    df["NI_TTM"] = df["NI"] + df["last_year_NI"] - df["pre_NI"]
    df["EPS_TTM"] = df["EPS"] + df["last_year_EPS"] - df["pre_EPS"]
    return df


def get_data_from_db(codes: Union[str, list[str]]) -> Dict[str, pd.DataFrame]:
    # 预处理 codes
    if isinstance(codes, str):
        codes = [codes]
    # 构建 SQL 查询
    query_codes = "', '".join(codes)
    query_base = "SELECT * FROM {} WHERE code IN ('{}') ORDER BY code ASC, date ASC"
    # 连接数据库
    with duckdb.connect(stocks_database_path, read_only=True) as conn:
        df_all1 = conn.execute(query_base.format("stocks_data", query_codes)).fetchdf()
        df_all2 = conn.execute(query_base.format("stocks_data_finance", query_codes)).fetchdf()
    df_all2 = df_all2.rename(
        columns={
            "date": "report_date",
            "code": "report_code",
            "营业总收入": "Rev",
            "营业总收入增长率": "Rev.YoY",
            "净利润": "Core_NP",
            "归母净利润": "NI",
            "归属母公司净利润增长率": "NI.YoY",
            "股东权益合计(净资产)": "NA",
            "摊薄每股净资产_期末股数": "BVPS(Diluted)",
            "基本每股收益": "EPS",
            "每股净资产": "BVPS",
            "每股资本公积金": "CRPS",
            "每股未分配利润": "REPS",
            "每股经营现金流": "OCFPS",
            "毛利率": "GPM",
            "销售净利率": "NPM",
            "净资产收益率(ROE)": "ROE",
            "总资产报酬率(ROA)": "ROA",
            "资产负债率": "DAR",
        }
    )
    # df_all2 = df_all2[["report_date", "report_code", "Rev", "Rev.YoY", "Core_NP", "NI", "NI.YoY", "NA", "EPS", "BVPS", "CRPS", "REPS", "OCFPS", "GPM", "NPM", "ROE", "ROA", "DAR"]]
    # df_all2 = df_all2[["report_date", "report_code", "NI", "ROE", "GPM", "NI.YoY", "Rev.YoY", "EPS", "BVPS", "DAR", "CRPS", "REPS", "OCFPS", "ROA"]]
    # 计算 TTM 财务指标
    df_all2 = df_all2.groupby("report_code").apply(_calc_ttm, include_groups=False).reset_index()  # lambda df: calc_ttm(df)
    # 匹配最近财报日期
    df_all1["financial_date"] = _get_recent_financial_dates(df_all1["date"], df_all2["report_date"])
    # 只获取需要的列
    df_all2 = df_all2[["report_date", "report_code", "NI", "NI_TTM", "ROE", "GPM", "NI.YoY", "Rev.YoY", "EPS", "EPS_TTM", "BVPS", "DAR", "CRPS", "REPS", "OCFPS", "ROA"]]
    # 合并数据
    result1 = {}
    for code, df_daily in df_all1.groupby("code"):
        df_financial = df_all2[df_all2["report_code"] == code]
        report_dates = df_daily["financial_date"].to_numpy()
        df_filtered = df_financial[df_financial["report_date"].isin(report_dates)]
        df = df_daily.merge(df_filtered, left_on="financial_date", right_on="report_date")
        # 计算 PE 和 PB
        df["PE"] = df["close"] / df["EPS_TTM"]
        df["PB"] = df["close"] / df["BVPS"]
        df = df[
            [
                "date",
                "code",
                "open",
                "close",
                "high",
                "low",
                "hfq_open",
                "hfq_close",
                "hfq_high",
                "hfq_low",
                "volume",
                "value",
                "turnover",
                "outstanding_shares",
                "outstanding_market",
                "PE",
                "PB",
                "report_date",
                "NI",
                "NI_TTM",
                "ROE",
                "GPM",
                "NI.YoY",
                "Rev.YoY",
                "EPS",
                "EPS_TTM",
                "BVPS",
                "DAR",
                "CRPS",
                "REPS",
                "OCFPS",
                "ROA",
            ]
        ]
        result1[code] = df.reset_index(drop=True)
    return result1


if __name__ == "__main__":
    code = "601898"
    dic_data = get_data_from_db(code)
    df = dic_data[code]
    date_list = ["2025-07-23", "2025-07-24", "2025-07-25"]  # 多个日期
    date_list = pd.to_datetime(date_list)
    df_parts = df[df["date"].isin(date_list)]
    report_dates = df_parts["report_date"].to_numpy()
    print(df_parts, report_dates)
    print(df[["date", "code", "PE", "PB"]])
    # codes = ["600332", "001391"]
    # dic_data1, dic_data2 = get_data_from_db(codes)
    # print(dic_data1, dic_data2)
