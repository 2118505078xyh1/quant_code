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
    con = duckdb.connect(str(stocks_database_path))
    stocks_name1 = "stocks_data"
    result = {}
    for code in codes:
        df = con.execute(f"SELECT * FROM {stocks_name1} WHERE code = '{code}';").fetchdf()
        df = df.sort_values("date")
        result[code] = df
    con.close()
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
