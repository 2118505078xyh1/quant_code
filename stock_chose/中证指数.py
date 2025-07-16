import akshare as ak
import os

info = ak.index_stock_info()
print(info.loc[700:750], info.loc[750:800])
# 000300           沪深300 2005-04-08 1-300 hs300
# 000510          中证A500 2005-01-04 1-500
# 000905           中证500 2007-01-15 301-800 hs500
# 000852        中证1000指数 2014-10-17 801-1800 hs1000
# 932222         中证2000指数   1801-3800不可用
# 298     000985         中证全指   2011-08-02
# 299     000986         全指能源   2011-08-02
# 300     000987         全指材料   2011-08-02
# 301     000988         全指工业   2011-08-02
# 302     000989         全指可选   2011-08-02
# 303     000990         全指消费   2011-08-02
# 304     000991         全指医药   2011-08-02
# 305     000992         全指金融   2011-08-02
# 306     000993         全指信息   2011-08-02
# 307     000994         全指电信   2011-08-02
# 308     000995         全指公用   2011-08-02

path_hs300 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hs300.csv")
index_df = ak.index_stock_cons_csindex(symbol="000300")
index_df["code"] = index_df["成分券代码"]
index_df.to_csv(path_hs300)

path_hs500 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hs500.csv")
index_df = ak.index_stock_cons_csindex(symbol="000905")
index_df["code"] = index_df["成分券代码"]
index_df.to_csv(path_hs500)

path_hs1000 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hs1000.csv")
index_df = ak.index_stock_cons_csindex(symbol="000852")
index_df["code"] = index_df["成分券代码"]
index_df.to_csv(path_hs1000)


print(index_df)
# index_df.to_csv(path_1)
# print(index_df['code'].values.tolist())000852
