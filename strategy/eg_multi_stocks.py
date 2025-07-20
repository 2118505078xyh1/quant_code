import logging
import time
import os
import pandas as pd
from pathlib import Path
from typing import Tuple, Dict
import duckdb
from core_backtrader import Cerebro
from get_data import get_data_from_db, get_code_csv
from SMA_strategy import SimpleMAStrategy3
from caculation_strategy import calculate_performance_metrics, format_metrics_as_string, score_strategy, get_his_list
from concurrent.futures import ProcessPoolExecutor


def one_test(code: str, df: pd.DataFrame, strategy_class: type, strategy_params: Dict[str, int]):
    import traceback

    try:
        start_date = "2015-04-07"
        end_date = "2030-01-01"
        strategy_class = SimpleMAStrategy3  # 这可能是问题源
        cerebro = Cerebro()
        cerebro.add_cash_and_comm(cash=1000000, buy_comm=0.0003, sell_comm=0.0008)
        cerebro.add_data(df=df, start_date=start_date, end_date=end_date)
        cerebro.add_strategy(strategy_class=strategy_class, strategy_params=strategy_params)
        big_df = cerebro.run()
        logging.info(f"{code}处理完成")
        results_dict = calculate_performance_metrics(code, big_df, 1000000, f"SMA(MA={strategy_params.get('maperiod','nan')})@{code}")
        results_str = format_metrics_as_string(results_dict)
        logging.info(results_str)
        return big_df, results_dict, results_str
    except Exception as e:
        logging.error(f"{code} 出错：{e}")
        traceback.print_exc()
        return None


def worker(strategy_class: type, strategy_params: Dict):
    t1 = time.time()
    code_list = get_code_csv("hs300.csv") + get_code_csv("hs500.csv") + get_code_csv("hs1000.csv")
    all_data = get_data_from_db(code_list)
    t2 = time.time()
    logging.info(f"数据加载完成,用时{(t2-t1):.2f}s")
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
        futures = [executor.submit(one_test, code, all_data[code], strategy_class, strategy_params) for code in code_list]
    t3 = time.time()
    logging.info(f"回测计算完成,用时{(t3-t2):.2f}s")
    logging.info(f"总用时{(t3-t1):.2f}s")
    return futures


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
    strategy_class = SimpleMAStrategy3
    strategy_params = {"maperiod": 120}
    futures = worker(strategy_class, strategy_params)
    t1 = time.time()
    all_df_dict = {}
    all_dict_list = []
    for f in futures:
        result_one = f.result()
        if result_one != None:
            all_df_dict[result_one[1]["code"]] = result_one[0]
            all_dict_list.append(result_one[1])
    all_dict_df = pd.DataFrame(all_dict_list)
    logging.info(strategy_params)
    logging.debug(all_df_dict["600875"])
    logging.debug(all_dict_df)
    all_columns = [
        "code",
        "strategy_name",
        "period",
        "start_value",
        "end_value",
        "net_pnl",
        "total_return",
        "cagr",
        "benchmark_total_return",
        "benchmark_cagr",
        "sharpe_ratio",
        "calmar_ratio",
        "max_drawdown",
        "pl_ratio",
        "win_ratio",
        "num_trades",
        "trade_frequency",
        "cagr_score",
        "sharpe_score",
        "calmar_score",
        "maxdd_score",
        "average_score",
    ]
    need_columns = ["cagr", "benchmark_cagr", "sharpe_ratio", "calmar_ratio", "max_drawdown", "pl_ratio", "win_ratio", "num_trades", "trade_frequency", "average_score"]
    need_df = all_dict_df[need_columns].apply(pd.to_numeric, errors="coerce")
    describe_df = need_df.describe()
    save_csv_all_dict_df = current_file.parent / (current_file.stem + ".csv")
    save_csv_describe = current_file.parent / (current_file.stem + "_des.csv")
    describe_df.to_csv(save_csv_describe)
    logging.info(describe_df)
    all_dict_df.to_csv(save_csv_all_dict_df)
    t2 = time.time()
    logging.info(f"回测结果整理完成，用时{(t2-t1):.2f}s")
