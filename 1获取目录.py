import sys
import os

file_path = __file__
file_dir0 = os.path.dirname(file_path)
file_dir1 = file_dir0 + "\股指"
file_name_list = os.listdir(file_dir1)
# print(file_path,file_dir1,file_name_list)
f = open(file_dir0 + "\\" + "1股指名字列表.txt", "w", encoding="utf-8")
f.write("")
f.close()

for _ in file_name_list:
    f = open(file_dir0 + "\\" + "1股指名字列表.txt", "a", encoding="utf-8")
    f.write(_ + "\n")
    f.close()
