import time
import pandas as pd
from pathlib import Path
import sys

project_code_path = Path(__file__).parent.parent.parent
dir_name = Path(__file__).parent.parent
sys.path.append(str(project_code_path))
sys.path.append(str(dir_name))
from strategy_engine import Cerebro
from get_data import get_data_from_db
from stock_chose.get_code import get_code_csv
from SMA_strategy import SimpleMAStrategy3
from DMA_strategy import DoubleMAStrategy3
from strategy_evaluation import format_metrics_as_string
from strategy_report import plot_performance, generate_html_report, get_his_list
from strategy_metrics import calculate_performance_metrics, calculate_performance_metrics_multi

t0 = time.time()
code = "601898"
df = get_data_from_db(code)[code]
# strategy_params = {"period": 20}
# strategy_name = f"SMA(MA={strategy_params.get('period', 'NAN')})@{code}"
# strategy = SimpleMAStrategy3(df, strategy_params)
strategy_params = {"short_period": 2, "long_period": 23}
strategy_name = f"DMA(params={strategy_params.get('short_period', 'NAN'),strategy_params.get('long_period', 'NAN')})@{code}"
strategy = DoubleMAStrategy3(df, strategy_params)
df = strategy.generate_signal()
t1 = time.time()
print(f"生成信号用时: {(t1-t0):.5f}s")

cerebro = Cerebro()
start_date = "2015-01-01"
end_date = "2030-01-01"
cerebro.add_data(df=df, start_date=start_date, end_date=end_date)
initial_cash = 1000000
stamp_tax_rate = 0.0005
commission_rate = 0.0003
buy_comm = commission_rate
sell_comm = commission_rate + stamp_tax_rate
cerebro.add_cash_and_comm(cash=initial_cash, buy_comm=buy_comm, sell_comm=sell_comm)
value_df, trade_df = cerebro.run()
t2 = time.time()
print(f"回测用时: {(t2-t1):.5f}s")


# 拓展功能
trade_df["code"] = code
dates = value_df.index.to_numpy()
strategy_values = value_df["strategy_value"].to_numpy()
base_price = df.loc[df["date"] >= start_date, "hfq_open"].iloc[0]
bench_values = df.loc[(df["date"] >= start_date) & (df["date"] <= end_date), "hfq_close"].to_numpy() / base_price
mask = trade_df["action"].isin(["sell", "final_hold"])
pnls = trade_df.loc[mask, "pnl"].to_numpy()  # series直接操作 转成 ndarray
results_dict = calculate_performance_metrics_multi(dates, strategy_values, bench_values, pnls, initial_cash, strategy_name)
results_str = format_metrics_as_string(results_dict)
t3 = time.time()
print(f"计算性能指标,性能字典转字符串用时: {(t3-t2):.5f}s")
print(f"回测总用时: {(t3-t1):.5f}s")
print(results_str)

is_csv = True
is_html = True
is_draw = True
path_list = []
if is_csv:
    csv_path = Path(__file__).parent / f"{strategy_name}.csv"
    trade_df.to_csv(csv_path)
    print(f"回测结果已保存至csv文件,位置 {csv_path}")
    path_list.append(csv_path)
if is_html:
    trade_df = trade_df.loc[trade_df["action"] != ""]
    his_series = get_his_list(trade_df)
    html_path = Path(__file__).parent / f"{strategy_name}.html"
    generate_html_report(his_series, html_path, strategy_name, results_dict)
    path_list.append(html_path)
if is_draw:
    plot_path = Path(__file__).parent / f"{strategy_name}.png"  # png/jpg
    plot_performance(dates, strategy_values, bench_values, plot_path, strategy_name)
    path_list.append(plot_path)
t4 = time.time()
print(f"回测用时: {(t4-t1):.2f}s")

time.sleep(5)
for _ in path_list:
    if _.exists() and _.is_file():
        _.unlink()
