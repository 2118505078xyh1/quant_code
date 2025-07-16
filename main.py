# main.py

import sys
import os
import pandas as pd
import numpy as np
from pyqtgraph.Qt import QtWidgets
import pyqtgraph as pg  # <--- 【关键修复】 在这里导入pyqtgraph库

# 动态添加项目根目录到Python搜索路径,确保能找到 ui 和 core 模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui.main_window import StockChartWindow

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    # 设置pyqtgraph的全局背景和前景颜色
    pg.setConfigOption("background", "w")
    pg.setConfigOption("foreground", "k")
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # 假设 '股票' 文件夹在项目根目录下
        file_path = os.path.join(script_dir, "stock", "601898.csv")
        # 确保能正确读取中文路径和可能存在的BOM
        raw_df = pd.read_csv(file_path, engine="python", encoding="utf-8-sig")
    except FileNotFoundError:
        print("错误：无法找到 '股票/601898.csv'。正在生成模拟数据...")
        dates = pd.date_range(end=pd.Timestamp.now().date(), periods=500)
        base_price = 100
        open_prices = base_price + np.random.uniform(-1, 1, 500).cumsum()
        close_prices = open_prices + np.random.uniform(-0.5, 0.5, 500)
        high_prices = np.maximum(open_prices, close_prices) + np.random.uniform(
            0, 0.5, 500
        )
        low_prices = np.minimum(open_prices, close_prices) - np.random.uniform(
            0, 0.5, 500
        )
        volumes = np.random.randint(100000, 1000000, 500)
        raw_df = pd.DataFrame(
            {
                "日期": dates,
                "开盘": open_prices,
                "收盘": close_prices,
                "最高": high_prices,
                "最低": low_prices,
                "成交量": volumes,
            }
        )
    window = StockChartWindow(raw_df)
    window.show()
    sys.exit(app.exec())
