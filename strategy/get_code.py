from pathlib import Path
from typing import Union
import duckdb
import pandas as pd
import sys

project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))
from path_all import stocks_database_path
from stock_chose.get_code import get_code_csv


def get_data_from_db(codes: Union[str, list[str]]) -> dict[str, pd.DataFrame]:
    if isinstance(codes, str):
        codes = [codes]
    stocks_name1 = "stocks_data"
    query_codes = "', '".join(codes)  # 构建 IN 查询语句
    query = f"""
        SELECT * 
        FROM {stocks_name1}
        WHERE code IN ('{query_codes}')
        ORDER BY code ASC, date ASC
    """
    con = duckdb.connect(stocks_database_path, read_only=True)
    df_all = con.execute(query).fetchdf()
    con.close()
    result = {str(code): df for code, df in df_all.groupby("code")}  # 分组成 dict
    return result


if __name__ == "__main__":
    code = "601898"
    dic_data = get_data_from_db(code)
    print(dic_data[code])
    codes = ["600332", "001391"]
    dic_data = get_data_from_db(codes)
    print(dic_data)
    codes = get_code_csv("hs300.csv")
    print(codes[0:20])
