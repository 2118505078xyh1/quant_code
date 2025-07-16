# verify_and_redownload.py

import akshare as ak
import pandas as pd
import os
import shutil
import time
from tqdm import tqdm
import numpy as np  # 用于分割列表
import random

# --- 配置参数 ---
path_stock_list_df = "<data_root>/stock_list_df.csv"
MAX_RETRIES = 3
PART_SIZE = 200  # 每个分块的大小
DATA_ROOT_PATH = "<data_root>/stock_data_parquet/"
TEMP_VERIFY_ROOT = "<data_root>/stock_data_parquet_temp_verify/"  # 用于校验的临时目录


class DataVerifier:
    """
    一个用于校验、增量下载和合并A股数据的健壮类。
    """

    def __init__(self, data_root, temp_dir):
        """
        初始化校验器。

        Args:
            data_root (str): 按年/月分区的Parquet数据的根目录。
            temp_dir (str): 用于存放临时下载分块文件的目录。
        """
        self.data_root = data_root
        self.temp_dir = temp_dir

        if not os.path.exists(self.data_root):
            raise FileNotFoundError(
                f"数据根目录不存在: {self.data_root}\n请先运行全量下载脚本。"
            )

        os.makedirs(self.temp_dir, exist_ok=True)
        print(f"数据校验器初始化成功，目标目录: {self.data_root}")
        print(f"临时分块目录: {self.temp_dir}")

    def get_downloaded_codes(self):
        """高效地从Parquet数据集中获取所有已下载的股票代码。"""
        print("正在读取本地已下载的股票代码列表...")
        try:
            df_codes = pd.read_parquet(
                self.data_root, columns=["code"], engine="pyarrow"
            )
            downloaded_codes = set(df_codes["code"].unique())
            print(f"本地数据库中已找到 {len(downloaded_codes)} 只股票。")
            return downloaded_codes
        except Exception as e:
            print(f"读取本地股票列表失败: {e}")
            return set()

    def get_market_codes(self):
        """从文件获取当前全市场A股代码列表。"""
        print("正在从文件获取最新的A股列表...")
        try:
            stock_list_df = pd.read_csv(path_stock_list_df, dtype={"代码": str})
            market_codes = set(stock_list_df["代码"].tolist())
            print(f"当前A股市场共有 {len(market_codes)} 只股票。")
            return market_codes
        except Exception as e:
            print(f"获取A股列表失败: {e}")
            return set()

    def download_stock_part(self, codes_part, part_num, total_parts):
        """
        下载指定部分股票列表的数据，并将其保存为临时Parquet文件。
        """
        part_file_path = os.path.join(self.temp_dir, f"missing_part_{part_num}.parquet")
        if os.path.exists(part_file_path):
            print(f"临时文件 'missing_part_{part_num}.parquet' 已存在，跳过下载。")
            return

        print(
            f"\n----- 开始下载第 {part_num}/{total_parts} 部分 ({len(codes_part)} 只股票) -----"
        )
        part_data = []
        for code in tqdm(codes_part, desc=f"下载第 {part_num} 部分"):
            for attempt in range(MAX_RETRIES):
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
                        stock_df = stock_df[
                            [col for col in required_cols if col in stock_df.columns]
                        ]
                        part_data.append(stock_df)
                    time.sleep(random.uniform(0.1, 0.2))  # 随机延时
                    break
                except Exception as e:
                    if attempt == MAX_RETRIES - 1:
                        tqdm.write(f"下载股票 {code} 最终失败: {e}")
                    else:
                        time.sleep((attempt + 1) * 2)
        if not part_data:
            print(f"第 {part_num} 部分未能下载任何有效数据。")
            return

        part_df = pd.concat(part_data, ignore_index=True)
        part_df.to_parquet(part_file_path, engine="pyarrow", compression="snappy")
        print(f"第 {part_num} 部分已成功保存到临时目录。")

    def merge_new_data_to_db(self, new_df):
        """将新下载的数据安全地、增量地合并到现有的按年/月分区的Parquet数据库中。"""
        if new_df.empty:
            print("没有新数据需要合并。")
            return

        print("\n----- 开始将新数据增量合并到Parquet数据库 -----")
        new_df["date"] = pd.to_datetime(new_df["date"])
        new_df["year"] = new_df["date"].dt.year
        new_df["month"] = new_df["date"].dt.month

        grouped = new_df.groupby(["year", "month"])
        for (year, month), data_for_month in tqdm(
            grouped, desc="合并新数据到分区", total=len(grouped)
        ):
            data_for_month.to_parquet(
                self.data_root,
                engine="pyarrow",
                compression="snappy",
                partition_cols=["year", "month"],
                existing_data_behavior="overwrite_or_ignore",
            )
        print("所有新数据已成功合并到数据库！")

    def run(self):
        """执行完整的数据校验和修复流程，包括分块下载。"""
        # 1. 找出差异
        downloaded_codes = self.get_downloaded_codes()
        market_codes = self.get_market_codes()
        if not market_codes:
            return
        missing_codes = sorted(list(market_codes - downloaded_codes))
        over_codes = sorted(list(downloaded_codes - market_codes))
        print(missing_codes, over_codes)

        if not missing_codes:
            print("\n检查完成：数据完整，无需补充下载。")
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
            return

        print(f"\n检查完成：发现 {len(missing_codes)} 只缺失或下载失败的股票。")

        # 2. 分块下载
        num_parts = int(np.ceil(len(missing_codes) / PART_SIZE))
        print(f"将下载任务分为 {num_parts} 个部分进行 (每部分约{PART_SIZE}只)。")
        code_parts = np.array_split(missing_codes, num_parts)
        for i, part in enumerate(code_parts):
            self.download_stock_part(part.tolist(), i + 1, num_parts)

        # 3. 合并所有下载的临时分块文件
        print("\n----- 所有部分下载完成，开始合并临时文件 -----")
        temp_files = [
            os.path.join(self.temp_dir, f)
            for f in os.listdir(self.temp_dir)
            if f.endswith(".parquet")
        ]
        if not temp_files:
            print("没有下载到任何新数据，流程结束。")
            shutil.rmtree(self.temp_dir)
            print(f"已成功删除临时目录: {self.temp_dir}")
            return

        newly_downloaded_data_list = [
            pd.read_parquet(file) for file in tqdm(temp_files, desc="读取临时分块")
        ]
        final_new_df = pd.concat(newly_downloaded_data_list, ignore_index=True)

        # 4. 将新数据合并到主数据库
        self.merge_new_data_to_db(final_new_df)

        # 5. 清理临时目录
        print("正在清理临时分块文件...")
        shutil.rmtree(self.temp_dir)
        print(f"已成功删除临时目录: {self.temp_dir}")

        print("\n查漏补缺流程全部完成！")


if __name__ == "__main__":

    # --- 执行 ---
    try:
        verifier = DataVerifier(
            DATA_ROOT_PATH,
            TEMP_VERIFY_ROOT,
        )
        verifier.run()
    except Exception as e:
        print(f"\n程序运行出错: {e}")
