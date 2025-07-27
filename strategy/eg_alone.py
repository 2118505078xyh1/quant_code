import time
import pandas as pd
from pathlib import Path
from engine import Cerebro
from get_data import get_data_from_db, get_code_csv
from SMA_strategy import SimpleMAStrategy3
from strategy_evaluation import format_metrics_as_string
from strategy_report import plot_performance, generate_html_report, get_his_list
from performance_metrics import calculate_performance_metrics


def one_test(code: str, strategy_class: type, strategy_params: dict) -> tuple[pd.DataFrame, dict, str]:
    df = get_data_from_db(code)[code]
    start_date = "2015-01-01"
    end_date = "2030-01-01"
    initial_cash = 1000000
    stamp_tax_rate = 0.0005
    commission_rate = 0.0003
    buy_comm = commission_rate
    sell_comm = commission_rate + stamp_tax_rate
    strategy = strategy_class(df, strategy_params)
    sig_df = strategy.generate_signal()
    cerebro = Cerebro()
    cerebro.add_cash_and_comm(cash=initial_cash, buy_comm=buy_comm, sell_comm=sell_comm)
    cerebro.add_data(df=sig_df, start_date=start_date, end_date=end_date)
    big_df = cerebro.run()
    strategy_name = f"SMA(MA={strategy_params.get('period', 30)})@{code}"
    results_dict = calculate_performance_metrics(code, big_df, initial_cash, strategy_name)
    results_str = format_metrics_as_string(results_dict)
    return big_df, results_dict, results_str


code = "601898"
t1 = time.time()
strategy_params = {"period": 20}
strategy_name = f"SMA(MA={strategy_params.get('period', 'NAN')})@{code}"
df_out, dict_out, str_out = one_test(code, SimpleMAStrategy3, strategy_params)
t2 = time.time()
print(str_out, df_out.columns, dict_out)
print(f"回测用时: {(t2-t1):.2f}s")

is_csv = True
is_html = True
is_draw = True
path_list = []
if is_csv:
    csv_path = Path(__file__).parent / f"{strategy_name}.csv"
    df_out.to_csv(csv_path)
    print(f"回测结果已保存至csv文件,位置 {csv_path}")
    path_list.append(csv_path)
if is_html:
    his_series = get_his_list(df_out)
    html_path = Path(__file__).parent / f"{strategy_name}.html"
    path_list.append(html_path)
    generate_html_report(df_out, his_series, html_path, strategy_name, dict_out)
if is_draw:
    plot_path = Path(__file__).parent / f"{strategy_name}.png"  # png/jpg
    plot_performance(df_out, plot_path, strategy_name)
    path_list.append(plot_path)
t2 = time.time()
print(f"回测用时: {(t2-t1):.2f}s")

time.sleep(5)
for _ in path_list:
    if _.exists() and _.is_file():
        _.unlink()
