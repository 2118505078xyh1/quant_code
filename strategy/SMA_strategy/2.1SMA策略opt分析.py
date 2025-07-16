import re
import numpy as np
import matplotlib.pyplot as plt
import os

file_path = __file__
file_dir0 = os.path.dirname(file_path)
f = open(file_dir0 + "\\2.1SMAopt.txt", "r", encoding="utf-8")
txt = []
i = 1
B = []
for line in f:
    txtline = line.strip()
    if txtline == "":
        next
    else:
        i += 1
        ret = re.search(r"\d+\.\d\d", txtline)
        timeline = re.search(r"\d+日", txtline)
        timeline1 = re.search(r"\d+", timeline.group())
        value = float(ret.group())
        if value > 1.7e07:
            B.append(
                [
                    float(timeline1.group()),
                    value,
                ]
            )
        #        print(ret.group(),timeline1.group(),)
        txt.append(
            [
                float(timeline1.group()),
                value,
            ]
        )
a1 = np.array(txt)
B = np.array(B)
a2 = a1[np.argsort(a1[:, 0])]
# print(a2)
plt.rcParams["font.sans-serif"] = ["SimHei"]  # 用来正常显示中文标签
plt.title("单均线取参")
plt.xlabel("横坐标")
plt.ylabel("纵坐标")
# my_x_ticks = np.arange(1,103,2)
# plt.xticks(my_x_ticks)
print(B)
plt.plot(
    a2[:, 0], a2[:, 1], label="最终受益", marker="o", markersize=10
)  # marker设置标记形状 markersize设置标记大小
plt.legend()
plt.grid(which="major", linestyle="-", linewidth=0.8, color="black")  # 主网格
plt.minorticks_on()  # 启用次要刻度
plt.grid(which="minor", linestyle=":", linewidth=0.5, color="gray")  # 次网格
plt.show()
