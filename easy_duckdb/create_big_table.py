from pathlib import Path
import time
from typing import Union, Dict
import duckdb
import pandas as pd
import numpy as np
import sys

project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path
from stock_chose.get_code import get_code_csv


def _get_recent_financial_dates(dates_daily: pd.Series, dates_report: pd.Series) -> pd.Series:
    """时点数据对齐"""
    idx = np.searchsorted(dates_report.to_numpy(), dates_daily.to_numpy(), side="right") - 1
    recent = np.full(len(idx), np.datetime64("NaT"), dtype="datetime64[ns]")
    valid = idx >= 0
    recent[valid] = dates_report.to_numpy()[idx[valid]]
    return pd.Series(recent, index=dates_daily.index)



def _calc_ttm_per(col_name: str, df: pd.DataFrame) -> pd.Series:
    df = df.copy()
    df[f"pre_{col_name}"] = df[col_name].shift(4)
    df[f"last_year_{col_name}"] = df.loc[df["month"] == 12, col_name]
    df[f"last_year_{col_name}"] = df[f"last_year_{col_name}"].ffill().shift(1)
    return df[col_name] + df[f"last_year_{col_name}"] - df[f"pre_{col_name}"]


def _calc_ttm(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values("report_date").copy()
    df["month"] = df["report_date"].dt.month
    for col_name in ["NP", "REV", "EPS", "OCFPS", "ROE"]:
        df[f"{col_name}_TTM"] = _calc_ttm_per(col_name, df)
    return df


def _calc_PE_PB(df_daily, df_financial):
    """计算PE,PG,PEG"""
    # 计算 PE 和 PB
    df["PE"] = df["close"] / df["EPS_TTM"]
    df["PB"] = df["close"] / df["BVPS"]
    df["PEG"] = df["PE"] / df["NP_YoY"]
    return df


def merge_data_from_db(codes: Union[str, list[str]]) -> Dict[str, pd.DataFrame]:
    # 预处理 codes
    if isinstance(codes, str):
        codes = [codes]
    # 构建 SQL 查询
    query_codes = "', '".join(codes)
    query1 = "SELECT * FROM stocks_data WHERE code IN ('{}') ORDER BY code ASC, date ASC"
    query2 = "SELECT * FROM stocks_data_finance WHERE report_code IN ('{}') ORDER BY report_code ASC, report_date ASC"
    # 连接数据库
    with duckdb.connect(stocks_database_path) as conn:
        df_all1 = conn.execute(query1.format(query_codes)).fetchdf()
        df_all2 = conn.execute(query2.format(query_codes)).fetchdf()
        conn.close()
    df_all2 = df_all2.rename(
        columns={
            "营业总收入": "REV",
            "营业总收入增长率": "REV_YoY",
            "扣非净利润": "Core_NP",
            "归母净利润": "NP",
            "归属母公司净利润增长率": "NP_YoY",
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
    # df_all2 = df_all2[["report_date", "report_code", "REV", "REV_YoY", "Core_NP", "NP", "NP_YoY", "NA", "EPS", "BVPS", "CRPS", "REPS", "OCFPS", "GPM", "NPM", "ROE", "ROA", "DAR"]]
    # df_all2 = df_all2[["report_date", "report_code", "NI", "ROE", "GPM", "NP_YoY", "Rev_YoY", "EPS", "BVPS", "DAR", "CRPS", "REPS", "OCFPS", "ROA"]]
    # 计算 TTM 财务指标
    df_all2 = df_all2.groupby("report_code").apply(_calc_ttm, include_groups=False).reset_index()  # lambda df: calc_ttm(df)
    df_all2["CFP"] = df_all2["OCFPS"] / df_all2["EPS_TTM"]
    # 只获取需要的列
    df_all2 = df_all2[
        [
            "report_date",
            "publish_date" ,
            "report_code",
            "NP",
            "NP_TTM",
            "Core_NP",
            "REV",
            "REV_TTM",
            "ROE",
            "ROE_TTM",
            "GPM",
            "NPM",
            "NP_YoY",
            "REV_YoY",
            "EPS",
            "EPS_TTM",
            "BVPS",
            "DAR",
            "CRPS",
            "REPS",
            "OCFPS",
            "OCFPS_TTM",
            "CFP",
            "ROA",
        ]
    ]
    # 合并数据
    df_all1["publish_date_aligned"] = _get_recent_financial_dates(df_all1["date"], df_all2["publish_date"])# 匹配最近财报发布日期
    df_filtered = df_all2.drop_duplicates(subset=['report_code', 'publish_date'],  keep='last')
    final_df = df_all1.merge(df_filtered,  how='left',left_on=['code', 'publish_date_aligned'],  right_on=['report_code', 'publish_date'])
    final_df["PE"] = final_df["close"] / final_df["EPS_TTM"].replace(0, np.nan)
    final_df["PB"] = final_df["close"] / final_df["BVPS"].replace(0, np.nan)
    final_df["PEG"] = final_df["PE"] / final_df["NP_YoY"].replace(0, np.nan)  # NP_YoY 可能为0或负，也需处理
    columns_to_keep = [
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
            "publish_date" ,
            "NP",
            "NP_TTM",
            "Core_NP",
            "REV",
            "REV_TTM",
            "ROE",
            "ROE_TTM",
            "GPM",
            "NPM",
            "NP_YoY",
            "REV_YoY",
            "EPS",
            "EPS_TTM",
            "BVPS",
            "DAR",
            "CRPS",
            "REPS",
            "OCFPS",
            "OCFPS_TTM",
            "CFP",
            "ROA",
            "PEG",
        ]
    final_df = final_df[columns_to_keep]
    # print( final_df[['date','publish_date','report_date']].to_numpy()[-200:] )
    result1 = { code : group   for code, group in final_df.groupby("code")}
    return result1


def create_big_table(codes: Union[str, list[str]]):
    # 预处理 codes
    if isinstance(codes, str):
        codes = [codes]
    with duckdb.connect(stocks_database_path) as con:
        table_name = "stocks_data_all"
        # con.execute(f"DROP TABLE IF EXISTS {table_name};")  # 删除表（如果存在）
        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {table_name} (
            date DATE,code VARCHAR,open FLOAT,close FLOAT,high FLOAT,
            low FLOAT,hfq_open FLOAT,hfq_close FLOAT,hfq_high FLOAT,hfq_low FLOAT,
            volume FLOAT,value FLOAT,turnover FLOAT,outstanding_shares FLOAT,outstanding_market FLOAT,
            PE FLOAT, PB FLOAT,report_date DATE,publish_date DATE,NP FLOAT,
            NP_TTM FLOAT,Core_NP FLOAT,REV FLOAT, REV_TTM FLOAT, ROE FLOAT,
            ROE_TTM FLOAT,GPM FLOAT, NPM FLOAT,NP_YoY FLOAT,REV_YoY FLOAT,
            EPS FLOAT,EPS_TTM FLOAT, BVPS FLOAT,DAR FLOAT,CRPS FLOAT,
            REPS FLOAT,OCFPS FLOAT,OCFPS_TTM FLOAT, CFP FLOAT,ROA FLOAT,
            PEG FLOAT
            );"""
        )
        dic_data = merge_data_from_db(codes)
        df = pd.DataFrame()
        for code in codes:
            df_one = dic_data[code]
            df = pd.concat(objs=[df, df_one], axis=0).reset_index(drop=True)
        print("读取完成，下面开始写入")
        con.register("tmp_df", df)
        con.execute(f"INSERT INTO {table_name} SELECT * FROM tmp_df;")
        con.unregister("tmp_df")
        con.execute(
            f"""
        DELETE FROM {table_name}
        WHERE rowid NOT IN (
            SELECT MAX(rowid)
            FROM {table_name}
            GROUP BY code, date
           ); """
        )  # 去重
        con.close()


if __name__ == "__main__":
    codes = ["600004"]
    # codes = ["600332", "001391"]
    dic_data = merge_data_from_db(codes)
    print(dic_data[codes[0]][["date", "EPS", "EPS_TTM", "ROE", "ROE_TTM", "OCFPS", "NP", "Core_NP", "REV", "GPM", "NPM", "CFP",'PE','PB']])
    df = dic_data[codes[0]]
    date_list = ["2025-07-23", "2025-07-24", "2025-07-25"]  # 多个日期
    date_list = pd.to_datetime(date_list)
    df_parts = df[df["date"].isin(date_list)]
    report_dates = df_parts["report_date"].to_numpy()
    print(df_parts.columns, report_dates)
    print(df[["date", "code", "PE", "PB"]])

    # code_list = get_code_csv("hs300.csv") + get_code_csv("hs500.csv")  # + get_code_csv("hs1000.csv")
    # t1 = time.time()
    # print("开始创建新表")
    # create_big_table(code_list)
    # t2 = time.time()
    # print(f"用时：{(t2-t1):.5f}s")
