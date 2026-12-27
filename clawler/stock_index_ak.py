import akshare as ak

from pathlib import Path

_DATA_ROOT = Path(__file__).resolve().parents[2] / "data"

# 股指
# zhongzheng500 = ak.index_zh_a_hist(symbol="510500", period="daily", start_date="19900101", end_date="20300101",)

shangzheng50 = ak.fund_etf_hist_em(symbol="510050", period="daily", start_date="19900101", end_date="20300101", adjust="qfq")
shangzheng50.to_csv(str(_DATA_ROOT / "etf" / "510050上证50.csv"), index=False)
# hushen300=ak.fund_etf_hist_em(symbol="510300", period="daily", start_date="19900101", end_date="20300101", adjust="qfq") # 301-800
# hushen300.to_csv("etf/510300沪深300.csv", index=False)
# zhongzheng500=ak.fund_etf_hist_em(symbol="510500", period="daily", start_date="19900101", end_date="20300101", adjust="qfq") # 301-800
# zhongzheng500.to_csv("etf/510500中证500.csv", index=False)
# zhongzheng1000=ak.fund_etf_hist_em(symbol="512100", period="daily", start_date="19900101", end_date="20300101", adjust="qfq") # 801-1800
# zhongzheng1000.to_csv("etf/512100中证1000.csv", index=False)
# zhongzheng2000=ak.fund_etf_hist_em(symbol="563300", period="daily", start_date="19900101", end_date="20300101", adjust="qfq") # 1801-3800
# zhongzheng2000.to_csv("etf/563300中证2000.csv", index=False)

print("结束了")
