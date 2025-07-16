# 三大财务报表 (利润表,资产负债表,现金流量表) sina
# 财务摘要 sina
import pandas as pd
import requests
import datetime
import os
import time


def stock_financial_report_sina(
    code: str = "600600", symbol: str = "资产负债表"
) -> pd.DataFrame:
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
    if len(code) == 6:
        if (
            code.startswith("6")
            or code.startswith("5")
            or code.startswith("9")
            or code.startswith("7")
        ):
            market = "sh"
        elif (
            code.startswith("0")
            or code.startswith("3")
            or code.startswith("1")
            or code.startswith("4")
            or code.startswith("8")
            or code.startswith("2")
        ):
            market = "sz"
        else:
            raise ValueError("代码错误")
    else:
        raise ValueError("代码错误")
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
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    }

    r = requests.get(
        url,
        params=params,
        headers=headers,
    )
    data_json = r.json()
    df_columns = [
        item["date_value"] for item in data_json["result"]["data"]["report_date"]
    ]
    big_df = pd.DataFrame()
    temp_df = pd.DataFrame()
    for date_str in df_columns:
        temp_df = pd.DataFrame(
            data_json["result"]["data"]["report_list"][date_str]["data"]
        )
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
    big_df["报告日"] = pd.to_datetime(big_df["报告日"])
    big_df = big_df.set_index("报告日").sort_index(ascending=True)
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
    if len(code) == 6:
        if (
            code.startswith("6")
            or code.startswith("5")
            or code.startswith("9")
            or code.startswith("7")
        ):
            market = "sh"
        elif (
            code.startswith("0")
            or code.startswith("3")
            or code.startswith("1")
            or code.startswith("4")
            or code.startswith("8")
            or code.startswith("2")
        ):
            market = "sz"
        else:
            raise ValueError("代码错误")
    else:
        raise ValueError("代码错误")
    paperCode = f"{market}{code}"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/114.0.0.0 Safari/537.36"
        )
    }
    url = "https://quotes.sina.cn/cn/api/openapi.php/CompanyFinanceService.getFinanceReport2022"
    params = {
        "paperCode": f"{paperCode}",
        "source": "gjzb",
        "type": "0",
        "page": "1",
        "num": "1000",
    }
    r = requests.get(url, params=params, headers=headers)

    # url = ("https://quotes.sina.cn/cn/api/openapi.php/CompanyFinanceService.getFinanceReport2022"f'?paperCode={paperCode}&source=gjzb&type=0&page=1&num=1000')
    # r = requests.get(url,headers=headers)
    data_json = r.json()
    key_list = list(data_json["result"]["data"]["report_list"].keys())

    temp_df = pd.DataFrame(
        data_json["result"]["data"]["report_list"][key_list[0]]["data"]
    )
    big_df = temp_df["item_title"]
    for key in key_list:
        temp_df = pd.DataFrame(data_json["result"]["data"]["report_list"][key]["data"])
        big_df = pd.concat(
            objs=[big_df, temp_df["item_value"]], axis=1, ignore_index=True
        )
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

    return final_df


if __name__ == "__main__":
    temp_path_abstract_sina = os.path.join(
        os.path.dirname(__file__), "abstract_sina.csv"
    )
    temp_path_debt_sina = os.path.join(os.path.dirname(__file__), "debt_sina.csv")
    temp_path_benefit_sina = os.path.join(os.path.dirname(__file__), "benefit_sina.csv")
    temp_path_cash_sina = os.path.join(os.path.dirname(__file__), "cash_sina.csv")

    # 获取财务摘要（按报告期）
    financial_abstract_df_sina = stock_financial_abstract_sina(code="600600")
    financial_abstract_df_sina.to_csv(temp_path_abstract_sina, encoding="utf-8-sig")
    print(financial_abstract_df_sina.columns)
    # # 获取资产负债表（按报告期）
    # financial_debt_df_sina=stock_financial_report_sina("600600",  "资产负债表")
    # financial_debt_df_sina.to_csv(temp_path_debt_sina,encoding='utf-8-sig')
    # print(financial_debt_df_sina)
    # # 获取利润表（按报告期）
    # financial_benefit_df_sina=stock_financial_report_sina("600600",  "利润表")
    # financial_benefit_df_sina.to_csv(temp_path_benefit_sina,encoding='utf-8-sig')
    # # 获取现金流量表（按报告期）
    # financial_cash_df_sina=stock_financial_report_sina("600600",  "现金流量表")
    # financial_cash_df_sina.to_csv(temp_path_cash_sina,encoding='utf-8-sig')

    time.sleep(10)
    for path in [
        temp_path_abstract_sina,
        temp_path_debt_sina,
        temp_path_benefit_sina,
        temp_path_cash_sina,
    ]:
        if os.path.exists(path):
            os.remove(path)
