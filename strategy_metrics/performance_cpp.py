import cpp_performance
import pandas as pd
from typing import Dict, Any


def calculate_performance_metrics_pyc(
    code: str, df: pd.DataFrame, start_value: float, strategy_name: str, strategy_params: Dict, risk_free_rate_annual: float = 0.0
) -> Dict[str, Any]:
    total_values = df["total_value"].to_numpy()
    bench_values = df["bench_value"].to_numpy()
    net_pnls = df["net_pnl"].to_numpy()
    states = df["state"].to_numpy()
    dates = df["date"]
    res = cpp_performance.calculate_metrics_cpp(total_values, bench_values, net_pnls, states, start_value, risk_free_rate_annual)
    start_date = dates.iloc[0]
    end_date = dates.iloc[-1]
    metrics = {
        "code": code,
        "strategy_name": strategy_name,
        "strategy_params": strategy_params,
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d"),
    }
    res_all = {**res, **metrics}
    return res_all
