import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np
import os
from typing import Union
from pathlib import Path


def plot_performance(dates: np.array, strategy_values: np.array, bench_values: np.array, save_path: Union[Path, str], strategy_name: str):
    """绘制策略的净值曲线和回撤曲线。"""
    # --- 1. 数据准备 ---
    if len(strategy_values) < 2:
        raise ValueError(f"警告:strategy_values 是空的或者只有很少行, 不能计算性能指标.")
    if len(strategy_values) != len(bench_values) or len(dates) != len(strategy_values):
        raise ValueError("日期,策略净值与基准净值长度不一样")
    # 计算回撤
    rolling_max = np.maximum.accumulate(strategy_values)  # cumulative maximum
    drawdowns = (strategy_values - rolling_max) / rolling_max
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
        2, 1, sharex=True, figsize=(12, 8), gridspec_kw={"height_ratios": [3, 1]}
    )  # 共享X轴 (日期轴)  # gridspec_kw 用于控制子图的高度比例,净值曲线占3/4，回撤曲线占1/4
    title_str = "策略资产净值曲线" + strategy_name
    fig.suptitle(title_str, fontsize=16)  # 使用 fig.suptitle 设置总标题
    # --- 3. 绘制净值曲线 (ax1) ---
    ax1.plot(dates, strategy_values, color="red", label="Strategy")
    ax1.plot(dates, bench_values, color="blue", label="Benchmark")
    ax1.grid(True)
    ax1.legend()
    ax1.set_ylabel("资产净值")
    ax1.set_title("净值曲线", fontsize=12)
    # --- 4. 绘制回撤曲线 (ax2) ---
    ax2.fill_between(dates, drawdowns, 0, color="indianred", alpha=0.5, label="Drawdown")
    ax2.grid(True)
    ax2.legend()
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
