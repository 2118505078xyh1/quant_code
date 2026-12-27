import akshare as ak
import pandas as pd

from pathlib import Path

_DATA_ROOT = Path(__file__).resolve().parents[2] / "data"

# 概念板块
# stock_board_concept_name_em_df = ak.stock_board_concept_name_em()
# print(stock_board_concept_name_em_df)
# 行业板块
# path_1 = str(_DATA_ROOT / "stock_chose" / "stock_board_industry.csv")
# stock_board_industry_name_em_df = ak.stock_board_industry_name_em()
# print(stock_board_industry_name_em_df)
# stock_board_industry_name_em_df.to_csv(path_1, index=False)
# stock_list_df = pd.read_csv(path_1, dtype={'板块名称': str})
# stock_list_df ['总市值'] = pd.to_numeric(stock_list_df ['总市值']/1e+8, errors='coerce') # 单位换算成亿元
# stock_list_df=stock_list_df.sort_values(by='总市值',ascending=False).reset_index(drop=True)
# stock_list_df.to_csv(path_1, index=False)
import akshare as ak

path_2 = str(_DATA_ROOT / "stock_chose" / "stock_board_industry2.csv")
industry_df = ak.stock_board_industry_summary_ths()
industry_df = industry_df.sort_values(by="总成交额", ascending=False).reset_index(drop=True)
industry_df.to_csv(path_2, index=False)
print(industry_df)
# 各指数pe,pb
# stock_market_pe_lg_df = ak.stock_market_pe_lg(symbol="上证")#symbol="上证"; choice of {"上证", "深证", "创业板", "科创版"}
# print(stock_market_pe_lg_df.iloc[-1])
# stock_market_pb_lg_df = ak.stock_market_pb_lg(symbol="上证")
# print(stock_market_pb_lg_df.iloc[-1])
# stock_market_pe_lg_df = ak.stock_market_pe_lg(symbol="深证")#symbol="上证"; choice of {"上证", "深证", "创业板", "科创版"}
# print(stock_market_pe_lg_df.iloc[-1])
# stock_market_pb_lg_df = ak.stock_market_pb_lg(symbol="深证")
# print(stock_market_pb_lg_df.iloc[-1])

# stock_index_pe_lg_df = ak.stock_index_pe_lg(symbol="上证50")#symbol="上证50"; choice of {"上证50", "沪深300", "上证380", "创业板50", "中证500", "上证180", "深证红利", "深证100", "中证1000", "上证红利", "中证100", "中证800"}
# print(stock_index_pe_lg_df)
# stock_index_pb_lg_df = ak.stock_index_pb_lg(symbol="上证50")
# print(stock_index_pb_lg_df)


# 财报摘要
# path_2 = str(_DATA_ROOT / "stock_chose" / "stock_financial_abstract_quarter.csv")
# stock_financial_abstract_ths_df = ak.stock_financial_abstract_ths(symbol="001231", indicator="按单季度") # "按单季度"
# stock_financial_abstract_ths_df.to_csv(path_2, index=False)
# stock_financial_abstract_ths_df=pd.read_csv(str(_DATA_ROOT / "stock_gain" / "stock_financial_abstract_ths_df2.csv"))
# print(stock_financial_abstract_ths_df['净资产收益率'],stock_financial_abstract_ths_df['净资产收益率'][0],stock_financial_abstract_ths_df['净资产收益率'][0]=='False',
#       type(stock_financial_abstract_ths_df['净资产收益率'][4]))
