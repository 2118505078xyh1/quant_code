# 三大财务报表 (利润表,资产负债表,现金流量表) sina
# 财务摘要 sina
import pandas as pd
import requests
import datetime
import os
import time
import random

def stock_financial_report_sina(code: str = "600600", symbol: str = "资产负债表") -> pd.DataFrame:
    """
    新浪财经-财务报表-三大报表
    https://vip.stock.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/600600/displaytype/4.phtml?source=fzb&qq-pf-to=pcqq.group

    :param code: 6位A股股票代码
    :type code: str
    :param sheet: choice of {"资产负债表", "利润表", "现金流量表"}
    :type sheet: str
    :return: 新浪财经-财务报表-三大报表
    :rtype: pandas.DataFrame
    """
    if len(code)==6:
        if code.startswith("6") or code.startswith("5") or  code.startswith("9") or  code.startswith("7"):
            market = "sh"
        elif code.startswith("0") or code.startswith("3") or code.startswith("1")  or code.startswith("4") or code.startswith("8") or code.startswith("2") : 
            market = "sz"
    else:
        print('代码错误')
    paperCode = f"{market}{code}"
    symbol_map = {"资产负债表": "fzb", "利润表": "lrb", "现金流量表": "llb"}
    url = "https://quotes.sina.cn/cn/api/openapi.php/CompanyFinanceService.getFinanceReport2022"
    params = {
        "paperCode": f"{paperCode}",
        "source": symbol_map[symbol],
        "type": "0",
        "page": "1",
        "num": "1000",
    }
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36" }
    
    r = requests.get(url, params=params,headers=headers,)
    data_json = r.json()
    df_columns = [item["date_value"] for item in data_json["result"]["data"]["report_date"]]
    big_df = pd.DataFrame()
    temp_df = pd.DataFrame()
    for date_str in df_columns:
        temp_df = pd.DataFrame(data_json["result"]["data"]["report_list"][date_str]["data"])
        temp_df = temp_df[["item_title", "item_value"]]
        temp_df["item_value"] = pd.to_numeric(temp_df["item_value"], errors="coerce")
        temp_tail_df = pd.DataFrame.from_dict(
            data={
                "数据源": data_json["result"]["data"]["report_list"][date_str][
                    "data_source"
                ],
                "是否审计": data_json["result"]["data"]["report_list"][date_str][
                    "is_audit"
                ],
                "公告日期": data_json["result"]["data"]["report_list"][date_str][
                    "publish_date"
                ],
                "币种": data_json["result"]["data"]["report_list"][date_str][
                    "rCurrency"
                ],
                "类型": data_json["result"]["data"]["report_list"][date_str]["rType"],
                "更新日期": datetime.datetime.fromtimestamp(
                    data_json["result"]["data"]["report_list"][date_str]["update_time"]
                ).isoformat(),
            },
            orient="index",
        )
        temp_tail_df.reset_index(inplace=True)
        temp_tail_df.columns = ["item_title", "item_value"]
        temp_df = pd.concat(objs=[temp_df, temp_tail_df], ignore_index=True)
        temp_df.columns = ["项目", date_str]
        big_df = pd.concat(objs=[big_df, temp_df[date_str]], axis=1, ignore_index=True)

    big_df = big_df.T
    big_df.columns = temp_df["项目"]
    big_df = pd.concat(objs=[pd.DataFrame({"报告日": df_columns}), big_df], axis=1)
    # 此处有 '国内票证结算' 和 '内部应收款'字段重复
    big_df = big_df.loc[:, ~big_df.columns.duplicated(keep="first")]
    big_df['报告日']=pd.to_datetime(big_df['报告日'])
    big_df=big_df.set_index('报告日').sort_index(ascending=True)
    # print(big_df.index,big_df.columns)
    return big_df

def stock_financial_abstract_sina(code: str = "600004") -> pd.DataFrame:
    """
    新浪财经-财务报表-关键指标
    https://vip.stock.finance.sina.com.cn/corp/go.php/vFD_FinanceSummary/stockid/600004.phtml

    :param code: 6位A股股票代码
    :type code: str
    :return: 新浪财经-财务报表-关键指标
    :rtype: pandas.DataFrame
    """
    if len(code)==6:
        if code.startswith("6") or code.startswith("5") or  code.startswith("9") or  code.startswith("7"):
            market = "sh"
        elif code.startswith("0") or code.startswith("3") or code.startswith("1")  or code.startswith("4") or code.startswith("8") or code.startswith("2") : 
            market = "sz"
    else:
        print('代码错误')
    paperCode = f"{market}{code}"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/114.0.0.0 Safari/537.36"
        )
    }
    url = (
        "https://quotes.sina.cn/cn/api/openapi.php/CompanyFinanceService.getFinanceReport2022"
    )
    params = {
        "paperCode": f"{paperCode}",
        "source": "gjzb",
        "type": "0",
        "page": "1",
        "num": "1000",
    }
    r = requests.get(url, params=params,headers=headers)

    # url = ("https://quotes.sina.cn/cn/api/openapi.php/CompanyFinanceService.getFinanceReport2022"f'?paperCode={paperCode}&source=gjzb&type=0&page=1&num=1000')
    # r = requests.get(url,headers=headers)
    data_json = r.json()
    key_list = list(data_json["result"]["data"]["report_list"].keys())

    temp_df = pd.DataFrame(data_json["result"]["data"]["report_list"][key_list[0]]["data"])
    big_df = temp_df["item_title"]
    for key in key_list:
        temp_df = pd.DataFrame(data_json["result"]["data"]["report_list"][key]["data"])
        big_df = pd.concat( objs=[big_df, temp_df["item_value"]], axis=1, ignore_index=True)
    big_df.index = big_df.iloc[:, 0]
    big_df = big_df.iloc[:, 1:]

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
    final_df.columns =  ["选项", "指标"] + key_list

    for item in final_df.columns[2:]:
        final_df[item] = pd.to_numeric(final_df[item], errors="coerce")

    return final_df

def get_deal_finance_a_sina(code: str = "600004") -> pd.DataFrame:
    """
    获取并处理新浪 A 股财务摘要信息（结构化、标准化、派生字段计算）

    :param code: 6位A股股票代码
    :type code: str
    :return: 整理后的财务摘要 DataFrame，按报告期升序排列
    :rtype: pandas.DataFrame
    """
    df = stock_financial_abstract_sina(code).T

    df.columns = df.iloc[1, :].tolist()
    df.index.name = "报告期"

    df = df.iloc[2:, ~df.columns.duplicated()]
    df = df.sort_index(ascending=True)

    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").round(5)
    df.index = pd.to_datetime(df.index, errors="coerce")
    df = df.reset_index() 

    if "每股盈余公积金" in df.columns and "每股资本公积金" in df.columns:
        df["每股公积金"] = df["每股盈余公积金"] + df["每股资本公积金"]
    df["code"] = code

    percent_cols = [
        "营业总收入增长率", "归属母公司净利润增长率", "毛利率", "销售净利率",
        "净资产收益率(ROE)", "总资产报酬率(ROA)", "资产负债率"
    ]
    for col in percent_cols:
        if col in df.columns:
            df[col] = (df[col] * 0.001).round(5)

    need_columns = [
        "报告期", "code", "营业总收入", "营业成本", "营业总收入增长率", "净利润", "归母净利润",
        "归属母公司净利润增长率", "股东权益合计(净资产)", "摊薄每股净资产_期末股数",
        "经营现金流量净额", "基本每股收益", "每股净资产", "每股现金流", "每股资本公积金",
        "每股盈余公积金", "每股公积金", "每股未分配利润", "每股经营现金流",
        "毛利率", "销售净利率", "净资产收益率(ROE)", "总资产报酬率(ROA)", "资产负债率"
    ]
    exist_columns = [col for col in need_columns if col in df.columns]

    return df[exist_columns]
def get_deal_finance_a_sina(code: str = "600004", max_retries: int = 3) -> pd.DataFrame:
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
        big_df.index = big_df.iloc[:, 0]
        big_df = big_df.iloc[:, 1:]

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
            "报告期", "code", "营业总收入", "营业成本", "营业总收入增长率", "净利润", "归母净利润",
            "归属母公司净利润增长率", "股东权益合计(净资产)", "摊薄每股净资产_期末股数",
            "经营现金流量净额", "基本每股收益", "每股净资产", "每股现金流", "每股资本公积金",
            "每股盈余公积金", "每股公积金", "每股未分配利润", "每股经营现金流",
            "毛利率", "销售净利率", "净资产收益率(ROE)", "总资产报酬率(ROA)", "资产负债率"
        ]
        exist_columns = [col for col in need_columns if col in df.columns]

        return df[exist_columns]

    except Exception as e:
        print(f"❌ {code} 最终失败: {e}")
        return pd.DataFrame()  # 返回空表安全兜底
if __name__=='__main__':
    temp_path_dealed_abstract_sina=os.path.join(os.path.dirname(__file__),"dealed_abstract_sina.csv")
    temp_path_abstract_sina=os.path.join(os.path.dirname(__file__),"abstract_sina.csv")
    temp_path_debt_sina=os.path.join(os.path.dirname(__file__),"debt_sina.csv")
    temp_path_benefit_sina=os.path.join(os.path.dirname(__file__),"benefit_sina.csv")
    temp_path_cash_sina=os.path.join(os.path.dirname(__file__),"cash_sina.csv")

    # 获取处理后财务摘要
    dealed_abstract_df_sina = get_deal_finance_a_sina(code="600600")
    dealed_abstract_df_sina.to_csv(temp_path_dealed_abstract_sina,encoding='utf-8-sig')

    # 获取财务摘要（按报告期）
    financial_abstract_df_sina = stock_financial_abstract_sina(code="600600")
    financial_abstract_df_sina.to_csv(temp_path_abstract_sina,encoding='utf-8-sig')
    # # 获取资产负债表（按报告期）
    # financial_debt_df_sina=stock_financial_report_sina("600600",  "资产负债表")
    # financial_debt_df_sina.to_csv(temp_path_debt_sina,encoding='utf-8-sig')
    # # 获取利润表（按报告期）
    # financial_benefit_df_sina=stock_financial_report_sina("600600",  "利润表")
    # financial_benefit_df_sina.to_csv(temp_path_benefit_sina,encoding='utf-8-sig')
    # # 获取现金流量表（按报告期）
    # financial_cash_df_sina=stock_financial_report_sina("600600",  "现金流量表")
    # financial_cash_df_sina.to_csv(temp_path_cash_sina,encoding='utf-8-sig')

    time.sleep(30)
    for path in [ temp_path_dealed_abstract_sina,temp_path_abstract_sina,temp_path_debt_sina,temp_path_benefit_sina, temp_path_cash_sina]:
        if os.path.exists(path):
            os.remove(path)
