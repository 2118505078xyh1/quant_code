# investigate_code_discrepancy_final_v2.py

import pandas as pd

def investigate_code_discrepancy(csv_path='stock_list_df.csv'):
    """
    调查A股列表总数与分类加总不符的原因，并根据最新规则进行精确划分。
    """
    try:
        df = pd.read_csv(csv_path, dtype={'代码': str})
        df.rename(columns={'代码': 'code', '名称': 'name'}, inplace=True)
        df['code'] = df['code'].str.zfill(6)     
        total_count = len(df)
        print(f"数据源返回的总证券数量: {total_count}\n")     
        # --- 定义已知【股票交易所】板块的精确筛选条件 ---
        # 沪市主板: 以 '60'开头600/601/602
        is_sh_main = df['code'].str.startswith('60')
        #print(is_sh_main,df[is_sh_main])
        
        # 沪市科创板: 以 '688' 或 '689' 开头
        is_star = df['code'].str.match(r'^68[89]')

        # 深市主板: 以 '00' 开头000/001/002中小板/003
        is_sz_main = df['code'].str.startswith('00')

        # 深市创业板: 以 '30' 开头
        is_chinext = df['code'].str.startswith('30')
        
        # 北交所主板: 以 '8''4''920' 开头 新三板 (43/83/87XXXX)
        is_bse = df['code'].str.startswith('4')| df['code'].str.startswith('8')| df['code'].str.startswith('920')

        # --- 合并所有三大交易所【股票】板块的条件 ---
        # 我们在这里定义“A股”为在沪、深、京三个交易所交易的普通股。
        is_a_stock = is_sh_main | is_sz_main | is_chinext | is_star | is_bse 
        is_hs_main = is_sh_main | is_sz_main
        
        # --- 筛选出A股股票和其他证券 ---
        a_stocks_df = df[is_a_stock]
        a_stocks_hs = df[is_hs_main]
        other_securities_df = df[~is_a_stock] 

        # --- 打印统计结果 ---
        print("--- A股各板块股票数量统计 (按交易所规则) ---")
        print(f"上海主板 (60XXXX):               {is_sh_main.sum():>5} 只")
        print(f"上海科创板 (68XXXX):             {is_star.sum():>5} 只")
        print(f"深圳主板 (00XXXX):               {is_sz_main.sum():>5} 只")
        print(f"深圳创业板 (30XXXX):             {is_chinext.sum():>5} 只")
        print(f"北京主板 (4/8/920XXX):           {is_bse.sum():>5} 只")
        print(f"沪深主板的A股股票数量:            {len(a_stocks_hs):>5} 只")
        print("-" * 45)        
        print(f"分类加总的A股股票数量:            {len(a_stocks_df):>5} 只")
        print(f"接口返回的总证券数量:             {total_count:>5} 只")
        print(f"差异 (非A股证券数量):            {len(other_securities_df):>5} 只")

        # --- 打印非A股证券以进行分析 ---
        if not other_securities_df.empty:
            print("\n--- 发现的非A股证券，可能是基金、债券、新三板等 ---")
            
            # 为了更好地分析，我们按代码前缀分组统计
            other_securities_df['prefix_2'] = other_securities_df['code'].str[:2]
            
            print("\n按两位前缀统计分布:")
            print(other_securities_df['prefix_2'].value_counts())
            
            print("\n非A股证券示例 (前20条):")
            # 检查 'name' 列是否存在
            if 'name' in other_securities_df.columns:
                print(other_securities_df[['code', 'name']].head(20))
            else:
                print(other_securities_df[['code']].head(20))

    except Exception as e:
        print(f"发生错误: {e}")

if __name__ == '__main__':
    # 确保有一个最新的 stock_list_df.csv 文件
    investigate_code_discrepancy()