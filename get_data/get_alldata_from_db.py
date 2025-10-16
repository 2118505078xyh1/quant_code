from typing import Union, Dict
from pathlib import Path
import pandas as pd
import sys
import duckdb

project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path


def get_data_from_db(codes: Union[str, list[str]]) -> Dict[str, pd.DataFrame]:
    # 预处理 codes
    if isinstance(codes, str):
        codes = [codes]
    # 构建 SQL 查询
    query_codes = "', '".join(codes)
    query_base = "SELECT * FROM {} WHERE code IN ('{}') ORDER BY code ASC, date ASC"
    table_name = "stocks_data_all"
    # 连接数据库
    with duckdb.connect(stocks_database_path, read_only=True) as conn:
        df = conn.execute(query_base.format(table_name, query_codes)).fetchdf()
        conn.close()
    df_dict = {str(code): df.reset_index(drop=True) for code, df in df.groupby("code")}
    return df_dict


def score_stock_rank(df: pd.DataFrame) -> pd.DataFrame:
    df_score = pd.DataFrame()
    df_score["code"] = df["code"]

    df_score["PE"] = df["PE"].where((df["PE"] >= 0) & (df["PE"] <= 70))
    df_score["PB"] = df["PB"]  # .where((df["PB"] <= 60))
    df_score["ROE_TTM"] = df["ROE_TTM"].where(df["ROE_TTM"] >= 0.05)
    df_score["GPM"] = df["GPM"].where(df["GPM"] >= 0.15)  # 毛利率
    df_score["DAR"] = df["DAR"].where(df["DAR"] <= 0.6)  # 资产负债率
    df_score["NP_YoY"] = df["NP_YoY"].where(df["NP_YoY"] >= -0.1)
    df_score["OCFPS_TTM"] = df["OCFPS_TTM"].where(df["OCFPS_TTM"] >= 0)  # 每股经营现金流
    df_score["EPS_TTM"] = df["EPS_TTM"].where(df["EPS_TTM"] >= 0)  # 每股收益
    df_score["CFP"] = df["CFP"].where(df["CFP"] >= 0.5)  # 现金含量,一份利润多少转化为现金

    df_score = df_score.dropna()
    N = len(df_score)
    df_score["PE_s"] = 1 - df_score["PE"].rank(method="average") / N  # 负向
    df_score["PB_s"] = 1 - df_score["PB"].rank(method="average") / N  # 负向
    df_score["ROE_TTM_s"] = df_score["ROE_TTM"].rank(method="average") / N  # 正向
    df_score["GPM_s"] = df_score["GPM"].rank(method="average") / N  # 正向
    df_score["DAR_s"] = 1 - df_score["DAR"].rank(method="average") / N  # 负向
    df_score["NP_YoY_s"] = df_score["NP_YoY"].rank(method="average") / N  # 正向
    df_score["CFP_s"] = df_score["CFP"].rank(method="average") / N  # 正向

    df_score["score"] = (
        df_score["ROE_TTM_s"] * 0.2
        + df_score["NP_YoY_s"] * 0.15
        + df_score["CFP_s"] * 0.1
        + df_score["GPM_s"] * 0.1
        + df_score["PE_s"] * 0.15
        + df_score["PB_s"] * 0.1
        + df_score["DAR_s"] * 0.1
    )
    df_score = df_score.sort_values(by=["score"]).reset_index(drop=True)
    return df_score


def score_stock_mean_std(df: pd.DataFrame) -> pd.DataFrame:
    df_score = pd.DataFrame()
    df_score["code"] = df["code"]

    df_score["PE"] = df["PE"].where((df["PE"] >= 0) & (df["PE"] <= 70))
    df_score["PB"] = df["PB"]  # .where((df["PB"] <= 60))
    df_score["ROE_TTM"] = df["ROE_TTM"].where(df["ROE_TTM"] >= 0.05)
    df_score["GPM"] = df["GPM"].where(df["GPM"] >= 0.15)  # 毛利率
    df_score["DAR"] = df["DAR"].where(df["DAR"] <= 0.6)  # 资产负债率
    df_score["NP_YoY"] = df["NP_YoY"].where(df["NP_YoY"] >= -0.1)
    df_score["OCFPS_TTM"] = df["OCFPS_TTM"].where(df["OCFPS_TTM"] >= 0)  # 每股经营现金流
    df_score["EPS_TTM"] = df["EPS_TTM"].where(df["EPS_TTM"] >= 0)  # 每股收益
    df_score["CFP"] = df["CFP"].where(df["CFP"] >= 0.5)  # 现金含量,一份利润多少转化为现金

    df_score = df_score.dropna()

    def _zscore(series, positive=True):
        """标准化 Z-score"""
        std = series.std() if series.std() != 0 else 1
        z = (series - series.mean()) / std
        return z if positive else -z

    # 正向因子
    df_score["ROE_TTM_s"] = _zscore(df_score["ROE_TTM"], True)  # 正向
    df_score["GPM_s"] = _zscore(df_score["GPM"], True)
    df_score["NP_YoY_s"] = _zscore(df_score["NP_YoY"], True)
    df_score["CFP_s"] = _zscore(df_score["CFP"], True)
    # 负向因子
    df_score["PE_s"] = _zscore(df_score["PE"], False)
    df_score["PB_s"] = _zscore(df_score["PB"], False)
    df_score["DAR_s"] = _zscore(df_score["DAR"], False)

    df_score["score"] = (
        df_score["ROE_TTM_s"] * 0.2
        + df_score["NP_YoY_s"] * 0.15
        + df_score["CFP_s"] * 0.1
        + df_score["GPM_s"] * 0.1
        + df_score["PE_s"] * 0.15
        + df_score["PB_s"] * 0.1
        + df_score["DAR_s"] * 0.1
    )
    df_score = df_score.sort_values(by=["score"]).reset_index(drop=True)
    return df_score


if __name__ == "__main__":
    codes = ["601898", "000301"]
    dic_data = get_data_from_db(codes)
    df = dic_data[codes[0]]
    date_list = ["2025-07-23", "2025-07-24", "2025-07-25"]  # 多个日期
    date_list = pd.to_datetime(date_list)
    df_parts = df[df["date"].isin(date_list)]
    print(df_parts, df_parts.columns)

    df_score = pd.DataFrame()
    query_base = "SELECT DISTINCT code FROM {} "
    # query_base = "SELECT * FROM {} where date==DATE '2025-7-25'"
    table_name = "stocks_data_all"
    # 连接数据库
    with duckdb.connect(stocks_database_path, read_only=True) as conn:
        df = conn.execute(query_base.format(table_name)).fetchdf()
        conn.close()
        print(11)
    print(df, df.columns)
    print(
        df.where((df["code"] == "000661")).sort_values(by=["code"])[
            [
                "date",
                "code",
                "PE",
                "PB",
                "report_date",
                "NP",
                "NP_TTM",
                "REV",
                "REV_TTM",
                "ROE",
                "ROE_TTM",
                "GPM",
                "NP_YoY",
                "Rev_YoY",
                "EPS",
                "EPS_TTM",
                "BVPS",
            ]
        ]
    )

    print(df)
    df1 = score_stock_rank(df)
    df2 = score_stock_mean_std(df)
    q1 = df1["score"].quantile(0.8)
    q2 = df2["score"].quantile(0.8)
    print(df1, "\n", df2)
    s1 = df1.where(df1["score"] >= q1).dropna().reset_index()["code"]
    s2 = df2.where(df2["score"] >= q2).dropna().reset_index()["code"]
    s_all = list(set(s1).intersection(set(s2)))
    print(s_all, len(s_all))
