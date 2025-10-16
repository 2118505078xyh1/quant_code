import numpy as np
from typing import Dict


def calc_basic_returns(strategy_values, bench_values, start_date, end_date):
    """返回num_years,strategy,bench,excess的returns_tot和cagr"""
    num_years = (end_date - start_date) / np.timedelta64(1, "D") / 365.25
    strategy_returns_tot = strategy_values[-1] - 1
    bench_returns_tot = bench_values[-1] - 1
    excess_returns_tot = strategy_returns_tot - bench_returns_tot
    strategy_cagr = ((1 + strategy_returns_tot) ** (1 / num_years)) - 1 if num_years > 0 else 0
    bench_cagr = ((1 + bench_returns_tot) ** (1 / num_years)) - 1 if num_years > 0 else 0
    excess_cagr = strategy_cagr - bench_cagr

    return {
        "num_years": num_years,
        "strategy_return": strategy_returns_tot,
        "bench_return": bench_returns_tot,
        "excess_return": excess_returns_tot,
        "strategy_cagr": strategy_cagr,
        "bench_cagr": bench_cagr,
        "excess_cagr": excess_cagr,
    }


def calc_volatility_and_dd(strategy_values, bench_values, strategy_daily, bench_daily, excess_daily):
    """返回strategy,bench,excess的volatility和max_dd"""
    strategy_std = strategy_daily.std(ddof=1)
    bench_std = bench_daily.std(ddof=1)
    excess_std = excess_daily.std(ddof=1)
    strategy_volatility = strategy_std * np.sqrt(252)
    bench_volatility = bench_std * np.sqrt(252)
    excess_volatility = excess_std * np.sqrt(252)

    rolling_max = np.maximum.accumulate(strategy_values)
    strategy_max_dd = ((strategy_values - rolling_max) / rolling_max).min()
    bench_rolling_max = np.maximum.accumulate(bench_values)
    bench_max_dd = ((bench_values - bench_rolling_max) / bench_rolling_max).min()
    excess_values_arr = (excess_daily + 1).cumprod()
    excess_rolling_max = np.maximum.accumulate(excess_values_arr)
    excess_max_dd = ((excess_values_arr - excess_rolling_max) / excess_rolling_max).min()

    return {
        "strategy_volatility": strategy_volatility,
        "bench_volatility": bench_volatility,
        "excess_volatility": excess_volatility,
        "strategy_max_dd": strategy_max_dd,
        "bench_max_dd": bench_max_dd,
        "excess_max_dd": excess_max_dd,
    }


def calc_ratios(
    strategy_daily,
    bench_daily,
    excess_daily,
    strategy_cagr,
    bench_cagr,
    excess_cagr,
    strategy_max_dd,
    bench_max_dd,
    excess_max_dd,
    risk_free_rate_annual=0.03,
    target_returns_annual=0.03,
):
    """返回strategy_sharpe,bench_sharpe,excess_sharpe,sortino_ratio,strategy_calmar,bench_calmar,excess_calmar,alpha,beta"""
    EPSILON = 1e-9
    rf_daily = (1 + risk_free_rate_annual) ** (1 / 252) - 1
    strategy_std = strategy_daily.std(ddof=1)
    bench_std = bench_daily.std(ddof=1)
    excess_std = excess_daily.std(ddof=1)

    skewness = np.mean((strategy_daily - strategy_daily.mean()) ** 3) / strategy_std**3
    kurtosis = np.mean((strategy_daily - strategy_daily.mean()) ** 4) / strategy_std**4
    # Sharpe
    strategy_sharpe = (strategy_daily.mean() - rf_daily) / (strategy_std + EPSILON) * np.sqrt(252)
    bench_sharpe = (bench_daily.mean() - rf_daily) / (bench_std + EPSILON) * np.sqrt(252)

    excess_sharpe = excess_daily.mean() / (excess_std + EPSILON) * np.sqrt(252)

    # Sortino
    target_daily = (1 + target_returns_annual) ** (1 / 252) - 1
    downside_diff = np.minimum(strategy_daily - target_daily, 0)
    downside_std = np.sqrt((downside_diff**2).mean())
    sortino_ratio = (strategy_daily.mean() - target_daily) / (downside_std + EPSILON) * np.sqrt(252)

    # Calmar
    strategy_calmar = strategy_cagr / (abs(strategy_max_dd) + EPSILON)
    bench_calmar = bench_cagr / (abs(bench_max_dd) + EPSILON)
    excess_calmar = excess_cagr / (abs(excess_max_dd) + EPSILON)

    # Alpha/Beta
    cov_matrix = np.cov(strategy_daily, bench_daily)
    cov = cov_matrix[0, 1]
    var_bench = cov_matrix[1, 1]
    beta = cov / (var_bench + EPSILON)
    alpha = (strategy_cagr - risk_free_rate_annual) - beta * (bench_cagr - risk_free_rate_annual)

    return {
        "strategy_sharpe": strategy_sharpe,
        "bench_sharpe": bench_sharpe,
        "excess_sharpe": excess_sharpe,
        "sortino_ratio": sortino_ratio,
        "strategy_calmar": strategy_calmar,
        "bench_calmar": bench_calmar,
        "excess_calmar": excess_calmar,
        "alpha": alpha,
        "beta": beta,
        "skewness": skewness,
        "kurtosis": kurtosis,
    }


def calc_trade_stats(weights, pnls, strategy_daily, num_years):
    """返回tot_trades,profits.size,losses.size,win_ratio,daily_win_ratio,pl_ratio,trade_frequency,equity_exposure"""

    profits, losses = pnls[pnls > 0], pnls[pnls < 0]
    average_profit = profits.mean() if profits.size > 0 else 0
    average_loss = losses.mean() if losses.size > 0 else 0
    pl_ratio = abs(average_profit / average_loss) if average_loss != 0 else 0
    tot_trades = pnls[~np.isnan(pnls)].size
    win_ratio = profits.size / tot_trades if tot_trades > 0 else 0
    daily_win_ratio = (strategy_daily > 0).mean()
    trade_frequency = tot_trades / num_years if num_years > 0 else 0
    equity_exposure = weights.mean()

    return {
        "tot_trades": tot_trades,
        "profit_trades": profits.size,
        "loss_trades": losses.size,
        "win_ratio": win_ratio,
        "daily_win_ratio": daily_win_ratio,
        "pl_ratio": pl_ratio,
        "trade_frequency": trade_frequency,
        "equity_exposure": equity_exposure,
    }


def calculate_performance_metrics_multi(
    dates: np.array,
    hold_values: np.array,
    strategy_values: np.array,
    bench_values: np.array,
    pnls: np.array,
    start_value: int,
    strategy_name: str,
    risk_free_rate_annual: float = 0.03,
    target_returns_annual: float = 0.03,
) -> Dict:

    start_date, end_date = dates[0], dates[-1]
    end_value = strategy_values[-1] * start_value

    # 每日收益率
    strategy_daily = strategy_values[1:] / strategy_values[:-1] - 1
    bench_daily = bench_values[1:] / bench_values[:-1] - 1
    excess_daily = strategy_daily - bench_daily

    # 分模块计算
    basic = calc_basic_returns(strategy_values, bench_values, start_date, end_date)
    risk = calc_volatility_and_dd(strategy_values, bench_values, strategy_daily, bench_daily, excess_daily)
    ratios = calc_ratios(
        strategy_daily,
        bench_daily,
        excess_daily,
        basic["strategy_cagr"],
        basic["bench_cagr"],
        basic["excess_cagr"],
        risk["strategy_max_dd"],
        risk["bench_max_dd"],
        risk["excess_max_dd"],
        risk_free_rate_annual,
        target_returns_annual,
    )
    trades = calc_trade_stats(hold_values / strategy_values, pnls, strategy_daily, basic["num_years"])

    return {
        "strategy_name": strategy_name,
        "start_date": str(start_date)[0:10],
        "end_date": str(end_date)[0:10],
        "duration_years": basic["num_years"],
        "start_value": start_value,
        "end_value": end_value,
        **basic,
        **risk,
        **ratios,
        **trades,
    }
