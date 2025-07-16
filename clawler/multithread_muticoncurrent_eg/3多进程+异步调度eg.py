import akshare as ak
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
import asyncio
import time


def fetch_stock_daily(symbol, start_date="20220531", end_date="20231027", adjust=""):
    """阻塞函数：抓取单只股票数据"""
    try:
        df = ak.stock_zh_a_daily(
            symbol=symbol, start_date=start_date, end_date=end_date, adjust=adjust
        )
        df["code"] = symbol
        return df
    except Exception as e:
        print(f"❌ {symbol} 获取失败：{e}")
        return pd.DataFrame()


async def fetch_all_stocks(symbol_list, max_workers=4):
    """异步调度器：用多进程并发调用 fetch_stock_daily"""
    loop = asyncio.get_running_loop()
    tasks = []
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        for symbol in symbol_list:
            task = loop.run_in_executor(executor, fetch_stock_daily, symbol)
            tasks.append(task)
        results = await asyncio.gather(*tasks)
    return pd.concat(results, ignore_index=True)


# 示例运行
if __name__ == "__main__":
    symbol_list = ["sh600519", "sz000333", "sz300750", "sh601318", "sz002594"]
    t0 = time.time()
    df_all = asyncio.run(fetch_all_stocks(symbol_list))
    print(df_all.head(), df_all.tail())
    print(f"✅ 共获取 {len(df_all)} 条数据，用时 {time.time()-t0:.2f} 秒")
