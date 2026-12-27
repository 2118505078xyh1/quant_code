import pandas as pd
import pyarrow.dataset as ds
import shutil
from tqdm import tqdm
import os

from pathlib import Path

_DATA_ROOT = Path(__file__).resolve().parents[2] / "data"

data_path = str(_DATA_ROOT / "data" / "stock_financial")
temp_path = str(_DATA_ROOT / "temp")
overwrite = True
data_path1 = str(_DATA_ROOT / "stock_data_parquet")
# shutil.rmtree(data_path)
os.makedirs(data_path, exist_ok=True)
os.makedirs(temp_path, exist_ok=True)
print("📥 正在读取 parquet 数据集...")
dataset = ds.dataset(data_path1, format="parquet", partitioning="hive")
# 加载为 pandas DataFrame
df = dataset.to_table().to_pandas()
if df.empty:
    raise ValueError("❌ 读取到的数据为空。")
print(f"📊 数据读取完毕，共计 {len(df)} 行，开始去重...")
df = df.drop_duplicates(subset=["code", "date"]).reset_index(drop=True)
print(f"✅ 去重后剩余 {len(df)} 行。")
required_cols = ["code", "报告期", "净资产收益率", "净利润", "扣非净利润", "销售毛利率", "营业总收入", "每股经营现金流", "资产负债率"]
existing_cols = [col for col in required_cols if col in df.columns]
df = df[existing_cols]
# 添加 year/month 分区列
df["date"] = pd.to_datetime(df["date"])
df["code"] = df["code"].astype(str)
# 分组按年、月合并
grouped = df.groupby(["code"])
for code, data_df in tqdm(grouped, desc="合并新数据到分区", total=len(grouped)):
    data_df.to_parquet(
        temp_path, engine="pyarrow", compression="snappy", partition_cols=["code"], index=False, existing_data_behavior="overwrite_or_ignore"
    )  #'delete_matching'	删除匹配再写 'overwrite_or_ignore'	覆盖或跳过 'error'（默认）	报错
if overwrite:
    print("♻️ 删除原数据目录并替换...")
    shutil.rmtree(data_path)
    shutil.move(temp_path, data_path)
    print(f"✅ 原数据已被处理后结果覆盖：{data_path}")
else:
    print(f"✅ 新数据已保存至：{temp_path}（原数据未改动）")
