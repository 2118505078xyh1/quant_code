import os
import pandas as pd

dirname2=os.path.dirname(os.path.dirname(__file__))
data_root =os.path.join(dirname2,'data/stock_a_data/') 
df_codes1 = pd.read_parquet( data_root, engine='pyarrow')
df_codes = pd.read_parquet( data_root, engine='pyarrow',filters=[('报告期', '==',pd.to_datetime('2025-3-31'))],columns=['code'])
codes = set(df_codes['code'].unique())
print(codes,df_codes,df_codes1,df_codes1.columns)


