import duckdb
import pandas as pd
import os
import sys

dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(dir))
from path_all import stocks_database_path

database_path = stocks_database_path
con = duckdb.connect(f"{database_path}")  # 建议用 .duckdb 文件，方便持久化
table_names = con.execute("SHOW TABLES;").fetchdf()
print(table_names)

table_name1 = "stocks_data"
table_name2 = "stocks_data_finance"

df1 = con.execute(f"SELECT * FROM {table_name1} WHERE code=000001;").fetchdf()
print(df1.iloc[-5:], df1.iloc[-1:]["close"])
df2 = con.execute(f"SELECT * FROM {table_name2} WHERE report_code=000001;").fetchdf()
print(df2.iloc[6:].columns)
# 市盈率PE=每股股价close/每股收益EPS
# 市净率PB=每股股价close/每股净资产
# 市销率PS=每股股价close/每股营收00
print(df2[["每股净资产"]])
df2_need = df2[
    [
        "report_date",
        "report_code",
        "营业总收入",
        "营业总收入增长率",
        "扣非净利润",
        "归母净利润",
        "归属母公司净利润增长率",
        "股东权益合计(净资产)",
        "基本每股收益",
        "每股净资产",
        "每股资本公积金",
        "每股未分配利润",
        "每股经营现金流",
        "毛利率",
        "销售净利率",
        "净资产收益率(ROE)",
        "总资产报酬率(ROA)",
        "资产负债率",
    ]
]
df2_need = df2_need.rename(
    columns={
        "营业总收入": "REV",
        "营业总收入增长率": "REV.YoY",
        "扣非净利润": "Core_NP",
        "归母净利润": "NP",
        "归属母公司净利润增长率": "NP.YoY",
        "股东权益合计(净资产)": "NA",
        "基本每股收益": "EPS",
        "每股净资产": "BVPS",
        "每股资本公积金": "CRPS",
        "每股未分配利润": "REPS",
        "每股经营现金流": "OCFPS",
        "毛利率": "GPM",
        "销售净利率": "NPM",
        "净资产收益率(ROE)": "ROE",
        "总资产报酬率(ROA)": "ROA",
        "资产负债率": "DAR",
    }
)
# 营业总收入	Total Operating Revenue / Revenue	Revenue
# 营业总收入增长率	Revenue Growth Rate	Revenue YoY / Rev. YoY
# 归母净利润	Net Profit Attributable to Shareholders of the Parent Company	NPATS / Net Income / NI
# 扣非净利润	Net Profit after Deducting Non-recurring Gains and Losses  NPNRI / Adj. Net Profit / Core Net Profit
# 净利润 英文：Net Profit / Net Income 缩写：NP / NI
# 扣非净利润（扣除非经常性损益后的净利润）英文：Net Profit after Deducting Non-recurring Gains and Losses
# 常用简写：Adj. Net Profit / Core Net Profit / NPAD（Net Profit After Deduction）
# 归母净利润（归属于母公司股东的净利润）英文：Net Profit Attributable to Shareholders of the Parent Company
# 常用缩写：NPATS（Net Profit Attributable to Shareholders） / Net Income to Parent
# 归属母公司净利润增长率	Net Profit Growth Rate	NI YoY / NPATS YoY
# 股东权益合计(净资产)	Total Shareholders' Equity	Equity / Net Assets
# 摊薄每股净资产_期末股数	Book Value Per Share (Diluted, Period-end)	BVPS (Diluted)
# 基本每股收益	Basic Earnings Per Share	EPS (Basic)
# 每股净资产	Book Value Per Share	BVPS
# 每股资本公积金	Capital Reserve per Share	CRPS *
# 每股盈余公积金	Surplus Reserve per Share	SRPS
# 每股公积金	Capital Surplus per Share（或Total Reserve per Share）	TRPS（不统一）
# 每股未分配利润	Retained Earnings per Share	REPS *
# 每股经营现金流	Operating Cash Flow per Share	OCFPS *
# 现金含量 OCF/NI
# 毛利率	Gross Profit Margin	GPM
# 销售净利率	Net Profit Margin	NPM
# 净资产收益率(ROE)	Return on Equity	ROE
# 总资产报酬率(ROA)	Return on Assets	ROA
# 资产负债率	Debt-to-Asset Ratio	DAR / Debt Ratio
df2_need["1"] = df2_need["NP"] / df2_need["EPS"]
df2_need["2"] = df2_need["NA"] / df2_need["BVPS"]
print(df2_need[["1", "2"]])
df2_need = df2_need[
    [
        "report_date",
        "report_code",
        "REV",
        "REV.YoY",
        "Core_NP",
        "NP",
        "NP.YoY",
        "NA",
        "EPS",
        "BVPS",
        "CRPS",
        "REPS",
        "OCFPS",
        "GPM",
        "NPM",
        "ROE",
        "ROA",
        "DAR",
    ]
]
df2_need = df2_need.set_index("report_date")
print(df2_need)
EPS = df2_need.iloc[-1]["EPS"] + df2_need.iloc[-2]["EPS"] - df2_need.iloc[-5]["EPS"]
print(EPS, 12.91 / 2.11, 12.91 / 2.15, 12.91 / 0.62 / 4)
print(df1.iloc[-1]["close"], 12.91 / df2_need.iloc[-1]["BVPS"], 12.91 / EPS)
