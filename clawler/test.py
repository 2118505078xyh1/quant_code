import os
import pandas as pd

dirname2=os.path.dirname(os.path.dirname(__file__))
data_root =os.path.join(dirname2,'data\\stocks_data') 
import pyarrow.dataset as ds
dataset = ds.dataset(data_root, format="parquet", partitioning="hive")
df_codes1 = pd.read_parquet( data_root, engine='pyarrow')
df_codes = pd.read_parquet( data_root, engine='pyarrow',filters=[('date', '==',pd.to_datetime('2025-3-31'))],columns=['code'])
codes = set(df_codes['code'].unique())
print(codes,df_codes,df_codes1,df_codes1.columns)


