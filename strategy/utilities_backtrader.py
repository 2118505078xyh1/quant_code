# plot html
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import os
from typing import Union
from pathlib import Path
from caculation_strategy import get_his_list


def plot_performance(value_df: pd.DataFrame, save_path: Union[Path, str], strategy_name: str):
    """绘制策略的净值曲线和回撤曲线。"""
    if value_df.empty:
        raise ValueError("输入的pd.DataFrame为空")
    # --- 1. 数据准备 ---
    # 复制数据，并将 'date' 设为索引
    plot_df = value_df[["date", "total_value", "bench_value"]].copy()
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
    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(12, 8), gridspec_kw={"height_ratios": [3, 1]})  # 共享X轴 (日期轴)  # gridspec_kw 用于控制子图的高度比例,净值曲线占3/4，回撤曲线占1/4
    title_str = "策略资产净值曲线" + strategy_name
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
        print(f"回测绘图已保存至png文件,位置 {save_path}")
    plt.show()


def generate_html_report(big_df: pd.DataFrame, html_path: Union[Path, str], strategy_name: str, dict_all: dict):
    """结果生成html文件"""
    his_array = get_his_list(big_df).to_numpy()
    history_df = big_df[["date", "history_log"]].copy()
    history_df = history_df[history_df["history_log"] != ""]
    history_df["all_log"] = history_df["date"].dt.date.astype(str) + history_df["history_log"]
    logs_arr = history_df["all_log"].to_numpy()
    cagr = dict_all.get("cagr", "")
    benchmark_cagr = dict_all.get("benchmark_cagr", "")
    max_drawdown = dict_all.get("max_drawdown", "")
    sharpe_ratio = dict_all.get("sharpe_ratio", "")
    calmar_ratio = dict_all.get("calmar_ratio", "")
    pl_ratio = dict_all.get("pl_ratio", "")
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
        <h1>策略回测报告{strategy_name}</h1>
        <table>
            <tr><th>指标</th><th>数值</th></tr>
            <tr><td>年化收益率(CAGR)</td><td>{cagr}</td></tr>
            <tr><td>基准年化收益率</td><td>{benchmark_cagr}</td></tr>
            <tr><td>最大回撤(Max Drawdown)</td><td>{max_drawdown}</td></tr>    
            <tr><td>夏普比率(Sharpe)</td><td>{sharpe_ratio}</td></tr>
            <tr><td>卡玛比率(Calmar)</td><td>{calmar_ratio}</td></tr>
            <tr><td>盈亏比</td><td>{pl_ratio}</td></tr>  
            <tr><td>胜率</td><td>{win_ratio}</td></tr>
        </table>
        <h2>交易日志</h2>
        <div class="log">{'<br>'.join(logs_arr)}{'<br>'.join(his_array)}</div>
    </body>
    </html>
    """
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        print(f"回测报告已保存至html文件,位置 {html_path}")
