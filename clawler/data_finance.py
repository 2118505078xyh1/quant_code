import asyncio
from concurrent.futures import ThreadPoolExecutor
import os
import sys
import time
import random
from pathlib import Path


def get_stocks_code() -> list[str]:
    """获取沪深主板股票代码"""
    import akshare as ak

    df = ak.stock_info_a_code_name()
    return df[df["code"].str.startswith(("000", "001", "002", "600", "601", "603", "605"))]["code"].tolist()


def worker(code, output_dir):
    try:
        time.sleep(random.uniform(1, 3))
        os.makedirs(output_dir, exist_ok=True)
        from clawler.needed_fun_clawler import finance_data_sina_needed

        df = finance_data_sina_needed(code)
        if not df.empty:
            file_path = os.path.join(output_dir, f"{code}.parquet")
            df.to_parquet(file_path, index=False)
            print(f"✅ 保存 {code} 成功")
            return True
        else:
            print(f"⚠️ {code} 数据为空")
            return False
    except Exception as e:
        print(f"❌ {code} 失败: {e}")
        return False


async def fetch_and_save_all(codes, output_dir, max_workers=10):
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        tasks = [loop.run_in_executor(executor, worker, code, output_dir) for code in codes]
        results = await asyncio.gather(*tasks, return_exceptions=True)
    return sum(1 for r in results if r is True)


async def run_batches(codes, output_dir, max_workers=30, batch_size=200):
    total = len(codes)
    print(codes[0:20])
    batches = [codes[i : i + batch_size] for i in range(0, total, batch_size)]
    for i, batch in enumerate(batches, 1):
        print(f"\n🚀 第 {i}/{len(batches)} 批，{len(batch)} 只股票")
        success = await fetch_and_save_all(batch, output_dir, max_workers)
        print(f"✅ 第 {i} 批完成，成功：{success}/{len(batch)}")
        await asyncio.sleep(random.uniform(1, 3))
    print("\n✅ 所有批次完成")


# 可作为独立运行，也可被其他脚本调用
if __name__ == "__main__":
    sys.path.append(str(Path(__file__).parent.parent))
    from path_all import stocks_data_finance_path
    from stock_chose.get_code_finance import get_need_codes

    # 执行异步财务数据抓取任务
    output_dir = str(stocks_data_finance_path)  # 保存目录
    max_workers = 30  #  最大线程数，建议 10~50 之间
    if not output_dir:
        raise ValueError(f"未输入保存目录")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    codes = get_need_codes("hs300") + get_need_codes("hs500") + get_need_codes("hs1000")
    print(f"🔍 股票总数：{len(codes)}")
    t1 = time.time()
    asyncio.run(run_batches(codes, output_dir=output_dir, max_workers=max_workers))
    print(f"\n⏱️ 总耗时：{time.time() - t1:.2f}s")  # 630s
