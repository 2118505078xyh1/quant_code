import asyncio
from concurrent.futures import ThreadPoolExecutor
import os
import sys
import time
import random
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
sys.path.append(str(Path(__file__).parent.parent))
from needed_fun_clawler import stock_data_em_needed, stock_data_sina_needed, stock_data_tx_needed
from path_local_clawler import stocks_data_path
from stock_chose.get_code import get_code_csv, get_need_codes


def get_stocks_code() -> list[str]:
    """获取沪深主板股票代码"""
    import akshare as ak

    df = ak.stock_info_a_code_name()
    return df[df["code"].str.startswith(("000", "001", "002", "600", "601", "603", "605"))]["code"].tolist()


def get_stocks_code1() -> list[str]:
    """获取自定义股票代码"""
    list_stocks = ["512690"]
    return list_stocks


def get_stocks_code2() -> list[str]:
    """获取沪深300股票代码"""
    return get_code_csv("hs300.csv")


def get_stocks_code3() -> list[str]:
    """获取沪深300,中证500,中证1000股票代码"""
    return get_need_codes("hs300") + get_need_codes("hs500") + get_need_codes("hs1000")


def worker(code, output_dir, fun):
    try:
        time.sleep(random.uniform(3, 7))
        os.makedirs(output_dir, exist_ok=True)

        df = fun(code)
        if not df.empty:
            file_path = os.path.join(output_dir, f"{code}.parquet")
            df.to_parquet(file_path, index=False)
            print(f"✅ 保存 {code} 成功{file_path}")
            return True
        else:
            print(f"⚠️ {code} 数据为空")
            return False
    except Exception as e:
        print(f"❌ {code} 失败: {e}")
        return False


async def fetch_and_save_all(codes, output_dir, fun, max_workers=10):
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        tasks = [loop.run_in_executor(executor, worker, code, output_dir, fun) for code in codes]
        results = await asyncio.gather(*tasks, return_exceptions=True)
    return sum(1 for r in results if r is True)


async def run_batches(codes, output_dir, fun, max_workers=30, batch_size=200):
    total = len(codes)
    batches = [codes[i : i + batch_size] for i in range(0, total, batch_size)]
    for i, batch in enumerate(batches, 1):
        print(f"\n🚀 第 {i}/{len(batches)} 批，{len(batch)} 只股票")
        success = await fetch_and_save_all(batch, output_dir, fun, max_workers)
        print(f"✅ 第 {i} 批完成，成功：{success}/{len(batch)}")
        await asyncio.sleep(random.uniform(3, 5))
    print("\n✅ 所有批次完成")


def run_fetch_data(output_dir: str, fun, codes: list, max_workers: int = 20):
    """
    执行异步数据抓取任务

    :param output_dir: 保存目录"
    :param max_workers: 最大线程数，建议 10~50 之间
    """
    if not output_dir:
        raise ValueError(f"未输入保存目录")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    print(f"🔍 股票总数：{len(codes)}")
    t1 = time.time()
    asyncio.run(run_batches(codes, output_dir=output_dir, fun=fun, max_workers=max_workers))
    print(f"\n⏱️ 总耗时：{time.time() - t1:.2f}s")


# 可作为独立运行，也可被其他脚本调用
if __name__ == "__main__":

    # run_fetch_data(output_dir=str(stocks_data_path), fun=stock_data_tx_needed, max_workers=30)

    # run_fetch_data(output_dir=str(stocks_data_path), fun=stock_data_sina_needed, codes=get_stocks_code3(), max_workers=30)

    run_fetch_data(output_dir=str(stocks_data_path), fun=stock_data_em_needed, codes=get_stocks_code3(), max_workers=30)
