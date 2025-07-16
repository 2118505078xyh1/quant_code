# 腾讯-A股历史行情数据  date,code,open,close,high,low,volume
import datetime
import numpy as np
import requests
import pandas as pd
import json
import time
import random
import codecs


def stock_zh_ah_data(only_name: bool = False) -> pd.DataFrame:
    """
    腾讯财经-港股-AH-实时行情或股票名称
    同时在沪深交易所和香港交易所上市的股票
    https://stockapp.finance.qq.com/mstats/#mod=list&id=hk_ah&module=HK&type=AH&sort=3&page=1&max=20

    :param only_name: True 只返回代码和名称，False 返回全部行情数据
    :return: DataFrame
    """
    hk_url = "http://stock.gtimg.cn/data/hk_rank.php"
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
    hk_params.update({"reqPage": "1"})
    r = requests.get(hk_url, params=hk_params, headers=hk_headers)
    r_str = codecs.decode(r.text, "unicode_escape")  # Unicode 编码格式->中文字符串
    json_data = json.loads(r_str[r_str.find("{") : r_str.rfind("}") + 1])
    page_count = json_data["data"]["page_count"]  # 腾讯财经-港股-AH-总页数
    big_df = pd.DataFrame()
    for i in range(page_count):
        hk_params.update({"reqPage": str(i)})
        r = requests.get(hk_url, params=hk_params, headers=hk_headers)
        r_str = codecs.decode(r.text, "unicode_escape")
        json_data = json.loads(r_str[r_str.find("{") : r_str.rfind("}") + 1])
        df_page = (
            pd.DataFrame(json_data["data"]["page_data"])
            .iloc[:, 0]
            .str.split("~", expand=True)
        )
        big_df = pd.concat([big_df, df_page], ignore_index=True)
    cols = [
        "代码",
        "名称",
        "最新价",
        "涨跌幅",
        "涨跌额",
        "买入",
        "卖出",
        "成交量",
        "成交额",
        "今开",
        "昨收",
        "最高",
        "最低",
    ]
    big_df = big_df.iloc[:, : len(cols)]
    big_df.columns = cols
    if only_name:
        return big_df[["代码", "名称"]]
    num_cols = [
        "最新价",
        "涨跌幅",
        "涨跌额",
        "买入",
        "卖出",
        "成交量",
        "成交额",
        "今开",
        "昨收",
        "最高",
        "最低",
    ]
    for col in num_cols:
        big_df[col] = pd.to_numeric(big_df[col], errors="coerce")
    return big_df


def stock_history_data_tx_hk(
    code: str,
    start_date: str = "",
    end_date: str = "",
    adjust: str = "",
    period: str = "day",
) -> pd.DataFrame:
    """
    从腾讯财经获取港股的历史行情数据

    :param code: 股票代码（A股: '600519' ，港股: '02318'）
    :param start_date: 起始日期（'YYYYMMDD'）
    :param end_date: 结束日期（'YYYYMMDD'）
    :param adjust: ''（不复权）、'qfq'（前复权）、'hfq'（后复权）
    :param period: 'day', 'week', 'month'（仅 A 股支持）
    :return: pandas.DataFrame 包含8列,'value'由估算得到
    [
    'date','code','open','close','high','low','volume','value'
    ]
    """
    if start_date == "":
        start_date = "19900101"
    if end_date == "":
        end_date = datetime.datetime.now().strftime("%Y%m%d")
    if len(code) == 5 and code.isdigit():  # 港股
        secid = f"hk{code}"
        if adjust == "":
            url = "http://web.ifzq.gtimg.cn/appstock/app/kline/kline"
        else:
            url = "https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get"
    else:
        raise ValueError("股票代码不合法")
    headers = {"User-Agent": "Mozilla/5.0", "Referer": f"http://gu.qq.com/{secid}/gp"}
    data_key = f"{adjust}{period}"
    if len(start_date) != 8 or len(end_date) != 8:
        raise ValueError("开始日期或结束日期格式应为YYYYMMDD")
    start_year = int(start_date[:4])
    end_year = int(end_date[:4])
    big_df = pd.DataFrame()
    for year in range(start_year, end_year + 1, 2):
        params = {
            "param": f"{secid},{period},{year}-01-01,{year+2}-01-01,640,{adjust}",
            "r": str(random.random()),
        }
        try:
            r = requests.get(url, params=params, headers=headers)
            r.raise_for_status()
            json_data = r.json()
            raw_data = json_data["data"][secid].get(data_key, [])
            if not raw_data:
                continue
            df = pd.DataFrame(raw_data)
            big_df = pd.concat(objs=[big_df, df], axis=0, ignore_index=True)
        except Exception as e:
            print(f"获取失败: {e}")
    if big_df.empty:
        print("无数据")
        return pd.DataFrame()
    # 字段处理
    if "hk" in secid and adjust:
        big_df.columns = [
            "date",
            "open",
            "close",
            "high",
            "low",
            "volume",
            "_",
            "_",
            "value",
        ]
        big_df["value"] = pd.to_numeric(big_df.get("value", 0), errors="coerce") * 10000
    else:
        big_df = big_df.iloc[:, :6]
        big_df.columns = ["date", "open", "close", "high", "low", "volume"]
    big_df["date"] = pd.to_datetime(big_df["date"], errors="coerce")
    big_df["volume"] = pd.to_numeric(big_df["volume"], errors="coerce")
    for x in ["open", "close", "high", "low"]:
        big_df[x] = pd.to_numeric(big_df[x], errors="coerce").round(2)
    big_df["code"] = code
    if "value" not in big_df.columns:
        big_df["value"] = (
            big_df["volume"] * (big_df["high"] + big_df["low"] + big_df["close"]) / 3
        )
    big_df = big_df[["date", "code", "open", "close", "high", "low", "volume", "value"]]
    start_date_dt = pd.to_datetime(start_date)
    end_date_dt = pd.to_datetime(end_date)
    big_df = big_df[(big_df["date"] >= start_date_dt) & (big_df["date"] <= end_date_dt)]
    big_df = big_df.loc[:, ~big_df.columns.duplicated()].drop_duplicates(
        subset=["date", "open"]
    )
    big_df = big_df.dropna().reset_index(drop=True)
    return big_df


def get_tx_start_year(symbol: str = "sh000919") -> str:
    """
    腾讯证券-获取所有股票数据的第一天, 注意这个数据是腾讯证券的历史数据第一天
    https://gu.qq.com/sh000919/zs
    :param symbol: 带市场标识的股票代码
    :type symbol: str
    :return: 开始日期
    :rtype: str
    """
    url = "https://web.ifzq.gtimg.cn/other/klineweb/klineWeb/weekTrends"
    params = {
        "code": symbol,
        "type": "qfq",
        "_var": "trend_qfq",
        "r": "0.3506048543943414",
    }
    r = requests.get(url, params=params)
    data_text = r.text
    url = "https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get"
    params = {
        "_var": "kline_monthqfq",
        "param": f"{symbol},month,,,320,qfq",
        "r": "0.751892490072597",
    }
    r = requests.get(url, params=params)
    print(r.url)
    if not data_text[data_text.find("={") + 1 :]:
        url = "https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get"
        params = {
            "_var": "kline_weekqfq",
            "param": f"{symbol},week,,,640,qfq",
            "r": "0.751892490072597",
        }
        r = requests.get(url, params=params)
        data_text = r.text
        start_date = data_text[data_text.find("={") + 1 :]
        return start_date
    start_date = data_text[data_text.find("={") + 1 :]
    return start_date


def stock_history_data_tx(
    code: str,
    start_date: str = "",
    end_date: str = "",
    adjust: str = "",
    period: str = "day",
) -> pd.DataFrame:
    """
    从腾讯财经获取A股的历史行情数据
    https://gu.qq.com/sh000919/zs

    :param code: A股股票代码: '600519'
    :param start_date: 起始日期（'YYYYMMDD'）
    :param end_date: 结束日期（'YYYYMMDD'）
    :param adjust: ''（不复权）、'qfq'（前复权）、'hfq'（后复权）
    :param period: 'day', 'week', 'month'（仅 A 股支持）
    :return: pandas.DataFrame 包含9列
    [
    'date','code','open','close','high','low','volume','value','turnover'
    ]
    """
    if start_date == "":
        start_date = "19900101"
    if end_date == "":
        end_date = datetime.datetime.now().strftime("%Y%m%d")
    if len(code) == 6 and code.isdigit():  # A股
        if code.startswith(
            (
                "6",
                "5",
            )
        ):
            market = "sh"
        elif code.startswith(
            (
                "0",
                "1",
                "2",
                "3",
            )
        ):
            market = "sz"
        else:
            raise ValueError("无法识别的A股代码")
    else:
        raise ValueError("无法识别的A股代码")
    secid = f"{market}{code}"
    url = "https://proxy.finance.qq.com/ifzqgtimg/appstock/app/newfqkline/get"
    # url = "http://web.ifzq.gtimg.cn/appstock/app/fqkline/get" 不好用,旧api
    # params={'_var':f'kline_{period}{adjust}',
    #         'param':f'{secid},{period},,,320,{adjust}',
    #         'r':'0.751892490072599'}
    headers = {
        "Referer": "http://stockapp.finance.qq.com/mstats/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/77.0.3865.120 Safari/537.36",
    }
    params = {
        "_var": f"kline_month",
        "param": f"{secid},month,,,640,",
        "r": "0.751892490072599",
    }
    r = requests.get(url=url, headers=headers, params=params)
    j = json.loads(r.text[r.text.find("{") : r.text.rfind("}") + 1])
    month_date = j["data"][f"{secid}"]["month"][0][0]
    start_year = max(int(start_date[:4]), int(month_date[0:4]) - 1)
    end_year = int(end_date[:4])
    big_df = pd.DataFrame()
    if period == "day":
        for year in range(start_year, end_year + 1, 2):
            params = {
                "_var": f"kline_{period}{adjust}",
                "param": f"{secid},{period},{year}-01-01,{year+2}-01-01,640,{adjust}",
                "r": "0.751892490072599",
            }
            r = requests.get(url=url, headers=headers, params=params)
            j = json.loads(r.text[r.text.find("{") : r.text.rfind("}") + 1])
            df = pd.DataFrame()
            if (
                ("data" in j.keys())
                and (f"{secid}" in j["data"].keys())
                and (f"{adjust}{period}" in j["data"][f"{secid}"].keys())
            ):
                raw_data = j["data"][f"{secid}"][f"{adjust}{period}"]
                df = pd.DataFrame(raw_data)
            big_df = pd.concat(objs=[big_df, df], ignore_index=True)
    else:
        raise ValueError(f"period{period}错误")
    if big_df.empty:
        raise ValueError(f"返回结果为空")
    big_df = big_df.rename(
        columns={
            0: "date",
            1: "open",
            2: "close",
            3: "high",
            4: "low",
            5: "volume",
            7: "turnover",
            8: "value",
        }
    )
    big_df = big_df.drop_duplicates(subset=["date", "close"]).reset_index(drop=True)
    float_columns = [
        "open",
        "close",
        "high",
        "low",
        "volume",
        "value",
        "turnover",
    ]
    big_df[float_columns] = big_df[float_columns].apply(pd.to_numeric, errors="coerce")
    big_df["date"] = pd.to_datetime(big_df["date"])
    big_df["volume"] *= 100
    big_df["value"] *= 10000
    big_df["turnover"] /= 100
    big_df["code"] = code
    big_df = big_df[
        [
            "date",
            "code",
            "open",
            "close",
            "high",
            "low",
            "volume",
            "value",
            "turnover",
        ]
    ]
    start_date_ts, end_date_ts = pd.to_datetime(start_date), pd.to_datetime(end_date)
    big_df = big_df.loc[
        (big_df["date"] >= start_date_ts) & (big_df["date"] <= end_date_ts), :
    ].reset_index(drop=True)
    return big_df


def stock_data_tx_needed(code: str, n: int = -1):
    """
    从腾讯财经获取A股最近n年的历史行情数据

    :param code: 股票代码（A股: '600519' ）
    :param n: 最近n年数据,n默认=-1,表示全部历史数据,n最好<=20
    :return: pandas.DataFrame 包含15列,'value'由估算得到
    [
    "date","code","open","close","high","low",
    "hfq_open","hfq_close","hfq_high","hfq_low","volume","value"
    ]
    """
    today_date = datetime.datetime.now().strftime("%Y%m%d")
    start_date = (
        "19900101"
        if n == -1
        else str(int(today_date[0:4]) - n) + today_date[4:6] + "01"
    )
    a = stock_history_data_tx(code, start_date, today_date)
    b = stock_history_data_tx(code, start_date, today_date, adjust="hfq")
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
    c = c.dropna().reset_index(drop=True)
    c["v"] = (c["high"] + c["low"] + c["close"]) * c["volume"] / 3
    c["p"] = abs(c["v"] - c["value"]) / c["v"]
    c.loc[c["p"] > 0.1, "value"] = c["v"]
    c["outstanding_shares"] = np.where(
        c["turnover"] != 0, c["volume"] / c["turnover"], np.nan
    )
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
    return c


if __name__ == "__main__":
    # # 港股AH股
    # df=stock_zh_ah_data() # 实时行情或者股票名称
    # print(df)
    # # h股
    # code='02097'#
    # df = stock_history_data_tx_hk("02097", "19900101", "20260731","",'day') # 日频历史数据,6列
    # print(df)
    # df = stock_history_data_tx_hk(code, "20240723", "20250331","hfq",'week') # 日频历史数据,7列有效值
    # print(df)
    # df = stock_history_data_tx_hk(code, "20240723", "20250331","qfq",'month') # 日频历史数据,7列有效值
    # print(df)
    # # A股
    code = "600001"  # '300750'
    # df = stock_history_data_tx(code,'19900901','20260701','hfq','day',) # 日频历史数据,6列
    # print(df)
    # # df = stock_history_data_tx(code,'20100601','20250701','qfq','week',) # 周频历史数据,6列
    # print(df)
    # df = stock_history_data_tx(code,'','','hfq','day',) # 月频历史数据,6列
    # print(df)
    # # 自定义
    df = stock_data_tx_needed(
        code,
    )
    print(df)

    # # akshare对比
    # import akshare as ak
    # stock_zh_a_hist_tx_df = ak.stock_zh_a_hist_tx(symbol="sh"+code, start_date="19900601", end_date="20260701", adjust="") # 腾讯
    # stock_zh_a_hist_tx_df=stock_zh_a_hist_tx_df.rename(columns={'amount':'volume',})
    # print(stock_zh_a_hist_tx_df)
