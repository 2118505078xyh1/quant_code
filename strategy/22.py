import duckdb
import sys
import os

dir = os.path.dirname(os.path.abspath(__file__))
dir1 = os.path.dirname(dir)
dir2 = os.path.dirname(dir1)
sys.path.append(dir1)
sys.path.append(dir2)
from path_all import stocks_database_path

database_path = stocks_database_path
con = duckdb.connect(f"{database_path}")  # 建议用 .duckdb 文件，方便持久化
table_names = con.execute("SHOW TABLES;").fetchdf()
print(table_names)

table_name1 = "stocks_data"
table_name2 = "stocks_data_finance"

df1 = con.execute(f"SELECT * FROM {table_name1} WHERE code=000001;").fetchdf()
print(df1.iloc[-5:], df1.iloc[-1:]["close"])
