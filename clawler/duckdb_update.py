# parquet->duckdb
import duckdb
import shutil
import os
from path_local import stocks_database_path

database_path=stocks_database_path
database_path = os.path.normpath(database_path)
dir_path = os.path.dirname(database_path)
if not os.path.exists(dir_path):
    print(f"❌ 路径{dir_path}不存在！")
    os.makedirs(dir_path)
    print(f"目录 {dir_path} 创建成功")
con = duckdb.connect(database_path) # 建议用 .duckdb 文件，方便持久化


# table_name='test_table'
# con.execute(f"CREATE TABLE IF NOT EXISTS {table_name} (date DATE,code VARCHAR,close FLOAT);")# 创建表（如果不存在）
# con.execute(f"ALTER TABLE {table_name} RENAME COLUMN trade_date TO date;")# 改列名
# rename_map = {'close': 'close_price', 'trade_date': 'date'}# 改名多列
# for old_name, new_name in rename_map.items():
#     con.execute(f"ALTER TABLE {table_name} RENAME COLUMN {old_name} TO {new_name}")

# # 插入数据
# con.execute(f"INSERT INTO {table_name} VALUES (DATE '2025-06-28','000001.SZ',  12.34);")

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


table_name1='stocks_data'
# con.execute(f'DROP TABLE IF EXISTS {stocks_name1};')# 删除表（如果存在）
con.execute(f"""
CREATE TABLE IF NOT EXISTS {table_name1} (
    date DATE,code VARCHAR,open FLOAT,close FLOAT,high FLOAT,
    low FLOAT,pre_close FLOAT,hfq_open FLOAT,hfq_close FLOAT,hfq_high FLOAT,
    hfq_low FLOAT,volume FLOAT,value FLOAT,turnover FLOAT,amplitude FLOAT,
    pct_change FLOAT,chg FLOAT,outstanding_shares FLOAT,outstanding_market FLOAT,
    );
""")# 创建表（如果不存在）
# [
#         "date", "code", "open", "close", "high", "low", 
#         'hfq_open', "hfq_close", "hfq_high", 'hfq_low', 
#         "volume", "value", 'turnover', 'amplitude', 'pct_change', 'chg',
#         'outstanding_shares', 'outstanding_market'
#     ]
import os
import pyarrow.dataset as ds
from path_local import stocks_data_path
data_path1=stocks_data_path
if os.path.isdir(data_path1):
    parquet_files = [ fname for fname in os.listdir(data_path1) if fname.endswith('.parquet')]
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
                con.register('tmp_df', df)
                con.execute(f"INSERT INTO {table_name1} SELECT * FROM tmp_df;")
                con.unregister('tmp_df')
        except Exception as e:
            print(f"读取或插入失败: {e}")
        shutil.rmtree(data_path1)
        os.makedirs(data_path1)
    else:
        print(f"{data_path1} 中无有效 Parquet 文件")
else:
    print(f"目录不存在：{data_path1}")
con.execute(f"""
    DELETE FROM {table_name1}
    WHERE rowid NOT IN (
        SELECT MAX(rowid)
        FROM {table_name1}
        GROUP BY code, date, close
    );
""") # 去重
df= con.execute(f"SELECT DISTINCT code FROM {table_name1} WHERE date= DATE '2025-07-11';").fetch_df()
a=df['code'].to_numpy()
print(df,len(a),len(list(set(a))))
# df= con.execute(f"SELECT * FROM {table_name1} WHERE code='600651';").fetch_df()

# print(df.tail())
table_name2='stocks_data_finance'
# con.execute(f'DROP TABLE IF EXISTS {stocks_name2};')# 删除表（如果存在）
con.execute(f"""
CREATE TABLE IF NOT EXISTS {table_name2} (
    "date" DATE,"code" VARCHAR,"营业总收入" FLOAT,
    "营业成本" FLOAT,"营业总收入增长率" FLOAT,"净利润" FLOAT,
    "归母净利润" FLOAT,"归属母公司净利润增长率" FLOAT,"股东权益合计(净资产)" FLOAT,
    "摊薄每股净资产_期末股数" FLOAT,"经营现金流量净额" FLOAT,"基本每股收益" FLOAT,
    "每股净资产" FLOAT,"每股现金流" FLOAT,"每股资本公积金" FLOAT,
    "每股盈余公积金" FLOAT,"每股公积金" FLOAT,"每股未分配利润" FLOAT,
    "每股经营现金流" FLOAT,"毛利率" FLOAT,"销售净利率" FLOAT,
    "净资产收益率(ROE)" FLOAT,"总资产报酬率(ROA)" FLOAT,"资产负债率" FLOAT,
    );
""")# 创建表（如果不存在）
# 'date', 'code', '营业总收入', '营业成本', '营业总收入增长率', '净利润', '归母净利润',
#        '归属母公司净利润增长率', '股东权益合计(净资产)', '摊薄每股净资产_期末股数', '经营现金流量净额', '基本每股收益',
#        '每股净资产', '每股现金流', '每股资本公积金', '每股盈余公积金', '每股公积金', '每股未分配利润', '每股经营现金流',
#        '毛利率', '销售净利率', '净资产收益率(ROE)', '总资产报酬率(ROA)', '资产负债率'
import os
import pyarrow.dataset as ds
from path_local import stocks_data_finance_path
data_path2=stocks_data_finance_path
# os.path.isdir(path) 目录 os.path.exists(path) 文件/目录
if os.path.exists(data_path2):
    parquet_files = [ fname for fname in os.listdir(data_path2) if fname.endswith('.parquet')]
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
            dataset = ds.dataset(data_path2, format="parquet", partitioning="hive")
            df = dataset.to_table().to_pandas()
            if not df.empty:
                con.register('tmp_df', df)
                con.execute(f"INSERT INTO {table_name2} SELECT * FROM tmp_df;")
                con.unregister('tmp_df')
        except Exception as e:
            print(f"读取或插入失败: {e}")
        shutil.rmtree(data_path2)
        os.makedirs(data_path2)
    else:
        print(f"{data_path2} 中无有效 Parquet 文件")
else:
    print(f"目录不存在：{data_path2}")
con.execute(f"""
    DELETE FROM {table_name2}
    WHERE rowid NOT IN (
        SELECT MAX(rowid)
        FROM {table_name2}
        GROUP BY  date, code,
    );
""")# 去重

# query = "SELECT column_name, data_type FROM INFORMATION_SCHEMA.COLUMNS WHERE table_name = ?" # 参数占位符（? 或 :name）只能用来替代“值”(日期,数字,字符串)
# df_info = con.execute(query, [stocks_name2]).fetchdf()
# print(df_info)
# df_info_describe = con.execute(f"DESCRIBE {stocks_name2}").fetchdf()
# print(df_info_describe)

print('更新完成')