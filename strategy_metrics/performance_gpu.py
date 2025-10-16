import cupy as cp
import pandas as pd
from typing import Dict, Any


def calculate_performance_metrics_cupy(
    code: str, value_df: pd.DataFrame, start_value: float, strategy_name: str, strategy_params: Dict, risk_free_rate_annual: float = 0.0
) -> Dict[str, Any]:
    """
    【GPU版本】使用 CuPy 计算详细的回测性能指标。
    要求：已安装 CuPy 并且有可用的 NVIDIA GPU。
    """
    # --- 0. 输入验证和准备 (CPU) ---
    if value_df.empty or len(value_df) < 2:
        print(f"警告: DataFrame for {code} 是空的或者只有很少行, 不能计算性能指标.")
        return {}
    # --- 1. 提取核心数据 (CPU & GPU) ---
    # CPU上的元数据
    dates = value_df["date"]
    start_date = dates.iloc[0]
    end_date = dates.iloc[-1]
    # 将计算密集型数据传输到GPU
    total_values_cp = cp.asarray(value_df["total_value"].values, dtype=cp.float64)
    bench_values_cp = cp.asarray(value_df["bench_value"].values, dtype=cp.float64)
    # 从GPU获取首尾值（也可以直接从DataFrame获取，但这样保持数据源一致）
    end_value = float(total_values_cp[-1].get())
    bench_end_value = float(bench_values_cp[-1].get())
    # --- 2. 计算整体收益指标 (在CPU, 因为是标量计算) ---
    num_years = (end_date - start_date).days / 365.25
    total_return = (end_value / start_value) - 1
    cagr = ((1 + total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0.0
    bench_return = (bench_end_value / start_value) - 1
    bench_cagr = ((1 + bench_return) ** (1 / num_years)) - 1 if num_years > 0 else 0.0

    # --- 3. 计算风险指标 (GPU) ---
    # 最大回撤
    def _cummax_cp(arr):
        result = cp.empty_like(arr)
        max_val = arr[0]
        result[0] = max_val
        for i in range(1, len(arr)):
            max_val = cp.maximum(max_val, arr[i])
            result[i] = max_val
        return result

    rolling_max_cp = _cummax_cp(total_values_cp)
    drawdown_cp = (total_values_cp - rolling_max_cp) / rolling_max_cp
    # 将结果从GPU传回CPU
    max_drawdown = float(drawdown_cp.min().get())
    # 夏普比率 在GPU上计算日收益率 (等同于 pct_change)
    daily_returns_cp = (total_values_cp[1:] / total_values_cp[:-1]) - 1
    risk_free_rate_daily = (1 + risk_free_rate_annual) ** (1 / 252) - 1
    sharpe_ratio_gpu = (daily_returns_cp.mean() - risk_free_rate_daily) / (daily_returns_cp.std(ddof=1) + 1e-10) * cp.sqrt(252)
    sharpe_ratio = float(sharpe_ratio_gpu.get())
    # 卡玛比率 (CPU计算)
    calmar_ratio = cagr / abs(max_drawdown) if max_drawdown != 0 else 0.0
    # --- 4. 计算交易统计 (CPU筛选, GPU计算) ---
    mask = value_df["state"].isin(["Sell", "Hold_last"])
    trades_pnls_pd = value_df.loc[mask, "net_pnl"]
    # 将交易盈亏数据传到GPU进行计算
    trades_pnls_cp = cp.asarray(trades_pnls_pd.values, dtype=cp.float64)
    p_list_cp = trades_pnls_cp[trades_pnls_cp > 0]
    l_list_cp = trades_pnls_cp[trades_pnls_cp < 0]
    average_profit = float(p_list_cp.mean().get()) if p_list_cp.size > 0 else 0.0
    average_loss = float(l_list_cp.mean().get()) if l_list_cp.size > 0 else 0.0
    pl_ratio = abs(average_profit / average_loss) if average_loss != 0 else 0.0
    num_trades = len(trades_pnls_cp)
    win_ratio = len(p_list_cp) / num_trades if num_trades != 0 else 0.0
    trade_frequency = num_trades / num_years if num_years > 0 else 0.0
    # --- 5. 组装并返回结果字典 (CPU) ---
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
