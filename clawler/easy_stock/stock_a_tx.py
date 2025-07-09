# 腾讯-A股历史行情数据  date,code,open,close,high,low,volume
from pyexpat import errors
from cycler import concat
import requests
import pandas as pd
from datetime import datetime
import json
import os
import time

def stock_history_data_tx(code: str,period:str='day',fq_type:str='qfq'):
    """
    从腾讯财经获取A股历史日K数据，最多最近640天

    :param code: 股票代码，带市场前缀，如 'sh600519''sz300750'
    :param period: K线类型（周期）day=日线,week=周线,month=月线
    :param fq_type: 复权类型, 'qfq' (前复权), 'hfq' (后复权), 'bfq' (不复权)
    :return: pandas.DataFrame
    """
    if len(code)==6:
        if code.startswith("6") or code.startswith("5") or  code.startswith("9") or  code.startswith("7"):
            market = "sh"
        elif code.startswith("0") or code.startswith("3") or code.startswith("1")  or code.startswith("4") or code.startswith("8") or code.startswith("2") : 
            market = "sz"
    else:print('代码错误')
    secid = f"{market}{code}"
    url = "http://web.ifzq.gtimg.cn/appstock/app/fqkline/get"
    params = {
        'param': f'{secid},{period},,,750,{fq_type}' # 默认750 max=800 超过变为640
    }
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36'
    } 
    try:
        response = requests.get(url, params=params, headers=headers)
        raw_data = response.json()
        response.raise_for_status()    
        data_list=raw_data['data'][secid][f'{fq_type}{period}'] # 数据在多层嵌套的JSON中 'day' 'qfqday', 'hfqday':
        if not data_list:
            print("未找到数据")
            return None
        df = pd.DataFrame(data_list) # 整理成DataFrame
        df1=df.iloc[:,0:6].copy()
        df1.columns = ['date', 'open', 'close', 'high', 'low','volume'] # 列名: 0:date, 1:open, 2:close, 3:high, 4:low, 5:volume      
        df1["date"] = pd.to_datetime(df1["date"])  
        df1=df1.set_index("date")
        df1=df1.apply(pd.to_numeric,errors='coerce')
        for col in ['open', 'close', 'high', 'low',]:
            df1[col] = df1[col].round(2) # 转换为数字类型
        df1=df1.reset_index()
        df1['code'] = code
        df1=df1[['date','code', 'open', 'close', 'high', 'low','volume']]
        return df1
    except (requests.exceptions.RequestException, json.JSONDecodeError) as e:
        print(f"请求或解析失败: {e}")
        return None
if __name__=='__main__':
    temp_path_stock_history_tx=os.path.join(os.path.dirname(__file__),"stock_history_tx.csv")

    # # 示例调用2
    # df =etf_history("159915", page=1)
    # print(df.head())
    # # 腾讯
    stock_history_data_tx_df = stock_history_data_tx(code='300750',period='day' ,fq_type='hfq') 
    stock_history_data_tx_df.to_csv(temp_path_stock_history_tx, encoding="utf-8-sig")
    print(stock_history_data_tx_df)
    # akshare对比
    import akshare as ak
    stock_zh_a_hist_tx_df = ak.stock_zh_a_hist_tx(symbol="sz300750", start_date="20220607", end_date="20301027", adjust="hfq") # 腾讯
    stock_zh_a_hist_tx_df=stock_zh_a_hist_tx_df.rename(columns={'amount':'volume',})
    print(stock_zh_a_hist_tx_df.head())

    time.sleep(30)
    for path in [temp_path_stock_history_tx,]:
        if os.path.exists(path):
            os.remove(path)
