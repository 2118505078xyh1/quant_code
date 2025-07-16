# 三大财务报表 (利润表,资产负债表,现金流量表),用akshare(ths,sina)获取数据
import akshare as ak
import pandas as pd
import numpy as np
import time
import os
from collections import OrderedDict


def to_float(columns: list[str], df: pd.DataFrame) -> pd.DataFrame:
    """
    将指定列中的字符串带单位数值（如 万亿、亿、万、%、逗号）转换为标准浮点数。

    :param columns: 需要转换的列名列表
    :param df: 待处理的 DataFrame
    :return: 数值已标准化的 DataFrame
    """
    unit_multipliers = OrderedDict(
        [
            ("万亿", 1e12),
            ("亿", 1e8),
            ("万", 1e4),
            ("%", 0.01),
        ]
    )
    invalid_values = {"false", "true", "--", "none", "nan", ""}

    for col in columns:
        if col not in df.columns:
            print(f"⚠️ 列 `{col}` 不存在，跳过")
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


def get_deal_finance_a_ths(code: str) -> pd.DataFrame:
    """
    获取并处理同花顺 A 股财务摘要（按报告期）
    :param code: 股票代码，如 '600519'
    :return: 清洗并标准化后的财务摘要数据
    """
    df = ak.stock_financial_abstract_ths(symbol=code, indicator="按报告期")
    df = df.set_index("报告期")
    df = df.iloc[:, ~df.columns.duplicated()]
    df = df.sort_index(ascending=True)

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


def get_deal_finance_a_sina(code: str = "600004") -> pd.DataFrame:
    """
    获取并处理新浪 A 股财务摘要信息（结构化、标准化、派生字段计算）
    :param code: A股代码（6位，不含 sh/sz）
    :return: 整理后的财务摘要 DataFrame，按报告期升序排列
    """
    df = ak.stock_financial_abstract(symbol=code).T
    df.columns = df.iloc[1, :].tolist()
    df.index.name = "报告期"
    df = df.iloc[2:, ~df.columns.duplicated()]
    df = df.sort_index(ascending=True)

    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").round(5)
    percent_cols = [
        "营业总收入增长率",
        "归属母公司净利润增长率",
        "毛利率",
        "销售净利率",
        "净资产收益率(ROE)",
        "总资产报酬率(ROA)",
        "资产负债率",
    ]
    for col in percent_cols:
        if col in df.columns:
            df[col] = (df[col] * 0.001).round(5)
    df.index = pd.to_datetime(df.index, errors="coerce")

    if "每股盈余公积金" in df.columns and "每股资本公积金" in df.columns:
        df["每股公积金"] = df["每股盈余公积金"] + df["每股资本公积金"]
    df["code"] = code
    need_columns = [
        "code",
        "营业总收入",
        "营业成本",
        "营业总收入增长率",
        "净利润",
        "归母净利润",
        "归属母公司净利润增长率",
        "股东权益合计(净资产)",
        "摊薄每股净资产_期末股数",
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
    exist_columns = [col for col in need_columns if col in df.columns]
    return df[exist_columns]


# ['code','营业总收入','营业成本','营业总收入增长率','净利润','归母净利润','归属母公司净利润增长率','股东权益合计(净资产)',
# '摊薄每股净资产_期末股数','经营现金流量净额','基本每股收益','每股净资产','每股现金流','每股资本公积金','每股盈余公积金','每股公积金',
# '每股未分配利润','每股经营现金流','毛利率','销售净利率','净资产收益率(ROE)','总资产报酬率(ROA)','资产负债率',]

if __name__ == "__main__":
    temp_path1 = os.path.join(os.path.dirname(__file__), "abstract_ths1.csv")
    temp_path2 = os.path.join(os.path.dirname(__file__), "abstract_sina.csv")

    code = "000063"

    stock_abstract_sina_df = get_deal_finance_a_sina(code)
    stock_abstract_sina_df.to_csv(temp_path2, encoding="utf-8-sig")
    print(stock_abstract_sina_df)

    stock_abstract_ths_df = get_deal_finance_a_ths(code)
    stock_abstract_ths_df.to_csv(temp_path1, encoding="utf-8-sig")
    print(stock_abstract_ths_df)

    # stock_financial_analysis_indicator_df = ak.stock_financial_analysis_indicator( symbol="600519", start_year="2019" ) # 新浪
    # print(stock_financial_analysis_indicator_df)

    time.sleep(10)
    for path in [
        temp_path1,
        temp_path2,
    ]:
        if os.path.exists(path):
            os.remove(path)
