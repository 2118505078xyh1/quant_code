import duckdb
import pandas as pd

# 建议用 .duckdb 文件，方便持久化
database_path = "<data_root>/quant_data.duckdb"
con = duckdb.connect(f"quant_data.duckdb")

# 创建表（如果不存在）
table_name = "test_table"
con.execute(
    f"CREATE TABLE IF NOT EXISTS {table_name} (date DATE,code VARCHAR,close FLOAT);"
)
# 改列名
# con.execute(f"ALTER TABLE {table_name} RENAME COLUMN trade_date TO date;")
# 改名多列
# rename_map = {'close': 'close_price', 'trade_date': 'date'}
# for old_name, new_name in rename_map.items():
#     con.execute(f"ALTER TABLE {table_name} RENAME COLUMN {old_name} TO {new_name}")

# 插入数据
con.execute(f"INSERT INTO {table_name} VALUES (DATE '2025-06-28','000001.SZ',  12.34);")
# 去重
# con.execute(f"""
# CREATE TABLE stocks_dedup AS SELECT DISTINCT * FROM {table_name};
# DROP TABLE {table_name};
# ALTER TABLE stocks_dedup RENAME TO {table_name};""")
con.execute(
    f"DELETE FROM {table_name} WHERE rowid NOT IN ( SELECT MIN(rowid) FROM {table_name} GROUP BY code, date, close);"
)
# 查询数据
df = con.execute(f"SELECT * FROM {table_name}").fetchdf()
# 显示查询结果
print(df)
# 创建表（如果不存在）
stocks_name1 = "stocks_data"
con.execute(
    f"""
CREATE TABLE IF NOT EXISTS {stocks_name1} (
    date DATE, 
    code VARCHAR,
    open FLOAT, 
    high FLOAT, 
    low FLOAT, 
    close FLOAT,
    volume FLOAT,
    amount FLOAT,);
"""
)
import pyarrow.dataset as ds

data_path1 = "<data_root>/stock_data_parquet"
dataset = ds.dataset(data_path1, format="parquet", partitioning="hive")
# 加载为 pandas DataFrame
df = dataset.to_table().to_pandas()
df = df.iloc[:, 0:8]
# 注册视图view
con.register("tmp_df", df)
# 插入数据
con.execute(f"INSERT INTO {stocks_name1}  SELECT * FROM tmp_df;")
# 释放视图view
con.unregister("tmp_df")
# 去重
con.execute(
    f"""
CREATE TABLE stocks_dedup AS SELECT DISTINCT * FROM {stocks_name1};
DROP TABLE {stocks_name1};
ALTER TABLE stocks_dedup RENAME TO {stocks_name1};"""
)
# 查询数据
df = con.execute(f"SELECT * FROM {stocks_name1};").fetchdf()
# 显示查询结果
print(df.head())

# 创建表（如果不存在）
stocks_name2 = "stocks_data_finance"
con.execute(f" DROP TABLE stocks")
con.execute(
    f"""
CREATE TABLE IF NOT EXISTS {stocks_name2} (
    date DATE, 
    code VARCHAR,
    roe FLOAT, 
    净利润 FLOAT, 
    扣非净利润 FLOAT, 
    销售毛利率 FLOAT,
    营业总收入 FLOAT,
    每股经营现金流 FLOAT,
    资产负债率 FLOAT,);
"""
)
import pyarrow.dataset as ds

data_path2 = "<data_root>/stock_data_finance"
dataset = ds.dataset(data_path2, format="parquet", partitioning="hive")
# 加载为 pandas DataFrame
df = dataset.to_table().to_pandas()
df = df.iloc[:, 0:9]
df = df[
    [
        "报告期",
        "code",
        "净资产收益率",
        "净利润",
        "扣非净利润",
        "销售毛利率",
        "营业总收入",
        "每股经营现金流",
        "资产负债率",
    ]
]
print(df.head())
# 注册视图view
con.register("tmp_df", df)
print(con.execute(f"PRAGMA table_info({stocks_name2})").fetchdf())
print(df.columns)  # 查看 tmp_df 有哪些列
# 插入数据
con.execute(f"INSERT INTO {stocks_name2}  SELECT * FROM tmp_df;")
# 释放视图view
con.unregister("tmp_df")
# 去重
con.execute(
    f"""
CREATE TABLE stocks_dedup AS SELECT DISTINCT * FROM {stocks_name2};
DROP TABLE {stocks_name2};
ALTER TABLE stocks_dedup RENAME TO {stocks_name2};"""
)
# 查询数据
df = con.execute(f"SELECT * FROM {stocks_name2};").fetchdf()
# 显示查询结果
print(df.head())
table_names = con.execute("SHOW TABLES;").fetchdf()
print(table_names)
