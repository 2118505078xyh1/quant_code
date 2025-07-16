# download.py
import random
import akshare as ak
import pandas as pd
import os
import shutil
import time
from tqdm import tqdm
import numpy as np
import pyarrow.dataset as ds

# 配置
path_stock = "<data_root>/stock_chose/stockpool2.csv"
temp1_root = "<data_root>/temp1_root/"
temp2_root = "<data_root>/temp2_root/"
data_root = "<data_root>/stock_data_parquet/"
part_size = 30  # 每个分块的大小
# 初始化
time_init = time.time()
if not os.path.exists(data_root):
    raise FileNotFoundError(f"数据根目录不存在: {data_root}。")
os.makedirs(temp1_root, exist_ok=True)
print(f"数据校验器初始化成功，目标目录: {data_root}临时分块目录: {temp1_root}")
# 获取本地和需要下载代码列表,找出差异
print("正在获取需要下载的股票代码列表...")
stock_list_df = pd.read_csv(path_stock)
stock_list_df["code"] = stock_list_df["code"].astype(str).str.zfill(6)
market_codes = set(stock_list_df["code"].tolist())
market_codes = set(["300875", "002125", "301176", "002017", "601991"])
print(f"当前A股市场共有 {len(market_codes)} 只股票。")
if not market_codes:
    raise ("需要下载的股票代码列表为空")
print("正在读取本地已下载的股票代码列表...")
try:
    df_codes = pd.read_parquet(
        data_root,
        engine="pyarrow",
        filters=[("date", "==", pd.to_datetime("2025-6-27"))],
        columns=["code"],
    )
    downloaded_codes = set(df_codes["code"].unique())
    print(f"本地数据库中已找到 {len(downloaded_codes)} 只股票。")
except Exception as e:
    print(f"读取本地股票列表失败: {e}")
    downloaded_codes = set()
missing_codes = sorted(list(market_codes - downloaded_codes))
print(missing_codes)
if not missing_codes:
    print("\n检查完成：数据完整，无需补充下载。")
    if os.path.exists(temp1_root):
        shutil.rmtree(temp1_root)
    exit()
print(f"\n检查完成：发现 {len(missing_codes)} 只缺失或下载失败的股票。")
#  计算分块数量，分块下载
num_parts = max(1, int(np.ceil(len(missing_codes) / part_size)))
print(f"将下载任务分为 {num_parts} 个部分进行。")
code_parts = np.array_split(missing_codes, num_parts)
for i, part in enumerate(code_parts):
    codes_part = part.tolist()
    part_num = i + 1
    total_parts = num_parts
    part_file_path = os.path.join(temp1_root, f"missing_part_{part_num}.parquet")
    if os.path.exists(part_file_path):
        print(f"临时文件 'missing_part_{part_num}.parquet' 已存在，跳过下载。")
        continue
    print(
        f"\n----- 开始下载第 {part_num}/{total_parts} 部分 ({len(codes_part)} 只股票) -----"
    )
    part_data = []
    for code in tqdm(codes_part, desc=f"下载第 {part_num} 部分"):
        try:
            stock_df = ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date="19900101",
                end_date="22000101",
                adjust="qfq",
            )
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
                existing_cols = [
                    col for col in required_cols if col in stock_df.columns
                ]
                part_data.append(stock_df[existing_cols])
            time.sleep(random.uniform(0, 0.3))
        except Exception as e:
            tqdm.write(f"下载股票 {code} 数据时出错: {e}")
            continue
    if not part_data:
        print(f"第 {part_num} 部分未能下载任何有效数据。")
        continue
    part_df = pd.concat(part_data, ignore_index=True)
    part_df.to_parquet(part_file_path, engine="pyarrow", compression="snappy")
    print(f"第 {part_num} 部分已成功保存到临时目录。")
# 合并所有下载的临时分块文件
print("\n----- 所有部分下载完成，开始合并临时文件 -----")
newly_downloaded_data_list = []
temp_files = [
    os.path.join(temp1_root, f)
    for f in os.listdir(temp1_root)
    if f.endswith(".parquet")
]
if not temp_files:
    raise ("没有下载到任何新数据，流程结束。")
for file_path in tqdm(temp_files, desc="读取临时分块"):
    newly_downloaded_data_list.append(pd.read_parquet(file_path))
dataset = ds.dataset(data_root, format="parquet", partitioning="hive")
# 加载为 pandas DataFrame
df_original = dataset.to_table().to_pandas()
newly_downloaded_data_list.append(df_original)
# 将新数据合并到主数据库
if newly_downloaded_data_list:
    new_df = pd.concat(newly_downloaded_data_list, ignore_index=True)
    subset = ["code", "date"]
    new_df = new_df.drop_duplicates(subset=subset).reset_index(drop=True)
    if new_df.empty:
        raise ("没有新数据需要合并。")
    print("\n----- 开始将新数据增量合并到Parquet数据库 -----")
    # 准备新数据以进行分区
    new_df["date"] = pd.to_datetime(new_df["date"])
    new_df["year"] = new_df["date"].dt.year
    new_df["month"] = new_df["date"].dt.month
    # 按(年, 月)分组，逐个分区进行合并
    grouped = new_df.groupby(["year", "month"])
    for (year, month), data_for_month in tqdm(
        grouped, desc="合并新数据到分区", total=len(grouped)
    ):
        data_for_month.to_parquet(
            temp2_root,
            engine="pyarrow",
            compression="snappy",
            partition_cols=["year", "month"],
            existing_data_behavior="overwrite_or_ignore",
        )
    print("所有新数据已成功合并到数据库！")
#  清理临时目录
shutil.rmtree(temp1_root)
print("正在清理临时分块文件...")
shutil.rmtree(data_root)
shutil.move(temp2_root, data_root)
print(
    f"已成功删除临时目录: {temp1_root}\n查漏补缺流程全部完成！\n总用时{time.time()-time_init:.2f}s"
)
