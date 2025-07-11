# 腾讯-A股历史行情数据  date,code,open,close,high,low,volume
import datetime
import requests
import pandas as pd
import json
import time
import random
import codecs
import random

def stock_zh_ah_data(only_name: bool = False) -> pd.DataFrame:
    """
    腾讯财经-港股-AH-实时行情或股票名称
    同时在沪深交易所和香港交易所上市的股票
    https://stockapp.finance.qq.com/mstats/#mod=list&id=hk_ah&module=HK&type=AH&sort=3&page=1&max=20

    :param only_name: True 只返回代码和名称，False 返回全部行情数据
    :return: DataFrame
    """
    hk_url="http://stock.gtimg.cn/data/hk_rank.php"
    hk_params = {
        "board": "A_H",
        "metric": "price",
        "pageSize": "20",
        "reqPage": "1",
        "order": "decs",
        "var_name": "list_data",
    }
    hk_headers = {
        "Referer": "http://stockapp.finance.qq.com/mstats/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/77.0.3865.120 Safari/537.36",
    }
    hk_params.update({"reqPage": '1'})
    r = requests.get(hk_url, params=hk_params, headers=hk_headers)
    r_str = codecs.decode(r.text,'unicode_escape') # Unicode 编码格式->中文字符串
    json_data = json.loads(r_str[r_str.find('{'):r_str.rfind("}")+1])
    page_count = json_data["data"]["page_count"]# 腾讯财经-港股-AH-总页数
    big_df = pd.DataFrame()
    for i in range(page_count):
        hk_params.update({"reqPage": str(i)})
        r = requests.get(hk_url, params=hk_params, headers=hk_headers)
        r_str = codecs.decode(r.text, 'unicode_escape')
        json_data = json.loads(r_str[r_str.find('{'):r_str.rfind("}")+1]) 
        df_page = pd.DataFrame(json_data["data"]["page_data"]).iloc[:, 0].str.split("~", expand=True)
        big_df = pd.concat([big_df, df_page], ignore_index=True)
    cols = ["代码","名称","最新价","涨跌幅","涨跌额","买入","卖出","成交量","成交额","今开","昨收","最高","最低"]
    big_df = big_df.iloc[:, :len(cols)]
    big_df.columns = cols
    if only_name:
        return big_df[["代码", "名称"]]
    num_cols = ["最新价","涨跌幅","涨跌额","买入","卖出","成交量","成交额","今开","昨收","最高","最低"]
    for col in num_cols:
        big_df[col] = pd.to_numeric(big_df[col], errors="coerce")
    return big_df



def stock_tx_history_data(code: str, start_date: str, end_date: str, adjust: str = '', period: str = 'day') -> pd.DataFrame:
    """
    从腾讯财经获取A股或港股的历史行情数据

    :param code: 股票代码（A股: '600519' ，港股: '02318'）
    :param start_date: 起始日期（'YYYYMMDD'）
    :param end_date: 结束日期（'YYYYMMDD'）
    :param adjust: ''（不复权）、'qfq'（前复权）、'hfq'（后复权）
    :param period: 'day', 'week', 'month'（仅 A 股支持）
    :return: pandas.DataFrame 包含 ['date','code','open','close','high','low','volume', 'value']
    """
    if len(code) == 6 and code.isdigit():  # A股
        if code.startswith(('6', '5',)):
            market = 'sh'
        elif code.startswith(('0', '1', '2', '3',)):
            market = 'sz'
        else:
            raise ValueError("无法识别的A股代码")
        secid = f"{market}{code}"
        url = "http://web.ifzq.gtimg.cn/appstock/app/fqkline/get"   
    elif len(code) == 5 and code.isdigit():  # 港股
        secid = f"hk{code}"
        if adjust == "":
            url = "http://web.ifzq.gtimg.cn/appstock/app/kline/kline"
        else:
            url = "https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get"
    else:
        raise ValueError("股票代码不合法")
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": f"http://gu.qq.com/{secid}/gp"
    }
    data_key = f"{adjust}{period}" 
    if len(start_date) != 8 or len(end_date) != 8:
        raise ValueError("开始日期或结束日期格式应为YYYYMMDD")
    start_year = int(start_date[:4])
    end_year = int(end_date[:4])
    big_df = pd.DataFrame()
    for year in range(start_year, end_year + 1,2):
        params = {
            "param": f"{secid},{period},{year}-01-01,{year+1}-12-31,600,{adjust}",
            "r": str(random.random())
        }
        try:
            r = requests.get(url, params=params, headers=headers)
            r.raise_for_status()
            json_data = r.json()
            raw_data = json_data['data'][secid].get(data_key, [])
            if not raw_data:
                continue
            df = pd.DataFrame(raw_data)
            big_df = pd.concat([big_df, df], ignore_index=True)
        except Exception as e:
            print(f"获取失败: {e}")
    if big_df.empty:
        print("无数据")
        return pd.DataFrame()
    # 字段处理
    if 'hk' in secid and adjust:
        big_df.columns = ["date", "open", "close", "high", "low", "volume", "_", "_", "value"]
        big_df['value'] = pd.to_numeric(big_df.get('value', 0), errors='coerce') * 10000
    else:
        big_df = big_df.iloc[:, :6]
        big_df.columns = ["date", "open", "close", "high", "low", "volume"]
    big_df["date"] = pd.to_datetime(big_df["date"], errors="coerce")
    big_df["volume"] =pd.to_numeric(big_df[ "volume"], errors="coerce")*100
    for x in ["open", "close", "high", "low"]:
        big_df[x]=pd.to_numeric(big_df[x],errors='coerce').round(2)
    big_df["code"] = code
    if "value" not in big_df.columns:
        big_df['value']=big_df["volume"]*(big_df['open']+big_df['close'])/2
    big_df = big_df[["date", "code", "open", "close", "high", "low", "volume",'value']]
    # 日期筛选
    start_date_dt = pd.to_datetime(start_date)
    end_date_dt = pd.to_datetime(end_date)
    big_df = big_df[(big_df["date"] >= start_date_dt) & (big_df["date"] <= end_date_dt)]
    return big_df.reset_index(drop=True)

def stock_data_tx_needed(code:str,n:int):
    """
    从腾讯财经获取A股最近n年的历史行情数据

    :param code: 股票代码（A股: '600519' ）
    :param n: 最近n(n>=1,为整数)年,n最好<=6
    :return: pandas.DataFrame 
    包含[ "date", "code", "open", "close", "high",
    "low",'pre_close','hfq_open', "hfq_close", "hfq_high",
    'hfq_low', "volume", 'amplitude', 'pct_change', 'chg',]
    """
    if n<1:raise ValueError('年数小于1,最近年数为整数,且大雨等于1年')
    date_now_str = str(datetime.datetime.now().date())
    end_date = date_now_str[0:4]+date_now_str[5:7]+date_now_str[8:10]
    start_date =str(int(end_date[0:4])-n)+end_date[4:6]+str(int(end_date[6:])-1)
    a=stock_tx_history_data(code,start_date,end_date,'','day',)
    b=stock_tx_history_data(code,start_date,end_date,'hfq','day',)
    b=b[['open','close','high','low']]
    b=b.rename(columns={
        "open": 'hfq_open', 
        "close": "hfq_close", 
        "high": "hfq_high", 
        "low": 'hfq_low'})
    c=pd.concat([a,b,],axis=1)
    c=c.loc[:,~c.columns.duplicated()]
    c.drop_duplicates(subset=['date','open'],inplace=True)
    c['pre_close']=c['close'].shift(1)
    c['chg']=c['close']-c['pre_close']
    c['pct_change']=c['chg']/c["pre_close"]
    c['amplitude']=(c['high']-c['low'])/c["pre_close"]
    c=c[[
        "date", "code", "open", "close", "high",
        "low", 'pre_close', 'hfq_open', "hfq_close", "hfq_high", 
        'hfq_low', "volume", 'amplitude', 'pct_change', 'chg',
    ]] # 15列
    return c.iloc[1:]

if __name__=='__main__':
    # # 港股AH股
    # df=stock_zh_ah_data() # 实时行情或者股票名称
    # print(df)
    # 港股
    # df = stock_tx_history_data("01033", "20240623", "20250331","",'day') # 日频历史数据,6列
    # print(df)
    # df = stock_tx_history_data("01033", "20240723", "20250331","hfq",'week') # 日频历史数据,7列有效值
    # print(df)
    # df = stock_tx_history_data("01033", "20240723", "20250331","qfq",'month') # 日频历史数据,7列有效值
    # print(df)
    # A股
    # df = stock_tx_history_data('300750','20100601','20250701','','day',) # 日频历史数据,6列
    # print(df)
    # df = stock_tx_history_data('300750','20100601','20250701','qfq','week',) # 周频历史数据,6列
    # print(df)
    # df = stock_tx_history_data('300750','20220601','20250701','hfq','month',) # 月频历史数据,6列
    # print(df)
    # 自定义
    df=stock_data_tx_needed('300750',6)
    print(df)
    # # akshare对比
    # import akshare as ak
    # stock_zh_a_hist_tx_df = ak.stock_zh_a_hist_tx(symbol="sz300750", start_date="20100601", end_date="20250701", adjust="hfq") # 腾讯
    # stock_zh_a_hist_tx_df=stock_zh_a_hist_tx_df.rename(columns={'amount':'volume',})
    # print(stock_zh_a_hist_tx_df)