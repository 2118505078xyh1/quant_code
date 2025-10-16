import duckdb
import shutil
import os
import sys

dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(dir))
from path_all import stocks_database_path, stocks_data_path, stocks_data_finance_path

database_path = stocks_database_path
database_path = os.path.normpath(database_path)
dir_path = os.path.dirname(database_path)
print(repr(database_path))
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

# # 插入数据
# con.execute(f"INSERT INTO {table_name} VALUES (DATE '2025-06-28','000001.SZ',  12.34);")#行
# con.execute('ALTER TABLE your_table ADD COLUMN new_column_name INTEGER DEFAULT 0;')#列
# con.execute(
#     'ALTER TABLE your_table ADD COLUMN new_column_name INTEGER;'
#     'UPDATE your_table SET new_column_name = 0;'
# )#列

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

# df = con.execute(f"SELECT * FROM {table_name}").fetchdf()# 查询数据
# print(df)# 显示查询结果

# query1="""
# CREATE TABLE new_table
# AS SELECT date, code, open,close, high, low,
# 0 AS pre_close, hfq_open, hfq_close, hfq_high, hfq_low,
# volume, value, turnover, amplitude, pct_change, chg,
# outstanding_shares, outstanding_market FROM stocks_data;

# DROP TABLE stocks_data;
# ALTER TABLE new_table RENAME TO stocks_data;"""#增加列
# con.execute(query=query1)

stocks_name1 = "stocks_data"
# con.execute(f'DROP TABLE IF EXISTS {stocks_name1};')# 删除表（如果存在）
con.execute(
    f"""
CREATE TABLE IF NOT EXISTS {stocks_name1} (
    date DATE,code VARCHAR,open FLOAT, 
    close FLOAT,high FLOAT,low FLOAT,pre_close FLOAT,
    hfq_open FLOAT,hfq_close FLOAT,hfq_high FLOAT,
    hfq_low FLOAT,volume FLOAT,value FLOAT,
    turnover FLOAT,amplitude FLOAT,pct_change FLOAT,
    chg FLOAT,outstanding_shares FLOAT,outstanding_market FLOAT,
    );
"""
)  # 创建表（如果不存在）
# [
#         "date", "code", "open", "close", "high", "low",
#         'pre_close', 'hfq_open', "hfq_close", "hfq_high", 'hfq_low',
#         "volume", "value", 'turnover', 'amplitude', 'pct_change', 'chg',
#         'outstanding_shares', 'outstanding_market'
#     ]

import os
import pyarrow.dataset as ds

data_path1 = stocks_data_path
if os.path.exists(data_path1) and os.path.getsize(data_path1) > 0:
    for fname in os.listdir(data_path1):
        fpath = os.path.join(data_path1, fname)
        if fname.endswith(".parquet") and os.path.getsize(fpath) == 0:
            print(f"删除空文件: {fname}")
            os.remove(fpath)
    df = duckdb.query(f"""SELECT * FROM parquet_scan('{data_path1}/*.parquet')""").to_df()
    if not df.empty:
        print(df.columns)
        con.register("tmp_df", df)  # 注册视图view
        con.execute(f"INSERT INTO {stocks_name1}  SELECT * FROM tmp_df;")  # 插入数据
        con.unregister("tmp_df")  # 释放视图view
        shutil.rmtree(data_path1)
        os.makedirs(data_path1)
con.execute(
    f"""
    DELETE FROM {stocks_name1}
    WHERE rowid NOT IN (
        SELECT MAX(rowid)
        FROM {stocks_name1}
        GROUP BY code, date, close
    );
"""
)  # 去重
# con.execute(f"DELETE FROM {stocks_name1} WHERE len(code)!=6;") # 如果代码长度不等于6，删除该行
df = con.execute(f"SELECT * FROM {stocks_name1};").fetchdf()  # 查询数据
print(df.head(), df.shape)

# df = con.execute(f"SELECT * FROM {stocks_name1} where code=300035;").fetchdf()
# print(df.head(),df.shape)


stocks_name2 = "stocks_data_finance"
# con.execute(f"DROP TABLE IF EXISTS {stocks_name2};")  # 删除表（如果存在）
con.execute(
    f"""
CREATE TABLE IF NOT EXISTS {stocks_name2} (
    "report_date" DATE,"publish_date" DATE,"report_code" VARCHAR,"营业总收入" FLOAT,"营业成本" FLOAT,
    "营业总收入增长率" FLOAT,"净利润" FLOAT,"扣非净利润" FLOAT, "归母净利润" FLOAT,"归属母公司净利润增长率" FLOAT,
    "股东权益合计(净资产)" FLOAT,"经营现金流量净额" FLOAT,"基本每股收益" FLOAT,"每股净资产" FLOAT,"每股现金流" FLOAT,
    "每股资本公积金" FLOAT,"每股盈余公积金" FLOAT,"每股公积金" FLOAT,"每股未分配利润" FLOAT,"每股经营现金流" FLOAT,
    "毛利率" FLOAT,"销售净利率" FLOAT,"净资产收益率(ROE)" FLOAT,"总资产报酬率(ROA)" FLOAT,"资产负债率" FLOAT,
    );
"""
)  # 创建表（如果不存在）
# a = [
# "report_date","publish_date" ,"report_code","营业总收入", "营业成本","营业总收入增长率","净利润", "扣非净利润","归母净利润", "归属母公司净利润增长率",
# "股东权益合计(净资产)","经营现金流量净额", "基本每股收益","每股净资产","每股现金流","每股资本公积金", "每股盈余公积金", "每股公积金","每股未分配利润","每股经营现金流",
# "毛利率", "销售净利率", "净资产收益率(ROE)", "总资产报酬率(ROA)", "资产负债率",
# ]


import os
import pyarrow.dataset as ds

data_path2 = stocks_data_finance_path
if os.path.exists(data_path2) and os.path.getsize(data_path2) > 0:
    for fname in os.listdir(data_path2):
        fpath = os.path.join(data_path2, fname)
        if fname.endswith(".parquet") and os.path.getsize(fpath) == 0:
            print(f"删除空文件: {fname}")
            os.remove(fpath)
    dataset = ds.dataset(data_path2, format="parquet", partitioning="hive")
    # 加载为 pandas DataFrame
    df = dataset.to_table().to_pandas()
    if not df.empty:
        print(df.columns)
        con.register("tmp_df", df)  # 注册视图view
        con.execute(f"INSERT INTO {stocks_name2}  SELECT * FROM tmp_df;")  # 插入数据
        con.unregister("tmp_df")  # 释放视图view
        shutil.rmtree(data_path2)
        os.makedirs(data_path2)
con.execute(
    f"""
    DELETE FROM {stocks_name2}
    WHERE rowid NOT IN (
        SELECT MAX(rowid)
        FROM {stocks_name2}
        GROUP BY  report_date, report_code,
    );
"""
)  # 去重
df = con.execute(f"SELECT * FROM {stocks_name2};").fetchdf()  # 查询数据
print(df.head(), len(df), df.shape)
df = con.execute(f"SELECT DISTINCT report_code FROM {stocks_name2};").fetchdf()
print(df.head(), df.shape)

# query = "SELECT column_name, data_type FROM INFORMATION_SCHEMA.COLUMNS WHERE table_name = ?" # 参数占位符（? 或 :name）只能用来替代“值”(日期,数字,字符串)
# df_info = con.execute(query, [stocks_name2]).fetchdf()
# print(df_info)
# df_info_describe = con.execute(f"DESCRIBE {stocks_name2}").fetchdf()
# print(df_info_describe)

table_names = con.execute("SHOW TABLES;").fetchdf()
print(table_names)
