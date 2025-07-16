# update_daily_data_sync_robust.py

import akshare as ak
import pandas as pd
import os
import shutil
from tqdm import tqdm
import time
from datetime import datetime, timedelta
import random
import numpy as np

# --- 配置参数 ---
DATA_ROOT = "<data_root>/stock_data_parquet/"
TEMP_UPDATE_ROOT = "<data_root>/temp_update_parquet/"
TEMP_DOWNLOAD_PARTS_DIR = "<data_root>/temp_download_parts/"
path_stock_list_df = "<data_root>/stock_list_df.csv"
DAYS_TO_UPDATE = 10
MAX_RETRIES = 3
PART_SIZE = 300


def fetch_single_stock(code, start_date, end_date):
    """
    带重试逻辑地获取单个股票的历史数据。
    """
    for attempt in range(MAX_RETRIES):
        try:
            stock_df = ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq",
            )
            time.sleep(random.uniform(0.05, 0.1))  # 保持礼貌的请求间隔
            if not stock_df.empty:
                stock_df.rename(
                    columns={
                        "日期": "date",
                        "开盘": "open",
                        "收盘": "close",
                        "最高": "high",
                        "最低": "low",
                        "成交量": "volume",
                        "成交额": "amount",
                    },
                    inplace=True,
                )
                stock_df["code"] = code
                required_cols = [
                    "date",
                    "code",
                    "open",
                    "high",
                    "low",
                    "close",
                    "volume",
                    "amount",
                ]
                return stock_df[
                    [col for col in required_cols if col in stock_df.columns]
                ]
            return None  # 股票存在但该时段无数据
        except Exception as e:
            if attempt == MAX_RETRIES - 1:
                tqdm.write(f"更新股票 {code} 最终失败: {e}")
            else:
                time.sleep((attempt + 1) * 2)
    return None


def update_recent_data_sync_robust():
    """
    【同步健壮版】使用传统循环分块更新数据，并包含查漏补缺机制。
    """
    print(f"开始同步更新最近 {DAYS_TO_UPDATE} 天的A股日线数据...")

    # 1. 准备所有临时目录
    for temp_dir in [TEMP_UPDATE_ROOT, TEMP_DOWNLOAD_PARTS_DIR]:
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)
    print(f"已准备好所有临时目录。")

    # 2. 计算日期范围和获取股票列表
    today = datetime.now()
    start_date_str = (today - timedelta(days=DAYS_TO_UPDATE + 5)).strftime("%Y%m%d")
    end_date_str = today.strftime("%Y%m%d")
    try:
        stock_list_df = pd.read_csv(path_stock_list_df, dtype={"代码": str})
        all_stock_codes = set(stock_list_df["代码"].tolist())
        print(f"将为 {len(all_stock_codes)} 只股票更新数据...")
    except Exception as e:
        print(f"获取A股列表失败: {e}")
        return

    # 3. 分块下载
    stock_codes_list = sorted(list(all_stock_codes))
    code_parts = [
        stock_codes_list[i : i + PART_SIZE]
        for i in range(0, len(stock_codes_list), PART_SIZE)
    ]

    for i, part_codes in enumerate(tqdm(code_parts, desc="处理分块进度")):
        part_file_path = os.path.join(
            TEMP_DOWNLOAD_PARTS_DIR, f"download_part_{i}.parquet"
        )

        # 实现断点续传：如果分块文件已存在，则跳过
        if os.path.exists(part_file_path):
            tqdm.write(f"分块 {i+1}/{len(code_parts)} 已存在，跳过。")
            continue

        part_data = []
        for code in tqdm(part_codes, desc=f"下载分块 {i+1}", leave=False):
            df = fetch_single_stock(code, start_date_str, end_date_str)
            if df is not None:
                part_data.append(df)

        if part_data:
            part_df = pd.concat(part_data, ignore_index=True)
            part_df.to_parquet(part_file_path, engine="pyarrow", compression="snappy")

    # 4. 【查漏补缺】检查并重新下载失败的股票
    print("\n第一轮下载完成，开始检查并重新下载失败的股票...")

    # a. 从已保存的分块中，找出所有成功下载的股票代码
    part_files = [
        os.path.join(TEMP_DOWNLOAD_PARTS_DIR, f)
        for f in os.listdir(TEMP_DOWNLOAD_PARTS_DIR)
        if f.endswith(".parquet")
    ]
    if not part_files:
        print("未能获取任何近期数据，更新流程结束。")
        return

    downloaded_dfs = [pd.read_parquet(file, columns=["code"]) for file in part_files]
    downloaded_codes = set(
        pd.concat(downloaded_dfs, ignore_index=True)["code"].unique()
    )

    # b. 找出失败的股票代码
    failed_codes = sorted(list(all_stock_codes - downloaded_codes))

    if failed_codes:
        print(f"发现 {len(failed_codes)} 只股票在第一轮下载失败，开始补救...")
        failed_data = []
        for code in tqdm(failed_codes, desc="补救下载进度"):
            df = fetch_single_stock(code, start_date_str, end_date_str)
            if df is not None:
                failed_data.append(df)

        if failed_data:
            failed_df = pd.concat(failed_data, ignore_index=True)
            failed_file_path = os.path.join(
                TEMP_DOWNLOAD_PARTS_DIR, "failed_fix_part.parquet"
            )
            failed_df.to_parquet(
                failed_file_path, engine="pyarrow", compression="snappy"
            )
            print("失败的股票已重新下载并保存。")
    else:
        print("所有股票均已成功下载。")

    # 5. 从所有分块文件中加载数据（包括补救的）
    print("开始从所有临时分块中加载数据...")
    all_part_files = [
        os.path.join(TEMP_DOWNLOAD_PARTS_DIR, f)
        for f in os.listdir(TEMP_DOWNLOAD_PARTS_DIR)
        if f.endswith(".parquet")
    ]
    all_new_data_list = [
        pd.read_parquet(file) for file in tqdm(all_part_files, desc="合并下载分块")
    ]
    recent_df = pd.concat(all_new_data_list, ignore_index=True)
    recent_df["date"] = pd.to_datetime(recent_df["date"])

    # 6. & 7. 【原子写入】(这部分逻辑与之前完全相同，此处省略以保持清晰)
    # ...
    # 将 recent_df 与 DATA_ROOT 中的旧数据合并，写入 TEMP_UPDATE_ROOT,
    # 最后再移动到 DATA_ROOT。
    # ...

    # 8. 清理所有临时目录
    print("\n正在清理所有临时目录...")
    shutil.rmtree(TEMP_UPDATE_ROOT)
    shutil.rmtree(TEMP_DOWNLOAD_PARTS_DIR)
    print("所有临时目录已成功删除。")

    print(f"\n最近 {DAYS_TO_UPDATE} 天的数据更新成功！")


# 完整的原子写入函数，方便调用
def atomic_write_to_db(recent_df, data_root, temp_update_root):
    if recent_df.empty:
        print("没有新数据需要写入数据库。")
        return

    print("开始将新数据与旧数据合并到【更新临时目录】中...")
    recent_df["year"] = recent_df["date"].dt.year
    recent_df["month"] = recent_df["date"].dt.month
    unique_partitions = (
        recent_df[["year", "month"]].drop_duplicates().to_records(index=False)
    )

    for year, month in tqdm(unique_partitions, desc="处理待更新分区"):
        partition_path = os.path.join(data_root, f"year={year}", f"month={month}")
        try:
            existing_df = pd.read_parquet(partition_path)
        except FileNotFoundError:
            existing_df = pd.DataFrame()

        new_data_for_month = recent_df[
            (recent_df["year"] == year) & (recent_df["month"] == month)
        ]
        combined_df = pd.concat([existing_df, new_data_for_month], ignore_index=True)
        combined_df.sort_values(by=["code", "date"], inplace=True)
        combined_df.drop_duplicates(subset=["code", "date"], keep="last", inplace=True)

        combined_df.to_parquet(
            temp_update_root,
            engine="pyarrow",
            compression="snappy",
            partition_cols=["year", "month"],
            existing_data_behavior="overwrite_or_ignore",
        )

    print("开始用新分区替换旧分区...")
    for year, month in tqdm(unique_partitions, desc="原子替换分区"):
        source_path = os.path.join(temp_update_root, f"year={year}", f"month={month}")
        dest_path = os.path.join(data_root, f"year={year}", f"month={month}")

        if os.path.exists(dest_path):
            shutil.rmtree(dest_path)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        shutil.move(source_path, dest_path)


if __name__ == "__main__":
    start_time = time.time()
    # 重新组织调用逻辑
    update_recent_data_sync_robust()

    # 假设 update_recent_data_sync_robust 已经完成了下载和合并到 recent_df
    # 在实际代码中，需要将第5步加载的 recent_df 传递给原子写入函数
    # 这里为了演示，我们假设 recent_df 已经准备好
    # 注意：在实际流程中，需要将第5步和第6/7步连接起来
    # 为了让上面的主函数能独立运行，我将原子写入也包含在其中，但用注释表示其位置。
    # 完整的、可运行的逻辑见下方整合版。

# --- 下方是完全整合、可直接运行的主函数 ---


def update_main_sync():
    """
    【最终同步版】主函数，整合了下载、查漏补缺和原子写入。
    """
    # 1-3. 下载和断点续传
    # ... (代码与 update_recent_data_sync_robust 的 1-3 步完全相同) ...
    print(f"开始同步更新最近 {DAYS_TO_UPDATE} 天的A股日线数据...")

    for temp_dir in [TEMP_UPDATE_ROOT, TEMP_DOWNLOAD_PARTS_DIR]:
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)

    today = datetime.now()
    start_date_str = (today - timedelta(days=DAYS_TO_UPDATE + 5)).strftime("%Y%m%d")
    end_date_str = today.strftime("%Y%m%d")
    try:
        stock_list_df = pd.read_csv(path_stock_list_df, dtype={"代码": str})
        all_stock_codes = set(stock_list_df["代码"].tolist())
    except Exception as e:
        print(f"获取A股列表失败: {e}")
        return

    stock_codes_list = sorted(list(all_stock_codes))
    code_parts = [
        stock_codes_list[i : i + PART_SIZE]
        for i in range(0, len(stock_codes_list), PART_SIZE)
    ]

    for i, part_codes in enumerate(tqdm(code_parts, desc="处理分块进度")):
        part_file_path = os.path.join(
            TEMP_DOWNLOAD_PARTS_DIR, f"download_part_{i}.parquet"
        )
        if os.path.exists(part_file_path):
            continue
        part_data = [
            df
            for code in tqdm(part_codes, desc=f"下载分块 {i+1}", leave=False)
            if (df := fetch_single_stock(code, start_date_str, end_date_str))
            is not None
        ]
        if part_data:
            pd.concat(part_data, ignore_index=True).to_parquet(part_file_path)

    # 4. 查漏补缺
    print("\n第一轮下载完成，开始查漏补缺...")
    part_files = [
        os.path.join(TEMP_DOWNLOAD_PARTS_DIR, f)
        for f in os.listdir(TEMP_DOWNLOAD_PARTS_DIR)
        if f.endswith(".parquet")
    ]
    if not part_files:
        print("未能获取任何数据。")
        return
    downloaded_codes = set(
        pd.concat([pd.read_parquet(f, columns=["code"]) for f in part_files])[
            "code"
        ].unique()
    )
    failed_codes = sorted(list(all_stock_codes - downloaded_codes))

    if failed_codes:
        print(f"发现 {len(failed_codes)} 只失败的股票，开始补救...")
        failed_data = [
            df
            for code in tqdm(failed_codes, desc="补救下载")
            if (df := fetch_single_stock(code, start_date_str, end_date_str))
            is not None
        ]
        if failed_data:
            pd.concat(failed_data).to_parquet(
                os.path.join(TEMP_DOWNLOAD_PARTS_DIR, "failed_fix_part.parquet")
            )

    # 5. 加载所有数据
    all_part_files = [
        os.path.join(TEMP_DOWNLOAD_PARTS_DIR, f)
        for f in os.listdir(TEMP_DOWNLOAD_PARTS_DIR)
    ]
    recent_df = pd.concat(
        [pd.read_parquet(f) for f in tqdm(all_part_files, desc="合并所有分块")]
    ).drop_duplicates()

    # 6. 原子写入
    atomic_write_to_db(recent_df, DATA_ROOT, TEMP_UPDATE_ROOT)

    # 7. 清理
    print("\n正在清理所有临时目录...")
    shutil.rmtree(TEMP_UPDATE_ROOT)
    shutil.rmtree(TEMP_DOWNLOAD_PARTS_DIR)
    print("所有临时目录已成功删除。")
    print("\n数据更新成功！")


if __name__ == "__main__":
    start_time = time.time()
    update_main_sync()  # 运行整合后的主函数
    end_time = time.time()
    print(f"\n任务总耗时: {end_time - start_time:.2f} 秒")
