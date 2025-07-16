# read_data_example.py

import pandas as pd
import os

# --- 配置参数 ---
# Parquet数据存储的根目录，现在是按年/月分区的
DATA_ROOT = "<data_root>/stock_data_parquet/"


def read_examples():
    """
    展示如何从按【年/月】分区的Parquet数据集中高效读取数据。
    """
    if not os.path.exists(DATA_ROOT) or not any(
        d.startswith("year=") for d in os.listdir(DATA_ROOT)
    ):
        print(f"数据目录不存在或为空: {DATA_ROOT}")
        print("请先运行数据下载脚本，并确保已按年/月分区存储。")
        return

    # --- 示例1: 读取 '南玻A(000012)' 的全部历史数据 ---
    # 即使数据按年/月分区，我们仍然可以对 'code' 列进行过滤。
    # Pyarrow 会自动扫描所有分区，但只读取包含相关数据的文件。
    print("--- 示例1: 读取 '南玻A(000012)' 的全部历史数据 ---")
    try:
        df_000012 = pd.read_parquet(
            DATA_ROOT, engine="pyarrow", filters=[("code", "==", "000012")]
        )
        print("数据读取成功！")
        print("数据形状 (行, 列):", df_000012.shape)
        # 按日期排序，确保数据是时间序列
        df_000012 = df_000012.sort_values("date").reset_index(drop=True)
        print("最新5条数据:")
        print(df_000012.tail())
    except Exception as e:
        print(f"读取失败: {e}")

    print("\n" + "=" * 50 + "\n")

    # --- 示例2: 读取 '平安银行(000001)' 在2023年的日线数据 ---
    # 这是按年/月分区最擅长的查询类型！
    # 我们可以直接在分区列上进行过滤，这会极大地提升读取速度。
    # Pyarrow 只会去访问 `year=2023` 这个目录下的12个文件，而不会扫描整个数据集。
    print("--- 示例2: 读取 '平安银行(000001)' 在2023年的日线数据 ---")
    try:
        df_000001_2023 = pd.read_parquet(
            DATA_ROOT,
            engine="pyarrow",
            filters=[("code", "==", "000001"), ("year", "==", 2023)],
        )  # 直接对分区列进行过滤，效率极高！
        print("数据读取成功！")
        print("数据形状 (行, 列):", df_000001_2023.shape)
        # 同样排序以确保顺序正确
        df_000001_2023 = df_000001_2023.sort_values("date").reset_index(drop=True)
        print("数据时段:")
        if not df_000001_2023.empty:
            print(
                f"从 {df_000001_2023['date'].min().date()} 到 {df_000001_2023['date'].max().date()}"
            )
            print("随机5条数据:")
            print(df_000001_2023.sample(min(5, len(df_000001_2023))))
        else:
            print("在2023年未找到该股票的数据。")
    except Exception as e:
        print(f"读取失败: {e}")

    print("\n" + "=" * 50 + "\n")

    # --- 示例3: 读取2024年1月份的所有股票数据 ---
    # 这个查询同样非常高效，因为它直接利用了分区。
    print("--- 示例3: 读取2024年1月份的所有股票数据 ---")
    try:
        df_jan_2024 = pd.read_parquet(
            DATA_ROOT,
            engine="pyarrow",
            filters=[("year", "==", 2024), ("month", "==", 1)],
        )
        print("数据读取成功！")
        print("数据形状 (行, 列):", df_jan_2024.shape)
        print("部分数据预览 (随机样本):")
        print(df_jan_2024.sample(min(5, len(df_jan_2024))))
    except Exception as e:
        print(f"读取失败: {e}")

    print("\n" + "=" * 50 + "\n")

    # --- 示例4: 读取指定一天 (2024-02-05) 的所有股票数据 ---
    # 即使分区是按月，我们仍然可以过滤到天。
    # Pyarrow会先定位到 `year=2024/month=2` 这个分区，然后读取该文件并在内存中过滤出特定日期。
    print("--- 示例4: 读取指定一天 (2024-02-05) 的所有股票数据 ---")
    target_date = pd.to_datetime("2024-02-05")
    try:
        df_single_day = pd.read_parquet(
            DATA_ROOT,
            engine="pyarrow",
            filters=[
                ("year", "==", target_date.year),
                ("month", "==", target_date.month),
                ("date", "==", target_date),
            ],
        )
        print("数据读取成功！")
        print(f"在 {target_date.date()} 共有 {len(df_single_day)} 只股票有交易数据。")
        print("部分数据预览:")
        print(df_single_day.head())
    except Exception as e:
        print(f"读取失败: {e}")


if __name__ == "__main__":
    read_examples()
