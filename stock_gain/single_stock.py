# sync_single_stock_lean.py

import akshare as ak
import pandas as pd
import os
import shutil
import time
from tqdm import tqdm


def single_stock(target_stock_code):
    # print(f"--- 开始为股票 {target_stock_code} 执行数据同步 ---")
    start_time = time.time()
    # --- 1/3. 从云端获取并准备 ---
    # print("步骤 1/3: 正在从云端获取并准备数据...")
    cloud_df = None
    for attempt in range(MAX_RETRIES):
        try:
            # 直接在链式调用中处理数据
            df_from_ak = ak.stock_zh_a_hist(
                symbol=target_stock_code,
                period="daily",
                start_date="19900101",
                end_date="22000101",
                adjust="qfq",
            )
            time.sleep(0.02)
            if not df_from_ak.empty:
                cloud_df = df_from_ak.rename(
                    columns={
                        "日期": "date",
                        "开盘": "open",
                        "收盘": "close",
                        "最高": "high",
                        "最低": "low",
                        "成交量": "volume",
                        "成交额": "amount",
                    }
                ).assign(
                    code=target_stock_code, date=lambda df: pd.to_datetime(df["date"])
                )
                cloud_df = cloud_df[
                    ["date", "code", "open", "high", "low", "close", "volume", "amount"]
                ]
                break
        except Exception as e:
            if attempt == MAX_RETRIES - 1:
                print(f"获取股票 {target_stock_code} 数据最终失败: {e}")
                return "failed:获取并准备数据"
            else:
                time.sleep((attempt + 1) * 2)

    if cloud_df is None or cloud_df.empty:
        print(f"未能获取到股票 {target_stock_code} 的数据，操作终止。")
        return "failed:未能获取到股票数据"

    # print(f"获取到 {len(cloud_df)} 条数据，准备同步...")
    # --- 3. 安全同步数据 ---

    # a. 准备临时目录
    if os.path.exists(TEMP_UPDATE_ROOT):
        shutil.rmtree(TEMP_UPDATE_ROOT)
    os.makedirs(TEMP_UPDATE_ROOT)
    # b. 找出云端数据涉及的所有分区
    cloud_df["year"] = cloud_df["date"].dt.year
    cloud_df["month"] = cloud_df["date"].dt.month
    partitions_to_sync = (
        cloud_df[["year", "month"]].drop_duplicates().to_records(index=False)
    )
    # print(f"步骤 2/3: 准备同步 {len(partitions_to_sync)} 个数据分区...步骤 3/3: 正在用新分区替换旧分区...")
    # c. 遍历分区，合并新旧数据，然后写入临时目录
    # for year, month in tqdm(partitions_to_sync, desc="合并并写入临时分区,用临时分区替换旧分区"):
    for year, month in partitions_to_sync:
        partition_path = os.path.join(DATA_ROOT, f"year={year}", f"month={month}")
        # 直接读取旧分区（如果存在）
        try:
            local_df = pd.read_parquet(partition_path)
        except (FileNotFoundError, IndexError):
            local_df = pd.DataFrame()

        # 从云端数据中筛选出本月的数据
        cloud_data_for_month = cloud_df[
            (cloud_df["year"] == year) & (cloud_df["month"] == month)
        ]
        # 直接合并，然后利用drop_duplicates去旧留新
        combined_df = pd.concat([local_df, cloud_data_for_month], ignore_index=True)
        # 按 'code' 和 'date' 去重，保留最后出现的记录 (也就是cloud_data)
        combined_df.drop_duplicates(subset=["code", "date"], keep="last", inplace=True)

        # 将合并、去重后的完整数据写入临时目录
        combined_df.to_parquet(
            TEMP_UPDATE_ROOT,
            engine="pyarrow",
            compression="snappy",
            partition_cols=["year", "month"],
            existing_data_behavior="overwrite_or_ignore",
        )
        # d. 原子替换所有受影响的分区
        source_path = os.path.join(TEMP_UPDATE_ROOT, f"year={year}", f"month={month}")
        dest_path = os.path.join(DATA_ROOT, f"year={year}", f"month={month}")
        if os.path.exists(dest_path):
            shutil.rmtree(dest_path)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        shutil.move(source_path, dest_path)
    # --- 4. 清理工作 ---
    shutil.rmtree(TEMP_UPDATE_ROOT)
    # print(f"\n--- 股票 {target_stock_code} 数据同步完成！ ---\n任务总耗时: {time.time() - start_time:.2f} 秒")
    return "successful"


if __name__ == "__main__":
    # --- 1. 配置参数 ---
    DATA_ROOT = "<data_root>/stock_data_parquet/"
    TEMP_UPDATE_ROOT = "<data_root>/temp_sync_stock_update/"
    path_stock_list_df = "<data_root>/stock_list_df.csv"
    PATH_LOG = "<data_root>/stock_parquet_gain/已下载股票日志.txt"
    MAX_RETRIES = 3
    # with open(PATH_LOG,'w',encoding='utf-8') as f:
    #     f.write('')
    #     f.close()
    target_stock_code = "601898"  # <--- 在这里修改你要同步的股票代码
    stock_list_df = pd.read_csv(path_stock_list_df, dtype={"代码": str})
    stock_list_df["代码"] = stock_list_df["代码"].str.zfill(6)
    market_codes = sorted(list(set(stock_list_df["代码"].tolist())))
    is_sh_main = stock_list_df["代码"].str.startswith("60")
    is_sz_main = stock_list_df["代码"].str.startswith("00")
    codes_sh = sorted(stock_list_df[is_sh_main]["代码"].values)  # 1823
    codes_sz = sorted(stock_list_df[is_sz_main]["代码"].values)  # 1623
    print(len(codes_sh), len(codes_sz))

    from datetime import datetime as dt

    for i in range(368, len(codes_sz)):
        str_results = single_stock(codes_sh[i])
        print(f"第{i}个股票{codes_sz[i]}结束")
        with open(
            PATH_LOG,
            "a",
            encoding="utf-8",
        ) as f:
            f.write(f"第{i}个股票{codes_sz[i]}结束,时间{dt.now()},结果{str_results}\n")
            f.close()
# import pandas as pd
# # --- 配置 ---
# DATA_ROOT = '<data_root>/stock_data_parquet/'
# target_code = '601898' # 你刚刚同步的股票代码
# # --- 读取数据 ---
# print(f"正在读取股票 {target_code} 的全部历史数据...")

# try:
#     # 使用 'filters' 参数进行谓词下推，极大地提高效率
#     df = pd.read_parquet(DATA_ROOT, engine='pyarrow',
#         filters=[('code', '==', target_code)])

#     if not df.empty:
#         df.set_index('date', inplace=True)
#         df.sort_index(inplace=True)

#         print("\n数据读取成功！")
#         print(f"数据形状: {df.shape} (行, 列)")
#         print(f"数据时间范围: 从 {df.index.min().date()} 到 {df.index.max().date()}")
#         print("\n--- 最新5条数据 ---")
#         print(df.tail())
#     else:
#         print(f"未在数据库中找到股票 {target_code} 的数据。")
# except Exception as e:
#     print(f"读取数据时发生错误: {e}")
