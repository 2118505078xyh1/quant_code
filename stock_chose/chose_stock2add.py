from decimal import MAX_PREC
import pandas as pd
import numpy as np
import time
import akshare as ak
import random

path_csv = "<data_root>/stock_chose/stockpool2.csv"
df = pd.read_csv(path_csv, dtype={"code": str})
indexs = df.index
columns = df.columns
if "industry" not in columns:
    df["industry"] = None
dic = {}
for i in range(len(indexs)):
    code = df.iloc[i]["code"]  # 获取当前行的股票代码
    time.sleep(random.uniform(0.05, 0.3))  # 假设random已导入
    stock_info_df = ak.stock_individual_info_em(symbol=code)
    if (
        not stock_info_df.empty
        and "value" in stock_info_df.columns
        and len(stock_info_df["value"]) > 1
    ):
        dic[code] = stock_info_df["value"].iloc[-2]
df["industry"] = df["code"].map(dic)
df.to_csv(path_csv, index=False)
