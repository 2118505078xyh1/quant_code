import os
import pandas as pd

dirname1=os.path.dirname(__file__)
dirname2=os.path.dirname(dirname1)
data_root =os.path.join(dirname2,'financial_data_sina/') 
df_codes1 = pd.read_parquet( data_root, engine='pyarrow')
df_codes = pd.read_parquet( data_root, engine='pyarrow',filters=[('报告期', '==',pd.to_datetime('2025-3-31'))],columns=['code'])
codes = set(df_codes['code'].unique())
print(codes,df_codes.head(),df_codes1.head())


import sys
import os


# 获取当前文件的目录
current_dir = os.path.dirname(os.path.abspath(__file__))
print('*'*100)
print('current_file_path:',os.path.abspath(__file__))

print('current_dir:',current_dir)
print('before _  sys.path ',sys.path)
sys.path.append(os.path.join("../learnTest"))
print('after _  sys.path ',sys.path)
print('*'*100)