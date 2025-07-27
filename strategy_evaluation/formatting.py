from typing import Dict, Any


# def format_metrics_as_string(metrics: Dict[str, Any]) -> str:
#     """
#     将包含性能指标的字典格式化为漂亮的、可读的字符串。
#     这个函数只负责展示，不负责计算。
#     """
#     if not metrics:
#         return "没有指标展示."
#     # 使用 .get(key, default_value) 来安全地获取值
#     s = []
#     s.append(f"\n{'='*29} 回测结果及分析 {'='*29}")
#     s.append(f"Strategy: {metrics.get('strategy_name', 'N/A')} on Code: {metrics.get('code', 'N/A')}")
#     s.append(f"Period: {metrics.get('start_date', 'N/A')} to {metrics.get('end_date', 'N/A')} ({metrics.get('duration_years', 0):.2f} years)")
#     s.append("-" * 75)
#     s.append(f"Start Value: {metrics.get('start_value', 0):>15,.2f} | End Value: {metrics.get('end_value', 0):>18,.2f}")
#     s.append("-" * 75)
#     s.append(f"                  | {'Strategy':>15} | {'Benchmark':>15}")
#     s.append(f"Total Return      | {metrics.get('total_return', 0):>15.2%} | {metrics.get('benchmark_return', 0):>15.2%}")
#     s.append(f"CAGR              | {metrics.get('cagr', 0):>15.2%} | {metrics.get('benchmark_cagr', 0):>15.2%}")
#     s.append("-" * 75)
#     s.append("Risk & Trade Metrics:")
#     s.append(f"  Max Drawdown    : {metrics.get('max_drawdown', 0):.2%}")
#     s.append(f"  Sharpe Ratio    : {metrics.get('sharpe_ratio', 0):.2f}")
#     s.append(f"  Calmar Ratio    : {metrics.get('calmar_ratio', 0):.2f}")
#     s.append("-" * 75)
#     s.append("Trading Statistics:")
#     s.append(f"  Total Trades    : {metrics.get('num_trades', 0)}")
#     s.append(f"  Win Rate        : {metrics.get('win_ratio', 0):.2%}")
#     s.append(f"  Profit/Loss Ratio : {metrics.get('pl_ratio', 0):.2f}")
#     s.append(f"  Trade Frequency : {metrics.get('trade_frequency', 0):.2f} trades/year")
#     s.append("=" * 75)
#     return "\n".join(s)
# def format_metrics_as_string(metrics: Dict[str, Any]) -> str:
#     """
#     将包含性能指标的字典格式化为漂亮的、可读的字符串。
#     这个函数只负责展示，不负责计算。
#     """
#     if not metrics:
#         return "没有指标展示."
#     s = []
#     s.append(f"\n{'='*35} 回测结果及分析 {'='*35}")
#     s.append(f"Strategy: {metrics.get('strategy_name', 'N/A')} on Code: {metrics.get('code', 'N/A')}")
#     s.append(f"Period: {metrics.get('start_date', 'N/A')} to {metrics.get('end_date', 'N/A')} ({metrics.get('duration_years', 0):.2f} years)")
#     s.append("-" * 100)
#     s.append(f"{'Start Value':<20}: {metrics.get('start_value', 0):>20,.2f} | {'End Value':<20}: {metrics.get('end_value', 0):>20,.2f}")
#     s.append("-" * 100)
#     s.append(f"{'':<20} | {'Strategy':>20} | {'Benchmark':>20}")
#     s.append(f"{'Total Return':<20} | {metrics.get('total_return', 0):>20.2%} | {metrics.get('benchmark_return', 0):>20.2%}")
#     s.append(f"{'CAGR':<20} | {metrics.get('cagr', 0):>20.2%} | {metrics.get('benchmark_cagr', 0):>20.2%}")
#     s.append("-" * 100)
#     s.append("Risk & Trade Metrics:")
#     s.append(f"{'Max Drawdown':<20}: {metrics.get('max_drawdown', 0):>20.2%}")
#     s.append(f"{'Sharpe Ratio':<20}: {metrics.get('sharpe_ratio', 0):>20.2f}")
#     s.append(f"{'Calmar Ratio':<20}: {metrics.get('calmar_ratio', 0):>20.2f}")
#     s.append("-" * 100)
#     s.append("Trading Statistics:")
#     s.append(f"{'Total Trades':<20}: {metrics.get('num_trades', 0):>20}")
#     s.append(f"{'Win Rate':<20}: {metrics.get('win_ratio', 0):>20.2%}")
#     s.append(f"{'Profit/Loss Ratio':<20}: {metrics.get('pl_ratio', 0):>20.2f}")
#     s.append(f"{'Trade Frequency':<20}: {metrics.get('trade_frequency', 0):>20.2f} trades/year")
#     s.append("=" * 100)
#     return "\n".join(s)
def format_metrics_as_string(metrics: Dict[str, Any]) -> str:
    """
    将包含性能指标的字典格式化为可读字符串（每行多展示一些指标）。
    """
    if not metrics:
        return "没有指标展示."

    s = []
    s.append(f"\n{'='*35} 回测结果及分析 {'='*35}")
    s.append(f"Strategy: {metrics.get('strategy_name', 'N/A')} | Code: {metrics.get('code', 'N/A')}")
    s.append(f"Period: {metrics.get('start_date', 'N/A')} ~ {metrics.get('end_date', 'N/A')} " f"({metrics.get('duration_years', 0):.2f} years)")
    s.append("-" * 95)
    s.append(f"Start Value: {metrics.get('start_value', 0):,.2f} | " f"End Value: {metrics.get('end_value', 0):,.2f}")
    s.append("-" * 95)
    s.append(f"{'Returns':<20} | {'Strategy':>15} | {'Benchmark':>15} | {'Difference':>15}")
    s.append(
        f"{'Total Return':<20} | {metrics.get('total_return', 0):>15.2%} | "
        f"{metrics.get('benchmark_return', 0):>15.2%} | "
        f"{metrics.get('total_return', 0) - metrics.get('benchmark_return', 0):>15.2%}"
    )
    s.append(f"{'CAGR':<20} | {metrics.get('cagr', 0):>15.2%} | " f"{metrics.get('benchmark_cagr', 0):>15.2%} | " f"{metrics.get('cagr', 0) - metrics.get('benchmark_cagr', 0):>15.2%}")
    s.append("-" * 95)
    s.append("Risk & Trade Metrics:")
    s.append(f"{'Max Drawdown:':<15}{metrics.get('max_drawdown',0):<15.2%}{'Sharpe Ratio:':<15}{metrics.get('sharpe_ratio',0):<15.2f}{'Calmar Ratio:':<15}{metrics.get('calmar_ratio',0):<15.2f}")
    s.append("Trading Statistics:")
    s.append(f"{'Win Rate:':<15}{metrics.get('win_ratio',0):<15.2%}{'Trade Frequency:':<15}{metrics.get('trade_frequency',0):<15.2f}{'P/L Ratio:':<15}{metrics.get('pl_ratio', 0):<15.2f}")
    s.append(f"{'Total Trades:':<15}{metrics.get('num_trades',0):<15} ")
    s.append("=" * 95)
    return "\n".join(s)
