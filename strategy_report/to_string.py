from typing import Dict, Any


def metrics_as_string(metrics: Dict[str, Any]) -> str:
    """
    将包含性能指标的字典格式化为可读字符串,只负责展示,不负责计算。
    """
    if not metrics:
        return "没有指标展示."
    # 17*4=68
    s = []
    s.append(f"\n{'='*26} 回测结果及分析 {'='*26}")
    s.append(f"策略名称: {metrics.get('strategy_name', None)} ")
    s.append(f"回测区间: {metrics.get('start_date', None)} ~ {metrics.get('end_date', None)} " f"({metrics.get('duration_years', 0):.2f} 年)")
    s.append(f"起始资金: {metrics.get('start_value', 0):,.2f} | " f"结束资金: {metrics.get('end_value', 0):,.2f}")

    # 收益类
    s.append(f'{"-" * 29} 收益表现 {"-" * 29}')
    s.append(f"{' '*6}指标{' '*6}|{' '*6}策略{' '*6}|{' '*6}基准{' '*6}|{' '*6}超额{' '*6}|")
    rows = [
        (f"{' '*4}总收益率{' '*4}", "strategy_return", "bench_return", "excess_return", "%"),
        (f"{' '*3}年化收益率{' '*3}", "strategy_cagr", "bench_cagr", "excess_cagr", "%"),
    ]
    for name, s_key, b_key, e_key, fmt in rows:
        s.append(f"{name}|{metrics.get(s_key,0):^16.2{fmt}}|" f"{metrics.get(b_key,0):^16.2{fmt}}|" f"{metrics.get(e_key,0):^16.2{fmt}}|")
    # 风险类
    s.append(f'{"-" * 29} 风险指标 {"-" * 29}')
    s.append(f"{' '*6}指标{' '*6}|{' '*6}策略{' '*6}|{' '*6}基准{' '*6}|{' '*6}超额{' '*6}|")
    rows = [
        (f"{' '*5}波动率{' '*5}", "strategy_volatility", "bench_volatility", "excess_volatility", "%"),
        (f"{' '*4}最大回撤{' '*4}", "strategy_max_dd", "bench_max_dd", "excess_max_dd", "%"),
        (f"{' '*3}Calmar比率{' '*3}", "strategy_calmar", "bench_calmar", "excess_calmar", "f"),
        (f"{' '*4}夏普比率{' '*4}", "strategy_sharpe", "bench_sharpe", "excess_sharpe", "f"),
    ]
    for name, s_key, b_key, e_key, fmt in rows:
        s.append(f"{name}|{metrics.get(s_key,0):^16.2{fmt}}|{metrics.get(b_key,0):^16.2{fmt}}|{metrics.get(e_key,0):^16.2{fmt}}|")
    s.append(f"{' '*2}Sortino比率{' '*3}|" f"{metrics.get('sortino_ratio',0):^16.2f}|{'-':^16}|{'-':^16}|")
    # 交易类
    s.append(f'{"-" * 29} 交易统计 {"-" * 29}')
    s.append(f"{' '*4}总交易数{' '*4}|{metrics.get('tot_trades',0):^16}|{' '*4}盈利笔数{' '*4}|{metrics.get('profit_trades',0):^16}|")
    s.append(f"{' '*4}亏损笔数{' '*4}|{metrics.get('loss_trades',0):^16}|{' '*6}胜率{' '*6}|{metrics.get('win_ratio',0):^16.2%}|")
    s.append(f"{' '*5}盈亏比{' '*5}|{metrics.get('pl_ratio',0):^16.2f}|{' '*3}年交易频率{' '*3}|{metrics.get('trade_frequency',0):^16.0f}|")
    s.append(f'{"-" * 29} 其他指标 {"-" * 29}')
    s.append(f"{' '*5}日胜率{' '*5}|{metrics.get('daily_win_ratio',0):^16.2%}|{' '*3}资金利用率{' '*3}|{metrics.get('equity_exposure',0):^16.2%}|")

    s.append(f"{' '*6}偏度{' '*6}|{metrics.get('skewness',0):^16.2f}|{' '*6}峰度{' '*6}|" f"{metrics.get('kurtosis',0):^15.2f} |")
    s.append(f"{'Alpha':^16}|" f"{metrics.get('alpha',0):^16.2f}|{'Beta':^16}|{metrics.get('beta',0):^16.2f}|")

    s.append("=" * 70)
    return "\n".join(s)
