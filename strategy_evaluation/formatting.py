from typing import Dict, Any


# def format_metrics_as_string(metrics: Dict[str, Any]) -> str:
#     """
#     将包含性能指标的字典格式化为漂亮的、可读的字符串。
#     这个函数只负责展示，不负责计算。
def format_metrics_as_string(metrics: Dict[str, Any]) -> str:
    """
    将包含性能指标的字典格式化为可读字符串（每行多展示一些指标）。
    """
    if not metrics:
        return "没有指标展示."

    s = []
    s.append(f"\n{'='*30} 回测结果及分析 {'='*30}")
    s.append(f"Strategy: {metrics.get('strategy_name', 'N/A')} | Code: {metrics.get('code', 'N/A')}")
    s.append(f"Period: {metrics.get('start_date', 'N/A')} ~ {metrics.get('end_date', 'N/A')} " f"({metrics.get('duration_years', 0):.2f} years)")
    s.append(f"Start Value: {metrics.get('start_value', 0):,.2f} | " f"End Value: {metrics.get('end_value', 0):,.2f}")
    s.append("-" * 70)
    # 收益类
    s.append(f"{'Returns:':<15} |{'Strategy':>15} |{'Benchmark':>15} |{'Excess':>15}")
    rows = [("Total Return", "strategy_return", "bench_return", "excess_return", "%"), ("CAGR", "strategy_cagr", "bench_cagr", "excess_cagr", "%")]
    for name, s_key, b_key, e_key, fmt in rows:
        s.append(f"{name:<15} |{metrics.get(s_key,0):>15.2{fmt}} |" f"{metrics.get(b_key,0):>15.2{fmt}} |" f"{metrics.get(e_key,0):>15.2{fmt}} |")
    s.append("-" * 70)
    # 风险类
    s.append("Risk Metrics:")
    rows = [
        ("Volatility", "strategy_volatility", "bench_volatility", "excess_volatility", "%"),
        ("Max Drawdown", "strategy_max_dd", "bench_max_dd", "excess_max_dd", "%"),
        ("Calmar Ratio", "strategy_calmar", "bench_calmar", "excess_calmar", "f"),
        ("Sharpe Ratio", "strategy_sharpe", "bench_sharpe", "excess_sharpe", "f"),
    ]
    for name, s_key, b_key, e_key, fmt in rows:
        s.append(f"{name:<15} |{metrics.get(s_key,0):>15.2{fmt}} |" f"{metrics.get(b_key,0):>15.2{fmt}} |" f"{metrics.get(e_key,0):>15.2{fmt}} |")
    s.append(
        f"{'Sortino:':<11}{metrics.get('sortino_ratio',0):>3.2f} |"
        f"{'Alpha:':<11}{metrics.get('alpha',0):>3.2f} |"
        f"{'Beta:':<11}{metrics.get('beta',0):>3.2f} |"
    )
    s.append("-" * 70)
    # 交易类
    s.append("Trading Statistics:")
    s.append(
        f"{'Total Trades:':<13}{metrics.get('tot_trades',0):>6} |"
        f"{'Profit Trades:':<18}{metrics.get('profit_trades',0):>6} |"
        f"{'Loss Trades:':<13}{metrics.get('loss_trades',0):>6} |"
    )
    s.append(f"{'Win Rate:':<13}{metrics.get('win_ratio',0):>6.2%} |" f"{'Daily Win Rate:':<18}{metrics.get('daily_win_ratio',0):>6.2%} |")
    s.append(f"{'P/L Ratio:':<13}{metrics.get('pl_ratio',0):>6.2f} |" f"{'Trade Freq(/year):':<18}{metrics.get('trade_frequency',0):>6.2f} |")
    s.append("=" * 70)
    return "\n".join(s)
