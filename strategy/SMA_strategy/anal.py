import pandas as pd
from pathlib import Path

c = Path(__file__).parent
df = pd.read_csv(c / "multi_stocks_sma_raw_results.csv")
print(df["code"])
# 分组统计结果
df2 = (
    df.groupby(["period"])[
        [
            "strategy_cagr",
            "strategy_sharpe",
            "excess_sharpe",
            "strategy_calmar",
            "strategy_max_dd",
            "alpha",
            "win_ratio",
            "trade_frequency",
            "duration_years",
        ]
    ]
    .mean()
    .reset_index()
    .sort_values(by=["strategy_cagr"], ascending=False)
)
df1 = (
    df.groupby(["code"])[
        [
            "strategy_cagr",
            "strategy_sharpe",
            "excess_sharpe",
            "strategy_calmar",
            "strategy_max_dd",
            "alpha",
            "win_ratio",
            "trade_frequency",
            "duration_years",
        ]
    ]
    .mean()
    .reset_index()
    .sort_values(by=["strategy_cagr"], ascending=False)
)

print(df1)
print(df2)
# multi_stocks_sma_raw_results
# 保存统计结果
