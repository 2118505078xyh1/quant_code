# plot html
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np
import os


def plot_performance(value_df: pd.DataFrame, title_str: str, save_path: str = ""):
    """绘制策略的净值曲线和回撤曲线。"""
    if value_df.empty:
        raise ValueError("输入的pd.DataFrame为空")
    # --- 1. 数据准备 ---
    # 复制数据，并将 'date' 设为索引
    plot_df = value_df.copy()
    plot_df["date"] = pd.to_datetime(plot_df["date"])
    plot_df.set_index("date", inplace=True)
    # 计算回撤
    plot_df["rolling_max"] = plot_df["total_value"].cummax()  # cumulative maximum
    plot_df["drawdown"] = (plot_df["total_value"] - plot_df["rolling_max"]) / plot_df["rolling_max"]
    plot_df.rename(columns={"total_value": "策略净值", "bench_value": "基准净值"}, inplace=True)
    # --- 2. 绘图设置 ---
    plt.style.use("seaborn-v0_8-whitegrid")
    # 设置matplotlib的中文字体以正确显示图例和标题
    try:
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
    except:
        try:
            plt.rcParams["font.sans-serif"] = ["SimHei"]
        except:
            print("警告: 中文字体没有找到")
    plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示问题
    # 创建子图
    fig, (ax1, ax2) = plt.subplots(
        2,
        1,
        sharex=True,  # 共享X轴 (日期轴)
        figsize=(12, 8),
        gridspec_kw={"height_ratios": [3, 1]},  # gridspec_kw 用于控制子图的高度比例,净值曲线占3/4，回撤曲线占1/4
    )
    fig.suptitle(title_str, fontsize=16)  # 使用 fig.suptitle 设置总标题
    # --- 3. 绘制净值曲线 (ax1) ---
    plot_df[["策略净值", "基准净值"]].plot(ax=ax1, color={"策略净值": "red", "基准净值": "blue"}, grid=True)
    ax1.set_ylabel("资产净值")
    ax1.set_title("净值曲线", fontsize=12)
    # --- 4. 绘制回撤曲线 (ax2) ---
    plot_df["drawdown"].plot(ax=ax2, kind="area", color="indianred", alpha=0.5, grid=True)  # 使用面积图填充回撤区域
    ax2.set_ylabel("回撤")
    ax2.set_title("回撤曲线", fontsize=12)
    ax2.set_xlabel("日期")
    # 格式化Y轴为百分比
    formatter = mticker.FuncFormatter(lambda y, _: f"{y:.0%}")
    ax2.yaxis.set_major_formatter(formatter)
    # --- 5. 显示与保存 ---
    plt.tight_layout(rect=(0, 0, 1, 0.96))  # 调整布局以适应总标题
    if save_path:  # 确保目录存在
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        plt.savefig(save_path, dpi=300)
        print(f"绘图保存至 {save_path}")
    plt.show()


def print_results(value_df: pd.DataFrame, start_value: int, title_str: str) -> dict:
    """打印最终的回测结果和性能指标"""
    total_values = value_df["total_value"]
    bench_values = value_df["bench_value"]
    dates = value_df["date"]
    end_value = total_values.iloc[-1]
    end_bench_value = bench_values.iloc[-1]
    pnl_comm = end_value - start_value  # 净盈亏
    start_date = dates.iloc[0]
    end_date = dates.iloc[-1]
    num_days = (end_date - start_date).days
    num_years = num_days / 365.25
    total_return = (end_value / start_value) - 1
    cagr = ((1 + total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0  # Compound Annual Growth Rate 复合年增长率,年化收益率
    bench_total_return = (end_bench_value / start_value) - 1
    bench_cagr = ((1 + bench_total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0
    excess_cagr = cagr - bench_cagr
    # --- 3. 计算风险指标 ---
    # 最大回撤
    rolling_max = total_values.cummax()
    drawdown = (total_values - rolling_max) / rolling_max
    max_drawdown = drawdown.min()
    # 夏普比率
    risk_free_rate_annual = 0  # 无风险利率
    daily_returns = total_values.pct_change().dropna()
    risk_free_rate_daily = (1 + risk_free_rate_annual) ** (1 / 252) - 1
    sharpe_ratio = ((daily_returns.mean() - risk_free_rate_daily) / daily_returns.std(ddof=1)) * np.sqrt(252) if daily_returns.std() != 0 else 0
    # 卡玛比率
    calmar_ratio = cagr / abs(max_drawdown) if max_drawdown != 0 else 0
    #
    pnls = value_df["net_pnl"]
    is_sell = value_df["state"] == "Sell"
    is_last_day = value_df.index == value_df.index[-1]
    has_position_last_day = value_df["hold_position"].iloc[-1] > 0
    mask_sell_or_last = is_sell | (is_last_day & has_position_last_day)
    trades_pnls = pnls[mask_sell_or_last]
    p_list = trades_pnls[trades_pnls > 0]
    l_list = trades_pnls[trades_pnls < 0]
    p_times = len(p_list)
    l_times = len(l_list)
    trades_times = len(trades_pnls)
    win_ratio = len(p_list) / (trades_times) if trades_times != 0 else 0
    average_l = -sum(l_list) / l_times if l_times != 0 else 0
    pl_ratio = ((sum(p_list) / p_times if p_times != 0 else 0) / average_l) if average_l != 0 else 0
    trade_frequency = trades_times / num_years  # 交易频率(Trade Frequency)
    print(f"\n{'='*20}回测结果及分析{'='*20}")
    print(f"策略名字: {title_str}\t\t回测周期: {start_date.strftime('%Y-%m-%d')} --- {end_date.strftime('%Y-%m-%d')}")
    print(f"初始总资金: {start_value:.2f}\t\t最终总资金: {end_value:.2f}\t\t净盈亏: {pnl_comm:.2f}\t")
    print(f"总收益率: {total_return:.2%}\t\t年化收益率(CAGR): {cagr:.2%}")
    print(f"基准总收益率: {bench_total_return:.2%}\t\t基准年化收益率: {bench_cagr:.2%}\t\t超额年化收益率: {excess_cagr:.2%}")
    print(f"夏普比率(sharpe): {sharpe_ratio:.2f}\t\t卡玛比率(calmar): {calmar_ratio:.2f}\t\t最大回撤(max_dd): {max_drawdown:.2%}")
    print(f"盈亏比(pl_ratio): {pl_ratio:.2f}\t\t胜率(win_ratio): {win_ratio:.2%}")
    print(f"交易次数: {trades_times}\t\t\t交易频率: {trade_frequency:.2f}次")
    dict_all = {
        "cagr": f"{cagr:.2%}",
        "max_drawdown": f"{max_drawdown:.2%}",
        "sharpe_ratio": f"{sharpe_ratio:.2f}",
        "calmar_ratio": f"{calmar_ratio:.2f}",
        "pl_ratio": f"{pl_ratio:.2f}",
        "win_ratio": f"{win_ratio:.2%}",
    }
    return dict_all


def generate_html_report(html_path: str, history_df: pd.DataFrame, dict_all: dict):
    """结果生成html文件"""
    history_df = history_df[history_df["history_log"] != ""]
    history_df["all_log"] = history_df["date"].dt.date.astype(str) + history_df["history_log"]
    logs = history_df["all_log"].to_numpy()
    cagr = dict_all.get("cagr", "")
    max_drawdown = dict_all.get("max_drawdown", "")
    sharpe_ratio = dict_all.get("sharpe_ratio", "")
    calmar_ratio = dict_all.get("calmar_ratio", "")
    pl_ratio = dict_all.get("pl_ratior", "")
    win_ratio = dict_all.get("win_ratio", "")
    html_content = f"""
    <html>
    <head>
        <meta charset="UTF-8">
        <title>回测报告</title>
        <style>
            body {{ font-family: Arial, sans-serif; padding: 20px; }}
            h1 {{ color: #2c3e50; }}
            table {{ border-collapse: collapse; width: 60%; margin-bottom: 30px; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: center; }}
            th {{ background-color: #3498db; color: white; }}
            .log {{ white-space: pre-wrap; background: #f5f5f5; padding: 10px; border: 1px solid #ddd; max-height: 300px; overflow-y: scroll; }}
        </style>
    </head>
    <body>
        <h1>策略回测报告</h1>
        <table>
            <tr><th>指标</th><th>数值</th></tr>
            <tr><td>年化收益率(CAGR)</td><td>{cagr}</td></tr>
            <tr><td>最大回撤(Max Drawdown)</td><td>{max_drawdown}</td></tr>    
            <tr><td>夏普比率(Sharpe)</td><td>{sharpe_ratio}</td></tr>
            <tr><td>卡玛比率(Calmar)</td><td>{calmar_ratio}</td></tr>
            <tr><td>盈亏比</td><td>{pl_ratio}</td></tr>  
            <tr><td>胜率</td><td>{win_ratio}</td></tr>
        </table>
        <h2>交易日志</h2>
        <div class="log">{'<br>'.join(logs)}</div>
    </body>
    </html>
    """
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        print(f"回测报告保存至 {html_path}")


def score_strategy(dict_all: dict):
    cagr_str = dict_all.get("cagr", "")
    cagr = float(cagr_str.strip("%")) / 100 if isinstance(cagr_str, str) and cagr_str.endswith("%") else 0  # 转为小数，如 0.0401
    max_drawdown_str = dict_all.get("cagr", "")
    max_drawdown = float(max_drawdown_str.strip("%")) / 100 if isinstance(max_drawdown_str, str) and max_drawdown_str.endswith("%") else 0
    sharpe = float(dict_all.get("sharpe_ratio", "0"))
    calmar = float(dict_all.get("calmar_ratio", "0"))
    # 各项分数计算（大于满分线时设为满分）
    cagr_score = round(min(cagr / 0.2, 1.0) * 100, 2)
    sharpe_score = round(min(sharpe / 2, 1.0) * 100, 2)
    calmar_score = round(min(calmar / 3, 1.0) * 100, 2)
    maxdd_score = round(max(0, 1 - max_drawdown) * 100, 2)
    total_score = round(cagr_score + sharpe_score + calmar_score + maxdd_score, 2)
    print(f"策略得分: {total_score}分")
    return [total_score, cagr_score, sharpe_score, calmar_score, maxdd_score]
