import duckdb
import pandas as pd
import os
import sys

dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(dir))
from path_local import stocks_database_path, stocks_data_finance_path


# 数据库duckdb
def get_code_duckdb(table_name: str) -> list[str]:
    database_path = stocks_database_path
    if not os.path.exists(database_path) or os.path.getsize(database_path) == 0:
        print("DuckDB 文件不存在或损坏，正在重建...")
        os.makedirs(os.path.dirname(database_path), exist_ok=True)
        con = duckdb.connect(database_path)
        con.execute("CREATE TABLE IF NOT EXISTS test (date TEXT, code TEXT);")
        con.close()
        print("初始化完成")
    con = duckdb.connect(database_path)
    df_codes = con.execute(
        f"SELECT DISTINCT code FROM {table_name} where date=DATE '2025-03-31';"
    ).fetchdf()
    codes = {}
    if not df_codes.empty:
        codes = set(df_codes["code"])
    return list(codes)


# csv
def get_code_csv(csv_name: str) -> list[str]:
    path_csv = os.path.join(os.path.dirname(__file__), csv_name)
    stock_list_df = pd.read_csv(path_csv)
    stock_list_df["code"] = stock_list_df["code"].astype(str).str.zfill(6)
    codes = set(stock_list_df["code"].tolist())
    return list(codes)


# parquet
def get_code_parquet(parquet_root: str) -> list[str]:
    if not os.path.exists(parquet_root):
        os.makedirs(parquet_root + "none.parquet")
    df = pd.read_parquet(parquet_root, engine="pyarrow")
    if ("date" not in df.columns) or ("code" not in df.columns):
        return []
    else:
        df = df[df["date"] == pd.to_datetime("2025-3-31")]
        df = df[["code"]]
        codes = set(df["code"].unique())
        return list(codes)


def get_need_codes(csv_name) -> list[str]:
    """ "hs300,hs500,hs1000"""
    local_codes1 = set(get_code_duckdb(table_name="stocks_data_finance"))
    local_codes2 = set(get_code_parquet(stocks_data_finance_path))
    codes = set(get_code_csv(csv_name=f"{csv_name}.csv")) - local_codes1 - local_codes2
    return list(codes)


if __name__ == "__main__":

    duckdb_codes = get_code_duckdb(table_name="stocks_data_finance")
    print(
        f"本地duckdb数据库中已找到 {len(duckdb_codes)} 只股票。\n{duckdb_codes[0:20]}"
    )

    csv_codes = get_code_csv(csv_name="hs300.csv")
    print(f"本地csv中已找到 {len(csv_codes)} 只股票。\n{csv_codes[0:20]}")

    parquet_codes = get_code_parquet(stocks_data_finance_path)
    print(f"本地parquet中已找到 {len(parquet_codes)} 只股票。\n{parquet_codes[0:20]}")

    need_codes = (
        get_need_codes("hs300") + get_need_codes("hs500") + get_need_codes("hs1000")
    )
    print(f"需要下载 {len(need_codes)} 只股票。\n{need_codes[0:20]}")
