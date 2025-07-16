import duckdb

database_path = stocks_database_path
con = duckdb.connect(f"{database_path}")  # 建议用 .duckdb 文件，方便持久化
table_names = con.execute("SHOW TABLES;").fetchdf()
print(table_names)

table_name1 = "stocks_data"
table_name2 = "stocks_data_finance"

df1 = con.execute(f"SELECT * FROM {table_name1} WHERE code=000001;").fetchdf()
print(df1.iloc[-5:], df1.iloc[-1:]["close"])
