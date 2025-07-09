import asyncio
from concurrent.futures import ThreadPoolExecutor
import os
import sys
import time
import random
from needed_fun import get_deal_finance_a_sina 
# 自定义的函数导入
project_path='D:\代码\quant'
sys.path.append(project_path)
from stock_chose.get_code import get_code_csv,get_need_codes

def get_stocks_code() -> list[str]:
    """获取沪深主板股票代码"""
    import akshare as ak
    df = ak.stock_info_a_code_name()
    return df[df["code"].str.startswith(("000", "001", "002", "600", "601", "603", "605"))]["code"].tolist()
def get_stocks_code1() -> list[str]:
    """测试"""
    list_stocks=[]
    return list_stocks

def get_stocks_code2() -> list[str]:
    """测试"""
    return get_code_csv('hs300.csv')

def get_stocks_code3() -> list[str]:
    """测试"""
    return get_need_codes()

def worker(code, output_dir):
    try:
        os.makedirs(output_dir, exist_ok=True)
        df = get_deal_finance_a_sina(code)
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

    success_count = sum(1 for r in results if r is True)
    print(f"\n✅ 成功：{success_count} / 总数：{len(codes)}")

async def main(output_dir, max_workers=30):
    codes = get_stocks_code3()
    print(f"🔍 需要抓取股票数：{len(codes)}")

    batch_size = 200
    tasks_total = len(codes)
    batches = [codes[i:i + batch_size] for i in range(0, tasks_total, batch_size)]

    for i, batch in enumerate(batches, start=1):
        print(f"\n🚀 将要下载 第 {i}/{len(batches)} 批，共 {len(batch)} 只股票")
        await fetch_and_save_all(batch, output_dir=output_dir, max_workers=max_workers)
        await asyncio.sleep(random.uniform(0.1, 1))  # 可调，防止封IP
        print(f"\n 已完成 第 {i}/{len(batches)} 批，共 {len(batch)} 只股票")

    print("✅ 全部批次完成")

if __name__ == "__main__":

    if len(sys.argv) > 1:
        output_dir = sys.argv[1]
    else:
        output_dir = "D:\\代码\\quant\\data\\stock_a_finance_data"
        print(f" 未指定输出路径，使用默认路径：{output_dir}")

    t1 = time.time()
    asyncio.run(main(output_dir=output_dir,max_workers=20))
    print(f"⏱️ 总用时：{time.time() - t1:.2f}s")