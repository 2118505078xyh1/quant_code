import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from mplfinance.original_flavor import candlestick_ohlc

# 设置 matplotlib 支持中文和负号
plt.rcParams["font.family"] = "SimHei"  # 使用黑体显示中文
plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题

# ---------- 技术指标计算函数 (与原代码相同，此处为完整性保留) ----------


def compute_kdj(df, n=9, k_period=3, d_period=3):
    """计算KDJ指标"""
    low_min = df["Low"].rolling(window=n).min()
    high_max = df["High"].rolling(window=n).max()
    rsv = (df["Close"] - low_min) / (high_max - low_min) * 100
    k = rsv.ewm(alpha=1 / k_period, adjust=False).mean()
    d = k.ewm(alpha=1 / d_period, adjust=False).mean()
    j = 3 * k - 2 * d
    return k, d, j


def compute_cci(df, n=14):
    """计算CCI指标"""
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    ma = tp.rolling(window=n).mean()
    md = tp.rolling(window=n).apply(lambda x: np.fabs(x - x.mean()).mean(), raw=True)
    cci = (tp - ma) / (0.015 * md)
    return cci


def compute_atr(df, n=14):
    """计算ATR指标"""
    high_low = df["High"] - df["Low"]
    high_close = np.abs(df["High"] - df["Close"].shift())
    low_close = np.abs(df["Low"] - df["Close"].shift())
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr = tr.rolling(window=n).mean()
    return atr


def compute_bbw(df, n=20):
    """计算布林带宽度(BBW)指标"""
    std = df["Close"].rolling(n).std()
    ma = df["Close"].rolling(n).mean()
    upper = ma + 2 * std
    lower = ma - 2 * std
    bbw = (upper - lower) / ma
    return bbw


def compute_macd(df, fast=12, slow=26, signal=9):
    """计算MACD指标"""
    ema_fast = df["Close"].ewm(span=fast, adjust=False).mean()
    ema_slow = df["Close"].ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    hist = macd - signal_line
    return macd, signal_line, hist


def compute_rsi(df, n=14):
    """计算RSI指标"""
    delta = df["Close"].diff()
    gain = delta.clip(lower=0).rolling(window=n).mean()
    loss = -delta.clip(upper=0).rolling(window=n).mean()
    # 防止除以零
    loss[loss == 0] = 1e-10
    rs = gain / loss
    rsi = 100 - 100 / (1 + rs)
    return rsi


def find_macd_cross(macd, signal):
    """寻找MACD金叉与死叉点"""
    buy_idx = []
    sell_idx = []
    for i in range(1, len(macd)):
        if macd[i - 1] <= signal[i - 1] and macd[i] > signal[i]:
            buy_idx.append(i)
        elif macd[i - 1] >= signal[i - 1] and macd[i] < signal[i]:
            sell_idx.append(i)
    return buy_idx, sell_idx


# ---------- 绘图主函数 (修改和优化后) ----------


def plot_stock_with_interactive_indicators(df, buy_idx, sell_idx):
    """
    绘制带有交互式十字光标和数据提示的股票图表。

    Args:
        df (pd.DataFrame): 包含股票数据和所有计算好的指标的DataFrame。
        buy_idx (list): MACD金叉的索引列表。
        sell_idx (list): MACD死叉的索引列表。
    """
    # 1. --- 图表布局设置 ---
    # 定义子图的高度比例，主图占3份，每个指标图占1份，底部留出一点空间
    subplot_heights = [3] + [1] * 8 + [0.3]
    total_rows = len(subplot_heights)

    # 创建Figure和GridSpec，hspace=0.05减小子图间的垂直间距
    fig = plt.figure(figsize=(20, 14), facecolor="#f0f0f0")  # 使用稍大的尺寸和背景色
    gs = gridspec.GridSpec(total_rows, 1, height_ratios=subplot_heights, hspace=0.1)

    # 创建一个列表来存储所有的子图(Axes)对象，方便后续统一操作
    all_axes = []

    # 2. --- 主图 (K线图) ---
    ax_main = fig.add_subplot(gs[0])
    all_axes.append(ax_main)

    # 准备K线图数据
    ohlc = df[["x", "Open", "High", "Low", "Close"]].values
    candlestick_ohlc(
        ax_main, ohlc, width=0.6, colorup="red", colordown="green", alpha=0.8
    )

    # 绘制均线、布林带和唐奇安通道
    ax_main.plot(df["x"], df["sma_short"], color="green", label="SMA 2", linewidth=1)
    ax_main.plot(df["x"], df["sma_long"], color="red", label="SMA 22", linewidth=1)
    ax_main.plot(
        df["x"], df["boll_upper"], "--", color="purple", label="Boll 上轨", linewidth=1
    )
    ax_main.plot(
        df["x"], df["boll_mid"], "-", color="gray", label="Boll 中轨", linewidth=1
    )
    ax_main.plot(
        df["x"], df["boll_lower"], "--", color="purple", label="Boll 下轨", linewidth=1
    )
    ax_main.plot(
        df["x"],
        df["donchian_upper"],
        ":",
        color="teal",
        label="Donchian 上轨",
        linewidth=1.2,
    )
    ax_main.plot(
        df["x"],
        df["donchian_lower"],
        ":",
        color="teal",
        label="Donchian 下轨",
        linewidth=1.2,
    )

    # 标记买卖点
    for idx in buy_idx:
        y = df.loc[idx, "Low"]
        ax_main.text(
            df.loc[idx, "x"],
            y * 0.99,
            "B",
            color="magenta",
            fontsize=12,
            fontweight="bold",
            ha="center",
            va="top",
        )
    for idx in sell_idx:
        y = df.loc[idx, "High"]
        ax_main.text(
            df.loc[idx, "x"],
            y * 1.01,
            "S",
            color="cyan",
            fontsize=12,
            fontweight="bold",
            ha="center",
            va="bottom",
        )

    # 主图设置
    ax_main.set_ylabel("价格")
    ax_main.legend(loc="upper left", ncol=3, fontsize=9)
    ax_main.grid(True, linestyle="--", alpha=0.5)
    ax_main.tick_params(
        axis="x", labelbottom=False
    )  # 隐藏主图的X轴标签，由最下方的图显示

    # 在主图标题位置预留一个文本对象，用于后续显示交互数据
    # 使用fig.suptitle可以在整个画布上添加标题，位置更灵活
    info_text = fig.suptitle(
        "股票 K 线与指标分析\n(将鼠标悬停在图表上查看详细数据)", fontsize=16, y=0.98
    )

    # 3. --- 指标子图 (代码优化：使用循环创建) ---
    # 定义指标信息：(列名, Y轴标签, [绘图参数字典列表])
    indicator_specs = [
        ("sma_diff", "SMA差", [{"key": "sma_diff", "color": "black"}]),
        ("Volume", "成交量", [{"type": "bar"}]),
        (
            "macd",
            "MACD",
            [
                {"type": "bar", "key": "hist", "color": "grey", "alpha": 0.5},
                {"key": "macd", "color": "fuchsia", "label": "MACD"},
                {"key": "signal", "color": "blue", "label": "Signal"},
            ],
        ),
        ("rsi", "RSI", [{"key": "rsi", "color": "orange", "label": "RSI(14)"}]),
        (
            "kdj",
            "KDJ",
            [
                {"key": "kdj_k", "color": "blue", "label": "K"},
                {"key": "kdj_d", "color": "orange", "label": "D"},
                {"key": "kdj_j", "color": "green", "label": "J"},
            ],
        ),
        ("cci", "CCI", [{"key": "cci", "color": "brown", "label": "CCI(14)"}]),
        ("atr", "ATR", [{"key": "atr", "color": "purple", "label": "ATR(14)"}]),
        ("bbw", "BBW", [{"key": "bbw", "color": "black", "label": "布林带宽度"}]),
    ]

    for i, (name, ylabel, plots) in enumerate(indicator_specs):
        # 创建子图，并共享主图的X轴
        ax = fig.add_subplot(gs[i + 1], sharex=ax_main)
        all_axes.append(ax)

        # 根据配置绘制图形
        for plot_info in plots:
            plot_type = plot_info.get("type", "line")
            key = plot_info.get("key", name)

            if plot_type == "bar":
                if key == "Volume":
                    # 成交量柱状图颜色根据涨跌决定
                    colors = [
                        "red" if c >= o else "green"
                        for c, o in zip(df["Close"], df["Open"])
                    ]
                    ax.bar(df["x"], df[key], color=colors, alpha=0.7)
                else:  # MACD hist
                    ax.bar(
                        df["x"],
                        df[key],
                        color=plot_info.get("color", "grey"),
                        alpha=plot_info.get("alpha", 0.5),
                    )
            else:  # line plot
                ax.plot(
                    df["x"],
                    df[key],
                    color=plot_info.get("color"),
                    label=plot_info.get("label"),
                    linewidth=1.2,
                )

        # 添加水平线 (RSI, CCI)
        if name == "rsi":
            ax.axhline(70, color="gray", linestyle="--", linewidth=0.8)
            ax.axhline(30, color="gray", linestyle="--", linewidth=0.8)
        if name == "cci":
            ax.axhline(100, color="gray", linestyle="--", linewidth=0.8)
            ax.axhline(-100, color="gray", linestyle="--", linewidth=0.8)

        # 子图通用设置
        ax.set_ylabel(ylabel, fontsize=10)
        ax.grid(True, linestyle="--", alpha=0.5)
        if ax.get_legend_handles_labels()[0]:  # 如果有label，则显示图例
            ax.legend(loc="upper left", fontsize=8)

        # 除了最后一个指标图，都隐藏X轴标签
        if i < len(indicator_specs) - 1:
            ax.tick_params(axis="x", labelbottom=False)

    # 设置最下方图表的 X 轴刻度标签
    last_ax = all_axes[-1]
    tick_indices = np.linspace(0, len(df["x"]) - 1, 10, dtype=int)
    last_ax.set_xticks(df["x"][tick_indices])
    last_ax.set_xticklabels(
        df["Date"].dt.strftime("%Y-%m-%d")[tick_indices], rotation=30, ha="right"
    )
    last_ax.set_xlabel("日期", fontsize=12)

    # 4. --- 交互功能实现 ---

    # 创建一个列表，用于存放所有子图上的垂直线对象
    cursor_lines = [
        ax.axvline(x=df["x"].iloc[0], color="k", linewidth=0.8, linestyle="--")
        for ax in all_axes
    ]

    def on_mouse_move(event):
        # 检查鼠标事件是否发生在任何一个子图内
        if not event.inaxes:
            return

        # 获取鼠标的 x 坐标
        x_coord = event.xdata
        if x_coord is None:
            return

        # 找到数据中最接近鼠标 x 坐标的点的索引
        # 使用 argmin() 可以非常高效地找到最小值对应的索引
        idx = np.abs(df["x"].values - x_coord).argmin()

        # 获取该索引对应的数据行
        data_point = df.iloc[idx]

        # --- 更新所有子图上的垂直线位置 ---
        for line in cursor_lines:
            line.set_xdata([data_point["x"]])

        # --- 更新标题区域的文本信息 ---
        info = (
            f"日期: {data_point['Date'].strftime('%Y-%m-%d')}  "
            f"开: {data_point['Open']:.2f}  高: {data_point['High']:.2f}  "
            f"低: {data_point['Low']:.2f}  收: {data_point['Close']:.2f}  "
            f"量: {data_point['Volume']/10000:.2f}万\n"
            f"SMA差: {data_point['sma_diff']:.2f} | "
            f"MACD: {data_point['macd']:.2f} | "
            f"RSI: {data_point['rsi']:.2f} | "
            f"K: {data_point['kdj_k']:.2f} D: {data_point['kdj_d']:.2f} J: {data_point['kdj_j']:.2f} | "
            f"CCI: {data_point['cci']:.2f} | "
            f"ATR: {data_point['atr']:.2f} | "
            f"BBW: {data_point['bbw']:.3f}"
        )
        info_text.set_text(info)

        # 重新绘制画布以显示更新
        fig.canvas.draw_idle()

    # 将 on_mouse_move 函数连接到 'motion_notify_event' 事件
    fig.canvas.mpl_connect("motion_notify_event", on_mouse_move)

    # 5. --- 最终调整与显示 ---
    plt.subplots_adjust(
        top=0.92, bottom=0.08, left=0.05, right=0.98
    )  # 调整布局，为标题和标签留出空间
    plt.show()


# ---------- 主程序入口 (与原代码基本相同) ----------
if __name__ == "__main__":
    # 读取数据
    # 请确保CSV文件与脚本在同一目录下的 '股票' 文件夹中，或使用绝对路径
    try:
        file_path = os.path.join(os.path.dirname(__file__), "etf\\512690酒.csv")
        print(file_path)
        df = pd.read_csv(file_path, parse_dates=["日期"])
    except FileNotFoundError:
        print(f"错误：无法找到文件。")
        # 为方便演示，若找不到文件则生成模拟数据
        print("正在生成模拟数据进行演示...")
        dates = pd.to_datetime(pd.date_range(end=pd.Timestamp.now(), periods=200).date)
        data = {
            "日期": dates,
            "开盘": np.random.uniform(10, 11, 200).cumsum() + 100,
            "收盘": np.random.uniform(-0.5, 0.5, 200).cumsum() + 105,
            "最高": np.random.uniform(0, 0.5, 200)
            + np.maximum(105, np.random.uniform(-0.5, 0.5, 200).cumsum() + 105),
            "最低": np.random.uniform(-0.5, 0, 200)
            + np.minimum(105, np.random.uniform(-0.5, 0.5, 200).cumsum() + 105),
            "成交量": np.random.randint(100000, 1000000, 200),
        }
        df = pd.DataFrame(data)

    df.rename(
        columns={
            "日期": "Date",
            "开盘": "Open",
            "最高": "High",
            "最低": "Low",
            "收盘": "Close",
            "成交量": "Volume",
        },
        inplace=True,
    )

    # 计算均线与指标
    df["sma_short"] = df["Close"].rolling(window=2).mean()
    df["sma_long"] = df["Close"].rolling(window=22).mean()
    df["sma_diff"] = df["sma_short"] - df["sma_long"]
    df["macd"], df["signal"], df["hist"] = compute_macd(df)
    df["rsi"] = compute_rsi(df)
    df["kdj_k"], df["kdj_d"], df["kdj_j"] = compute_kdj(df)
    df["cci"] = compute_cci(df)
    df["atr"] = compute_atr(df)

    # 布林带
    df["boll_mid"] = df["Close"].rolling(20).mean()
    df["boll_std"] = df["Close"].rolling(20).std()
    df["boll_upper"] = df["boll_mid"] + 2 * df["boll_std"]
    df["boll_lower"] = df["boll_mid"] - 2 * df["boll_std"]
    df["bbw"] = compute_bbw(df)

    # 唐奇安通道
    n_donchian = 20
    df["donchian_upper"] = df["High"].rolling(n_donchian).max()
    df["donchian_lower"] = df["Low"].rolling(n_donchian).min()
    df["donchian_mid"] = (df["donchian_upper"] + df["donchian_lower"]) / 2

    # 清理包含NaN的数据行，并重置索引
    df = df.dropna().reset_index(drop=True)
    # 为绘图和索引创建 'x' 轴
    df["x"] = df.index

    # 找出MACD买卖点
    buy_idx, sell_idx = find_macd_cross(df["macd"].values, df["signal"].values)

    # 选择要绘制的数据范围（例如，最近100条数据）
    df_plot = df.iloc[-100:].copy()

    # 将全局的买卖点索引转换为局部索引 (相对于 df_plot)
    start_idx = df.index.get_loc(df_plot.index[0])
    buy_idx_local = [
        i - start_idx for i in buy_idx if start_idx <= i < start_idx + len(df_plot)
    ]
    sell_idx_local = [
        i - start_idx for i in sell_idx if start_idx <= i < start_idx + len(df_plot)
    ]

    # 再次重置索引，确保 df_plot 的索引从0开始，与 'x' 列对应
    df_plot.reset_index(drop=True, inplace=True)
    df_plot["x"] = df_plot.index

    # 调用新的交互式绘图函数
    plot_stock_with_interactive_indicators(df_plot, buy_idx_local, sell_idx_local)
