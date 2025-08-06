from ast import Index
import pandas as pd
import numpy as np
from typing import Dict, Any

EPSILON = 1e-10


def calcalate_returns():
    return {}


def calculate_performance_metrics(
    dates: np.array,
    strategy_values: np.array,
    bench_values: np.array,
    pnls: np.array,
    start_value: int,
    strategy_name: str,
    risk_free_rate_annual: float = 0.03,
    target_returns_annual: float = 0.03,
) -> Dict[str, Any]:
    """计算详细的回测性能指标，并返回一个包含原始数值的字典。"""
    if strategy_values.empty or len(strategy_values) < 2:
        raise ValueError(f"警告:strategy_values 是空的或者只有很少行, 不能计算性能指标.")
    if len(strategy_values) != len(bench_values):
        raise ValueError("策略净值与基准净值长度不一样")
    if not strategy_values.index.equals(bench_values.index):
        raise ValueError("策略净值与基准索引不一样")

    end_value = strategy_values[-1] * start_value
    start_date, end_date = dates[0], dates[-1]
    # print(strategy_values)
    # --- 年限 ---
    # num_years = len(strategy_values) / 252
    num_years = (end_date - start_date).days / 365.25
    # --- 收益类 ---
    # 总收益率
    strategy_returns_tot = end_value - 1
    bench_returns_tot = bench_values[-1] - 1
    excess_returns_tot = strategy_returns_tot - bench_returns_tot
    # Compound Annual Growth Rate 复合年增长率,年化收益率
    strategy_cagr = ((1 + strategy_returns_tot) ** (1 / num_years)) - 1 if num_years > 0 else 0
    bench_cagr = ((1 + bench_returns_tot) ** (1 / num_years)) - 1 if num_years > 0 else 0
    excess_cagr = strategy_cagr - bench_cagr
    # 每天收益率
    strategy_daily = strategy_values[1:].to_numpy() / strategy_values[:-1].to_numpy() - 1
    bench_daily = bench_values[1:].to_numpy() / bench_values[:-1].to_numpy() - 1
    excess_daily = strategy_daily - bench_daily
    # --- 风险类 ---
    # 波动率
    strategy_std = np.sqrt(np.sum((strategy_daily - strategy_daily.mean()) ** 2) / (len(strategy_daily) - 1))
    strategy_volatility = strategy_std * np.sqrt(252)
    bench_std = bench_daily.std(ddof=1)
    bench_volatility = bench_std * np.sqrt(252)
    excess_std = np.sqrt(np.sum((excess_daily - excess_daily.mean()) ** 2) / (len(excess_daily) - 1))
    excess_volatility = excess_std * np.sqrt(252)
    # 最大回撤
    rolling_max = np.maximum.accumulate(strategy_values)
    strategy_max_dd = ((strategy_values - rolling_max) / rolling_max).min()
    bench_rolling_max = np.maximum.accumulate(bench_values)
    bench_max_dd = ((bench_values - bench_rolling_max) / bench_rolling_max).min()
    excess_values_arr = (excess_daily + 1).cumprod()
    excess_rolling_max = np.maximum.accumulate(excess_values_arr)
    excess_max_dd = ((excess_values_arr - excess_rolling_max) / excess_rolling_max).min()
    # 卡玛比率
    strategy_calmar = strategy_cagr / (abs(strategy_max_dd) + EPSILON)
    bench_calmar = strategy_cagr / (abs(bench_max_dd) + EPSILON)
    excess_calmar = excess_cagr / (abs(excess_max_dd) + EPSILON)
    # 夏普比率
    # _ = s[1:].to_numpy() / s[:-1].to_numpy() - 1
    # _ = s[1:].reset_index(drop=True) / s[:-1].reset_index(drop=True) - 1
    # _ = s.pct_change().dropna()
    rf_daily = (1 + risk_free_rate_annual) ** (1 / 252) - 1
    strategy_sharpe = (strategy_daily.mean() - rf_daily) / (strategy_std + EPSILON) * np.sqrt(252)
    bench_sharpe = (bench_daily.mean() - rf_daily) / (bench_std + EPSILON) * np.sqrt(252)
    excess_sharpe = (excess_daily.mean()) / (excess_std + EPSILON) * np.sqrt(252)  # 超额夏普/信息比率(IR/information_ratio)
    # print(excess_sharpe, excess_daily)
    # 索提诺比率
    target_daily = (1 + target_returns_annual) ** (1 / 252) - 1
    downside_diff = np.minimum(strategy_daily - target_daily, 0)
    downside_std = np.sqrt((downside_diff**2).mean())
    sortino_ratio = (strategy_daily.mean() - target_daily) / (downside_std + EPSILON) * np.sqrt(252)
    # 夏普考虑整体波动风险
    # 超额夏普强调相对基准的表现
    # 索提诺只关注负面风险（下行风险）
    # beta, alpha
    cov_matrix = np.cov(strategy_daily, bench_daily)
    cov = cov_matrix[0, 1]  # 协方差
    var_bench = cov_matrix[1, 1]  # 基准方差
    beta = cov / (var_bench + EPSILON)
    # 计算 β（系统性风险）含义：策略收益对市场（基准）波动的敏感度。
    # β = 1 → 策略和基准同等波动
    # β > 1 → 策略比基准更“激进”，波动更大
    # β < 1 → 策略比基准更“稳健”，波动较小
    # β < 0 → 策略和基准走势相反（对冲属性）
    alpha = (strategy_cagr - risk_free_rate_annual) - beta * (bench_cagr - risk_free_rate_annual)
    # α 衡量的是 超额收益，即策略在考虑市场风险后，是否还能额外跑赢基准。
    # α > 0：说明策略有“选股能力”或超额回报。
    # α ≈ 0：说明策略收益主要来自市场 β 暴露，没有特别优势。
    # α < 0：说明策略表现劣于基准。
    # --- 交易类 ---
    profits, losses = pnls[pnls > 0], pnls[pnls < 0]
    # 平均收益 / 平均亏损  / 盈亏比（Profit-Loss Ratio）
    average_profit = profits.mean() if profits.size > 0 else 0
    average_loss = losses.mean() if losses.size > 0 else 0
    pl_ratio = abs(average_profit / average_loss) if average_loss != 0 else 0
    # 交易次数/胜率/每天胜率/交易频率(Trade Frequency)
    tot_trades = pnls.size
    win_ratio = profits.size / tot_trades if tot_trades > 0 else 0
    daily_win_ratio = (strategy_daily > 0).mean()
    trade_frequency = tot_trades / num_years if num_years > 0 else 0
    # --- 结果 ---
    metrics = {
        "strategy_name": strategy_name,
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d"),
        "duration_years": num_years,
        "start_value": start_value,
        "end_value": end_value,
        "strategy_return": strategy_returns_tot,
        "bench_return": bench_returns_tot,
        "strategy_cagr": strategy_cagr,
        "excess_return": excess_returns_tot,
        "bench_cagr": bench_cagr,
        "excess_cagr": excess_cagr,
        "strategy_volatility": strategy_volatility,
        "bench_volatility": bench_volatility,
        "excess_volatility": excess_volatility,
        "strategy_max_dd": strategy_max_dd,
        "bench_max_dd": bench_max_dd,
        "excess_max_dd": excess_max_dd,
        "strategy_calmar": strategy_calmar,
        "bench_calmar": bench_calmar,
        "excess_calmar": excess_calmar,
        "strategy_sharpe": strategy_sharpe,
        "bench_sharpe": bench_sharpe,
        "excess_sharpe": excess_sharpe,
        "sortino_ratio": sortino_ratio,
        "alpha": alpha,
        "beta": beta,
        "tot_trades": tot_trades,
        "profit_trades": profits.size,
        "loss_trades": losses.size,
        "win_ratio": win_ratio,
        "daily_win_ratio": daily_win_ratio,
        "pl_ratio": pl_ratio,
        "trade_frequency": trade_frequency,
    }

    return metrics
