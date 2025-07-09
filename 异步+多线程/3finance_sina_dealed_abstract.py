import asyncio
from concurrent.futures import ThreadPoolExecutor
import os
import sys
import time

sys.path.append("<data_root>/quant")
from clawler.finance_sina import get_deal_finance_a_sina  # 确保正确导入
from stock_chose.get_code import get_code_csv
print(sys.path)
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
    return get_code_csv()


def worker(code,output_dir="financial_data",):
    os.makedirs(output_dir, exist_ok=True)
    try:
        df = get_deal_finance_a_sina(code)
        if not df.empty:
            file_path = os.path.join(output_dir, f"{code}.parquet")
            df.to_parquet(file_path, index=False)
            print(f"✅ 保存 {code} 成功")
        return True
    except Exception as e:
        print(f"❌ {code} 失败: {e}")
        return False

async def fetch_and_save_all(codes,  max_workers=10):
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        tasks = [loop.run_in_executor(executor, worker, code) for code in codes]
        results = await asyncio.gather(*tasks)
    success_count = sum(results)
    print(f"✅ 成功保存 {success_count}/{len(codes)} 只股票")

async def main():
    codes = get_stocks_code2()
    print(f"🔍 需要抓取股票数：{len(codes)}")
    await fetch_and_save_all(codes,  max_workers=20)

if __name__ == "__main__":
    t1=time.time()
    asyncio.run(main())
    print(f'用时{(time.time()-t1):.3f}s')
