import re
import numpy as np
import matplotlib.pyplot as plt

f = open("2.2DMAopt.txt", "r", encoding="utf-8")
txt = []
i = 1
for line in f:
    txtline = line.strip()
    if txtline != "":
        i += 1
        ret_1 = re.search(r"总资金 \d+\.\d\d", txtline)
        if ret_1:
            ret = re.search(r"\d+", ret_1.group())
            timeline_1 = re.search(r"快线\d+日", txtline)
            if timeline_1:
                timeline1 = re.search(r"\d+", timeline_1.group())
                timeline_2 = re.search(r"慢线\d+日", txtline)
                if timeline_2:
                    timeline2 = re.search(r"\d+", timeline_2.group())
                    # print(ret.group(),timeline1.group(),timeline2.group())
                    if timeline1 and timeline2 and ret:
                        txt.append([float(timeline1.group()), float(timeline2.group()), float(ret.group())])
arr = np.array(txt)
arr_sorted = arr[arr[:, 2].argsort()]
from collections import defaultdict

# 把数据按 param1 分类
grouped = defaultdict(list)
for param1, param2, value in txt:
    grouped[param1].append((param2, value))
print(grouped)
# 画图
plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.figure(figsize=(10, 6))
for param1, pairs in sorted(grouped.items()):  # 18
    pairs.sort()  # 按 param2 排序
    x = [p for p, _ in pairs]
    y = [v for _, v in pairs]
    plt.plot(x, y, marker="o", label=f"param1 = {param1}")
plt.xlabel("param2")
plt.ylabel("value")
plt.title("param2 vs value 不同 param1 条件下")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()

# fig = plt.figure()
# ax = plt.axes(projection='3d')
# x,y,z=a2[:,0],a2[:,1],a2[:,2],
# ax.plot3D(x, y, z, )# 绘制三维线图
# ax.set_title('3D line plot')
# #ax.scatter3D(x,y,z, c=z, cmap='rainbow')#绘制三维散点图
# #ax.set_title('3D Scatter plot')
# plt.show()

# list1=[]
# j=0
# k=0
# A=[]
# B=[]
# for i in range(2,100):
#     for _ in a2[k:,:]:
#         if _[0]==i and i!=99:
#             list1.append(_)
#             j+=1
#             if _[2]>=1.7e+06:
#                 B.append(_)
#         elif _[0]>i or i==99:
#             if i==99:
#                 list1.append(_)
#                 j+=1
#                 if _[2]>=1.7e+06:
#                    B.append(_)
#             a3=np.array(list1)
#             a4 = a3[np.argsort(a3[:,1])]
#             k=j
#             list1=[]
#             for xx in a4:
#                A.append([i*100+xx[1],xx[2]])
#             #print(i)
#             if (i+1)%10==0:
#                 A1=np.array(A)
#                 #print(A1,i,B)
#                 plt.figure(figsize=(15, 6))
#                 plt.plot(A1[:,0],A1[:,1] ,marker='o', )
#                 plt.grid(which="major", linestyle="-", linewidth=0.8, color="black")  # 主网格
#                 plt.minorticks_on()  # 启用次要刻度
#                 plt.grid(which="minor", linestyle=":", linewidth=0.5, color="gray")  # 次网格
#                 #plt.show()
#                 A=[]
#             a3=np.array([])
#             a4 = a3
#             break
# B=np.array(B)
# for x in B:
#     print("(MA双均线:快线%d日,慢线%d日),期末总资金 %.2f\n" % (x[0], x[1],x[2]))
# #print(B,)
