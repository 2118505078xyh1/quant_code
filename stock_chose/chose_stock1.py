#价值股pb<1.5,pe<15
#成长股pb<3-5,pe<40且盈利增速>30%
#roe>10%排除劣质股,roe>15%强势股
from decimal import MAX_PREC
import pandas as pd
import akshare as ak
import numpy as np
import time
import os 

# pb pe  price 沪深主板 size
# ---  配置筛选阈值 ---
max_pe=50
min_pe=3
min_pb=0
max_pb=10
max_size=100000
min_size=10
max_price=3000
min_price=5
MAX_RETRIES = 3
path_save_csv='<data_root>/stock_chose/stockpool1.csv'
path_stock_list_df = '<data_root>/全市场实时行情快照数据/stock_list_df20250620.csv'

#  ---  获取全市场实时行情快照数据 ---
if  not os.path.exists(path_stock_list_df):
    spot_df = None   
    for attempt in range(MAX_RETRIES):
        try:
            print("正在获取全市场行情快照...")
            spot_df = ak.stock_zh_a_spot_em()
            spot_df.to_csv(path_stock_list_df, index=False)
            if not spot_df.empty:
                print(f"成功获取到 {len(spot_df)} 只证券的行情。")
                break
        except Exception as e:
            if attempt == MAX_RETRIES - 1:
                print(f"获取行情数据最终失败: {e}")
                exit() # 获取失败则退出脚本
            else:
                print(f"获取行情失败，将在 {(attempt + 1) * 2} 秒后重试...")
                time.sleep((attempt + 1) * 2)
    if spot_df is None or spot_df.empty:
       raise("未能获取到任何行情数据，程序终止。")
stock_list_df = pd.read_csv(path_stock_list_df, dtype={'代码': str})
stock_list_df['代码'] = stock_list_df['代码'].str.zfill(6)
market_codes = sorted(list(set(stock_list_df['代码'].tolist())))
is_sh_main = stock_list_df['代码'].str.startswith('60')
is_sz_main = stock_list_df['代码'].str.startswith('00')
codes_sh=sorted(stock_list_df[is_sh_main]['代码'].values)#1823
codes_sz=sorted(stock_list_df[is_sz_main]['代码'].values)#1623
print(len(codes_sh),len(codes_sz))
if __name__ == '__main__':
    print("--- 开始根据PE和PB进行基本面选股 ---")
    print(f"筛选条件: PE >{min_pb} 且 PE < {max_pe}, PB > {min_pb} 且 PB < {max_pb}, price > {min_price} 且 price < {max_price}")
    start_time = time.time()
    spot_df = pd.read_csv(path_stock_list_df, dtype={'代码': str})
    # --- 3. 数据清洗和准备 ---
    # a. 重命名关键列   
    spot_df.rename(columns={'代码': 'code','名称': 'name', '市盈率-动态': 'pe','市净率': 'pb','流通市值': 'value','今开':'open',}, inplace=True)  
    # b. 只保留我们需要的列
    required_cols = ['code', 'name', 'pe', 'pb','value','open']
    # 使用 a.intersection(b) 来安全地获取存在的列
    existing_cols = list(set(required_cols).intersection(spot_df.columns))
    df_to_filter = spot_df[existing_cols].copy()
    # c. 将PE和PB列转换为数值类型
    df_to_filter['pe'] = pd.to_numeric(df_to_filter['pe'], errors='coerce')
    df_to_filter['pb'] = pd.to_numeric(df_to_filter['pb'], errors='coerce')
    df_to_filter['open'] = pd.to_numeric(df_to_filter['open'], errors='coerce')
    df_to_filter['value'] = pd.to_numeric(round(df_to_filter['value']/1e+8,3), errors='coerce') # 单位换算成亿元
    # d. 移除包含NaN值的行
    original_count = len(df_to_filter)
    df_to_filter.dropna(subset=['pe', 'pb','value'], inplace=True)
    print(f"数据清洗：移除了 {original_count - len(df_to_filter)} 个没有有效PE或PB的证券。")
    # --- 4. 应用筛选逻辑 ---
    # a. 定义筛选条件
    condition_pe = (df_to_filter['pe'] > min_pe) & (df_to_filter['pe'] < max_pe)
    condition_pb = (df_to_filter['pb'] > min_pb) & (df_to_filter['pb'] < max_pb)
    condition_price = (df_to_filter['open'] >min_price) & (df_to_filter['open'] < max_price)
    condition_hscode = (df_to_filter['code'].str.startswith('00'))|(df_to_filter['code'].str.startswith('60'))
    condition_pb_pe_price_hs=condition_pb & condition_pe & condition_price & condition_hscode
    condition_value1 = (df_to_filter['value'] > 0) & (df_to_filter['value'] < 100)
    condition_value2 = (df_to_filter['value'] >=100) & (df_to_filter['value'] < 500)
    condition_value5 = (df_to_filter['value'] >=500) & (df_to_filter['value'] < 1000)
    condition_value4 = (df_to_filter['value'] >=1000) & (df_to_filter['value'] < 10000)
    condition_value3 = (df_to_filter['value'] >=500) 
    condition_size = (df_to_filter['value'] <=max_size) &(df_to_filter['value'] >=min_size) 
    # b. 执行筛选
    selected_stocks_init = df_to_filter[condition_pb_pe_price_hs]
    selected_stocks= df_to_filter[condition_pb_pe_price_hs&condition_size].sort_values(by='value',ascending=False).reset_index(drop=True)
    selected_stocks_value1=df_to_filter[condition_pb_pe_price_hs&condition_value1].sort_values(by='value',ascending=False).reset_index(drop=True)
    selected_stocks_value2=df_to_filter[condition_pb_pe_price_hs&condition_value2].sort_values(by='value').reset_index(drop=True)
    selected_stocks_value3=df_to_filter[condition_pb_pe_price_hs&condition_value3].sort_values(by='value').reset_index(drop=True)
    selected_stocks_value4=df_to_filter[condition_pb_pe_price_hs&condition_value4].sort_values(by='value').reset_index(drop=True)
    selected_stocks_value5=df_to_filter[condition_pb_pe_price_hs&condition_value5].sort_values(by='value').reset_index(drop=True)
    #print(selected_stocks_value1,'\n',selected_stocks_value2,'\n',selected_stocks_value3,'\n')
    # c. 排序和重置索引
    selected_stocks = selected_stocks.sort_values(by='pe').reset_index(drop=True)
    selected_stocks = selected_stocks.sort_values(by='value',ascending=False).reset_index(drop=True)
    # --- 5. 输出结果 ---
    if not selected_stocks.empty:
        print(f"\n筛选完成！共找到 {len(selected_stocks)} 只符合条件的股票。")
        print("\n--- 股票列表 (按市盈率从低到高排序) ---")    
        # 为了更好的显示效果，设置Pandas的显示选项
        # --- 调整 Pandas 显示选项 ---
        pd.set_option('display.width', 1000)        # 增加显示宽度
        pd.set_option('display.max_columns', None) # 显示所有列
        pd.set_option('display.colheader_justify', 'right') # 列头右对齐
        pd.set_option('display.float_format', lambda x: '%.2f' % x) # 浮点数保留2位小数
        # 格式化输出，让数字对齐
        selected_stocks['pe'] = selected_stocks['pe'].map('{:.2f}'.format)
        selected_stocks['pb'] = selected_stocks['pb'].map('{:.2f}'.format)      
        print(selected_stocks)
        # 保存到csv与txt文件
        fixed_columns_order = ['code', 'name',  'pe', 'pb', 'value','open',]
        selected_stocks.to_csv(path_save_csv, columns=fixed_columns_order,index=False, encoding='utf-8-sig')
        list_stock=selected_stocks['code'].values
        print(f"已将选股结果保存到csv文件 {path_save_csv}")
    else:
        print("\n筛选完成，没有找到符合条件的股票。")     
    end_time = time.time()
    print(f"任务总耗时: {end_time - start_time:.2f} 秒")