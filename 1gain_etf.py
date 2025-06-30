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



# 股指
# zhongzheng500 = ak.index_zh_a_hist(symbol="510500", period="daily", start_date="19900101", end_date="20300101",) 

shangzheng50=ak.fund_etf_hist_em(symbol="510050", period="daily", start_date="19900101", end_date="20300101", adjust="qfq")
shangzheng50.to_csv(f'<data_root>/etf/510050上证50.csv', index=False)
# hushen300=ak.fund_etf_hist_em(symbol="510300", period="daily", start_date="19900101", end_date="20300101", adjust="qfq") # 301-800
# hushen300.to_csv(f'<data_root>/etf/510300沪深300.csv', index=False)
# zhongzheng500=ak.fund_etf_hist_em(symbol="510500", period="daily", start_date="19900101", end_date="20300101", adjust="qfq") # 301-800
# zhongzheng500.to_csv(f'<data_root>/etf/510500中证500.csv', index=False)
# zhongzheng1000=ak.fund_etf_hist_em(symbol="512100", period="daily", start_date="19900101", end_date="20300101", adjust="qfq") # 801-1800
# zhongzheng1000.to_csv(f'<data_root>/etf/512100中证1000.csv', index=False)
# zhongzheng2000=ak.fund_etf_hist_em(symbol="563300", period="daily", start_date="19900101", end_date="20300101", adjust="qfq") # 1801-3800
# zhongzheng2000.to_csv(f'<data_root>/etf/563300中证2000.csv', index=False)
print('结束了')

