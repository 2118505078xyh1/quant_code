import akshare as ak
path_1 = '<data_root>/stock_chose/stock_hs300.csv'
index_stock_cons_csindex_df = ak.index_stock_cons_csindex(symbol="000300")
index_stock_cons_csindex_df['code']=index_stock_cons_csindex_df['成分券代码']
index_stock_cons_csindex_df.to_csv(path_1)
print(index_stock_cons_csindex_df['成分券代码'].values.tolist())