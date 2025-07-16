# 三大财务报表 (利润表,资产负债表,现金流量表) sina,ths
# 财务摘要 sina,ths
import os
from finance_sina import *
from finance_ths import *

if __name__ == "__main__":
    temp_path_abstract_ths = os.path.join(os.path.dirname(__file__), "abstract_ths.csv")
    temp_path_debt_ths = os.path.join(os.path.dirname(__file__), "debt_ths.csv")
    temp_path_benefit_ths = os.path.join(os.path.dirname(__file__), "benefit_ths.csv")
    temp_path_cash_ths = os.path.join(os.path.dirname(__file__), "cash_ths.csv")

    temp_path_abstract_sina = os.path.join(
        os.path.dirname(__file__), "abstract_sina.csv"
    )
    temp_path_debt_sina = os.path.join(os.path.dirname(__file__), "debt_sina.csv")
    temp_path_benefit_sina = os.path.join(os.path.dirname(__file__), "benefit_sina.csv")
    temp_path_cash_sina = os.path.join(os.path.dirname(__file__), "cash_sina.csv")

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

    # 获取财务摘要（按报告期）
    financial_abstract_df_sina = stock_financial_abstract_sina(code="600600")
    financial_abstract_df_sina.to_csv(temp_path_abstract_sina, encoding="utf-8-sig")
    # 获取资产负债表（按报告期）
    financial_debt_df_sina = stock_financial_report_sina("600600", "资产负债表")
    financial_debt_df_sina.to_csv(temp_path_debt_sina, encoding="utf-8-sig")
    # 获取利润表（按报告期）
    financial_benefit_df_sina = stock_financial_report_sina("600600", "利润表")
    financial_benefit_df_sina.to_csv(temp_path_benefit_sina, encoding="utf-8-sig")
    # 获取现金流量表（按报告期）
    financial_cash_df_sina = stock_financial_report_sina("600600", "现金流量表")
    financial_cash_df_sina.to_csv(temp_path_cash_sina, encoding="utf-8-sig")

    time.sleep(10)
    for path in [
        temp_path_abstract_ths,
        temp_path_debt_ths,
        temp_path_benefit_ths,
        temp_path_cash_ths,
        temp_path_abstract_sina,
        temp_path_debt_sina,
        temp_path_benefit_sina,
        temp_path_cash_sina,
    ]:
        if os.path.exists(path):
            os.remove(path)
