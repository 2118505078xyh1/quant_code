# download_finance.py
import akshare as ak
import pandas as pd
import os
import shutil
import time
from tqdm import tqdm
import numpy as np  # 用于分割列表
import random
import pyarrow.dataset as ds
import duckdb


def to_float(required_convert_cols, part_df):
    for col in required_convert_cols:  # 先统一转成字符串，再进行替换，最后转为数字
        if col in part_df.columns:
            temp_series = pd.to_numeric(part_df[col], errors="coerce")
            s_work = part_df[col].astype(str).str.strip()
            # --- 识别并替换特殊非数值字符串为 NaN ---
            nan_equivalents = ["false", "true", "--", "none", "nan", ""]
            s_work[s_work.str.lower().isin(nan_equivalents)] = np.nan
            # --- 统一处理单位和符号 ---
            result = pd.Series(np.nan, index=part_df[col].index, dtype=float)
            # 创建布尔掩码(mask)来识别不同类型的字符串 na=False确保空值不参与判断，避免警告
            is_wanyi = s_work.str.contains("万亿", na=False)
            is_yi = s_work.str.contains("亿", na=False)
            is_wan = s_work.str.contains("万", na=False)
            is_pct = s_work.str.contains("%", na=False)
            # --- 分别处理每种情况 ---
            # 最高优先级：同时包含'万'和'亿'
            mask_wanyuan = is_wanyi
            if mask_wanyuan.any():
                # 替换掉所有单位，然后乘以 10^12
                nums_str = s_work[mask_wanyuan].str.replace("万亿", "", regex=False)
                nums = pd.to_numeric(nums_str, errors="coerce")
                result.loc[mask_wanyuan] = nums * 1e12
            # 处理带'亿'的不带万
            mask_yi_only = ~is_wan & is_yi
            if mask_yi_only.any():
                nums = pd.to_numeric(
                    s_work[is_yi].str.replace("亿", "", regex=False), errors="coerce"
                )
                result.loc[is_yi] = nums * 1e8
            # 处理带'万'的 且不带'亿'
            mask_wan_only = is_wan & ~is_yi
            if mask_wan_only.any():
                nums = pd.to_numeric(
                    s_work[mask_wan_only].str.replace("万", "", regex=False),
                    errors="coerce",
                )
                result.loc[mask_wan_only] = nums * 1e4
            # 处理带'%'的
            mask_pct_only = is_pct & ~is_yi & ~is_wan
            if mask_pct_only.any():
                nums = pd.to_numeric(
                    s_work[mask_pct_only].str.replace("%", "", regex=False),
                    errors="coerce",
                )
                result.loc[mask_pct_only] = nums / 100.0
            # --- 处理剩余的、看起来像普通数字的字符串 --- 这些是不包含任何特殊单位，也不是空值的行
            mask_plain = ~is_wanyi & ~is_yi & ~is_wan & ~is_pct & s_work.notna()
            if mask_plain.any():
                # 移除千位分隔符','后，直接转换为数字 errors='coerce'会把任何仍然无法转换的（比如意外的字母）变成NaN
                result.loc[mask_plain] = pd.to_numeric(
                    s_work[mask_plain].str.replace(",", "", regex=False),
                    errors="coerce",
                )
            part_df[col] = result.astype(float).round(5)
        else:
            print(f"{col}列在DataFrame不存在")
    return part_df


if __name__ == "__main__":
    time_init = time.time()
    # --- 配置 ---
    dirname1 = os.path.dirname(__file__)
    dirname2 = os.path.dirname(dirname1)
    path_stock_list = os.path.join(dirname2, "stock_chose/stockpool1.csv")
    # path_stock_list = '<data_root>/stock_chose/stock_hs300.csv'
    data_root = os.path.join(dirname2, "stock_data_finance/")
    temp1_root = os.path.join(dirname2, "temp_finance_parts1/")
    temp2_root = os.path.join(dirname2, "temp_finance_parts2/")
    part_size = 30  # 每个分块的理想大小
    database_path = "<data_root>/quant_data.duckdb"
    table_name1 = "stocks_data_finance"
    # 1. 获取本地和市场代码列表
    con = duckdb.connect(f"{database_path}")
    df_codes = con.execute(
        f"SELECT DISTINCT code FROM {table_name1} where date=DATE '2025-03-31';"
    ).fetchdf()
    if not df_codes.empty:
        loccal_codes = set(df_codes["code"])
        print(f"本地数据库中已找到 {len(loccal_codes)} 只股票。")
    else:
        print(f"警告: 从本地数据库读取了空的 DataFrame。")
    list_stock = []
    df_init = pd.read_csv(path_stock_list)
    df_init["code"] = df_init["code"].astype(str).str.zfill(6)
    list_stock = df_init["code"].values
    market_codes = set(list_stock)
    if not market_codes:
        raise (f"股票池代码列表为空")
    print(f"股票池代码列表有 {len(market_codes)} 只股票。")
    # 2. 找出差异
    missing_codes = sorted(list(market_codes - loccal_codes))
    if not missing_codes:
        print("\n检查完成：数据完整，无需补充下载。")
        if os.path.exists(temp1_root):
            shutil.rmtree(temp1_root)
        exit()
    print(f"\n检查完成：发现 {len(missing_codes)} 只缺失或下载失败的股票。")
    # --- 执行 ---
    os.makedirs(data_root, exist_ok=True)
    os.makedirs(temp1_root, exist_ok=True)
    print(f"数据校验器初始化成功，目标目录: {data_root}\n临时分块目录: {temp1_root}")
    # 3. 计算分块数量并分块下载
    num_parts = max(1, int(np.ceil(len(missing_codes) / part_size)))
    print(f"将下载任务分为 {num_parts} 个部分进行。")
    code_parts = np.array_split(missing_codes, num_parts)
    for i, part in enumerate(code_parts):
        codes_part = part.tolist()
        part_num = i + 1
        total_parts = num_parts
        part_file_path = os.path.join(temp1_root, f"finance_part_{part_num}.parquet")
        if os.path.exists(part_file_path):
            print(f"临时文件 'finance_part_{part_num}.parquet' 已存在，跳过下载。")
            continue
        print(
            f"\n----- 开始下载第 {part_num}/{total_parts} 部分 ({len(codes_part)} 只股票) -----"
        )
        part_data = []
        for code in tqdm(codes_part, desc=f"下载第 {part_num} 部分"):
            try:
                stock_df = ak.stock_financial_abstract_ths(
                    symbol=code, indicator="按单季度"
                )
                # stock_df=stock_df[-4:]
                if not stock_df.empty:
                    stock_df["code"] = code
                    required_cols = [
                        "code",
                        "报告期",
                        "净资产收益率",
                        "净利润",
                        "扣非净利润",
                        "销售毛利率",
                        "营业总收入",
                        "每股经营现金流",
                        "资产负债率",
                    ]
                    existing_cols = [
                        col for col in required_cols if col in stock_df.columns
                    ]
                    part_data.append(stock_df[existing_cols])
                time.sleep(random.uniform(0.05, 0.3))
            except Exception as e:
                tqdm.write(f"下载股票 {code} 数据时出错: {e}")
                continue
        if not part_data:
            raise (f"第 {part_num} 部分未能下载任何有效数据。")
        key_columns = ["code", "报告期"]
        part_df = pd.concat(part_data, ignore_index=True)
        part_df = part_df.drop_duplicates(subset=key_columns, keep="first")
        required_convert_cols = [
            "净资产收益率",
            "净利润",
            "扣非净利润",
            "销售毛利率",
            "营业总收入",
            "每股经营现金流",
            "资产负债率",
        ]
        part_df = to_float(required_convert_cols, part_df)
        part_df.to_parquet(
            part_file_path,
            engine="pyarrow",
            compression="snappy",
        )
        print(f"第 {part_num} 部分已成功保存到临时目录。")
    # 4. 合并所有下载的临时分块文件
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
    # 5. 将新数据合并到主数据库
    if newly_downloaded_data_list:
        new_df = pd.concat(newly_downloaded_data_list, ignore_index=True)
        subset = ["code", "报告期"]
        new_df = new_df.drop_duplicates(subset=subset).reset_index(drop=True)
        if new_df.empty:
            raise ("没有新数据需要合并。")
        print("\n----- 开始将新数据增量合并到Parquet -----")
        new_df["date"] = pd.to_datetime(new_df["报告期"])
        new_df["code"] = new_df["code"].astype(str).str.zfill(6)
        grouped = new_df.groupby(
            [
                "code",
            ]
        )
        for code, data_df in tqdm(grouped, desc="合并新数据到分区", total=len(grouped)):
            print(data_df)
            data_df.to_parquet(
                temp2_root,
                engine="pyarrow",
                compression="snappy",
                partition_cols=["code"],
                existing_data_behavior="overwrite_or_ignore",
            )
        print("所有新数据已成功合并到Parquet ！")
    # 6. 清理临时目录
    print("正在清理临时分块文件...")
    shutil.rmtree(temp1_root)
    print(f"已成功删除临时目录: {temp1_root}")
    shutil.rmtree(data_root)
    shutil.move(temp2_root, data_root)
    print(f"\n查漏补缺流程全部完成,用时{time.time()-time_init:.2f}s")
