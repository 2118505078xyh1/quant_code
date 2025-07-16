# 价值股pb<1.5,pe<15
# 成长股pb<3-5,pe<40且盈利增速>30%
# roe>10%排除劣质股,roe>15%强势股
import pandas as pd
import time
import os

# pb pe  price size roe gpm profit_yoy
# ---  配置筛选阈值 ---
max_pe = 30  # 30 5-20
min_pe = 0
max_pb = 3  # 3 1.5
max_size = 200
min_size = 15
min_roe = 10  # 15 20
min_gpm = 30  # 30 50
min_profit_yoy = 0  # 20 30
max_price = 20
min_price = 6
max_peg = 1.1
MAX_RETRIES = 3
dirname1 = os.path.dirname(__file__)
dirname2 = os.path.dirname(dirname1)
path_read_csv = os.path.join(dirname1, "stockpool1.csv")
path_save_csv = os.path.join(dirname1, "stockpool2.csv")

if __name__ == "__main__":
    print(f"\n--- 开始根据PE和PB进行基本面选股 ---")
    start_time = time.time()
    spot_df = pd.read_csv(path_read_csv, dtype={"code": str})
    spot_df["peg"] = spot_df["pe"] / spot_df["profit_yoy"]
    # --- 3. 数据清洗和准备 ---
    # 数据准备
    required_cols = [
        "code",
        "name",
        "pe",
        "pb",
        "size",
        "open",
        "volume",
        "amount",
        "turnover",
        "roe",
        "gpm",
        "profit_yoy",
        "peg",
    ]
    # 使用 a.intersection(b) 来安全地获取存在的列
    existing_cols = list(set(required_cols).intersection(spot_df.columns))
    df_to_filter = spot_df[existing_cols].copy()
    print(df_to_filter)
    # --- 4. 应用筛选逻辑 ---
    # a. 定义筛选条件
    condition_pe = (df_to_filter["pe"] > min_pe) & (df_to_filter["pe"] < max_pe)
    condition_pb = df_to_filter["pb"] < max_pb
    condition_price = (df_to_filter["open"] > min_price) & (
        df_to_filter["open"] < max_price
    )
    condition_roe = df_to_filter["roe"] > min_roe
    condition_gpm = df_to_filter["gpm"] > min_gpm
    condition_profit_yoy = df_to_filter["profit_yoy"] > min_profit_yoy
    condition_peg = df_to_filter["peg"] <= max_peg
    condition_tot6 = (
        condition_pb
        & condition_pe
        & condition_price
        & condition_roe
        & condition_gpm
        & condition_profit_yoy
        & condition_peg
    )
    # 筛选非银行
    condition_nobank = (df_to_filter["name"].str[-2:] != "银行") & (
        df_to_filter["name"].str[-2:] != "商行"
    )
    # 筛选市值
    size_quantile1 = df_to_filter["size"].quantile(0.7)
    condition_value1 = (df_to_filter["size"] > 0) & (df_to_filter["size"] < 100)
    condition_value2 = (df_to_filter["size"] >= 100) & (df_to_filter["size"] < 500)
    condition_value5 = (df_to_filter["size"] >= 500) & (df_to_filter["size"] < 1000)
    condition_value4 = (df_to_filter["size"] >= 1000) & (df_to_filter["size"] < 10000)
    condition_value3 = df_to_filter["size"] >= 500
    condition_size = (min_size <= df_to_filter["size"]) & (
        df_to_filter["size"] <= size_quantile1
    )
    # b. 执行筛选
    selected_stocks_init = df_to_filter[condition_tot6 & condition_nobank]
    selected_stocks = (
        df_to_filter[condition_tot6 & condition_nobank & condition_size]
        .sort_values(by="size", ascending=False)
        .reset_index(drop=True)
    )
    selected_stocks_value1 = (
        df_to_filter[condition_tot6 & condition_nobank & condition_value1]
        .sort_values(by="size", ascending=False)
        .reset_index(drop=True)
    )
    selected_stocks_value2 = (
        df_to_filter[condition_tot6 & condition_nobank & condition_value2]
        .sort_values(by="size")
        .reset_index(drop=True)
    )
    selected_stocks_value3 = (
        df_to_filter[condition_tot6 & condition_nobank & condition_value3]
        .sort_values(by="size")
        .reset_index(drop=True)
    )
    selected_stocks_value4 = (
        df_to_filter[condition_tot6 & condition_nobank & condition_value4]
        .sort_values(by="size")
        .reset_index(drop=True)
    )
    selected_stocks_value5 = (
        df_to_filter[condition_tot6 & condition_nobank & condition_value5]
        .sort_values(by="size")
        .reset_index(drop=True)
    )
    # print(selected_stocks_value1,'\n',selected_stocks_value2,'\n',selected_stocks_value3,'\n')
    # c. 排序和重置索引
    selected_stocks = selected_stocks.sort_values(by="pe", ascending=False).reset_index(
        drop=True
    )
    selected_stocks = selected_stocks.sort_values(by="code").reset_index(drop=True)
    print(
        f"筛选条件: {min_pe}<PE<{max_pe}, PB<{max_pb}, {min_price}<price<{max_price}, {min_size}<size<{size_quantile1:.2f},",
        f"roe>{min_roe}%, 毛利率>{min_gpm}%, 净利润年增长率>{min_profit_yoy}% ",
    )
    # --- 5. 输出结果 ---
    if not selected_stocks.empty:
        print(f"筛选完成！共找到 {len(selected_stocks)} 只符合条件的股票。")
        # 保存到csv与txt文件
        fixed_columns_order = [
            "code",
            "name",
            "pe",
            "pb",
            "size",
            "open",
            "volume",
            "amount",
            "turnover",
            "roe",
            "gpm",
            "profit_yoy",
            "peg",
        ]
        print("--- 股票列表 (按股票代码从低到高排序) ---")
        print(selected_stocks[fixed_columns_order].head(3))
        selected_stocks.to_csv(
            path_save_csv,
            columns=fixed_columns_order,
            index=False,
            encoding="utf-8-sig",
        )
        list_stock = selected_stocks["code"].values
        print(f"已将选股结果保存到csv文件 {path_save_csv}")
    else:
        print("\n筛选完成，没有找到符合条件的股票。")
    end_time = time.time()
    print(f"任务总耗时: {end_time - start_time:.2f} 秒")
