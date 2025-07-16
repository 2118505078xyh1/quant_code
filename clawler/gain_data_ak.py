import akshare as ak
import pandas as pd

# 纳指,黄金,比特币,大A//石油,煤炭,白酒


def index_to_txt(name_str, path):
    index_global = ak.index_global_hist_em(symbol=name_str)  # 1991
    index_global = index_global.iloc[:, :8]
    del index_global["代码"]
    del index_global["名称"]
    index_global.columns = [
        "date",
        "open",
        "close",
        "high",
        "low",
        "vamplitude ",
    ]
    index_global["date"] = pd.to_datetime(
        index_global["date"],
    )
    index_global.set_index("date")
    start_date = str(index_global.iloc[0]["date"]).replace("-", "")
    end_date = str(index_global.iloc[-1]["date"]).replace("-", "")
    name_str = name_str.replace("/", "-")
    file_path = path + name_str + "-" + start_date + "-" + end_date + ".csv"
    index_global.to_csv(file_path, index=False)
    return index_global


def stock_zh_to_txt(str_stock):
    stock_zh_df = ak.stock_zh_a_hist(
        symbol=str_stock,
        period="daily",
        start_date="",
        end_date="20300101",
        adjust="qfq",
    )
    stock_zh_df = stock_zh_df.iloc[:, :8]
    # stock_zh_df.columns = ['vamplitude ',]
    stock_zh_df.rename(
        columns={
            "日期": "date",
            "股票代码": "code",
            "开盘": "open",
            "收盘": "close",
            "最高": "high",
            "最低": "low",
            "成交量": "volume",
            "成交额": "amount",
        },
        inplace=True,
    )
    stock_zh_df["date"] = pd.to_datetime(
        stock_zh_df["date"],
    )
    stock_zh_df.set_index("date")
    stock_zh_df.to_csv(f"<data_root>/股票/{str_stock}.csv", index=False)


# name_str="纳斯达克"
# path_0='<data_root>/股指/'
# index_to_txt(name_str,path_0)

# index_global_NDX = ak.index_global_hist_em(symbol="纳斯达克") #1991 #排名第1/总计60万亿美元
# index_global_NDX.to_csv(r'D:\/quant\/股指\/1纳斯达克1991-202506.csv', index=False) #786% 11.3% *****
# index_global_SPX = ak.index_global_hist_em(symbol="标普500") #1991
# index_global_SPX .to_csv(r'D:\/quant\/股指\/1标普500-1991-202506.csv', index=False) #399% 8.4% #DJIA 316% 7,3%

# index_global_000300 = ak.index_global_hist_em(symbol="沪深300") #2005 #2/10
# index_global_000300.to_csv(r'D:\/quant\/股指\/2沪深300-2005-202506.csv', index=False) #300% 7.1% *****
# index_global_000001 = ak.index_global_hist_em(symbol="上证指数") #1990
# index_global_000001.to_csv(r'D:\/quant\/股指\/2上证指数1990-202506.csv', index=False) #182% 5.3% *****
# index_global_399001 = ak.index_global_hist_em(symbol="深证成指") #1990
# index_global_399001.to_csv(r'D:\/quant\/股指\/2深证成指1990-202506.csv', index=False) #256% 6.6%

# index_global_N225 = ak.index_global_hist_em(symbol="日经225") #1987 #3/7 *****
# index_global_N225.to_csv(r'D:\/quant\/股指\/3日经225-1987-202506.csv', index=False) # 230% 6.2%

# index_global_SENSEX = ak.index_global_hist_em(symbol="印度孟买SENSEX") #1990 #4/4 *****
# index_global_SENSEX.to_csv(r'D:\/quant\/股指\/4印度孟买SENSEX1990-202506.csv', index=False) #1071% 13.3%

# index_global_HSI = ak.index_global_hist_em(symbol="恒生指数") #1990 #5/4 *****
# index_global_HSI.to_csv(r'D:\/quant\/股指\/5恒生指数1990-202506.csv', index=False) #71% pass

# index_global_FTSE = ak.index_global_hist_em(symbol="英国富时100") # 1984 #6/3
# index_global_FTSE.to_csv(r'D:\/quant\/股指\/6英国富时100指数1984-202506.csv', index=False) #56% pass

# index_global_FCHI = ak.index_global_hist_em(symbol="法国CAC40") #1990 #7/3
# index_global_FCHI.to_csv(r'D:\/quant\/股指\/7法国CAC40-1990-202506.csv', index=False) #65% pass

# index_global_TSX = ak.index_global_hist_em(symbol="加拿大S&P/TSX") #1990 #8/3  *****
# index_global_TSX.to_csv(r'D:\/quant\/股指\/8加拿大S&P-TSX1990-202506.csv', index=False) #159% 5%

# index_global_GDAXI = ak.index_global_hist_em(symbol="德国DAX30") # 1991 #9/2  *****
# index_global_GDAXI.to_csv(r'D:\/quant\/股指\/9德国DAX30-1991-202506.csv', index=False) #344% 7.6%

# print(index_global_TSX,ak.index_global_spot_em())
path_dir = "<data_root>/股指/"
# list_index_global=["纳斯达克","标普500","沪深300","上证指数","深证成指","日经225","印度孟买SENSEX","恒生指数","英国富时100","法国CAC40","加拿大S&P/TSX","德国DAX30"]
# list_index_global=["沪深300","上证指数"]
# for _ in list_index_global:
#      index_to_txt(_,path_dir)

# stock_hk_index_daily= ak.stock_hk_index_daily_sina(symbol="HSTECH")#HSI恒生指数,HSTECH恒生科技指数 2013/01-2025/6
# stock_hk_index_daily.to_csv(r'D:\/quant\/hk.HSTECH.csv', index=False)

# index_us_stock_df = ak.index_us_stock_sina(symbol=".DJI")#2004-01-02choice of {".IXIC"纳斯达克, ".DJI"道琼斯, ".INX"标普500, ".NDX"纳斯达克100}2004/01-2025/6
# index_us_stock_df.to_csv(r'D:\/quant\/.DJI.csv', index=False)
# get_index_df1("纳斯达克")

# index_global_ukx= ak.index_global_hist_sina(symbol="英国富时100指数")
# index_global_ukx.to_csv(r'D:\/quant\/英国富时100指数1000.csv', index=False)
# print(index_global_ukx, ak.index_global_name_table())

# 获取A股股票历史交易数据
# str_stock='601898'
# stock_zh_a_hist_df = ak.stock_zh_a_hist( symbol=str_stock, period="daily",start_date="",end_date="20300101", adjust="qfq")
# stock_zh_a_hist_df.to_csv(f'<data_root>/股票/{str_stock}.csv', index=False)
# #stock_zh_a_hist_df.to_excel( r'D:\/quant\/601898ak.SH.xlsx', index=False)
# stock_zh_to_txt('601898')

# 获取A股股票代码名
# stock_list_df = ak.stock_info_a_code_name()
# stock_list_df.to_csv(f'<data_root>/stock_list_df.csv', index=False)

# etf
str_etf = "510050"
fund_etf_hist_em_df = ak.fund_etf_hist_em(
    symbol=str_etf,
    period="daily",
    start_date="20000101",
    end_date="20230201",
    adjust="qfq",
)
print(fund_etf_hist_em_df)
fund_etf_hist_em_df.to_csv(f"<data_root>/etf/{str_etf}.csv", index=False)
# 获取沪深300历史交易数据
# df_300 = ak.stock_zh_a_hist(symbol="000001")
# df_300.to_csv(r'D:\/quant\/000300.csv', index=False)
# print(df_300)

# index_zh_a_hist_min_em_df = ak.index_zh_a_hist_min_em(symbol="000001", period="1", start_date="2025-6-6 09:30:00", end_date="2025-6-6 19:00:00")
# print(index_zh_a_hist_min_em_df)


print("已完成下载")
# | 功能     | 函数名                             | 来源   |
# | ------ | ------------------------------- | ---- |
# | A 股日线  | `ak.stock_zh_a_hist`            | 新浪   |
# | 分钟线    | `ak.stock_zh_a_minute`          | 腾讯   |
# | ETF 日线 | `ak.fund_etf_hist_em`           | 东方财富 |
# | 港股     | `ak.stock_hk_hist`              | 新浪   |
# | 美股     | `ak.stock_us_hist`              | 新浪   |
# | A 股财报  | `ak.stock_financial_abstract`   | 东方财富 |
# | A 股指标  | `ak.stock_individual_fund_flow` | 东方财富 |
