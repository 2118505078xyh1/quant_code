import akshare as ak
from pathlib import Path

dir = Path(__file__).parent
# 股指
# zhongzheng500 = ak.index_zh_a_hist(symbol="510500", period="daily", start_date="19900101", end_date="20300101",)

# shangzheng50 = ak.fund_etf_hist_em(symbol="510050", period="daily", start_date="19900101", end_date="20300101", adjust="qfq")
# shangzheng50.to_csv(f"<data_root>/etf/510050上证50.csv", index=False)
# hushen300 = ak.fund_etf_hist_em(symbol="510300", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 1-300
# path = dir / "hs300.csv" # 61万亿
# hushen300.to_csv(str(path), index=False)
zhongzheng500 = ak.fund_etf_hist_em(symbol="510500", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 301-800
path = dir / "hs500.csv" # 15万亿
zhongzheng500.to_csv(str(path), index=False)
zhongzheng1000=ak.fund_etf_hist_em(symbol="512100", period="daily", start_date="19900101", end_date="20300101", adjust="hfq") # 801-1800
path = dir / "hs1000.csv" # 13.3万亿
zhongzheng1000.to_csv(str(path), index=False)
zhongzheng2000=ak.fund_etf_hist_em(symbol="563300", period="daily", start_date="19900101", end_date="20300101", adjust="hfq") # 1801-3800
path = dir / "hs2000.csv" # 11.03万亿
zhongzheng2000.to_csv(str(path), index=False)
print("结束了")
