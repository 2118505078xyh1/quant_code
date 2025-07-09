import duckdb
import pandas as pd
import os

#数据库duckdb
def get_code_duckdb(table_name:str)-> list[str]:
    database_path='<data_root>/quant_data.duckdb'
    con = duckdb.connect(f'{database_path}')
    df_codes = con.execute(f"SELECT DISTINCT code FROM {table_name} where date=DATE '2025-03-31';").fetchdf()
    if not df_codes.empty :
        codes = set(df_codes['code'])
    else:codes={}
    return list(codes)

# csv
def get_code_csv(csv_name:str)-> list[str]:
    path_csv = os.path.join(os.path.dirname(__file__),csv_name)
    stock_list_df = pd.read_csv(path_csv)
    stock_list_df['code']=stock_list_df['code'].astype(str).str.zfill(6)
    codes = set(stock_list_df['code'].tolist())
    return list(codes)

# parquet
def get_code_parquet(parquet_dirname:str)-> list[str]:
    dirname_root=os.path.dirname(os.path.dirname(__file__))
    data_root =os.path.join(dirname_root,parquet_dirname) 
    df_codes = pd.read_parquet( data_root, engine='pyarrow',filters=[('date', '==',pd.to_datetime('2025-3-31'))],columns=['code'])
    codes = set(df_codes['code'].unique())
    return list(codes)

def get_need_codes():
    local_codes=set(get_code_duckdb(table_name='stocks_data_finance')) 
    codes=set(get_code_csv(csv_name='hs300.csv'))-local_codes
    return list(codes)

if __name__ == '__main__':
    duckdb_codes=get_code_duckdb(table_name='stocks_data_finance')
    print(f"本地duckdb数据库中已找到 {len(duckdb_codes)} 只股票。\n{duckdb_codes[0:20]}")

    csv_codes=get_code_csv(csv_name='hs300.csv')
    print(f"本地csv中已找到 {len(csv_codes)} 只股票。\n{csv_codes[0:20]}")

    need_codes=get_need_codes()
    print(f"需要下载 {len(need_codes)} 只股票。\n{need_codes[0:20]}")

    parquet_codes=get_code_parquet(parquet_dirname='data/stock_a_finance/')
    print(f"本地parquet中已找到 {len(parquet_codes)} 只股票。\n{parquet_codes[0:20]}")
