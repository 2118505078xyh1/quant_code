import pandas as pd
import requests
import time
import random
import os
import datetime
import numpy as np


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
        params = {"paperCode": paperCode, "source": "gjzb", "type": "0", "page": "1", "num": "1000"}
        headers = {
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) " "AppleWebKit/537.36 (KHTML, like Gecko) " "Chrome/114.0.0.0 Safari/537.36")
        }
        for attempt in range(1, max_retries + 1):
            try:
                time.sleep(random.uniform(2, 10))  # 防封IP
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
        df["report_code"] = code
        df["report_date"] = df["报告期"]
        # 派生指标
        if "每股盈余公积金" in df.columns and "每股资本公积金" in df.columns:
            df["每股公积金"] = df["每股盈余公积金"] + df["每股资本公积金"]
        percent_cols = ["营业总收入增长率", "归属母公司净利润增长率", "毛利率", "销售净利率", "净资产收益率(ROE)", "总资产报酬率(ROA)", "资产负债率"]
        for col in percent_cols:
            if col in df.columns:
                df[col] = (df[col] * 0.01).round(5)
        # 根据财报报告期截止日，计算最晚法定披露截止日。
        year = df["report_date"].dt.year
        month = df["report_date"].dt.month
        choices = [
            pd.to_datetime({"year": year, "month": 4, "day": 30}),
            pd.to_datetime({"year": year, "month": 8, "day": 31}),
            pd.to_datetime({"year": year, "month": 10, "day": 31}),
            pd.to_datetime({"year": year + 1, "month": 4, "day": 30}),
        ]
        conditions = [month == 3, month == 6, month == 9, month == 12]
        df["publish_date"] = np.select(conditions, choices, default=pd.NaT)
        df["publish_date"]=pd.to_datetime(df["publish_date"])
        need_columns = [
            "report_date",
            "publish_date",
            "report_code",
            "营业总收入",
            "营业成本",
            "营业总收入增长率",
            "净利润",
            "扣非净利润",
            "归母净利润",
            "归属母公司净利润增长率",
            "股东权益合计(净资产)",
            "经营现金流量净额",
            "基本每股收益",
            "每股净资产",
            "每股现金流",
            "每股资本公积金",
            "每股盈余公积金",
            "每股公积金",
            "每股未分配利润",
            "每股经营现金流",
            "毛利率",
            "销售净利率",
            "净资产收益率(ROE)",
            "总资产报酬率(ROA)",
            "资产负债率",
        ]
        # a = [
        #     "report_date", "publish_date","report_code","营业总收入", "营业成本","营业总收入增长率",
        #     "净利润", "扣非净利润","归母净利润", "归属母公司净利润增长率","股东权益合计(净资产)",
        #     "经营现金流量净额", "基本每股收益","每股净资产","每股现金流","每股资本公积金",
        #     "每股盈余公积金", "每股公积金","每股未分配利润","每股经营现金流","毛利率",
        #     "销售净利率", "净资产收益率(ROE)", "总资产报酬率(ROA)", "资产负债率",
        exist_columns = [col for col in need_columns if col in df.columns]
        time.sleep(random.uniform(0.1, 1))
        return df[exist_columns]
    except Exception as e:
        print(f"❌ {code} 最终失败: {e}")
        return pd.DataFrame()  # 返回空表安全兜底


# sina,tx收盘后更新
from easy_stock.stock_a_em import stock_data_em_needed, stock_history_data_em
from easy_stock.stock_a_sina import stock_data_sina_needed, stock_history_data_sina
from easy_stock.stock_a_tx import stock_data_tx_needed, stock_history_data_tx


def add4(c):
    c["pre_close"] = c["close"].shift(1)
    c["chg"] = c["close"] - c["pre_close"]
    c["pct_change"] = c["chg"] / c["pre_close"]
    c["amplitude"] = (c["high"] - c["low"]) / c["pre_close"]
    c = c[
        [
            "date",
            "code",
            "open",
            "close",
            "high",
            "low",
            "pre_close",
            "hfq_open",
            "hfq_close",
            "hfq_high",
            "hfq_low",
            "volume",
            "value",
            "turnover",
            "amplitude",
            "pct_change",
            "chg",
            "outstanding_shares",
            "outstanding_market",
        ]
    ]  # 19列
    return c


if __name__ == "__main__":
    temp_path_dealed_abstract_sina = os.path.join(os.path.dirname(__file__), "dealed_abstract_sina.csv")
    temp_path_dealed_stock_em = os.path.join(os.path.dirname(__file__), "dealed_stock_em.csv")

    # 获取处理后财务摘要
    dealed_abstract_df_sina = finance_data_sina_needed(code="600600")
    dealed_abstract_df_sina.to_csv(temp_path_dealed_abstract_sina, encoding="utf-8-sig")
    print( dealed_abstract_df_sina.columns)
    print(dealed_abstract_df_sina[["report_date", "publish_date"]].to_numpy()[-20:])

    # 获取处理后股票日频数据
    code = "000001"
    # a = stock_data_sina_needed(code)
    # print(a)
    # b=stock_data_em_needed(code)
    # print(b)
    # c = stock_data_tx_needed(code)
    # print(c)
    # print(set(b['date'])-set(a['date']))
    # c.to_csv(temp_path_dealed_abstract_sina,encoding='utf-8-sig')
    # tx em 8093 910108
    # sina 8090 910108

    time.sleep(5)
    for path in [temp_path_dealed_abstract_sina, temp_path_dealed_stock_em]:
        if os.path.exists(path):
            os.remove(path)
