import time
import numpy as np
from bokeh.plotting import figure, show
from bokeh.embed import file_html
from bokeh.resources import INLINE
import os, webbrowser

x = np.linspace(0, 10, 1000)
y = np.sin(x)

# === 5. bokeh ===
p_bokeh = figure(
    title="5. bokeh", x_axis_label="x", y_axis_label="sin(x)", width=800, height=300
)
p_bokeh.line(x, y, line_width=2)

# show(p_bokeh)
# temp_path1=os.path.join(os.path.dirname(__file__),"draw_eg2.html")
# time.sleep(3)
# os.remove(temp_path1)

html = file_html(p_bokeh, INLINE, "temp_plot")
temp_path2 = os.path.join(os.path.dirname(__file__), "bokeh_temp_chart.html")
with open(temp_path2, "w", encoding="utf-8") as f:
    f.write(html)
webbrowser.open(temp_path2)
time.sleep(3)
os.remove(temp_path2)

# === 6. pyqtgraph ===
import pyqtgraph as pg
from pyqtgraph.Qt import QtWidgets
import sys

x = np.linspace(0, 10, 1000)
y = np.sin(x)

app = QtWidgets.QApplication(sys.argv)
win = pg.plot(title="6. pyqtgraph")
win.plot(x, y, pen="b")
win.show()
sys.exit(app.exec())
