import akshare as ak

# etf


# str_etf="512690"
# fund_etf_hist_em_df = ak.fund_etf_hist_em(symbol=str_etf, period="daily", start_date="19900101", end_date="20300101", adjust="qfq")
# # stock_zh_df =stock_zh_df .iloc[:, :8]  
# # #stock_zh_df.columns = ['vamplitude ',]
# # stock_zh_df.rename(columns={'日期': 'date', '股票代码': 'code','开盘':'open','收盘':'close',"最高":'high',"最低":'low','成交量': 'volume', '成交额': 'amount',}, inplace=True)
# # stock_zh_df.index = pd.to_datetime(stock_zh_df ['date'],)
# fund_etf_hist_em_df .to_csv(f'<data_root>/etf/512690酒.csv', index=False)

# str_etf="515220"
# fund_etf_hist_em_df = ak.fund_etf_hist_em(symbol=str_etf, period="daily", start_date="19900101", end_date="20300101", adjust="qfq")
# fund_etf_hist_em_df .to_csv(f'<data_root>/etf/515220煤炭.csv', index=False)



print('结束了')

