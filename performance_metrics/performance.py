import pandas as pd
import numpy as np
from typing import Dict, Any


def calculate_performance_metrics(code: str, value_df: pd.DataFrame, start_value: int, strategy_name: str, strategy_params: Dict, risk_free_rate_annual: float = 0.0) -> Dict[str, Any]:
    """计算详细的回测性能指标，并返回一个包含原始数值的字典。"""
    # --- 0. 输入验证和准备 ---
    if value_df.empty or len(value_df) < 2:
        print(f"警告: DataFrame for {code} 是空的或者只有很少行, 不能计算性能指标.")
        return {}  # 返回空字典
    df = value_df.copy()
    # --- 1. 提取核心数据 ---
    total_values = df["total_value"]
    bench_values = df["bench_value"]
    dates = df["date"]
    # start_value = total_values.iloc[0]
    end_value = total_values.iloc[-1]
    start_date = dates.iloc[0]
    end_date = dates.iloc[-1]
    # --- 2. 计算整体收益指标 ---
    # num_years = (end_date - start_date).days / 365.25
    num_years = len(total_values) / 252
    total_return = (end_value / start_value) - 1
    cagr = ((1 + total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0  # Compound Annual Growth Rate 复合年增长率,年化收益率
    bench_return = (bench_values.iloc[-1] / start_value) - 1
    bench_cagr = ((1 + bench_return) ** (1 / num_years)) - 1 if num_years > 0 else 0
    # --- 3. 计算风险指标 ---
    # 最大回撤
    rolling_max = total_values.cummax()
    drawdown = (total_values - rolling_max) / rolling_max
    max_drawdown = drawdown.min()
    #     daily_returns_cp = (total_values_cp[1:] / total_values_cp[:-1]) - 1
    # risk_free_rate_daily = (1 + risk_free_rate_annual) ** (1 / 252) - 1
    # sharpe_ratio_gpu = (daily_returns_cp.mean() - risk_free_rate_daily) / (daily_returns_cp.std(ddof=1) + 1e-10) * cp.sqrt(252)
    # sharpe_ratio = float(sharpe_ratio_gpu.get())
    # 夏普比率
    # _ = s[1:].to_numpy() / s[:-1].to_numpy() - 1
    # _ = s[1:].reset_index(drop=True) / s[:-1].reset_index(drop=True) - 1
    # _ = s.pct_change().dropna()
    daily_returns = total_values[1:].to_numpy() / total_values[:-1].to_numpy() - 1
    # risk_free_rate_annual = 0  # 无风险利率
    risk_free_rate_daily = (1 + risk_free_rate_annual) ** (1 / 252) - 1
    sharpe_ratio = (daily_returns.mean() - risk_free_rate_daily) / (daily_returns.std(ddof=1) + 1e-10) * np.sqrt(252)
    # 卡玛比率
    calmar_ratio = cagr / (abs(max_drawdown) + 1e-10)
    # --- 4. 计算交易统计 (向量化方法) ---
    mask = df["state"].isin(["Sell", "Hold_last"])
    # pnls = df.loc[mask, "net_pnl"] series直接操作
    # profits = pnls[pnls > 0]  # 用方括号隐式直接筛选
    # profits = pnls.loc[pnls > 0] # 用 .loc 显式按布尔索引筛选,底层完全一样
    pnls = df.loc[mask, "net_pnl"].to_numpy()  # 转成 ndarray
    # 用向量化逻辑分类
    profits = pnls[pnls > 0]
    losses = pnls[pnls < 0]
    # 平均收益 / 平均亏损
    average_profit = profits.mean() if profits.size > 0 else 0
    average_loss = losses.mean() if losses.size > 0 else 0
    # 盈亏比（Profit-Loss Ratio）
    pl_ratio = abs(average_profit / average_loss) if average_loss != 0 else 0
    # 胜率
    num_trades = pnls.size
    win_ratio = profits.size / num_trades if num_trades > 0 else 0
    # 交易频率(Trade Frequency)
    trade_frequency = num_trades / num_years if num_years > 0 else 0
    # --- 5. 组装并返回原始数值字典,返回的字典包含的是浮点数和整数 ---
    metrics = {
        "code": code,
        "strategy_name": strategy_name,
        "strategy_params": strategy_params,
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d"),
        "duration_years": num_years,
        "start_value": start_value,
        "end_value": end_value,
        "total_return": total_return,
        "cagr": cagr,
        "benchmark_return": bench_return,
        "benchmark_cagr": bench_cagr,
        "max_drawdown": max_drawdown,
        "sharpe_ratio": sharpe_ratio,
        "calmar_ratio": calmar_ratio,
        "num_trades": num_trades,
        "win_ratio": win_ratio,
        "pl_ratio": pl_ratio,
        "trade_frequency": trade_frequency,
    }
    return metrics
