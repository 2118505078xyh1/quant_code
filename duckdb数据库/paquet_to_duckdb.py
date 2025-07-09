
import duckdb
import shutil
import os
import pyarrow.dataset as ds
def daily_k():
    database_path='<data_root>/quant_data.duckdb'
    con = duckdb.connect(f'{database_path}') # 建议用 .duckdb 文件，方便持久化
    #  创建表（如果不存在）
    stocks_name1='stocks_data'
    con.execute(f"""
    CREATE TABLE IF NOT EXISTS {stocks_name1} (
        date DATE, 
        code VARCHAR,
        open FLOAT, 
        high FLOAT, 
        low FLOAT, 
        close FLOAT,
        volume FLOAT,
        value FLOAT,);
    """) 
    data_path1 = '<data_root>/stock_a_data'
    if os.path.exists(data_path1):
        dataset = ds.dataset(data_path1, format="parquet", partitioning="hive")
        # 加载为 pandas DataFrame
        df = dataset.to_table().to_pandas()
        df=df.iloc[:,0:8]
        df=df[['date','code','open','high','low','close','volume','amount']]
        df['code']=df['code'].astype(str).str.zfill(6)
        #print(df.head())
        # 注册视图view
        con.register('tmp_df', df)
        # 插入数据
        con.execute(f"INSERT INTO {stocks_name1}  SELECT * FROM tmp_df;")
        # 释放视图view
        con.unregister('tmp_df')
        shutil.rmtree(data_path1)
    # 去重
    con.execute(f"""
        DELETE FROM {stocks_name1}
        WHERE rowid NOT IN (
            SELECT MAX(rowid)
            FROM {stocks_name1}
            GROUP BY code, date, close
        );
    """)# 去重
def finance():
    database_path='<data_root>/quant_data.duckdb'
    con = duckdb.connect(f'{database_path}') # 建议用 .duckdb 文件，方便持久化
    #  创建表（如果不存在）   
    stocks_name2='stocks_data_finance'
    # con.execute(f'DROP TABLE IF EXISTS {stocks_name2};')# 删除表（如果存在）
    con.execute(f"""
    CREATE TABLE IF NOT EXISTS {stocks_name2} (
        "date" DATE,"code" VARCHAR,"营业总收入" FLOAT,
        "营业成本" FLOAT,"营业总收入增长率" FLOAT,"净利润" FLOAT,
        "归母净利润" FLOAT,"归属母公司净利润增长率" FLOAT,"股东权益合计(净资产)" FLOAT,
        "摊薄每股净资产_期末股数" FLOAT,"经营现金流量净额" FLOAT,"基本每股收益" FLOAT,
        "每股净资产" FLOAT,"每股现金流" FLOAT,"每股资本公积金" FLOAT,
        "每股盈余公积金" FLOAT,"每股公积金" FLOAT,"每股未分配利润" FLOAT,
        "每股经营现金流" FLOAT,"毛利率" FLOAT,"销售净利率" FLOAT,
        "净资产收益率(ROE)" FLOAT,"总资产报酬率(ROA)" FLOAT,"资产负债率" FLOAT
    );
    """)# 创建表（如果不存在）

    # 'date', 'code', '营业总收入', '营业成本', '营业总收入增长率', '净利润', '归母净利润',
    #        '归属母公司净利润增长率', '股东权益合计(净资产)', '摊薄每股净资产_期末股数', '经营现金流量净额', '基本每股收益',
    #        '每股净资产', '每股现金流', '每股资本公积金', '每股盈余公积金', '每股公积金', '每股未分配利润', '每股经营现金流',
    #        '毛利率', '销售净利率', '净资产收益率(ROE)', '总资产报酬率(ROA)', '资产负债率'
    data_path2 = '<data_root>/stock_a_finance_data'
    if os.path.exists(data_path2):
        dataset = ds.dataset(data_path2, format="parquet", partitioning="hive")
        # 加载为 pandas DataFrame
        df = dataset.to_table().to_pandas()
        print(df.columns)
        # 注册视图view
        con.register('tmp_df', df)
        # print(con.execute(f"PRAGMA table_info({stocks_name2})").fetchdf())
        # print(df.columns)  # 查看 tmp_df 有哪些列
        # 插入数据
        con.execute(f"INSERT INTO {stocks_name2}  SELECT * FROM tmp_df;")
        # 释放视图view
        con.unregister('tmp_df')
        shutil.rmtree(data_path2)
    # 去重
    con.execute(f"""
        DELETE FROM {stocks_name2}
        WHERE rowid NOT IN (
            SELECT MAX(rowid)
            FROM {stocks_name2}
            GROUP BY  date, code,
        );
    """)# 去重