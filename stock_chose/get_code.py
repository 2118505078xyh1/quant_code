import code
import duckdb
import pandas as pd
import os

#数据库duckdb
def get_code_duckdb()-> list[str]:
    database_path='<data_root>/quant_data.duckdb'
    table_name='stocks_data_finance'
    # 1. 获取本地和市场代码列表
    con = duckdb.connect(f'{database_path}')
    df_codes = con.execute(f"SELECT DISTINCT code FROM {table_name} where date=DATE '2025-03-31';").fetchdf()
    if not df_codes.empty :
        codes = set(df_codes['code'])
    else:codes={}
    return list(codes)

# csv
def get_code_csv()-> list[str]:
    path_csv = os.path.join(os.path.dirname(__file__),'stockpool2.csv')
    stock_list_df = pd.read_csv(path_csv)
    stock_list_df['code']=stock_list_df['code'].astype(str).str.zfill(6)
    codes = set(stock_list_df['code'].tolist())
    return list(codes)

# parquet
def get_code_parquet()-> list[str]:
    dirname1=os.path.dirname(__file__)
    dirname2=os.path.dirname(dirname1)
    data_root =os.path.join(dirname2,'stock_data_finance/') 
    df_codes = pd.read_parquet( data_root, engine='pyarrow',filters=[('date', '==',pd.to_datetime('2025-6-27'))],columns=['code'])
    codes = set(df_codes['code'].unique())
    return list(codes)

    return get_code_parquet
if __name__ == '__main__':
    duckdb_codes=get_code_duckdb()
    print(f"本地duckdb数据库中已找到 {len(duckdb_codes)} 只股票。\n{duckdb_codes[0:20]}")

    csv_codes=get_code_csv()
    print(f"本地csv中已找到 {len(csv_codes)} 只股票。\n{csv_codes}")

    parquet_codes=get_code_parquet()
    print(f"本地parquet中已找到 {len(parquet_codes)} 只股票。\n{parquet_codes}")
