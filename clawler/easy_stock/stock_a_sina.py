# 新浪财经-A股-个股的历史行情数据  date,open,close,high,low,volume,value,turnover,outstanding_share,fq-factor
import py_mini_racer
import pandas as pd
import requests
import demjson_sina as demjson
import JavaScript_sina 
hk_js_decode=JavaScript_sina.hk_js_decode
# zh-sina-a
zh_sina_a_stock_url = ("http://vip.stock.finance.sina.com.cn/quotes_service/api/" 
                       "json_v2.php/Market_Center.getHQNodeData")
zh_sina_a_stock_payload = {
    "page": "1",
    "num": "80",
    "sort": "symbol",
    "asc": "1",
    "node": "hs_a",
    "symbol": "",
    "_s_r_a": "page",
}
zh_sina_a_stock_count_url = ("http://vip.stock.finance.sina.com.cn/quotes_service/api/"
                             "json_v2.php/Market_Center.getHQNodeStockCount?node=hs_a")
zh_sina_a_stock_outstanding_share_url = ("https://stock.finance.sina.com.cn/stock/api/jsonp.php/"
                              "var%20KKE_ShareAmount_{}=/StockService.getAmountBySymbol?_=20&symbol={}")

zh_sina_a_stock_hist_url = "https://finance.sina.com.cn/realstock/company/{}/hisdata_klc2/klc_kl.js"
zh_sina_a_stock_hfq_url = "https://finance.sina.com.cn/realstock/company/{}/hfq.js"
zh_sina_a_stock_qfq_url = "https://finance.sina.com.cn/realstock/company/{}/qfq.js"  


def stock_zh_a_daily(code: str = "603843",start_date: str = "19900101", end_date: str = "21000101",adjust: str = "",) -> pd.DataFrame:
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
    :rtype: pandas.DataFrame
    """
    # -------- 校验与编码股票代码 --------
    if not (len(code) == 6 and code[0] in "036"):
        raise ValueError(f"股票代码错误: {code}，应为6位且以0/3/6开头")
    market = "sh" if code.startswith("6") else "sz"
    symbol = market + code
    # -------- 获取复权因子 --------
    def _get_fq_factor(method: str) -> pd.DataFrame:
        url = zh_sina_a_stock_hfq_url if method == "hfq" else zh_sina_a_stock_qfq_url
        res = requests.get(url.format(symbol))
        data = eval(res.text.split("=")[1].split("\n")[0])["data"]
        if not data:
            raise ValueError(f"sina {method} factor not available")
        df = pd.DataFrame(data)
        df.columns=["date", f"{method}_factor"]
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df=df.set_index('date').sort_index(ascending=True).reset_index()    
        return df
    if adjust.endswith("-factor"):
        return _get_fq_factor(adjust.split("-")[0])
    # -------- 获取历史行情 --------
    res = requests.get(zh_sina_a_stock_hist_url.format(symbol))
    js_code = py_mini_racer.MiniRacer()
    js_code.eval(hk_js_decode)
    dict_list = js_code.call("d", res.text.split("=")[1].split(";")[0].replace('"', ""))
    data_df = pd.DataFrame(dict_list)
    data_df["date"] = pd.to_datetime(data_df["date"], errors="coerce") 
    data_df['value'] = data_df["amount"]
    try:
        data_df["date"] = data_df["date"].dt.tz_localize(None)  # 去时区
    except AttributeError:
        pass
    data_df.set_index("date", inplace=True)
    data_df.drop(columns=["prevclose", "postVol", "postAmt",'amount'], errors="ignore", inplace=True)
    # -------- 获取流通股本 --------
    res = requests.get(zh_sina_a_stock_outstanding_share_url.format(symbol, symbol))
    json_data = demjson.decode(res.text[res.text.find("["): res.text.rfind("]") + 1])
    share_df = pd.DataFrame(json_data,)
    share_df.columns=["date", "outstanding_share"]
    share_df["date"] = pd.to_datetime(share_df["date"], errors="coerce")
    try:
        share_df["date"] = share_df["date"].dt.tz_localize(None)  # 去时区
    except AttributeError:
        pass
    share_df.set_index("date", inplace=True)
    # -------- 合并并计算换手率,调整列顺序 --------
    temp_df = pd.merge(data_df, share_df, left_index=True, right_index=True, how="outer")
    temp_df.ffill(inplace=True)
    temp_df = temp_df.astype("float")
    temp_df["outstanding_share"] *= 10000
    temp_df["turnover"] = temp_df["volume"] / temp_df["outstanding_share"]
    temp_df["code"] = code
    temp_df = temp_df[[
        "code","open", "close", "high", "low", "volume", "value", "turnover", "outstanding_share",
    ]]
    # -------- 复权处理 --------
    if adjust in {"hfq", "qfq"}:
        factor_df = _get_fq_factor(adjust)
        factor_df[f"{adjust}_factor"]= factor_df[f"{adjust}_factor"].astype(float)
        factor_df.set_index('date',inplace=True)
        temp_df = pd.merge(temp_df, factor_df, left_index=True, right_index=True, how="left") # how="inner"/"outer"/
        temp_df=temp_df.ffill().dropna()
        for col in ["open", "high", "low", "close"]:
            if adjust == "hfq":
                temp_df[col] *= temp_df[f"{adjust}_factor"]
            else:
                temp_df[col] /= temp_df[f"{adjust}_factor"]
        temp_df.drop(columns=[f"{adjust}_factor"], inplace=True)
    # -------- 公共收尾处理 --------
    temp_df = temp_df.sort_index()
    start_date = pd.to_datetime(start_date)
    end_date = pd.to_datetime(end_date)
    temp_df = temp_df.loc[start_date:end_date]
    temp_df.drop_duplicates(subset=["open", "high", "low", "close", "volume", "value"], inplace=True)
    temp_df[["open", "high", "low", "close"]] = temp_df[["open", "high", "low", "close"]].round(2)
    temp_df=temp_df.dropna().reset_index()
    temp_df["date"] = pd.to_datetime(temp_df["date"], errors="coerce").dt.date
    return temp_df

if __name__ == "__main__":
    stock_zh_a_daily_df_hfq = stock_zh_a_daily(code="000001", start_date="19900101",end_date="20260701",adjust="qfq",)#000001/300100/600050
    print(stock_zh_a_daily_df_hfq)

    # stock_zh_a_daily_df= stock_zh_a_daily(code="000001", start_date="19900101", end_date="20260701",)
    # print(stock_zh_a_daily_df)
  
    # stock_zh_a_daily_df_qfq = stock_zh_a_daily(code="000001", start_date="19900101", end_date="20260701",adjust="qfq",)
    # print(stock_zh_a_daily_df_qfq)

    # qfq_factor_df = stock_zh_a_daily(code="000001", adjust="qfq-factor")
    # print(qfq_factor_df)

    # hfq_factor_df = stock_zh_a_daily(code="000001", adjust="hfq-factor")
    # print(hfq_factor_df)

    # akshare对比
    import akshare as ak
    stock_zh_a_hist_sina_df = ak.stock_zh_a_daily(symbol="sz000001", start_date="19900611", end_date="20301027", adjust="hfq") # 新浪
    # stock_zh_a_hist_sina_df = ak.stock_zh_a_daily(symbol="sz000001", adjust="hfq-factor")
    stock_zh_a_hist_sina_df=stock_zh_a_hist_sina_df.rename(columns={'amount':'value',})
    stock_zh_a_hist_sina_df=stock_zh_a_hist_sina_df[['date', 'open', 'close', 'high', 'low','volume','value','outstanding_share','turnover']] # 改变顺序
    print(stock_zh_a_hist_sina_df)
