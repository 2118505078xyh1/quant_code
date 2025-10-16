import pandas as pd


def filter_excel(input_file, output_file, target_list, sheet_name=0):
    # 读取 Excel
    df = pd.read_excel(input_file, sheet_name=sheet_name)

    # 对每一行：若该行所有单元格的文本中同时包含所有 target_list 元素，则保留
    def contains_all_targets(row):
        row_str = " ".join(row.astype(str))
        return all(t in row_str for t in target_list)

    mask = df.apply(contains_all_targets, axis=1)

    # 选出匹配到的行
    mask.iloc[0:2] = True
    filtered_df = df[mask]
    # 保存到新 Excel
    filtered_df.columns = [col if not str(col).startswith("Unnamed") else " " for col in filtered_df.columns]
    filtered_df.to_excel(output_file, index=False)
    print(f"已将匹配到 '{target_list}' 的行保存到 {output_file}")
    save_excel_auto_width(output_file)


from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


def save_excel_auto_width(file_name):
    # 打开这个文件
    wb = load_workbook(file_name)
    ws = wb.active
    # 遍历列，设置列宽
    if ws:
        for col_idx, col in enumerate(ws.columns, 1):
            # 取这一列所有单元格的字符串长度
            max_length = 0
            for cell in col:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            # 计算列宽（适当加一点空隙）
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = max_length + 2
    wb.save(file_name)
    print(f"已保存并自动调整列宽：{file_name}")


# from openpyxl import load_workbook, Workbook


# def filter_excel(input_file, output_file, target_str):
#     wb = load_workbook(input_file)
#     ws = wb.active

#     new_wb = Workbook()
#     new_ws = new_wb.active

#     row_index = 1
#     for row in ws.iter_rows():
#         # 把每个单元格转成字符串，看是否匹配
#         values = [str(cell.value) if cell.value is not None else "" for cell in row]
#         if any(target_str in v for v in values):
#             # 整行复制到新表，包括样式
#             for col_index, cell in enumerate(row, start=1):
#                 new_cell = new_ws.cell(row=row_index, column=col_index, value=cell.value)

#                 # 复制样式（字体、边框、填充、对齐方式、数字格式）
#                 if cell.has_style:
#                     new_cell.font = cell.font
#                     new_cell.border = cell.border
#                     new_cell.fill = cell.fill
#                     new_cell.number_format = cell.number_format
#                     new_cell.protection = cell.protection
#                     new_cell.alignment = cell.alignment

#                 # 复制列宽（只设置一次）
#                 if row_index == 1:
#                     new_ws.column_dimensions[new_cell.column_letter].width = ws.column_dimensions[cell.column_letter].width

#             row_index += 1

#     new_wb.save(output_file)
#     print(f"已保存到 {output_file}，保留了样式和列宽。")


# 示例调用

root = "D:\\Downloads\\"
# file_name1 =  "附件2市（州）选调职位表.xlsx"
# filter_excel(input_file=root+file_name1, output_file=root + "筛选结果"+file_name1, target_list=["交通运输"], sheet_name=0)

file_name1 = "中央机关及其直属机构2026年度考试录用公务员招考简章.xlsx"
sheet_num = 2
target_list = ["重庆", "数学"]
out_name = root + "筛选结果" + str(sheet_num) + str(target_list) + file_name1
# filter_excel(input_file=root + file_name1, output_file=out_name, target_list=target_list, sheet_name=sheet_num)
sheet_num = 0
target_list = ["成都", "数学"]
file_name2 = "2025年下半年全省公开招聘中小学教师（省属）岗位和条件要求一览表.xlsx"
out_name = root + "筛选结果" + str(sheet_num) + str(target_list) + file_name2
filter_excel(input_file=root + file_name2, output_file=out_name, target_list=target_list, sheet_name=sheet_num)
