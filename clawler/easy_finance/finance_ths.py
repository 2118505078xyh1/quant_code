# 三大财务报表 (利润表,资产负债表,现金流量表) ths
# 财务摘要 ths
import requests
import pandas as pd
import numpy as np
import os
import time
import json
from collections import OrderedDict
from bs4 import BeautifulSoup


def to_float(columns: list[str], df: pd.DataFrame) -> pd.DataFrame:
    """
    将指定列中的字符串带单位数值（如 万亿、亿、万、%、逗号）转换为标准浮点数。

    :param columns: 需要转换的列名列表
    :type columns: list[str]
    :param df: 待处理的 DataFrame
    :type df: pandas.DataFrame
    :return: 数值已标准化的 DataFrame
    :rtype: pandas.DataFrame
    """
    unit_multipliers = OrderedDict(
        [
            ("万亿", 1e12),
            ("亿", 1e8),
            ("万", 1e4),
            ("千", 1e3),
            ("%", 0.01),
        ]
    )
    invalid_values = {"false", "true", "--", "none", "nan", ""}

    for col in columns:
        if col not in df.columns:
            print(f" 列 `{col}` 不存在，跳过")
            continue

        s = df[col].astype(str).str.strip().str.lower()
        s = s.where(~s.isin(invalid_values), np.nan)

        result = pd.Series(np.nan, index=df.index, dtype=float)
        handled = pd.Series(False, index=df.index)

        for unit, multiplier in unit_multipliers.items():
            mask = s.str.contains(unit, na=False)
            if mask.any():
                cleaned = (
                    s[mask]
                    .str.replace(unit, "", regex=False)
                    .str.replace(",", "", regex=False)
                )
                result[mask] = pd.to_numeric(cleaned, errors="coerce") * multiplier
                handled |= mask

        mask_plain = ~handled & s.notna()
        if mask_plain.any():
            cleaned = s[mask_plain].str.replace(",", "", regex=False)
            result[mask_plain] = pd.to_numeric(cleaned, errors="coerce")
        df[col] = result.round(5)
    return df


def stock_financial_report_ths(
    code: str = "000063", sheet: str = "debt", indicator: str = "按报告期"
) -> pd.DataFrame:
    """
    同花顺-财务指标（资产负债表、利润表、现金流量表）
    来源：
    - 资产负债表: https://basic.10jqka.com.cn/api/stock/finance/{code}_debt.json
    - 利润表: https://basic.10jqka.com.cn/api/stock/finance/{code}_benefit.json
    - 现金流量表: https://basic.10jqka.com.cn/api/stock/finance/{code}_cash.json

    :param code: 6位A股股票代码，如 "000063"
    :type code: str
    :param sheet: 表类型，"debt"（资产负债）、"benefit"（利润表）、"cash"（现金流量）
    :type sheet: str
    :param indicator: 指标类型，"按报告期"、"按单季度"、"按年度"
    :type indicator: str
    :return: DataFrame 格式的财务数据，带“报告期”列
    :rtype: pandas.DataFrame
    """
    assert sheet in {
        "debt",
        "benefit",
        "cash",
    }, " 参数 sheet 必须是 'debt'、'benefit' 或 'cash'"
    assert indicator in {
        "按报告期",
        "按单季度",
        "按年度",
    }, " 参数 indicator 必须是 '按报告期'、'按单季度'、'按年度'"

    url = f"https://basic.10jqka.com.cn/api/stock/finance/{code}_{sheet}.json"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        r = requests.get(url, headers=headers)
        data_json = json.loads(json.loads(r.text)["flashData"])
    except Exception as e:
        print(f" 请求或解析失败：{e}")
        return pd.DataFrame()

    # 获取字段名索引
    df_index = [
        item[0] if isinstance(item, list) else item
        for item in data_json.get("title", [])
    ]

    # 根据 indicator 选择表数据
    data_key_map = {"按报告期": "report", "按单季度": "simple", "按年度": "year"}

    key = data_key_map.get(indicator)
    if key not in data_json:
        print(f" 指标类型 '{indicator}' 在数据中不存在")
        return pd.DataFrame()

    table_data = data_json[key]
    if len(table_data) < 2:
        print(f" 数据为空：{code} - {sheet} - {indicator}")
        return pd.DataFrame()

    # 构建 DataFrame
    temp_df = pd.DataFrame(table_data[1:], columns=table_data[0], index=df_index[1:])
    temp_df = temp_df.T.reset_index().rename(columns={"index": "报告期"})
    temp_df = temp_df.set_index("报告期").sort_index(ascending=True)
    df = to_float(temp_df.columns.to_list(), temp_df)
    return df


def stock_financial_abstract_ths(
    code: str = "000063", indicator: str = "按报告期"
) -> pd.DataFrame:
    """
    同花顺-财务指标-主要指标
    https://basic.10jqka.com.cn/new/000063/finance.html

    :param code: 股票代码
    :type code: str
    :param indicator: choice of {"按报告期", "按年度", "按单季度"}
    :type indicator: str
    :return: 同花顺-财务指标-主要指标
    :rtype: pandas.DataFrame
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/114.0.0.0 Safari/537.36"
    }
    url = f"https://basic.10jqka.com.cn/new/{code}/finance.html"
    r = requests.get(url, headers=headers)
    soup = BeautifulSoup(r.text, features="lxml")
    data_json = None
    find_tag = soup.find(name="p", attrs={"id": "main"})
    if find_tag:
        data_text = find_tag.get_text()
        if data_text and data_text.strip():
            data_json = json.loads(data_text)
        else:
            print("错误：找到了 <p id='main'> 标签，但其内容为空。")
    else:
        print("错误：在 HTML 中没有找到 <p id='main'> 标签。")

    if not data_json:
        raise ValueError("data_json是None")
    df_index = [
        item[0] if isinstance(item, list) else item for item in data_json["title"]
    ]
    if indicator == "按报告期":
        temp_df = pd.DataFrame(
            data_json["report"][1:], columns=data_json["report"][0], index=df_index[1:]
        )
    elif indicator == "按单季度":
        temp_df = pd.DataFrame(
            data_json["simple"][1:], columns=data_json["simple"][0], index=df_index[1:]
        )
    else:
        temp_df = pd.DataFrame(
            data_json["year"][1:], columns=data_json["year"][0], index=df_index[1:]
        )
    temp_df = temp_df.T
    temp_df.reset_index(inplace=True)
    temp_df.rename(columns={"index": "报告期"}, inplace=True)
    temp_df.sort_values(by="报告期", ignore_index=True, inplace=True)
    return temp_df


def get_deal_finance_a_ths(code: str) -> pd.DataFrame:
    """
    获取并处理同花顺 A 股财务摘要（按报告期）

    :param code: 6位A股股票代码，如 '600519'
    :type code: str
    :return: 清洗并标准化后的财务摘要数据
    :rtype: pandas.DataFrame
    """
    df = stock_financial_abstract_ths(code=code, indicator="按报告期")
    df = df.set_index("报告期")
    df = df.iloc[:, ~df.columns.duplicated()]
    df = df.sort_index(ascending=True)
    df = df.reset_index()

    target_cols = [
        "营业总收入",
        "营业总收入同比增长率",
        "净利润",
        "净利润同比增长率",
        "基本每股收益",
        "每股净资产",
        "每股资本公积金",
        "每股未分配利润",
        "每股经营现金流",
        "销售净利率",
        "销售毛利率",
        "净资产收益率",
        "资产负债率",
    ]
    existing_cols = [col for col in target_cols if col in df.columns]
    df = to_float(existing_cols, df)

    df["code"] = code
    ordered_cols = ["code"] + existing_cols
    df = df[ordered_cols]
    return df


if __name__ == "__main__":
    temp_path_abstract_ths = os.path.join(os.path.dirname(__file__), "abstract_ths.csv")
    temp_path_debt_ths = os.path.join(os.path.dirname(__file__), "debt_ths.csv")
    temp_path_benefit_ths = os.path.join(os.path.dirname(__file__), "benefit_ths.csv")
    temp_path_cash_ths = os.path.join(os.path.dirname(__file__), "cash_ths.csv")

    # 获取财务摘要（按报告期）
    financial_abstract_df_ths = get_deal_finance_a_ths(code="600600")
    financial_abstract_df_ths.to_csv(temp_path_abstract_ths, encoding="utf-8-sig")
    # 获取资产负债表（按报告期）
    financial_debt_df_ths = stock_financial_report_ths("600600", "debt", "按报告期")
    financial_debt_df_ths.to_csv(temp_path_debt_ths, encoding="utf-8-sig")
    # 获取利润表（按单季度）
    financial_benefit_df_ths = stock_financial_report_ths(
        "600600", "benefit", "按单季度"
    )
    financial_benefit_df_ths.to_csv(temp_path_benefit_ths, encoding="utf-8-sig")
    # 获取现金流量表（按年度）
    financial_cash_df_ths = stock_financial_report_ths("600600", "cash", "按年度")
    financial_cash_df_ths.to_csv(temp_path_cash_ths, encoding="utf-8-sig")

    time.sleep(10)
    for path in [
        temp_path_abstract_ths,
        temp_path_debt_ths,
        temp_path_benefit_ths,
        temp_path_cash_ths,
    ]:
        if os.path.exists(path):
            os.remove(path)
