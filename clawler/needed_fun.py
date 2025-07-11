from encodings.punycode import T
import pandas as pd
import requests
import time
import random
import os
import datetime

def finance_data_sina_needed(code: str = "600004", max_retries: int = 3) -> pd.DataFrame:
    """
    获取新浪A股财务摘要，增加异常处理、重试机制、空响应保护
    :param code: 股票代码（6位）
    :param max_retries: 最大重试次数
    :return: 财务摘要 DataFrame（如失败则为空表）
    """
    def fetch_json():
        if len(code) == 6:
            if code[0] in {"6", "5", "9", "7"}:
                market = "sh"
            elif code[0] in {"0", "3", "1", "4", "8", "2"}:
                market = "sz"
            else:
                raise ValueError("未知市场代码")
        else:
            raise ValueError("代码长度应为6位")

        paperCode = f"{market}{code}"
        url = "https://quotes.sina.cn/cn/api/openapi.php/CompanyFinanceService.getFinanceReport2022"
        params = {
            "paperCode": paperCode,
            "source": "gjzb",
            "type": "0",
            "page": "1",
            "num": "1000",
        }
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/114.0.0.0 Safari/537.36"
            )
        }

        for attempt in range(1, max_retries + 1):
            try:
                time.sleep(random.uniform(0.5, 1.2))  # 防封IP
                resp = requests.get(url, params=params, headers=headers, timeout=5)
                resp.raise_for_status()
                text = resp.text.strip()
                if not text or not text.startswith("{"):
                    raise ValueError("返回为空或非 JSON 格式")
                return resp.json()
            except Exception as e:
                print(f"⚠️ [{code}] 第 {attempt} 次尝试失败：{e}")
                time.sleep(1.5)
        raise RuntimeError(f"❌ [{code}] 多次请求失败")

    try:
        data_json = fetch_json()
        key_list = list(data_json["result"]["data"]["report_list"].keys())

        temp_df = pd.DataFrame(data_json["result"]["data"]["report_list"][key_list[0]]["data"])
        big_df = temp_df["item_title"]
        for key in key_list:
            temp_df = pd.DataFrame(data_json["result"]["data"]["report_list"][key]["data"])
            big_df = pd.concat([big_df, temp_df["item_value"]], axis=1, ignore_index=True)
        big_df = big_df.set_index(big_df.columns[0])

        # 分类标签切片
        categories = [
            ("常用指标", "每股指标"),
            ("每股指标", "盈利能力"),
            ("盈利能力", "成长能力"),
            ("成长能力", "收益质量"),
            ("收益质量", "财务风险"),
            ("财务风险", "营运能力"),
            ("营运能力", None),
        ]
        result_df_list = []
        for label, next_label in categories:
            if next_label:
                sub_df = big_df.loc[label:next_label].iloc[1:-1]
            else:
                sub_df = big_df.loc[label:].iloc[1:]
            sub_df = sub_df.reset_index()
            sub_df.insert(0, "选项", label)
            result_df_list.append(sub_df)    
        final_df = pd.concat(result_df_list, ignore_index=True)
        final_df.columns = ["选项", "指标"] + key_list
        for item in final_df.columns[2:]:
            final_df[item] = pd.to_numeric(final_df[item], errors="coerce")
        df = final_df.T
        df.columns = df.iloc[1, :].tolist()
        df = df.iloc[2:, ~df.columns.duplicated()]
        df.index.name = "报告期"
        df = df.sort_index()
        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").round(5)
        df.index = pd.to_datetime(df.index, errors="coerce")
        df = df.reset_index()
        df["code"] = code
        df["date"] = df['报告期']
        # 派生指标
        if "每股盈余公积金" in df.columns and "每股资本公积金" in df.columns:
            df["每股公积金"] = df["每股盈余公积金"] + df["每股资本公积金"]

        percent_cols = [
            "营业总收入增长率", "归属母公司净利润增长率", "毛利率", "销售净利率",
            "净资产收益率(ROE)", "总资产报酬率(ROA)", "资产负债率"
        ]
        for col in percent_cols:
            if col in df.columns:
                df[col] = (df[col] * 0.001).round(5)
        need_columns = [
            "date", "code", "营业总收入", "营业成本", "营业总收入增长率", "净利润", "归母净利润",
            "归属母公司净利润增长率", "股东权益合计(净资产)", "摊薄每股净资产_期末股数",
            "经营现金流量净额", "基本每股收益", "每股净资产", "每股现金流", "每股资本公积金",
            "每股盈余公积金", "每股公积金", "每股未分配利润", "每股经营现金流",
            "毛利率", "销售净利率", "净资产收益率(ROE)", "总资产报酬率(ROA)", "资产负债率"
        ]
        exist_columns = [col for col in need_columns if col in df.columns]
        time.sleep( random.uniform(0.3, 1.0))
        return df[exist_columns]
    except Exception as e:
        print(f"❌ {code} 最终失败: {e}")
        return pd.DataFrame()  # 返回空表安全兜底

def stock_data_em_needed(code: str, start_date: str = "20000101", end_date: str = ''):
    """
    一步获取A股历史行情数据，包含不复权和后复权两种价格，并计算流通股本。

    :param code: 股票代码，如 "000001"
    :param start_date: 开始日期，格式 "YYYYMMDD"
    :param end_date: 结束日期，格式 "YYYYMMDD"，默认为今天
    :return: pandas.DataFrame
    """
    from easy_stock.stock_a_em import stock_history_data_em
    a=stock_history_data_em(code=code)
    b=stock_history_data_em(code=code,adjust='hfq')
    b=b[['open','close','high','low']]
    b=b.rename(columns={
        "open": 'hfq_open', 
        "close": "hfq_close", 
        "high": "hfq_high", 
        "low": 'hfq_low'})
    c=pd.concat([a,b,],axis=1)
    c=c.loc[:,~c.columns.duplicated()]
    c.drop_duplicates(subset=['date','open'],inplace=True)
    c=c.dropna().reset_index(drop=True)
    c['outstanding_market']=c["value"]/c["turnover"]
    c['outstanding_shares']=c["volume"]/c["turnover"]
    c['pre_close']=c['close'].shift(1)
    c=c[[
        "date", "code", "open", "close", "high", 
        "low", 'pre_close','hfq_open', "hfq_close", "hfq_high",
        'hfq_low', "volume", "value", 'turnover', 'amplitude',
        'pct_change', 'chg', 'outstanding_shares', 'outstanding_market'
    ]] # 19列
    time.sleep(random.uniform(1, 8)) # 防止被封ip
    return c

def stock_data_sina_needed(code):
    """
    从新浪财经获取A股的历史行情数据

    :param code: 股票代码（A股: '600519'）
    :return: pandas.DataFrame 
    包含[
        "date", "code", "open", "close", "high", "low",
        'pre_close','hfq_open', "hfq_close", "hfq_high", 'hfq_low', 
        "volume", "value", 'turnover', 'amplitude', 'pct_change', 
        'chg', 'outstanding_shares', 'outstanding_market'
    ]
    """
    from easy_stock.stock_a_sina import stock_zh_a_daily
    a=stock_zh_a_daily(code=code)
    b=stock_zh_a_daily(code=code,adjust='hfq')
    b=b[['open','close','high','low']]
    b=b.rename(columns={
        "open": 'hfq_open', 
        "close": "hfq_close", 
        "high": "hfq_high", 
        "low": 'hfq_low'})
    c=pd.concat([a,b,],axis=1)
    c=c.loc[:,~c.columns.duplicated()]
    c.drop_duplicates(subset=['date','open'],inplace=True)
    c=c.dropna().reset_index()
    c['outstanding_market']=c["value"]/c["turnover"]
    c['pre_close']=c['close'].shift(1)
    c['chg']=c['close']-c['pre_close']
    c['pct_change']=c['chg']/c["pre_close"]
    c['amplitude']=(c['high']-c['low'])/c["pre_close"]
    c['outstanding_shares']=c['outstanding_share']
    c=c[[
        "date", "code", "open", "close", "high", 
        "low", 'pre_close','hfq_open', "hfq_close", "hfq_high",
        'hfq_low', "volume", "value", 'turnover', 'amplitude',
        'pct_change', 'chg', 'outstanding_shares', 'outstanding_market'
    ]] # 19列
    time.sleep(random.uniform(0.1, 1)) # 防止被封ip
    return c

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
    from easy_stock.stock_a_tx import stock_tx_history_data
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
    temp_path_dealed_abstract_sina=os.path.join(os.path.dirname(__file__),"dealed_abstract_sina.csv")
    temp_path_dealed_stock_em=os.path.join(os.path.dirname(__file__),"dealed_stock_em.csv")

    # 获取处理后财务摘要
    # dealed_abstract_df_sina = finance_data_sina_needed(code="600600")
    # dealed_abstract_df_sina.to_csv(temp_path_dealed_abstract_sina,encoding='utf-8-sig')
    # print(dealed_abstract_df_sina)
    # 获取处理后股票日频数据
    
    c=stock_data_sina_needed("600651")
    print(c)
    c=stock_data_em_needed("600651")
    print(c,c.iloc[:,5:])
    c=stock_data_tx_needed("600651",2)
    print(c)
    # dealed_stock_df_em = stock_data_em_needed(code="600600")
    # dealed_stock_df_em .to_csv(temp_path_dealed_abstract_sina,encoding='utf-8-sig')
    # print( dealed_stock_df_em, )

    time.sleep(5)
    for path in [ temp_path_dealed_abstract_sina,temp_path_dealed_stock_em,]:
        if os.path.exists(path):
            os.remove(path)
