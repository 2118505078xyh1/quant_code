# parquet->duckdb
import duckdb
import shutil
import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from path_all import stocks_database_path, stocks_data_path, stocks_data_finance_path

database_path = stocks_database_path
database_path = os.path.normpath(database_path)
dir_path = os.path.dirname(database_path)
if not os.path.exists(dir_path):
    print(f"❌ 路径{dir_path}不存在！")
    os.makedirs(dir_path)
    print(f"目录 {dir_path} 创建成功")
con = duckdb.connect(database_path)  # 建议用 .duckdb 文件，方便持久化

# table_name='test_table'
# con.execute(f"CREATE TABLE IF NOT EXISTS {table_name} (date DATE,code VARCHAR,close FLOAT);")# 创建表（如果不存在）
# con.execute(f"ALTER TABLE {table_name} RENAME COLUMN trade_date TO date;")# 改列名
# rename_map = {'close': 'close_price', 'trade_date': 'date'}# 改名多列
# for old_name, new_name in rename_map.items():
#     con.execute(f"ALTER TABLE {table_name} RENAME COLUMN {old_name} TO {new_name}")
# con.execute(f"INSERT INTO {table_name} VALUES (DATE '2025-06-28','000001.SZ',  12.34);")# 插入数据
# con.execute(f"""
# CREATE TABLE stocks_dedup AS SELECT DISTINCT * FROM {table_name};
# DROP TABLE {table_name};
# ALTER TABLE stocks_dedup RENAME TO {table_name};""") # 去重
# con.execute(f"""
#     DELETE FROM {table_name}
#     WHERE rowid NOT IN (
#         SELECT MAX(rowid)
#         FROM {table_name}
#         GROUP BY code, date, close
#     );
# """)# 去重

data_path1 = stocks_data_path
table_name1 = "stocks_data"
if os.path.isdir(data_path1):
    parquet_files = [fname for fname in os.listdir(data_path1) if fname.endswith(".parquet")]
    valid_files = []
    for fname in parquet_files:
        fpath = os.path.join(data_path1, fname)
        if os.path.getsize(fpath) > 0:
            valid_files.append(fname)
        else:
            print(f"删除空文件: {fname}")
            os.remove(fpath)
    if valid_files:
        try:
            df = duckdb.query(f"""SELECT * FROM parquet_scan('{data_path1}/*.parquet')""").to_df()
            print(df.head())
            if not df.empty:
                con.register("tmp_df", df)
                con.execute(f"INSERT INTO {table_name1} SELECT * FROM tmp_df;")
                con.unregister("tmp_df")
        except Exception as e:
            print(f"读取或插入失败: {e}")
        shutil.rmtree(data_path1)
        os.makedirs(data_path1)
    else:
        print(f"{data_path1} 中无有效 Parquet 文件")
else:
    print(f"目录不存在：{data_path1}")
con.execute(
    f"""
    DELETE FROM {table_name1}
    WHERE rowid NOT IN (
        SELECT MAX(rowid)
        FROM {table_name1}
        GROUP BY code, date
    );
"""
)  # 去重
df = con.execute(f"SELECT DISTINCT code FROM {table_name1} WHERE date= DATE '2025-07-25';").fetch_df()
a = df["code"].to_numpy()
print(df, len(a), len(list(set(a))))
# df= con.execute(f"SELECT * FROM {table_name1} WHERE code='600651';").fetch_df()
# print(df.tail())
# df= con.execute(f"SELECT * FROM {table_name1} ;").fetch_df()
# print(df)

data_path2 = stocks_data_finance_path
# os.path.isdir(path) 目录 os.path.exists(path) 文件/目录
table_name2 = "stocks_data_finance"
if os.path.exists(data_path2):
    parquet_files = [fname for fname in os.listdir(data_path2) if fname.endswith(".parquet")]
    valid_files = []
    for fname in parquet_files:
        fpath = os.path.join(data_path2, fname)
        if os.path.getsize(fpath) > 0:
            valid_files.append(fname)
        else:
            print(f"删除空文件: {fname}")
            os.remove(fpath)
    if valid_files:
        try:
            import pyarrow.dataset as ds

            dataset = ds.dataset(data_path2, format="parquet", partitioning="hive")
            df = dataset.to_table().to_pandas()
            if not df.empty:
                con.register("tmp_df", df)
                con.execute(f"INSERT INTO {table_name2} SELECT * FROM tmp_df;")
                con.unregister("tmp_df")
        except Exception as e:
            print(f"读取或插入失败: {e}")
        shutil.rmtree(data_path2)
        os.makedirs(data_path2)
    else:
        print(f"{data_path2} 中无有效 Parquet 文件")
else:
    print(f"目录不存在：{data_path2}")
con.execute(
    f"""
    DELETE FROM {table_name2}
    WHERE rowid NOT IN (
        SELECT MAX(rowid)
        FROM {table_name2}
        GROUP BY   report_date,  report_code,
    );
"""
)  # 去重
df = con.execute(f"SELECT DISTINCT report_code FROM {table_name2} WHERE report_date= DATE '2025-03-31';").fetch_df()
a = df["report_code"].to_numpy()
print(df, len(a), len(list(set(a))))
# query = "SELECT column_name, data_type FROM INFORMATION_SCHEMA.COLUMNS WHERE table_name = ?" # 参数占位符（? 或 :name）只能用来替代“值”(日期,数字,字符串)
# df_info = con.execute(query, [stocks_name2]).fetchdf()
# print(df_info)
# df_info_describe = con.execute(f"DESCRIBE {table_name2}").fetchdf()
# print(df_info_describe)
# df= con.execute(f"SELECT * FROM {table_name2} ;").fetch_df()
# print(df)
print("更新完成")
