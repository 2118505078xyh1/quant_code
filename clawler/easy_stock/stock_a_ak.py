# akshare对比
import akshare as ak

# stock_zh_a_hist_em_df = ak.stock_zh_a_hist( symbol='600653', period="daily",start_date="19900101",end_date="20300101", adjust="") # 东方财富网
# stock_zh_a_hist_em_df=stock_zh_a_hist_em_df.rename(columns={'日期':'date','股票代码':'code','开盘':'open','收盘':'close','最高':'high','最低':'low',
#                                                     '成交量':'volume','成交额':'value','振幅':'amplitude','涨跌幅':'pct_change','涨跌额':'chg',
#                                                     '换手率':'turnover'})
# print(stock_zh_a_hist_em_df)

# stock_zh_a_hist_tx_df = ak.stock_zh_a_hist_tx(symbol="sh600653", start_date="19900101", end_date="20301027", adjust="") # 腾讯
# stock_zh_a_hist_tx_df=stock_zh_a_hist_tx_df.rename(columns={'amount':'volume',})
# print(stock_zh_a_hist_tx_df)

stock_zh_a_hist_sina_df = ak.stock_zh_a_daily(
    symbol="sh600653", start_date="19900101", end_date="20301027", adjust=""
)  # 新浪
stock_zh_a_hist_sina_df = stock_zh_a_hist_sina_df.rename(
    columns={
        "amount": "value",
    }
)
stock_zh_a_hist_sina_df = stock_zh_a_hist_sina_df[
    [
        "date",
        "open",
        "close",
        "high",
        "low",
        "volume",
        "value",
        "outstanding_share",
        "turnover",
    ]
]  # 改变顺序
print(stock_zh_a_hist_sina_df)
