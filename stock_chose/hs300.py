import akshare as ak
import os 
path_1 = os.path.join(os.path.dirname(os.path.abspath(__file__)),'hs300.csv')
print(path_1)
index_stock_cons_csindex_df = ak.index_stock_cons_csindex(symbol="000300")
index_stock_cons_csindex_df['code']=index_stock_cons_csindex_df['成分券代码']
index_stock_cons_csindex_df.to_csv(path_1)
print(index_stock_cons_csindex_df['code'].values.tolist())