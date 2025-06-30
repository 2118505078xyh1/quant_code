import pandas as pd
import akshare as ak
import numpy as np
import time
import os
from chose_stock1add import stock_add

# 配置筛选阈值
max_pe = 50
min_pe = 3
max_pb = 10
max_size = 100000
min_size = 10
max_price = 3000
min_price = 5
MAX_RETRIES = 3
path_save_csv = '<data_root>/stock_chose/stockpool1.csv'
path_stock_list_df = '<data_root>/全市场实时行情快照数据/stock_list_df20250627.csv'
data_root = '<data_root>/stock_data_finance/'

# 获取全市场实时行情快照数据
if not os.path.exists(path_stock_list_df):
    spot_df = None   
    for attempt in range(MAX_RETRIES):
        try:
            print("正在获取全市场行情快照...")
            spot_df = ak.stock_zh_a_spot_em()
            spot_df = spot_df.sort_values(by='代码', ascending=False).reset_index(drop=True)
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

stock_list_df = pd.read_csv(path_stock_list_df, dtype={'代码': str})
stock_list_df['代码'] = stock_list_df['代码'].str.zfill(6)
market_codes = sorted(list(set(stock_list_df['代码'].tolist())))
is_sh_main = stock_list_df['代码'].str.startswith('60')
is_sz_main = stock_list_df['代码'].str.startswith('00')
codes_sh = sorted(stock_list_df[is_sh_main]['代码'].values)
codes_sz = sorted(stock_list_df[is_sz_main]['代码'].values)

if __name__ == '__main__':
    print("--- 开始根据初步选股 ---")   
    start_time = time.time()
    spot_df = pd.read_csv(path_stock_list_df, dtype={'代码': str})
    # 数据清洗和准备
    spot_df.rename(columns={'代码': 'code', '名称': 'name', '市盈率-动态': 'pe', '市净率': 'pb', '流通市值': 'value', '今开': 'open',
                            '成交量': 'volume', '成交额': 'amount', '换手率': 'turnover'}, inplace=True)
    required_cols = ['code', 'name', 'pe', 'pb', 'value', 'open','volume', 'amount', 'turnover']
    
    # 使用 a.intersection(b) 来安全地获取存在的列
    existing_cols = list(set(required_cols).intersection(spot_df.columns))
    df_to_filter = spot_df[existing_cols].copy()

    # 将PE和PB列转换为数值类型
    df_to_filter['pe'] = pd.to_numeric(df_to_filter['pe'], errors='coerce')
    df_to_filter['pb'] = pd.to_numeric(df_to_filter['pb'], errors='coerce')
    df_to_filter['open'] = pd.to_numeric(df_to_filter['open'], errors='coerce')
    df_to_filter['value'] = pd.to_numeric(round(df_to_filter['value']/1e+8, 3), errors='coerce')  # 单位换算成亿元
    df_to_filter['amount'] = pd.to_numeric(df_to_filter['amount']/1e+8, errors='coerce')
    df_to_filter['turnover'] = pd.to_numeric(df_to_filter['turnover'], errors='coerce')

    # 移除包含NaN值的行
    df_to_filter.dropna(subset=['pe', 'pb', 'value'], inplace=True)
    print(f"数据清洗：移除了 {len(spot_df) - len(df_to_filter)} 个没有有效PE或PB的证券。")

    # 定义筛选条件
    condition_pe = (df_to_filter['pe'] > min_pe) & (df_to_filter['pe'] < max_pe)
    pb_quantile_70 = df_to_filter['pb'].quantile(0.7)
    condition_pb = (df_to_filter['pb'] < pb_quantile_70)
    condition_price = (df_to_filter['open'] > min_price) & (df_to_filter['open'] < max_price)
    condition_hscode = (df_to_filter['code'].str.startswith('00')) | (df_to_filter['code'].str.startswith('60'))
    condition_size = (df_to_filter['value'] <= max_size) & (df_to_filter['value'] >= min_size)

    # 根据PE, PB和价格进行初步筛选
    condition_pb_pe_price_hs = condition_pb & condition_pe & condition_price & condition_hscode
    selected_stocks_init = df_to_filter[condition_pb_pe_price_hs]
    
    # 筛选换手率和成交金额位于后70%
    turnover_quantile_70 = df_to_filter['turnover'].quantile(0.7)
    amount_quantile_70 = df_to_filter['amount'].quantile(0.7)
    condition_turnover_70 = df_to_filter['turnover'] <= turnover_quantile_70
    condition_amount_70 = df_to_filter['amount'] <= amount_quantile_70
    print(f"筛选条件:\n{min_pe}<pe<{max_pe}, pb<{pb_quantile_70}, {min_price}<price<{max_price}, turnover<{turnover_quantile_70}, amount<{amount_quantile_70:.2f}亿")
    # 综合筛选条件
    selected_stocks = df_to_filter[condition_pb_pe_price_hs & condition_size & condition_turnover_70 & condition_amount_70].sort_values(by='value', ascending=False).reset_index(drop=True)
    # 输出结果
    if not selected_stocks.empty:
        print(f"筛选完成！共找到 {len(selected_stocks)} 只符合条件的股票。")
        # 排序和重置索引
        selected_stocks = selected_stocks.sort_values(by='code').reset_index(drop=True)
        # 增加净资产收益率, 毛利率, 净利润年增长率
        print("--- 增加净资产收益率, 毛利率, 净利润年增长率 ---")
        selected_stocks = stock_add(selected_stocks, data_root)
        # 保存到CSV
        fixed_columns_order = ['code', 'name', 'pe', 'pb', 'value', 'open','volume', 'amount', 'turnover', 'roe', 'gpm', 'profit_yoy']
        selected_stocks.to_csv(path_save_csv, columns=fixed_columns_order, index=False, encoding='utf-8-sig')
        print(f"已将选股结果保存到csv文件 {path_save_csv}")
    else:
        print("筛选完成，没有找到符合条件的股票。")
    end_time = time.time()
    print(f"任务总耗时: {end_time - start_time:.2f} 秒")
