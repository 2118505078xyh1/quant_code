import pandas as pd
import numpy as np
from typing import Dict, Any


def calculate_performance_metrics(code: str, value_df: pd.DataFrame, start_value: int, strategy_name: str, risk_free_rate_annual: float = 0.0) -> Dict[str, Any]:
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
    num_years = (end_date - start_date).days / 365.25
    total_return = (end_value / start_value) - 1
    cagr = ((1 + total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0  # Compound Annual Growth Rate 复合年增长率,年化收益率
    bench_return = (bench_values.iloc[-1] / start_value) - 1
    bench_cagr = ((1 + bench_return) ** (1 / num_years)) - 1 if num_years > 0 else 0
    # --- 3. 计算风险指标 ---
    # 最大回撤
    rolling_max = total_values.cummax()
    drawdown = (total_values - rolling_max) / rolling_max
    max_drawdown = drawdown.min()
    # 夏普比率
    daily_returns = total_values.pct_change().dropna()
    # risk_free_rate_annual = 0  # 无风险利率
    risk_free_rate_daily = (1 + risk_free_rate_annual) ** (1 / 252) - 1
    sharpe_ratio = ((daily_returns.mean() - risk_free_rate_daily) / daily_returns.std(ddof=1)) * np.sqrt(252) if daily_returns.std() != 0 else 0.0
    # 卡玛比率
    calmar_ratio = cagr / abs(max_drawdown) if max_drawdown != 0 else 0.0
    # --- 4. 计算交易统计 (向量化方法) ---
    mask = (df["state"] == "Sell") | (df["state"] == "Hold at last")
    trades_pnls = df.loc[mask, "net_pnl"]
    if not trades_pnls.empty:
        p_list = trades_pnls.loc[trades_pnls > 0]
        l_list = trades_pnls.loc[trades_pnls < 0]
        average_loss = l_list.mean() if not l_list.empty else 0
        average_profit = p_list.mean() if not p_list.empty else 0
        pl_ratio = abs(average_profit / average_loss) if average_loss != 0 else 0
        # print(pl_ratio, average_loss, average_profit)
        num_trades = len(trades_pnls)
        win_ratio = len(p_list) / num_trades if num_trades != 0 else 0
    else:
        pl_ratio, win_ratio, num_trades = 0.0, 0.0, 0
    trade_frequency = num_trades / num_years  # 交易频率(Trade Frequency)
    # --- 5. 组装并返回原始数值字典,返回的字典包含的是浮点数和整数 ---
    metrics = {
        "code": code,
        "strategy_name": strategy_name,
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
    dict_score = score_strategy(metrics)
    dict_all = {**metrics, **dict_score}
    return dict_all


def format_metrics_as_string(metrics: Dict[str, Any]) -> str:
    """
    将包含性能指标的字典格式化为漂亮的、可读的字符串。
    这个函数只负责展示，不负责计算。
    """
    if not metrics:
        return "没有指标展示."
    # 使用 .get(key, default_value) 来安全地获取值
    s = []
    s.append(f"\n{'='*25} 回测结果及分析 {'='*25}")
    s.append(f"Strategy: {metrics.get('strategy_name', 'N/A')} on Code: {metrics.get('code', 'N/A')}")
    s.append(f"Period: {metrics.get('start_date', 'N/A')} to {metrics.get('end_date', 'N/A')} ({metrics.get('duration_years', 0):.2f} years)")
    s.append("-" * 75)
    s.append(f"Start Value: {metrics.get('start_value', 0):>15,.2f} | End Value: {metrics.get('end_value', 0):>18,.2f}")
    s.append("-" * 75)
    s.append(f"                  | {'Strategy':>15} | {'Benchmark':>15}")
    s.append(f"Total Return      | {metrics.get('total_return', 0):>15.2%} | {metrics.get('benchmark_return', 0):>15.2%}")
    s.append(f"CAGR              | {metrics.get('cagr', 0):>15.2%} | {metrics.get('benchmark_cagr', 0):>15.2%}")
    s.append("-" * 75)
    s.append("Risk & Trade Metrics:")
    s.append(f"  Max Drawdown    : {metrics.get('max_drawdown', 0):.2%}")
    s.append(f"  Sharpe Ratio    : {metrics.get('sharpe_ratio', 0):.2f}")
    s.append(f"  Calmar Ratio    : {metrics.get('calmar_ratio', 0):.2f}")
    s.append("-" * 75)
    s.append("Trading Statistics:")
    s.append(f"  Total Trades    : {metrics.get('num_trades', 0)}")
    s.append(f"  Win Rate        : {metrics.get('win_ratio', 0):.2%}")
    s.append(f"  Profit/Loss Ratio : {metrics.get('pl_ratio', 0):.2f}")
    s.append(f"  Trade Frequency : {metrics.get('trade_frequency', 0):.2f} trades/year")
    s.append("=" * 75)
    return "\n".join(s)


def score_strategy(dict_all: dict) -> dict:
    cagr_str = dict_all.get("cagr", "")
    cagr = float(cagr_str.strip("%")) / 100 if isinstance(cagr_str, str) and cagr_str.endswith("%") else 0  # 转为小数，如 0.0401
    max_drawdown_str = dict_all.get("max_drawdown", "")
    max_drawdown = float(max_drawdown_str.strip("%")) / 100 if isinstance(max_drawdown_str, str) and max_drawdown_str.endswith("%") else 0
    sharpe = float(dict_all.get("sharpe_ratio", "0"))
    calmar = float(dict_all.get("calmar_ratio", "0"))
    # 各项分数计算（大于满分线时设为满分）
    cagr_score = round(min(cagr / 0.2, 1.0) * 100, 2)
    sharpe_score = round(min(sharpe / 2, 1.0) * 100, 2)
    calmar_score = round(min(calmar / 3, 1.0) * 100, 2)
    maxdd_score = round(max(0, (0.3 - abs(max_drawdown)) / 0.3) * 100, 2)
    average_score = round((cagr_score + sharpe_score + calmar_score + maxdd_score) / 4, 2)
    dict_score = {"cagr_score": f"{cagr_score}", "sharpe_score": f"{sharpe}", "calmar_score": f"{calmar_score}", "maxdd_score": f"{maxdd_score}", "average_score": f"{average_score:.2f}"}
    return dict_score


def get_his_list(big_df: pd.DataFrame) -> pd.Series:
    need_df = big_df[(big_df["state"] != "") | ((big_df["hold_position"].iloc[-1] > 0) & (big_df.index == big_df.index[-1]))].copy().reset_index()
    need_df["his"] = ""
    need_df.loc[need_df["state"] == "Buy", "his"] = (
        need_df["date"].astype(str)
        + ":"
        + "Buy "
        + need_df["hold_position"].astype(str)
        + "股@ "
        + need_df["open"].astype(str)
        + ",手续费 "
        + need_df["comm"].round(2).astype(str)
        + ",收盘后净值 "
        + need_df["total_value"].round(2).astype(str)
    )
    need_df.loc[need_df["state"] == "Sell", "his"] = (
        need_df["date"].astype(str)
        + ":"
        + need_df["state"]
        + " "
        + need_df["hold_position"].shift(1).round(0).astype(str)
        + " 股@ "
        + need_df["open"].astype(str)
        + ",手续费 "
        + need_df["comm"].round(2).astype(str)
        + ",清仓后净值 "
        + need_df["total_value"].round(2).astype(str)
        + ",净盈亏 "
        + need_df["net_pnl"].round(2).astype(str)
    )
    need_df.loc[need_df["state"] == "", "his"] = (
        need_df["date"].astype(str)
        + ":Hold"
        + " "
        + need_df["hold_position"].astype(str)
        + " 股@ "
        + need_df["close"].astype(str)
        + ",期末总资金 "
        + need_df["total_value"].round(2).astype(str)
        + ",净盈亏 "
        + need_df["net_pnl"].round(2).astype(str)
    )
    return need_df["his"]
