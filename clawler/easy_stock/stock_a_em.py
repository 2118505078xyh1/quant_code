# 获取股票etf历史数据  同花顺-A股/ETF历史行情数据  date,code,open,close,high,low,volume,value,turnover,amplitude,pct_change,chg

from pyexpat import errors
from cycler import concat
import requests
import pandas as pd
from datetime import datetime
import json
import os
import time

def stock_history_data_em(code: str, start_date: str = "20000101", end_date: str = None,period: str = 'day', adjust: str = ''):
    """
    获取东方财富历史数据

    :param code: 股票/etf代码，如 "000001"
    :param start_date: 开始日期，格式为 "20000101"
    :param end_date: 结束日期，默认今天
    :param period: K线类型（周期）'day':101,'week':102,'month':103,'5min':5,1,15,30,60
    :param adjust: 复权方式,'bfq','qfq','hfq'
    :return: pandas.DataFrame
    """
    # 自动补全证券所代码
    period_dir={'day':101,'week':102,'month':103,'1min':1,'5min':5,'15min':15,'30min':30,'60min':60} # 101=日线,102=周线,103=月线,5=5分钟线
    period=period_dir.get(period,101)
    adjust_dir={'':0,'qfq':1,'hfq':2} # 0=不复权，1=前复权，2=后复权
    adjust=adjust_dir.get(adjust,0)
    if len(code)==6:
        if code.startswith("6") or code.startswith("5") or  code.startswith("9") or  code.startswith("7"):
            market = "1"
        elif code.startswith("0") or code.startswith("3") or code.startswith("1")  or code.startswith("4") or code.startswith("8") or code.startswith("2") : 
            market = "0"
    else:print('代码错误')
    secid = f"{market}.{code}"
    # 0	深圳证券交易所	0.000001	深市股票，如 平安银行 主板00,创业板30开头,深B以2开头 ,深市etf159 lof160-169 北交所4,8,920开头 
    # 1	上海证券交易所	1.600000	沪市股票，如 浦发银行 主板60,7,科创板68开头,沪B以9开头 ,沪市etf51 lof50
    # 105	港股（港交所）	105.HK00001	如汇丰控股
    # 116	美股（纳斯达克/纽交所）	116.AAPL	如苹果公司
    # 113	中概股（美股中的中资企业）	113.BABA	如阿里巴巴
    # 128	期货（商品期货）	128.RB2310	如 螺纹钢
    # 145	基金（ETF、公募）	145.159915	如创业板ETF  
    # 139	债券	139.113011	可转债、公司债
    # 140	可转债（债转股）	140.110030	如 债券代码以 110、113 开头
    if not end_date:
        end_date = datetime.now().strftime("%Y%m%d")
    url = (
        "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        f"?secid={secid}"
        f"&fields1=f1,f2,f3,f4,f5,f6"
        f"&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65,f66"
        f"&klt={period}" # K线类型（周期）101=日线,102=周线,103=月线,5=5分钟线
        f"&fqt={adjust}" # 复权类型	0=不复权，1=前复权，2=后复权
        f"&beg={start_date}&end={end_date}"
    )
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    }
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        data = response.json()
        if not data or 'data' not in data or 'klines' not in data['data']:
            print("数据获取失败")
            return pd.DataFrame()
    else:
        print("请求失败:", response.status_code)
    # 字符串格式为：'2023-01-03,13.08,13.08,12.88,13.04,20661124,269118497.00,1.53,1.19,1.77,12.87,13.10'
    raw_data = data['data']['klines']

    # [0]          日期                  2025-07-02
    # [1]          开盘价                12.31
    # [2]          收盘价                12.32
    # [3]          最高价                12.41
    # [4]          最低价                12.23
    # [5]          成交量（股）          1200412
    # [6]          成交额（元）          1481842212.50
    # [7]          振幅（%）             1.46
    # [8]          涨跌幅（%）           0.16
    # [9]          涨跌额（元）          0.02
    # [10]         换手率（%）           0.62
    # [11]         市盈率（静）          0     ← 某些数据可能无值
    # [12]         市盈率（动）          0
    # [13]         市净率                0
    # [14]         市值（亿）            0.00 实时估值etf
    # [15]         流通市值（亿）        0
    df = pd.DataFrame([x.split(',') for x in raw_data],)
    df1=df.iloc[:,0:11].copy()
    df1.columns=["date", "open", "close", "high", "low", "volume", "value", "amplitude", "pct_change", "chg", "turnover", ]
    # columns = ["date", "open", "close", "high", "low",
    # "volume", "value", "amplitude", "pct_change", "chg",
    # "turnover",'未知参数','zero1','zero2','实时估值','zero3']
    df1["date"] = pd.to_datetime(df1["date"])
    df1.set_index("date", inplace=True)
    # 转换为数字类型
    for col in df1.columns:
        df1[col] = pd.to_numeric(df1[col], errors='coerce')
    df1['code'] = code
    df1=df1.reset_index()
    df1=df1[["date","code", "open", "close", "high", "low", "volume", "value", "turnover", "amplitude", "pct_change", "chg", ]]
    df2=df.iloc[:,10:]
    if (code.startswith("1") or code.startswith("5")) and end_date==datetime.now().strftime("%Y%m%d"):
        valuation=df2.iloc[-1,-2] # 实时估值
        print(valuation)
    return df1

def etf_history(fund_code: str, page: int = 1):
    url = (
        f"https://fundf10.eastmoney.com/F10DataApi.aspx?"
        f"type=lsjz&code={fund_code}&page={page}&per=20"
    )
    headers = {
        "User-Agent": "Mozilla/5.0"
    }
    r = requests.get(url, headers=headers)
    r.encoding = "utf-8"
    # 提取 HTML 表格部分（简单粗暴）
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(r.text, "html.parser")
    table = soup.find("table")
    if table is None:
        return pd.DataFrame()    
    df = pd.read_html(str(table))[0]
    df = df.rename(columns=lambda x: x.strip())
    return df



def stock_history_data_bymyself(code: str,start_date: str = "20000101", end_date: str = None):
    if not end_date:
        end_date = datetime.now().strftime("%Y%m%d")
    df1=stock_history_data_em(code,start_date=start_date,end_date=end_date,period='day', adjust='')
    df2=stock_history_data_em(code,start_date=start_date,end_date=end_date,period='day', adjust='hfq')
    df1=df1[["date","code", "open", "close", "high", "low", "volume", "value",'turnover','amplitude','pct_change','chg']]
    df2=df2[["date","code", "open", "close", "high", "low", "volume", "value",]]

    df2=df2.rename(columns={"open":'hfq_open', "close":"hfq_close", "high":"hfq_high", "low":'hfq_low',})
    df=pd.concat(objs=[df1,df2,],axis=1,)
    #df=df.drop_duplicates(keep='last',subset=["date","code", ])#去除重复行
    df=df.loc[:,~df.columns.duplicated()]#除重复列
    df=df[["date","code","open","close","high","low",'hfq_open',"hfq_close","hfq_high",'hfq_low',"volume","value",'turnover','amplitude','pct_change','chg',]]
    return df



# amplitude/振幅=(high-low)pre_close
# change/chg/涨跌额=close-pre_close
# pct_change/涨跌幅=(close-pre_close)/pre_close
# turnover/换手率=成交量/流通股本(outstanding_share)
if __name__=='__main__':
    temp_path_stock_history_em=os.path.join(os.path.dirname(__file__),"stock_history_em.csv")
    temp_path_stock_history_bm=os.path.join(os.path.dirname(__file__),"stock_history_bm.csv")
    # 东方财富
    stock_history_data_em_df = stock_history_data_em("300750",start_date="",period='day', adjust='hfq') #159915 510050  002884 300750
    print(stock_history_data_em_df)
    stock_history_data_em_df.to_csv(temp_path_stock_history_em, encoding="utf-8-sig")
    # # 示例调用2
    # df =etf_history("159915", page=1)
    # print(df.head())

    # bymyself
    stock_history_data_bm_df = stock_history_data_bymyself("300750",start_date="",) #159915 510050  002884 300750
    print(stock_history_data_bm_df)
    stock_history_data_bm_df.to_csv(temp_path_stock_history_bm, encoding="utf-8-sig")
  
    # akshare对比
    # import akshare as ak
    # stock_zh_a_hist_em_df = ak.stock_zh_a_hist( symbol='300750', period="daily",start_date="",end_date="20300101", adjust="") # 东方财富网
    # stock_zh_a_hist_em_df=stock_zh_a_hist_em_df.rename(columns={'日期':'date','股票代码':'code','开盘':'open','收盘':'close','最高':'high','最低':'low',
    #                                                     '成交量':'volume','成交额':'value','振幅':'amplitude','涨跌幅':'pct_change','涨跌额':'chg',
    #                                                     '换手率':'turnover'})
    # print(stock_zh_a_hist_em_df)

    time.sleep(30)
    for path in [temp_path_stock_history_em,temp_path_stock_history_bm]:
        if os.path.exists(path):
            os.remove(path)
