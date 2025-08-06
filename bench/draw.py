import fractions
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt

# 1. 读取文件夹下所有 CSV
folder = Path(__file__).parent
# files = glob.glob(os.path.join(folder, "*.csv"))
files = folder.glob("*.csv")  # generator
dataframes = []
for file in files:
    # code = os.path.splitext(os.path.basename(file))[0]  # 股票代码 = 文件名
    code = file.stem
    df = pd.read_csv(file, usecols=["日期", "收盘"])
    df = df.rename(columns={"收盘": code})  # 收盘价列改为股票代码
    df["date"] = pd.to_datetime(df["日期"])
    dataframes.append(df[["date", code]])
# 2. 合并所有股票的收盘价
df_all = dataframes[0]
for df in dataframes[1:]:
    df_all = pd.merge(df_all, df, on="date", how="outer")
df_all = df_all.sort_values("date").set_index("date")
# 3. 缺失值填充（先前向填充，再后向填充）
s_date = pd.to_datetime("2020-01-01")
e_date = pd.to_datetime("2025-07-30")
df_all = df_all.ffill().bfill()[s_date:e_date]


# -----画出热力图---------
def plot_heatmap(matrix, title):
    """绘制热力图函数（仅用 matplotlib）"""
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(matrix, cmap="coolwarm", interpolation="nearest")
    ax.set_title(title, fontsize=12)
    ax.set_xticks(range(len(matrix.columns)))
    ax.set_xticklabels(matrix.columns, rotation=45, ha="right")
    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)
    for i in range(len(matrix.index)):
        for j in range(len(matrix.columns)):
            ax.text(j, i, f"{matrix.iloc[i, j]:.2f}", ha="center", va="center", color="black", fontsize=8)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)


def plot_heatmap_simple(matrix, title):
    """绘制热力图函数（仅用 matplotlib）"""
    plt.figure(figsize=(6, 6))
    plt.imshow(matrix, cmap="coolwarm", interpolation="nearest")
    plt.title(title, fontsize=12)
    plt.xticks(ticks=range(len(matrix.columns)), labels=matrix.columns, rotation=45, ha="right")
    plt.yticks(ticks=range(len(matrix.index)), labels=matrix.index)
    for i in range(len(matrix.index)):
        for j in range(len(matrix.columns)):
            plt.text(j, i, f"{matrix.iloc[i, j]:.2f}", ha="center", va="center", color="black", fontsize=8)
    plt.colorbar(fraction=0.046, pad=0.04)


def rolling_corr(stock1: str, stock2: str, window: int):
    """画两个股票的window日滚动相关系数4"""
    rolling_corr = returns[stock1].rolling(window).corr(returns[stock2])
    plt.figure(figsize=(10, 4))
    plt.plot(rolling_corr, label=f"{stock1} vs {stock2} {window}日滚动相关")
    plt.axhline(0, color="red", linestyle="--", linewidth=1)
    plt.title(f"{stock1} 和 {stock2} 的{window}日滚动相关性")
    plt.xlabel("日期")
    plt.ylabel("相关系数")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.6)


df_all = df_all / df_all.iloc[0]  # 标准化价格
print(df_all)
returns = df_all.pct_change().dropna()  # 计算日收益率
corr_matrix = returns.corr()  # 相关性矩阵
# 画图1
ax1 = df_all.plot(figsize=(14, 7), title="标准化价格走势对比", grid=True)
ax1.legend(loc="center left", bbox_to_anchor=(1.0, 0.5))
# 画图2
# plot_heatmap(corr_matrix, "收益率相关性矩阵热力图")
plot_heatmap_simple(corr_matrix, "收益率相关性矩阵热力图")
# 画箱型图3
# plt.figure(figsize=(8, 6))
# returns.boxplot(grid=True)
# # plt.figure(figsize=(8, 6))
# # plt.boxplot([returns[col] for col in returns.columns], tick_labels=list(returns.columns))
# # plt.grid(True, linestyle="--", alpha=0.6)
# plt.title("股票收益率分布箱型图")
# plt.ylabel("日收益率")
# plt.xticks(rotation=45)
# 画两个股票的30日滚动相关系数4
window = 30
stock1 = "芯片"
stock2 = "纳指100"

rolling_corr("芯片", "酒", window)
rolling_corr("芯片", "hs300", window)
rolling_corr("芯片", "hs1000", window)
rolling_corr("hs300", "酒", window)
rolling_corr("纳指100", "hs300", window)
rolling_corr("纳指100", "酒", window)
rolling_corr("芯片", "纳指100", window)
# rolling_corr(stock1, stock2, 60)
plt.rcParams["font.sans-serif"] = ["SimHei"]  # 设置中文字体（黑体）
plt.rcParams["axes.unicode_minus"] = False  # 正常显示负号
plt.tight_layout()
plt.show()
