import os
import pandas as pd
import time
import numpy as np
import duckdb


def stock_add(df_init):
    df_init["code"] = df_init["code"].astype(str).str.zfill(6)
    list_code = df_init["code"].values.tolist()
    # print(f"--- 开始获取 {len(list_code)} 只股票的最新财务数据 ---")
    load_columns = ["code", "date", "净利润", "销售毛利率", "roe"]
    database_path = "<data_root>/quant_data.duckdb"
    con = duckdb.connect(f"{database_path}")
    table_name1 = "stocks_data_finance"
    df = con.execute(
        f"SELECT * FROM {table_name1} where code in {list_code} ;"
    ).fetchdf()
    # print(f"成功加载了 {len(all_finance_df)} 条财务数据，对应 {all_finance_df['code'].nunique()} 只股票。")
    # --- 预处理数据：排序以便后续按组计算 ---先按股票代码排序，再按日期排序，确保每只股票的数据是按时间顺序排列的。
    all_finance_df = df.sort_values(by=["code", "date"]).reset_index(drop=True)

    # --- 定义一个向量化计算函数，并使用 groupby().apply() ---
    # 这种方式比在 Python 循环中迭代更高效，因为 Pandas 在底层会进行优化。
    def calculate_finance_metrics(group):
        if len(group) < 8:
            return pd.Series({"roe": np.nan, "gpm": np.nan, "profit_yoy": np.nan})
        recent_data = group.tail(8)
        # 计算各项指标
        # 净利润同比增长 (Profit YoY)
        net_profit_recent_4 = recent_data["净利润"].iloc[-4:].sum()
        net_profit_prev_4 = recent_data["净利润"].iloc[-8:-4].sum()
        # 稳健处理除以零的情况
        if net_profit_prev_4 == 0:
            if net_profit_recent_4 > 0:
                profit_yoy = 9999.99  # 从零增长到正数，视为极大增长
            elif net_profit_recent_4 == 0:
                profit_yoy = 0.0  # 从零到零
            else:  # net_profit_recent_4 < 0
                profit_yoy = -9999.99  # 从零到负数，视为极大下降
        else:
            profit_yoy = round((net_profit_recent_4 / net_profit_prev_4 - 1) * 100, 2)
        # 销售毛利率 (Gross Profit Margin) - 取最近4季度的平均值
        gpm = round(recent_data["销售毛利率"].iloc[-4:].mean() * 100, 2)
        # 净资产收益率 (Return on Equity) - 取最近4季度的和
        roe = round(recent_data["roe"].iloc[-4:].sum() * 100, 2)
        return pd.Series({"roe": roe, "gpm": gpm, "profit_yoy": profit_yoy})

    # 将计算函数应用到每个股票组
    # 这会将 `all_finance_df` 按 'code' 分组，然后对每个组应用 `calculate_finance_metrics` 函数
    result_df = (
        all_finance_df.groupby("code", group_keys=False)
        .apply(calculate_finance_metrics, include_groups=False)
        .reset_index()
    )
    df_merged = pd.merge(df_init, result_df, on="code", how="inner")
    return df_merged


if __name__ == "__main__":
    database_path = "<data_root>/quant_data.duckdb"
    table_name1 = "stocks_data_finance"
    dirname1 = os.path.dirname(__file__)
    csv_path = os.path.join(
        dirname1, "stockpool1.csv"
    )  #'<data_root>/stock_chose/stockpool1.csv'
    save_path = os.path.join(
        dirname1, "stockpool1add.csv"
    )  #'<data_root>/stock_chose/stockpool1add.csv'
    # --- 在这里定义你想要查询的股票列表 ---
    time_init = time.time()
    df_init = pd.read_csv(csv_path)
    df_init["code"] = df_init["code"].astype(str).str.zfill(6)
    list_code = df_init["code"].values.tolist()
    new_colums = {"roe", "gpm", "profit_yoy"}
    if new_colums < set(df_init.columns):
        print("已经增加过财务指标")
        exit()
    # list_code = [ '600875', '600398','002202','000728','603806', ]
    try:
        print(f"--- 开始获取 {len(list_code)} 只股票的最新财务数据 ---")
        load_columns = ["code", "date", "净利润", "销售毛利率", "roe"]
        con = duckdb.connect(f"{database_path}")
        df = con.execute(
            f"SELECT * FROM {table_name1} where code in {list_code} ;"
        ).fetchdf()
        df = df[load_columns]
        print(f"成功加载了 {len(df)} 条财务数据，对应 {df['code'].nunique()} 只股票。")
        # --- 预处理数据：排序以便后续按组计算 ---先按股票代码排序，再按日期排序，确保每只股票的数据是按时间顺序排列的。
        all_finance_df = df.sort_values(by=["code", "date"]).reset_index(drop=True)

        # --- 定义一个向量化计算函数，并使用 groupby().apply() ---
        # 这种方式比在 Python 循环中迭代更高效，因为 Pandas 在底层会进行优化。
        def calculate_finance_metrics(group):
            if len(group) < 8:
                return pd.Series({"roe": np.nan, "gpm": np.nan, "profit_yoy": np.nan})
            recent_data = group.tail(8)
            # 计算各项指标
            # 净利润同比增长 (Profit YoY)
            net_profit_recent_4 = recent_data["净利润"].iloc[-4:].sum()
            net_profit_prev_4 = recent_data["净利润"].iloc[-8:-4].sum()
            # 稳健处理除以零的情况
            if net_profit_prev_4 == 0:
                if net_profit_recent_4 > 0:
                    profit_yoy = 9999.99  # 从零增长到正数，视为极大增长
                elif net_profit_recent_4 == 0:
                    profit_yoy = 0.0  # 从零到零
                else:  # net_profit_recent_4 < 0
                    profit_yoy = -9999.99  # 从零到负数，视为极大下降
            else:
                profit_yoy = (net_profit_recent_4 / net_profit_prev_4 - 1) * 100
            # 销售毛利率 (Gross Profit Margin) - 取最近4季度的平均值
            gpm = recent_data["销售毛利率"].iloc[-4:].mean() * 100
            # 净资产收益率 (Return on Equity) - 取最近4季度的和
            roe = recent_data["roe"].iloc[-4:].sum() * 100
            return pd.Series({"roe": roe, "gpm": gpm, "profit_yoy": profit_yoy})

        # 将计算函数应用到每个股票组
        # 这会将 `all_finance_df` 按 'code' 分组，然后对每个组应用 `calculate_finance_metrics` 函数
        result_df = (
            all_finance_df.groupby("code", group_keys=False)
            .apply(calculate_finance_metrics, include_groups=False)
            .reset_index()
        )
        result_df["roe"] = result_df["roe"].round(2)
        result_df["gpm"] = result_df["gpm"].round(2)
        result_df["profit_yoy"] = result_df["profit_yoy"].round(2)
        df_merged = pd.merge(df_init, result_df, on="code", how="inner")
        # 保存到 CSV，并指定 encoding='utf-8-sig' 避免 Excel 打开乱码，index=False 避免写入额外索引列
        df_merged.to_csv(csv_path, index=False, encoding="utf-8-sig")
        # 将结果转换为DataFrame并按ROE降序排序
        latest_df = result_df.sort_values(by="roe", ascending=False).reset_index(
            drop=True
        )
        if not latest_df.empty:
            print("\n--- 最新查询结果 ---")
            print(latest_df.head(3))
        else:
            print("\n未能查询到任何数据。")
    except FileNotFoundError:
        print(f"错误: 财务数据文件未找到。请检查路径。")
        latest_df = pd.DataFrame()  # 确保在错误时也定义 latest_df
    except Exception as e:
        print(f"处理财务数据时发生错误: {e}")
        latest_df = pd.DataFrame()  # 确保在错误时也定义 latest_df
    print(f"任务总用时:{time.time()-time_init:.2f}s")
