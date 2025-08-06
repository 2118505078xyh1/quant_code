import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import webbrowser
import os
import time

# 数据
x = np.linspace(0, 10, 1000)
y = np.sin(x)
df = pd.DataFrame({"x": x, "y": y})

# === 1. pandas.plot() ===
plt.figure(figsize=(10, 3))
df.plot(x="x", y="y", title="1. pandas.plot()", ax=plt.gca())
plt.tight_layout()
plt.show()

# === 2. matplotlib ===
plt.figure(figsize=(10, 3))
plt.plot(x, y)
plt.title("2. matplotlib")
plt.xlabel("x")
plt.ylabel("sin(x)")
plt.grid(True)
plt.tight_layout()
plt.show()

# === 3. seaborn ===
plt.figure(figsize=(10, 3))
sns.set_theme(style="darkgrid")
sns.lineplot(data=df, x="x", y="y")
plt.title("3. seaborn")
plt.tight_layout()
plt.show()

# === 4. plotly ===

fig_plotly = px.line(df, x="x", y="y", title="4. plotly")


temp_path = os.path.join(os.path.dirname(__file__), "plotly_temp_chart.html")
fig_plotly.write_html(temp_path)

webbrowser.open(temp_path)
time.sleep(3)
os.remove(temp_path)
plt.rcParams["font.sans-serif"] = ["SimHei"]  # 设置中文字体（黑体）
plt.rcParams["axes.unicode_minus"] = False  # 正常显示负号
