import pandas as pd

df = pd.DataFrame({'signal': [0, 0, 1, 0, 1]}, index=[100, 101, 102, 103, 104])

# 返回第一个 >0 的索引（这里是 102）
first_index = df[df['signal'] > 0].first_valid_index()
print(first_index,)  # 输出 102

# 如果你想要的是“第几行”
row_index = df.index.get_loc(first_index) if first_index is not None else 0
print(row_index)  # 输出 2