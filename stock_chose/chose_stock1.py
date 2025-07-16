import pandas as pd
import akshare as ak
import time
import os
from chose_stock1add import stock_add

# 配置筛选阈值
max_pe = 60
min_pe = 0
max_pb = 60
max_size = 100000
min_size = 10
max_price = 3000
min_price = 5
MAX_RETRIES = 3
dirname1 = os.path.dirname(__file__)
dirname2 = os.path.dirname(dirname1)
path_save_csv = os.path.join(dirname1, "stockpool1.csv")
path_stock_list_df = os.path.join(
    dirname2, "全市场实时行情快照数据/stock_list_df20250711.csv"
)
# 获取全市场实时行情快照数据
if not os.path.exists(path_stock_list_df):
    spot_df = None
    for attempt in range(MAX_RETRIES):
        try:
            print("正在获取全市场行情快照...")
            spot_df = ak.stock_zh_a_spot_em()
            spot_df = spot_df.sort_values(by="代码", ascending=False).reset_index(
                drop=True
            )
            spot_df.to_csv(path_stock_list_df, index=False)
            if not spot_df.empty:
                print(f"成功获取到 {len(spot_df)} 只证券的行情。")
                break
        except Exception as e:
            if attempt == MAX_RETRIES - 1:
                print(f"获取行情数据最终失败: {e}")
                exit()  # 获取失败则退出脚本
            else:
                print(f"获取行情失败，将在 {(attempt + 1) * 2} 秒后重试...")
                time.sleep((attempt + 1) * 2)
    if spot_df is None or spot_df.empty:
        raise Exception("未能获取到任何行情数据，程序终止。")
stock_list_df = pd.read_csv(path_stock_list_df, dtype={"代码": str})
stock_list_df["代码"] = stock_list_df["代码"].str.zfill(6)
market_codes = sorted(list(set(stock_list_df["代码"].tolist())))
is_sh_main = stock_list_df["代码"].str.startswith("60")
is_sz_main = stock_list_df["代码"].str.startswith("00")
codes_sh = sorted(stock_list_df[is_sh_main]["代码"].values)
codes_sz = sorted(stock_list_df[is_sz_main]["代码"].values)
if __name__ == "__main__":
    print("--- 开始根据初步选股 ---")
    start_time = time.time()
    spot_df = pd.read_csv(path_stock_list_df, dtype={"代码": str})
    # 数据清洗和准备
    spot_df.rename(
        columns={
            "代码": "code",
            "名称": "name",
            "市盈率-动态": "pe",
            "市净率": "pb",
            "流通市值": "size",
            "今开": "open",
            "成交量": "volume",
            "成交额": "amount",
            "换手率": "turnover",
        },
        inplace=True,
    )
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
    ]
    # 使用 a.intersection(b) 来安全地获取存在的列
    existing_cols = list(set(required_cols).intersection(spot_df.columns))
    df_to_filter = spot_df[existing_cols].copy()
    # 将PE和PB列转换为数值类型
    df_to_filter["pe"] = pd.to_numeric(df_to_filter["pe"], errors="coerce")
    df_to_filter["pb"] = pd.to_numeric(df_to_filter["pb"], errors="coerce")
    df_to_filter["open"] = pd.to_numeric(df_to_filter["open"], errors="coerce")
    df_to_filter["size"] = pd.to_numeric(
        round(df_to_filter["size"] / 1e8, 3), errors="coerce"
    )  # 单位换算成亿元
    df_to_filter["amount"] = pd.to_numeric(
        df_to_filter["amount"] / 1e8, errors="coerce"
    )
    df_to_filter["turnover"] = pd.to_numeric(df_to_filter["turnover"], errors="coerce")
    # 移除包含NaN值的行
    df_to_filter.dropna(subset=["pe", "pb", "size"], inplace=True)
    print(
        f"数据清洗：移除了 {len(spot_df) - len(df_to_filter)} 个没有有效PE或PB的证券。"
    )
    # 筛选沪深主板和市盈率大于0
    condition_hscode = (df_to_filter["code"].str.startswith("00")) | (
        df_to_filter["code"].str.startswith("60")
    )
    condition_pe0 = df_to_filter["pe"] > 0
    df_to_filter1 = df_to_filter[condition_hscode & condition_pe0]
    # 筛选pe市盈率,pb市净率,价格,流通市值
    pe_quantile1 = df_to_filter1["pe"].quantile(0.6)
    condition_pe = (df_to_filter1["pe"] > min_pe) & (df_to_filter1["pe"] < pe_quantile1)
    pb_quantile = df_to_filter1["pb"].quantile(0.6)
    condition_pb = df_to_filter1["pb"] < pb_quantile
    condition_price = (df_to_filter1["open"] > min_price) & (
        df_to_filter1["open"] < max_price
    )
    condition_size = (df_to_filter1["size"] <= max_size) & (
        df_to_filter1["size"] >= min_size
    )
    df_to_filter2 = df_to_filter1[
        condition_pb & condition_pe & condition_price & condition_size
    ]
    # 筛选换手率和成交金额
    turnover_quantile = df_to_filter2["turnover"].quantile(0.9)
    amount_quantile = df_to_filter2["amount"].quantile(0.9)
    condition_turnover = df_to_filter2["turnover"] <= turnover_quantile
    condition_amount = df_to_filter2["amount"] <= amount_quantile
    print(
        f"筛选条件:\n沪深主板, {min_pe}<pe<{pe_quantile1:.2f}, pb<{pb_quantile:.2f}, {min_price}<price<{max_price}, {min_size}<size<{max_size}, turnover<{turnover_quantile:.2f}, amount<{amount_quantile:.2f}亿"
    )
    # 综合筛选条件
    selected_stocks = df_to_filter2[condition_turnover & condition_amount]
    # 输出结果
    if not selected_stocks.empty:
        print(f"筛选完成！共找到 {len(selected_stocks)} 只符合条件的股票。")
        # 排序和重置索引
        selected_stocks = selected_stocks.sort_values(by="code").reset_index(drop=True)
        # 增加净资产收益率, 毛利率, 净利润年增长率
        # print("--- 增加净资产收益率, 毛利率, 净利润年增长率 ---")
        # selected_stocks = stock_add(selected_stocks,)
        # 保存到CSV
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
        ]
        selected_stocks = selected_stocks.sort_values(
            by="size", ascending=False
        ).reset_index(drop=True)
        selected_stocks.to_csv(
            path_save_csv,
            columns=fixed_columns_order,
            index=False,
            encoding="utf-8-sig",
        )
        print(len(selected_stocks))
        print(f"已将选股结果保存到csv文件 {path_save_csv}")
    else:
        print("筛选完成，没有找到符合条件的股票。")
    end_time = time.time()
    print(f"任务总耗时: {end_time - start_time:.2f} 秒")
