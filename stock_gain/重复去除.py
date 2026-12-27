import pandas as pd
import pyarrow.dataset as ds
import shutil
from tqdm import tqdm

from pathlib import Path

_DATA_ROOT = Path(__file__).resolve().parents[2] / "data"


def deduplicate_parquet_folder(folder_path, subset=None, temp_path=None, overwrite=True):
    """
    去除 Parquet 数据集中重复行并按年/月重新分区保存。

    参数：
    - folder_path: 原始 parquet 数据目录
    - subset: 用于去重的列（例如 ['code', 'date']）
    - temp_path: 临时保存路径（建议不同于原目录）
    - overwrite: 是否用处理后结果替换原数据
    """
    if temp_path is None:
        temp_path = folder_path.rstrip("/") + "_deduped"

    print("📥 正在读取 parquet 数据集...")
    dataset = ds.dataset(folder_path, format="parquet", partitioning="hive")

    # 加载为 pandas DataFrame
    df = dataset.to_table().to_pandas()

    if df.empty:
        raise ValueError("❌ 读取到的数据为空。")

    print(f"📊 数据读取完毕，共计 {len(df)} 行，开始去重...")
    df = df.drop_duplicates(subset=subset).reset_index(drop=True)
    print(f"✅ 去重后剩余 {len(df)} 行。")

    # 添加 year/month 分区列
    df["date"] = pd.to_datetime(df["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month

    # 分组按年、月合并
    grouped = df.groupby(["year", "month"])

    for (year, month), data_for_month in tqdm(grouped, desc="合并新数据到分区", total=len(grouped)):
        data_for_month.to_parquet(
            temp_path, engine="pyarrow", compression="snappy", partition_cols=["year", "month"], existing_data_behavior="overwrite_or_ignore"
        )  # PyArrow >= 14

    if overwrite:
        print("♻️ 删除原数据目录并替换...")
        shutil.rmtree(folder_path)
        shutil.move(temp_path, folder_path)
        print(f"✅ 原数据已被处理后结果覆盖：{folder_path}")
    else:
        print(f"✅ 新数据已保存至：{temp_path}（原数据未改动）")


folder = str(_DATA_ROOT / "stock_data_parquet")
deduplicate_parquet_folder(folder_path=folder, subset=["code", "date"], overwrite=True)
