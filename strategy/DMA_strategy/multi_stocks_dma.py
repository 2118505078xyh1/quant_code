import logging
import time
import os
import sys
import pandas as pd
from pathlib import Path
from typing import Dict, List, Type

sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent))
from get_data import get_data_from_db
from stock_chose.get_code import get_code_csv
from DMA_strategy import DoubleMAStrategy3
from concurrent.futures import ProcessPoolExecutor, as_completed
from strategy_evaluation import format_metrics_as_string
from strategy_metrics import calculate_performance_metrics, calculate_performance_metrics_multi
from strategy_engine import Cerebro, Cerebro_numba, Cerebro_pyd


def setup_logging_for_process():
    """每个子进程启动时调用的日志配置函数。"""
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s - %(processName)s - %(levelname)s - %(message)s")


def one_stock(code: str, df: pd.DataFrame, strategy_class: type, strategy_params: Dict[str, int]):
    import traceback

    try:
        start_date = "2015-01-01"
        end_date = "2030-01-01"
        if df is None or df.empty or len(df) < strategy_params["long_period"]:
            raise ValueError(f"数据无效或太短：{code}")
        strategy_name = f"DMA(params={strategy_params.get('short_period', 'NAN'),strategy_params.get('long_period', 'NAN')})@{code}"
        strategy = strategy_class(df, strategy_params)
        df = strategy.generate_signal()
        cerebro = Cerebro()
        initial_cash = 1000000
        cerebro.add_cash_and_comm(cash=initial_cash, buy_comm=0.0003, sell_comm=0.0008)
        cerebro.add_data(df=df, start_date=start_date, end_date=end_date)
        value_df, trade_df = cerebro.run()
        logging.info(f"{code}处理完成")
        trade_df["code"] = code
        dates = value_df.index.to_numpy()
        strategy_values = value_df["strategy_value"].to_numpy()
        base_price = df.loc[df["date"] >= start_date, "hfq_open"].iloc[0]
        bench_values = df.loc[(df["date"] >= start_date) & (df["date"] <= end_date), "hfq_close"].to_numpy() / base_price
        mask = trade_df["action"].isin(["sell", "final_hold"])
        pnls = trade_df.loc[mask, "pnl"].to_numpy()  # series直接操作 转成 ndarray
        results_dict = calculate_performance_metrics_multi(dates, strategy_values, bench_values, pnls, initial_cash, strategy_name)
        results_str = format_metrics_as_string(results_dict)
        logging.debug(results_str)
        return code, results_dict
    except Exception as e:
        logging.error(f"{code} 出错：{e}")
        traceback.print_exc()
        return None


def run_backtests_in_parallel(strategy_class: Type, strategy_params: Dict, all_data: Dict[str, pd.DataFrame], code_list: List[str]) -> pd.DataFrame:
    """
    在多个CPU核心上并行运行回测策略，并收集性能指标。
    """

    with ProcessPoolExecutor(max_workers=os.cpu_count(), initializer=setup_logging_for_process) as executor:
        futures = [executor.submit(one_stock, code, all_data[code], strategy_class, strategy_params) for code in code_list]
    results_list = []
    # as_completed 会在任何一个future完成时立即返回它
    for future in as_completed(futures):
        result_one = future.result()
        code = ""
        if result_one != None:
            code = result_one[0]
        try:
            # one_stock 应该返回一个元组 (df_result, dict_metrics)
            if result_one != None and result_one[1]:  # 确保结果和指标字典非空
                results_list.append(result_one[1])
        except Exception as exc:
            logging.error(f"股票代码 {code} 的回测任务生成了一个异常: {exc}")
    if not results_list:
        logging.warning("所有回测任务均未返回有效结果。")
        return pd.DataFrame()
    return pd.DataFrame(results_list)


def params_for_stocks(short_period: int, long_period: int, all_data: Dict[str, pd.DataFrame], code_list: list):
    """
    针对给定的策略和参数，运行回测并计算性能指标的描述性统计。
    """
    t0 = time.time()
    strategy_class = DoubleMAStrategy3
    strategy_params = {"short_period": short_period, "long_period": long_period}
    all_dict_df = run_backtests_in_parallel(strategy_class, strategy_params, all_data, code_list)
    need_columns = [
        "strategy_cagr",
        "bench_cagr",
        "strategy_sharpe",
        "strategy_calmar",
        "strategy_max_dd",
        "excess_calmar",
        "alpha",
        "pl_ratio",
        "win_ratio",
        "trade_frequency",
    ]
    need_df = all_dict_df[need_columns].apply(pd.to_numeric, errors="coerce")
    describe_df = need_df.describe()
    row_mean = describe_df.loc["mean"]
    row_mean["short_period"] = short_period
    row_mean["long_period"] = long_period
    t1 = time.time()
    logging.info(f"策略参数为{strategy_params}的回测计算完成,用时{(t1-t0):.2f}s")
    logging.debug(all_dict_df.columns)
    logging.debug(row_mean)
    return row_mean


def generate_param_grid(min_short=2, max_long=100):
    for p1 in range(min_short, max_long):
        for p2 in range(p1 + 1, max_long + 1):
            yield p1, p2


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
    code_list = get_code_csv("hs300.csv")  # + get_code_csv("hs500.csv") + get_code_csv("hs1000.csv")
    all_data = get_data_from_db(code_list)
    t2 = time.time()
    logging.info(f"数据加载完成,用时{(t2-t1):.2f}s")
    l = []
    for p1, p2 in generate_param_grid(2, 6):
        row_mean = params_for_stocks(p1, p2, all_data, code_list)
        l.append(row_mean)
    df = pd.concat(l, axis=1).T
    print(df)
    save_csv_describe = current_file.parent / (current_file.stem + "_des.csv")
    df.to_csv(save_csv_describe)
