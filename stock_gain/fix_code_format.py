# fix_code_format.py

import pandas as pd
import os
import shutil
from tqdm import tqdm

from pathlib import Path

_DATA_ROOT = Path(__file__).resolve().parents[2] / "data"

# --- 配置参数 ---
DATA_ROOT = str(_DATA_ROOT / "stock_data_parquet") + "/"
# 创建一个临时目录用于安全的写回操作，防止中途失败破坏数据
TEMP_FIX_DIR = str(_DATA_ROOT / "temp_fix_code") + "/"


def fix_code_format_in_partitions():
    """
    遍历所有分区，检查并修复'code'列的格式，确保为6位带前导零的字符串。
    """
    if not os.path.exists(DATA_ROOT):
        print(f"数据目录不存在: {DATA_ROOT}")
        return
    # 1. 获取所有分区路径
    partition_paths = []
    for dirpath, dirnames, filenames in os.walk(DATA_ROOT):
        # 如果当前目录包含 .parquet 文件，就认为它是一个分区目录
        if any(fname.endswith(".parquet") for fname in filenames):
            partition_paths.append(dirpath)
    all_partitions = partition_paths
    if not all_partitions:
        print("未找到任何数据分区。")
        return
    print(f"开始检查并修复 {len(all_partitions)} 个分区中的股票代码格式...")
    # 2. 遍历每个分区进行修复
    for partition_path in tqdm(all_partitions, desc="修复分区进度"):
        try:
            # a. 读取整个分区的数据
            df = pd.read_parquet(partition_path, engine="pyarrow")
            if "code" not in df.columns:
                tqdm.write(f"警告: 分区 {os.path.basename(partition_path)} 中没有 'code' 列，已跳过。")
                continue
            # b. 检查是否需要修复
            #    高效检查：如果所有代码的长度都是6，则无需修复
            code_lengths = df["code"].astype(str).str.len()
            if (code_lengths == 6).all():
                # tqdm.write(f"分区 {os.path.basename(partition_path)} 无需修复，已跳过。")
                continue

            tqdm.write(f"发现需要修复的分区: {partition_path}")

            # c. 在内存中修复 'code' 列
            #    使用 .zfill(6) 在左边补零，直到总长度为6
            df["code"] = df["code"].astype(str).str.zfill(6)

            # d. 安全地写回数据（使用临时目录）
            #    首先，将修复后的数据写入临时位置
            #    这里我们不使用分区写入，因为我们是针对单个分区文件操作
            temp_file_path = os.path.join(TEMP_FIX_DIR, "fixed_partition.parquet")
            os.makedirs(TEMP_FIX_DIR, exist_ok=True)
            df.to_parquet(temp_file_path, engine="pyarrow", compression="snappy")

            #    然后，用修复后的文件替换旧的整个分区目录
            #    这是为了保持原始的分区结构 (year=.../month=...)
            shutil.rmtree(partition_path)  # 删除旧的、有问题的分区目录
            os.makedirs(partition_path)  # 重新创建空的同名目录

            #    将修复好的单个文件移动到新的分区目录中
            #    Parquet数据集通常期望分区目录下有一个或多个文件
            final_file_name = os.path.basename(temp_file_path).replace("fixed_partition", "data")
            shutil.move(temp_file_path, os.path.join(partition_path, final_file_name))

        except Exception as e:
            tqdm.write(f"处理分区 {partition_path} 时发生错误: {e}")
            # 清理临时文件，以防万一
            if os.path.exists(TEMP_FIX_DIR):
                shutil.rmtree(TEMP_FIX_DIR)
            continue

    # 3. 清理临时目录
    if os.path.exists(TEMP_FIX_DIR):
        shutil.rmtree(TEMP_FIX_DIR)

    print("\n所有分区的股票代码格式修复完成！")


if __name__ == "__main__":
    fix_code_format_in_partitions()
