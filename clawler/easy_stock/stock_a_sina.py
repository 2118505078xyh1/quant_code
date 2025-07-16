# 新浪财经-A股-个股的历史行情数据  date,open,close,high,low,volume,value,turnover,outstanding_share,fq-factor
import datetime
from tracemalloc import start
import py_mini_racer
import pandas as pd
import requests
import sys
import os
import json
import codecs
import time
import random

sys.path.append(os.path.dirname(__file__))
import JavaScript_sina

hk_js_decode = JavaScript_sina.hk_js_decode


def count_stock() -> int:
    """getHQNodeStockCount	获取总股票数量	node=hs_a"""
    zh_sina_a_stock_count_url = (
        "http://vip.stock.finance.sina.com.cn/quotes_service/api/"
        "json_v2.php/Market_Center.getHQNodeStockCount?node=hs_a"
    )
    res = requests.get(zh_sina_a_stock_count_url)
    num = int(json.loads(res.text))
    return num


def zh_sina_spot():
    """获取全A股快照行情数据"""
    url = "https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData"
    params = {
        "page": "1",
        "num": "100",
        "sort": "symbol",
        "asc": "1",
        "node": "hs_a",
        "symbol": "",
        "_s_r_a": "page",
    }
    n = count_stock()
    big_df = pd.DataFrame()
    total_pages = n // 100 + 1
    for i in range(1, total_pages + 1):
        params["page"] = str(i)
        res = requests.get(url, params=params)
        json_data = json.loads(res.text)
        df = pd.DataFrame(json_data)
        big_df = pd.concat([big_df, df], ignore_index=True)
    return big_df


def stock_history_data_sina(
    code: str = "603843",
    start_date: str = "19900101",
    end_date: str = "21000101",
    adjust: str = "",
) -> pd.DataFrame:
    """
    新浪财经-A股-个股的历史行情数据
    https://finance.sina.com.cn/realstock/company/sh603843/nc.shtml

    :param code: 600000;股票代码,0/3/6开头，必须是6位
    :type code str
    :param start_date: 19900101; 开始日期
    :type start_date: str
    :param end_date: 20250101; 结束日期
    :type end_date: str
    :param adjust: 默认为空: 返回不复权的数据; qfq: 返回前复权后的数据; hfq: 返回后复权后的数据; hfq-factor: 返回后复权因子; qfq-factor: 返回前复权因子
    :type adjust: str
    :return: 行情数据
    :rtype: pandas.DataFrame 包含10列
    [
    "date","code","open", "close", "high", "low",
    "volume", "amount", "turnover", "outstanding_share",
    ]
    """
    # -------- 校验与编码股票代码 --------
    if not (len(code) == 6 and code[0] in "036"):
        raise ValueError(f"股票代码错误: {code}，应为6位且以0/3/6开头")
    market = "sh" if code.startswith("6") else "sz"
    symbol = market + code
    # -------- 获取复权因子 --------
    zh_sina_a_stock_hfq_url = "https://finance.sina.com.cn/realstock/company/{}/hfq.js"
    zh_sina_a_stock_qfq_url = "https://finance.sina.com.cn/realstock/company/{}/qfq.js"

    def _get_fq_factor(method: str) -> pd.DataFrame:
        url = zh_sina_a_stock_hfq_url if method == "hfq" else zh_sina_a_stock_qfq_url
        res = requests.get(url.format(symbol))
        data = eval(res.text.split("=")[1].split("\n")[0])["data"]
        if not data:
            raise ValueError(f"sina {method} factor not available")
        df = pd.DataFrame(data)
        df.columns = ["date", f"{method}_factor"]
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.set_index("date").sort_index(ascending=True).reset_index()
        return df

    if adjust.endswith("-factor"):
        return _get_fq_factor(adjust.split("-")[0])
    # -------- 获取历史行情 --------
    zh_sina_a_stock_hist_url = (
        "https://finance.sina.com.cn/realstock/company/{}/hisdata_klc2/klc_kl.js"
    )
    res = requests.get(zh_sina_a_stock_hist_url.format(symbol))
    js_code = py_mini_racer.MiniRacer()
    js_code.eval(hk_js_decode)
    dict_list = js_code.call("d", res.text.split("=")[1].split(";")[0].replace('"', ""))
    data_df = pd.DataFrame(dict_list)
    data_df = data_df[
        [
            "date",
            "open",
            "close",
            "high",
            "low",
            "volume",
            "amount",
        ]
    ]
    data_df["date"] = pd.to_datetime(data_df["date"], errors="coerce").dt.tz_localize(
        None
    )
    need_float_columns = [
        "open",
        "close",
        "high",
        "low",
        "volume",
        "amount",
    ]
    data_df[need_float_columns] = data_df[need_float_columns].apply(
        pd.to_numeric, errors="coerce"
    )
    data_df = data_df.rename(columns={"amount": "value"})
    data_df.set_index("date", inplace=True)
    # -------- 获取流通股本 --------
    zh_sina_a_stock_outstanding_share_url = (
        "https://stock.finance.sina.com.cn/stock/api/jsonp.php/"
        "var%20KKE_ShareAmount_{}=/StockService.getAmountBySymbol?_=20&symbol={}"
    )
    res = requests.get(zh_sina_a_stock_outstanding_share_url.format(symbol, symbol))
    r_str = codecs.decode(res.text, "unicode_escape")
    start = r_str.find("[")
    end = r_str.rfind("]") + 1
    if start == -1 or end == -1:
        raise ValueError("找不到合法的 JSON 数据列表结构（中括号）")
    json_data = json.loads(r_str[start:end])
    share_df = pd.DataFrame(
        json_data,
    )
    share_df.columns = ["date", "outstanding_share"]
    share_df["date"] = pd.to_datetime(share_df["date"], errors="coerce").dt.tz_localize(
        None
    )
    share_df["outstanding_share"] = pd.to_numeric(
        share_df["outstanding_share"], errors="coerce"
    )
    share_df.set_index("date", inplace=True)
    # -------- 合并并计算换手率,调整列顺序 --------
    big_df = pd.merge(data_df, share_df, on="date", how="left")
    big_df = big_df.ffill().bfill()
    big_df = big_df.apply(pd.to_numeric, errors="coerce")
    big_df["outstanding_share"] *= 10000
    big_df["turnover"] = big_df["volume"] / big_df["outstanding_share"]
    big_df["code"] = code
    # -------- 复权处理 --------
    if adjust in {"hfq", "qfq"}:
        factor_df = _get_fq_factor(adjust)
        factor_df[f"{adjust}_factor"] = pd.to_numeric(
            factor_df[f"{adjust}_factor"], errors="coerce"
        )
        factor_df.set_index("date", inplace=True)
        big_df = pd.merge(
            big_df, factor_df, on="date", how="outer"
        )  # how="inner"/"outer"/
        big_df = big_df.ffill().dropna()
        for col in ["open", "high", "low", "close"]:
            if adjust == "hfq":
                big_df[col] *= big_df[f"{adjust}_factor"]
            else:
                big_df[col] /= big_df[f"{adjust}_factor"]
        n = 2 if code.startswith(("6", "3", "0")) else 3
        big_df[["open", "high", "low", "close"]] = big_df[
            ["open", "high", "low", "close"]
        ].round(n)
    # -------- 公共收尾处理 --------
    temp_df = big_df[
        [
            "code",
            "open",
            "close",
            "high",
            "low",
            "volume",
            "value",
            "turnover",
            "outstanding_share",
        ]
    ]
    temp_df = temp_df.sort_index()
    start_date_ts = pd.to_datetime(start_date)
    end_date_ts = pd.to_datetime(end_date)
    temp_df = temp_df.loc[start_date_ts:end_date_ts].reset_index()
    temp_df["date"] = pd.to_datetime(temp_df["date"], errors="coerce")
    c1 = [
        "open",
        "close",
        "high",
        "low",
        "volume",
        "value",
        "turnover",
        "outstanding_share",
    ]
    temp_df[c1] = temp_df[c1].apply(pd.to_numeric, errors="coerce").astype(float)
    temp_df = temp_df.loc[:, ~temp_df.columns.duplicated()].drop_duplicates(
        subset=[
            "date",
            "close",
        ]
    )
    temp_df = temp_df.dropna().reset_index(drop=True)
    return temp_df


def stock_data_sina_needed(code, n: int = -1):
    """
    从新浪财经获取A股的历史行情数据

    :param code: 股票代码（A股: '600519'）
    :param n: 最近n年数据,n默认=-1,表示全部历史数据
    :return: pandas.DataFrame 包含15列,
    [
        "date", "code", "open", "close", "high", "low",
        'hfq_open', "hfq_close", "hfq_high", 'hfq_low', "volume", "value",
        'turnover', 'outstanding_shares', 'outstanding_market'
    ]
    """
    today_date = datetime.datetime.now().strftime("%Y%m%d")
    start_date = (
        "19900101"
        if n == -1
        else str(int(today_date[0:4]) - n) + today_date[4:6] + "01"
    )
    a = stock_history_data_sina(code, start_date, today_date)
    b = stock_history_data_sina(code, start_date, today_date, adjust="hfq")
    if a.empty or b.empty:
        return pd.DataFrame()
    b = b[["date", "open", "close", "high", "low"]]
    b = b.rename(
        columns={
            "open": "hfq_open",
            "close": "hfq_close",
            "high": "hfq_high",
            "low": "hfq_low",
        }
    )
    c = a.merge(b, left_on="date", right_on="date")
    c = c.loc[:, ~c.columns.duplicated()].drop_duplicates(
        subset=["date", "close"],
    )
    c = c.dropna().reset_index()
    c["v"] = (c["high"] + c["low"] + c["close"]) * c["volume"] / 3
    c["p"] = abs(c["v"] - c["value"]) / c["v"]
    c.loc[c["p"] > 0.1, "value"] = c["v"]
    c["outstanding_shares"] = c["outstanding_share"]
    c["outstanding_market"] = c["close"] * c["outstanding_shares"]
    c = c[
        [
            "date",
            "code",
            "open",
            "close",
            "high",
            "low",
            "hfq_open",
            "hfq_close",
            "hfq_high",
            "hfq_low",
            "volume",
            "value",
            "turnover",
            "outstanding_shares",
            "outstanding_market",
        ]
    ]  # 15列
    time.sleep(random.uniform(0.1, 1))  # 防止被封ip
    return c


if __name__ == "__main__":
    # # 股票数量
    # num=count_stock()
    # print(num)
    # # 股票快照
    # spot_df=zh_sina_spot()
    # print(spot_df)
    # spot_df.to_csv('spot_sina.csv')
    # 需要的股票数据
    code = "600001"
    df = stock_data_sina_needed(code, 3)
    print(df)
    # # 日频历史数据
    # stock_df_hfq = stock_history_data_sina(code, start_date="19910226",end_date="20260701",adjust="hfq",)#000001/300100/600050
    # print(stock_df_hfq,len(list(set(stock_df_hfq['date']))),type(stock_df_hfq.loc[1,'date']))
    # stock_zh_a_daily_df= stock_history_data_sina(code, start_date="19900101", end_date="20260701",adjust='')
    # print(stock_zh_a_daily_df)
    # stock_zh_a_daily_df_qfq = stock_history_data_sina(code="000001", start_date="19900101", end_date="20260701",adjust="qfq",)
    # print(stock_zh_a_daily_df_qfq)
    # # 赋权因子
    # qfq_factor_df = stock_history_data_sina(code="000001", adjust="qfq-factor")
    # print(qfq_factor_df)
    # hfq_factor_df = stock_history_data_sina(code="000001", adjust="hfq-factor")
    # print(hfq_factor_df)

    # # akshare对比
    # import akshare as ak
    # stock_sina_df = ak.stock_zh_a_daily(symbol='sh'+code, start_date="19900611", end_date="20301027", adjust="hfq") # 新浪
    # stock_sina_df = ak.stock_zh_a_daily(symbol="sz000001", adjust="hfq-factor")
    # stock_sina_df=stock_sina_df.rename(columns={'amount':'value',})
    # stock_sina_df=stock_sina_df[['date', 'open', 'close', 'high', 'low','volume','value','outstanding_share','turnover']]
    # stock_sina_df["date"]=pd.to_datetime(stock_sina_df['date'])

    # print(stock_sina_df,len(list(set(stock_sina_df['date']))),type(stock_sina_df.loc[1,'date']))
    # print(set(stock_df_hfq['date'])-set(stock_sina_df['date']))
