import pandas as pd


path0 = f"<data_root>/etf/510050上证50.csv"
path1 = f"<data_root>/etf/510300沪深300.csv"
path2 = f"<data_root>/etf/510500中证500.csv"
path3 = f"<data_root>/etf/512100中证1000.csv"
path4 = f"<data_root>/etf/563300中证2000.csv"
pd0 = pd.read_csv(path0)
pd1 = pd.read_csv(path1)
pd2 = pd.read_csv(path2)
pd3 = pd.read_csv(path3)
pd4 = pd.read_csv(path4)
pd0 = pd0[-420:]
pd1 = pd1[-420:]
pd2 = pd2[-420:]
pd3 = pd3[-420:]
pd4 = pd4[-420:]
print(
    pd0.describe(),
    pd1.describe(),
    pd2.describe(),
    pd3.describe(),
    pd4.describe(),
)
