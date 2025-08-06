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
# zhongzheng500 = ak.fund_etf_hist_em(symbol="510500", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 301-800
# path = dir / "hs500.csv" # 15万亿
# zhongzheng500.to_csv(str(path), index=False)
# zhongzheng1000=ak.fund_etf_hist_em(symbol="512100", period="daily", start_date="19900101", end_date="20300101", adjust="hfq") # 801-1800
# path = dir / "hs1000.csv" # 13.3万亿
# zhongzheng1000.to_csv(str(path), index=False)
# zhongzheng2000=ak.fund_etf_hist_em(symbol="563300", period="daily", start_date="19900101", end_date="20300101", adjust="hfq") # 1801-3800
# path = dir / "hs2000.csv" # 11.03万亿
# zhongzheng2000.to_csv(str(path), index=False)
# df = ak.fund_etf_hist_em(symbol="518880", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 1801-3800
# path = dir / "黄金.csv"  # 588
# df = ak.fund_etf_hist_em(symbol="512000", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 1801-3800
# path = dir / "券商.csv"  # 490
# df.to_csv(str(path), index=False)
# df = ak.fund_etf_hist_em(symbol="513050", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 1801-3800
# path = dir / "中概互联网.csv"  # 273
# df.to_csv(str(path), index=False)
# df = ak.fund_etf_hist_em(symbol="159941", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 1801-3800
# path = dir / "纳指100.csv"  # 273
# df.to_csv(str(path), index=False)
# df = ak.fund_etf_hist_em(symbol="159995", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 1801-3800
# path = dir / "芯片.csv"  # 262
# df.to_csv(str(path), index=False)
# df = ak.fund_etf_hist_em(symbol="512170", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 1801-3800
# path = dir / "医疗.csv"  # 265
# df.to_csv(str(path), index=False)
# df = ak.fund_etf_hist_em(symbol="512890", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 1801-3800
# path = dir / "红利低波.csv"  # 214
# df.to_csv(str(path), index=False)
# df = ak.fund_etf_hist_em(symbol="512690", period="daily", start_date="19900101", end_date="20300101", adjust="hfq")  # 1801-3800
# path = dir / "酒.csv"  # 151
# df.to_csv(str(path), index=False)


print("结束了")
