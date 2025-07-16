import akshare as ak
import pandas as pd
from concurrent.futures import ProcessPoolExecutor, as_completed
import time


def fetch_stock_daily(symbol, start_date="20220531", end_date="20231027", adjust=""):
    try:
        df = ak.stock_zh_a_daily(
            symbol=symbol, start_date=start_date, end_date=end_date, adjust=adjust
        )
        df["code"] = symbol
        return df
    except Exception as e:
        print(f"❌ {symbol} 获取失败：{e}")
        return pd.DataFrame()


def fetch_all_stocks(symbol_list, max_workers=4):
    all_data = []
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(fetch_stock_daily, symbol): symbol for symbol in symbol_list
        }
        for future in as_completed(futures):
            symbol = futures[future]
            try:
                df = future.result()
                all_data.append(df)
            except Exception as e:
                print(f"❌ {symbol} 报错: {e}")
    return pd.concat(all_data, ignore_index=True)


if __name__ == "__main__":
    t0 = time.time()
    symbols = ["sh600519", "sz000333", "sz300750", "sh601318", "sz002594"]
    df_all = fetch_all_stocks(symbols, max_workers=4)
    print(df_all.head())
    print(f"✅ 多进程总用时: {time.time() - t0:.2f} 秒")
