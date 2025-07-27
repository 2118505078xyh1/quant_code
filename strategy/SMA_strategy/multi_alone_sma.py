import logging
import time
import os
import sys
import pandas as pd
from pathlib import Path
from typing import Dict, List, Type
from concurrent.futures import ProcessPoolExecutor, as_completed
from math import ceil
import traceback
from functools import partial
import matplotlib.pyplot as plt

project_code = Path(__file__).parent.parent
sys.path.append(str(project_code))

from get_code import get_data_from_db, get_code_csv
from engine import Cerebro, Cerebro_numba, Cerebro_pyd
from SMA_class import SimpleMAStrategy3
from strategy_evaluation import format_metrics_as_string
from strategy_report import plot_performance, generate_html_report, get_his_list
from performance_metrics import calculate_performance_metrics, calculate_performance_metrics_pyc


def run_strategy_for_one_stock(code: str, df: pd.DataFrame, period_list: List[int]) -> List[dict]:
    """单只股票多个参数回测"""
    results = []
    start_date = "2015-01-01"
    end_date = "2030-01-01"
    for period in period_list:
        try:
            strategy_params = {"period": period}
            strategy = SimpleMAStrategy3(df, strategy_params)
            sig_df = strategy.generate_signal()
            cerebro = Cerebro_pyd()
            init_cash = 1000000
            cerebro.add_cash_and_comm(cash=init_cash, buy_comm=0.0003, sell_comm=0.0008)
            cerebro.add_data(sig_df, start_date, end_date)
            big_df = cerebro.run()
            first_buy = big_df["hfq_open"].iloc[0]
            big_df["bench_value"] = (big_df["hfq_close"] / first_buy) * init_cash
            results_dict = calculate_performance_metrics_pyc(code, big_df, init_cash, f"SMA({period})", strategy_params)
            results_dict["period"] = period  # 加上 period 方便分组
            results.append(results_dict)
        except Exception:
            logging.error(f"{code} period={period} 出错:\n{traceback.format_exc()}")
    return results


def run_all_stocks_parallel(all_data: Dict[str, pd.DataFrame], code: str, period_list: List[int]) -> pd.DataFrame:
    """并行每只股票的回测（每只股票内循环多个参数）"""
    t0 = time.time()
    count_cpu = os.cpu_count()
    with ProcessPoolExecutor(max_workers=count_cpu, initializer=setup_logging_for_process) as executor:
        futures = [executor.submit(run_strategy_for_one_stock, code, all_data[code], period_list)]
        all_results = []
        for f in as_completed(futures):
            all_results.extend(f.result())
    logging.info(f"所有股票回测完成，用时 {(time.time() - t0):.2f}s，共 {len(all_results)} 条记录")
    return pd.DataFrame(all_results)


def setup_logging_for_process():
    """每个子进程启动时调用的日志配置函数。"""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(processName)s - %(levelname)s - %(message)s")


def generate_param_grid(min_period=2, max_period=100):
    """参数网格"""
    for p in range(min_period, max_period):
        yield p


# 获取文件名（包括扩展名）file_path.name
# 获取文件名（不包括扩展名）file_path.stem 茎干,词干
# 获取文件扩展名 file_path.suffix 后缀，添后缀
if __name__ == "__main__":
    current_file = Path(__file__)
    logs = current_file.parent / (current_file.stem + ".log")
    # 文件输出 handler(处理程序)
    file_handler = logging.FileHandler(logs, encoding="utf-8")
    # 控制台输出 handler
    console_handler = logging.StreamHandler()
    handlers = [file_handler, console_handler]
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s", handlers=handlers)
    t1 = time.time()
    code = "512690"
    all_data = get_data_from_db(code)
    t2 = time.time()
    logging.info(f"数据加载完成,用时{(t2 - t1):.2f}s")
    param_list = list(generate_param_grid(2, 100))
    df_all = run_all_stocks_parallel(all_data, code, param_list)
    print(f"回测总用时{time.time() - t2}")
    # 保存原始结果
    df_all.to_csv(current_file.parent / f"{current_file.stem}_raw_results.csv", index=False)
    # 分组统计结果
    group_df = df_all.groupby("period")[["cagr", "sharpe_ratio", "calmar_ratio", "max_drawdown", "win_ratio", "trade_frequency", "duration_years"]].mean().reset_index()
    print(group_df)
    print(group_df.describe())
    # 保存统计结果
    save_csv_describe = current_file.parent / f"{current_file.stem}_describe.csv"
    plt.figure(figsize=(10, 6))
    group_df.plot(x="period", y=["cagr", "sharpe_ratio", "calmar_ratio", "win_ratio"], title="", grid=True, ax=plt.gca())
    plt.tight_layout()
    plt.show()
    plt.figure(figsize=(10, 6))
    group_df.plot(x="period", y=["cagr"], title="", grid=True, ax=plt.gca())
    plt.tight_layout()
    plt.show()
    group_df.to_csv(save_csv_describe, index=False)
    # df = pd.concat(l, axis=1).T.reset_index(drop=True)
