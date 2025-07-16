import duckdb
import pandas as pd
import os
import sys

dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(dir))
from path_local import stocks_database_path, stocks_data_path
import datetime

today_date = datetime.datetime.now().strftime("%Y-%m-%d")
today_date = "2025-07-14"


# 数据库duckdb
def get_code_duckdb(table_name: str) -> list[str]:
    database_path = stocks_database_path
    if not os.path.exists(database_path):
        os.makedirs(database_path)
    con = duckdb.connect(f"{database_path}")
    df_codes = con.execute(
        f"SELECT DISTINCT code FROM {table_name} where date=DATE '{today_date}';"
    ).fetchdf()
    if not df_codes.empty:
        codes = set(df_codes["code"])
    else:
        codes = {}
    return list(codes)


# csv
def get_code_csv(csv_name: str) -> list[str]:
    path_csv = os.path.join(os.path.dirname(__file__), csv_name)
    stock_list_df = pd.read_csv(path_csv)
    stock_list_df["code"] = stock_list_df["code"].astype(str).str.zfill(6)
    codes = set(stock_list_df["code"].tolist())
    return list(codes)


# parquet
def get_code_parquet(parquet_dirname: str) -> list[str]:
    parquet_root = stocks_data_path
    if not os.path.exists(parquet_root):
        os.makedirs(parquet_root)
    df = pd.read_parquet(parquet_root, engine="pyarrow")
    if ("date" not in df.columns) or ("code" not in df.columns):
        return []
    else:
        df = df[df["date"] == pd.to_datetime(f"{today_date}")]
        df = df[["code"]]
        codes = set(df["code"].unique())
        return list(codes)


def get_need_codes(csv_name) -> list[str]:
    """ "hs300,hs500,hs1000"""
    local_codes1 = set(get_code_duckdb(table_name="stocks_data"))
    local_codes2 = set(get_code_parquet(stocks_data_path))
    codes = set(get_code_csv(csv_name=f"{csv_name}.csv")) - local_codes1 - local_codes2
    return list(codes)


if __name__ == "__main__":

    duckdb_codes = get_code_duckdb(table_name="stocks_data")
    print(
        f"本地duckdb数据库中已找到 {len(duckdb_codes)} 只股票。\n{duckdb_codes[0:20]}"
    )

    csv_codes = (
        get_code_csv(csv_name="hs300.csv")
        + get_code_csv("hs500.csv")
        + get_code_csv("hs1000.csv")
    )
    print(f"本地csv中已找到 {len(csv_codes)} 只股票。\n{csv_codes[0:20]}")

    parquet_codes = get_code_parquet(stocks_data_path)
    print(f"本地parquet中已找到 {len(parquet_codes)} 只股票。\n{parquet_codes[0:20]}")

    need_codes = (
        get_need_codes("hs300") + get_need_codes("hs500") + get_need_codes("hs1000")
    )
    print(f"需要下载 {len(need_codes)} 只股票。\n{need_codes[0:20]}")
