# plot html
import jinja2
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np


def plot_results(value_df: pd.DataFrame, title_str: str):
    """绘制净值曲线和回撤"""
    if value_df.empty:
        raise ValueError("输入的pd.DataFrame为空")
    plt.style.use("seaborn-v0_8-whitegrid")
    try:
        plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
    except:
        plt.rcParams["font.sans-serif"] = ["SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    value_df = value_df[["date", "value", "bench_value"]]
    value_df["date"] = pd.to_datetime(value_df["date"])
    value_df.set_index("date", inplace=True)
    rolling_max = value_df["value"].cummax()
    drawdown = (value_df["value"] - rolling_max) / rolling_max
    fig, (ax1, ax2) = plt.subplots(
        2, 1, sharex=True, figsize=(10, 6), gridspec_kw={"height_ratios": [5, 1]}
    )
    ax1.plot(value_df.index, value_df["value"], label="策略净值", color="red")
    ax1.plot(value_df.index, value_df["bench_value"], label="基准净值", color="b")
    ax1.set_title(title_str, fontsize=16)
    ax1.set_ylabel("资产净值")
    ax1.legend()
    ax2.fill_between(drawdown.index, drawdown, 0, color="indianred", alpha=0.5)
    ax2.set_title("回撤曲线", fontsize=16)
    ax2.set_ylabel("回撤比例")
    ax2.set_xlabel("日期")
    ax2.yaxis.set_major_formatter(plt.FuncFormatter("{:.0%}".format))
    plt.tight_layout()
    plt.show()


def generate_html_report(html_path: str, history_logs: list, dict_all: dict):
    """结果生成html文件"""
    logs = history_logs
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
            <tr><td>年化收益率(CAGR)</td><td>{cagr:.2%}</td></tr>
            <tr><td>最大回撤(Max Drawdown)</td><td>{max_drawdown:.2%}</td></tr>    
            <tr><td>夏普比率(Sharpe)</td><td>{sharpe_ratio:.2f}</td></tr>
            <tr><td>卡玛比率(Calmar)</td><td>{calmar_ratio:.2f}</td></tr>
            <tr><td>盈亏比</td><td>{pl_ratio:.2f}</td></tr>  
            <tr><td>胜率</td><td>{win_ratio:.2%}</td></tr>
        </table>
        <h2>交易日志</h2>
        <div class="log">{'<br>'.join(logs)}</div>
    </body>
    </html>
    """

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    # print(f"回测报告已保存到: {self.html_path}")


def print_results(value_df: pd.DataFrame, title_str: str) -> dict:
    """打印最终的回测结果和性能指标"""
    start_value = value_df["value"].iloc[0]
    end_value = value_df["value"].iloc[-1]
    end_bench_value = value_df["bench_value"].iloc[-1]
    pnl_comm = end_value - start_value  # 净盈亏
    start_date = value_df.iloc[0]["date"]
    end_date = value_df.iloc[-1]["date"]
    num_days = (end_date - start_date).days
    num_years = num_days / 365.25
    total_return = (end_value / start_value) - 1
    cagr = (
        ((1 + total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0
    )  # Compound Annual Growth Rate 复合年增长率,年化收益率
    bench_total_return = (end_bench_value / start_value) - 1
    bench_cagr = (
        ((1 + bench_total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0
    )
    excess_cagr = cagr - bench_cagr
    rolling_max = value_df["value"].cummax()
    drawdown = (value_df["value"] - rolling_max) / rolling_max
    max_drawdown = drawdown.min()
    daily_returns = value_df["value"].pct_change().dropna()
    sharpe_ratio = (
        (daily_returns.mean() / daily_returns.std(ddof=1)) * np.sqrt(252)
        if daily_returns.std() != 0
        else 0
    )
    calmar_ratio = -cagr / max_drawdown if max_drawdown != 0 else 0
    pl_list = value_df["net_pnl"]
    p_list = []
    l_list = []
    zero_list = []
    trades_times = 0
    for i in range(len(pl_list)):
        if value_df["state"].iloc[i] == "Sell" or i == len(pl_list) - 1:
            trades_times += 1
            if pl_list[i] > 0:
                p_list.append(pl_list[i])
            elif pl_list[i] < 0:
                l_list.append(pl_list[i])
            else:
                zero_list.append(pl_list[i])
    p_times = len(p_list)
    l_times = len(l_list)
    zero_times = len(zero_list)
    win_ratio = len(p_list) / (trades_times) if trades_times != 0 else 0
    average_l = -sum(l_list) / l_times if l_times != 0 else 0
    pl_ratio = (
        ((sum(p_list) / p_times if p_times != 0 else 0) / average_l)
        if average_l != 0
        else 0
    )
    trade_frequency = trades_times / num_years  # 交易频率(Trade Frequency)
    print(f"\n{'='*20}回测结果及分析{'='*20}")
    print(f"策略名字: {title_str}")
    print(
        f"回测周期: {start_date.strftime('%Y-%m-%d')} --- {end_date.strftime('%Y-%m-%d')}"
    )
    print(f"初始总资金: {start_value:.2f}\t\t最终总资金: {end_value:.2f}")
    print(f"净盈亏: {pnl_comm:.2f}\t")
    print(f"总收益率: {total_return:.2%}\t\t年化收益率(CAGR): {cagr:.2%}")
    print(f"基准总收益率: {bench_total_return:.2%}\t\t基准年化收益率: {bench_cagr:.2%}")
    print(f"超额年化收益率: {excess_cagr:.2%}\t\t最大回撤(max_dd): {max_drawdown:.2%}")
    print(
        f"夏普比率(sharpe): {sharpe_ratio:.2f}\t\t卡玛比率(calmar): {calmar_ratio:.2f}"
    )
    print(f"盈亏比(pl_ratio): {pl_ratio:.2f}\t\t胜率(win_ratio): {win_ratio:.2%}")
    print(f"交易次数: {trades_times}\t\t\t交易频率: {trade_frequency:.2f}次")
    dict_all = {
        "cagr": f"{cagr:.5f}",
        "max_drawdown": f"{max_drawdown:.5f}",
        "sharpe_ratio": f"{sharpe_ratio:.2f}",
        "calmar_ratio": f"{calmar_ratio:.2f}",
        "pl_ratio": f"{pl_ratio:.2f}",
        "win_ratio": f"{win_ratio:.5f}",
    }
    return dict_all


def score_strategy(dict_all: dict):
    cagr = float(dict_all.get("cagr", ""))
    max_drawdown = float(dict_all.get("cagr", ""))
    sharpe = float(dict_all.get("sharpe_ratio", "0"))
    calmar = float(dict_all.get("calmar_ratio", "0"))

    max_dd = abs(max_drawdown)
    # 各项分数计算（大于满分线时设为满分）
    cagr_score = round(min(cagr / 0.2, 1.0) * 100, 2)
    sharpe_score = round(min(sharpe / 2, 1.0) * 100, 2)
    calmar_score = round(min(calmar / 3, 1.0) * 100, 2)
    maxdd_score = round(max(0, 1 - abs(max_dd)) * 100, 2)
    total_score = round(cagr_score + sharpe_score + calmar_score + maxdd_score, 2)
    print(f"策略得分: {total_score}分")
    return [total_score, cagr_score, sharpe_score, calmar_score, maxdd_score]


if __name__ == "__main__":
    plot_results(value_curve, title_str)
    generate_html_report(html_path, history_logs, df)
