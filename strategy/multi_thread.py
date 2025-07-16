from concurrent.futures import ThreadPoolExecutor


# 2025/7/12
def batch_backtest_parallel(fun, stock_list, max_workers=10):
    results = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(fun, code) for code in stock_list]
        for f in futures:
            try:
                result = f.result()
                if result is not None:
                    results.append(result)
            except Exception as e:
                print(f"回测失败：{e}")
    return results
