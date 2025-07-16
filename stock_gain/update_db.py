import duckdb
import shutil
import os
import pyarrow.dataset as ds

database_path = "<data_root>/quant_data.duckdb"
con = duckdb.connect(f"{database_path}")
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
data_path1 = "<code_root>/stock_data"
if os.path.exists(data_path1):
    dataset = ds.dataset(data_path1, format="parquet", partitioning="hive")
    # 加载为 pandas DataFrame
    df = dataset.to_table().to_pandas()
    if df.empty:
        print(f"路径{data_path1}的文件为空空文件")
    else:
        df = df.iloc[:, 0:8]
        df = df[["date", "code", "open", "high", "low", "close", "volume", "amount"]]
        df["code"] = df["code"].astype(str).str.zfill(6)
        # print(df.head())
        # 注册视图view
        con.register("tmp_df", df)
        # 插入数据
        con.execute(f"INSERT INTO {stocks_name1}  SELECT * FROM tmp_df;")
        # 释放视图view
        con.unregister("tmp_df")
    shutil.rmtree(data_path1)
else:
    print(f"路径{data_path1}的文件不存在")
# 去重
con.execute(
    f"""
CREATE TABLE stocks_dedup AS SELECT DISTINCT * FROM {stocks_name1};
DROP TABLE {stocks_name1};
ALTER TABLE stocks_dedup RENAME TO {stocks_name1};"""
)
con.execute(f"DELETE FROM {stocks_name1} WHERE len(code)!=6;")
# 查询数据
df = con.execute(f"SELECT * FROM {stocks_name1};").fetchdf()
# 显示查询结果
df = con.execute(f"SELECT * FROM {stocks_name1} where code=300035;").fetchdf()
print(df.head(2), df.shape)

# 创建表（如果不存在）
stocks_name2 = "stocks_data_finance"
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
data_path2 = "<code_root>/stock_data_finance"
if os.path.exists(data_path2):
    dataset = ds.dataset(data_path2, format="parquet", partitioning="hive")
    # 加载为 pandas DataFrame
    df = dataset.to_table().to_pandas()
    if df.empty:
        print(f"路径{data_path2}的文件为空文件")
    else:
        df["code"] = df["code"].astype(str).str.zfill(6)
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
        print(df.head(2))
        # 注册视图view
        con.register("tmp_df", df)
        # print(con.execute(f"PRAGMA table_info({stocks_name2})").fetchdf())
        # print(df.columns)  # 查看 tmp_df 有哪些列
        # 插入数据
        con.execute(f"INSERT INTO {stocks_name2}  SELECT * FROM tmp_df;")
        # 释放视图view
        con.unregister("tmp_df")
    shutil.rmtree(data_path2)
else:
    print(f"路径{data_path2}的文件不存在")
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
df = con.execute(f"SELECT DISTINCT code FROM {stocks_name2};").fetchdf()
print(df.head(2), df.shape)


table_names = con.execute("SHOW TABLES;").fetchdf()
print(table_names)
