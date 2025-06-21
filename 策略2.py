

import pandas as pd

# 示例数据
data = {
    'Open': [100, 102, 101, 105],
    'High': [103, 104, 106, 108],
    'Low':  [99, 100, 98, 104],
    'Close':[102, 101, 105, 107],
    'Volume':[300, 500, 400, 600]
}
dates = pd.date_range('2024-01-01', periods=4)

df = pd.DataFrame(data, index=dates)
import mplfinance as mpf
# 自定义颜色配置
my_marketcolors = mpf.make_marketcolors(
    up='red',           # 阳线（Close > Open）
    down='green',       # 阴线
    edge='inherit',      # K线边框颜色（'inherit' 表示跟随 up/down）
    wick='black',        # 烛芯颜色
    volume='in',         # 成交量柱子颜色跟随 up/down
    ohlc='black'         # OHLC 图线条颜色
)
# 自定义图表风格
my_style = mpf.make_mpf_style(
    base_mpf_style='charles',  # 基础模板 'charles' 'classic', 'yahoo', 'nightclouds' 
    marketcolors=my_marketcolors,
    facecolor="#7cf07c4f",        # K线区域背景色（浅灰）
    figcolor="#7cf07c4f",         # 整张图背景色
    gridcolor="#f51919f3",
    rc={'font.family': 'SimHei', 'axes.unicode_minus': False}  # 支持中文
)
apds = [mpf.make_addplot(df['Close'] , scatter=True, markersize=100, marker='^', color='blue')]
mpf.plot(df, type='candle', style=my_style, title='蜡烛图',
         ylabel='价格',mav=(5, 10),addplot=apds,volume=True)
