import duckdb
import pandas as pd


database_path='<data_root>/quant_data.duckdb'
con = duckdb.connect(f'{database_path}')# 建议用 .duckdb 文件，方便持久化


table_names=con.execute('SHOW TABLES;').fetchdf()
print(table_names)

stocks_name1= 'stocks_data'
stocks_name2= 'stocks_data_finance'
# 查询数据
df = con.execute(f"SELECT * FROM {stocks_name2};").fetchdf()
# 显示查询结果
print(df.head(),df.shape)