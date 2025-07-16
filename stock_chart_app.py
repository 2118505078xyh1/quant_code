# stock_chart_app.py (最终UI统一版)

import os
import sys
import pandas as pd
import numpy as np

import pyqtgraph as pg
from pyqtgraph import FillBetweenItem
from pyqtgraph.Qt import QtWidgets, QtCore, QtGui
from pyqtgraph.Qt.QtWidgets import (
    QDockWidget,
    QCheckBox,
    QVBoxLayout,
    QWidget,
    QPushButton,
    QSpinBox,
    QHBoxLayout,
    QLabel,
    QGroupBox,
    QDoubleSpinBox,
    QTabWidget,
    QColorDialog,
)

import technical_indicators as ti


class CandlestickItem(pg.GraphicsObject):
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.picture = QtGui.QPicture()
        self.generatePicture()

    def generatePicture(self):
        p = QtGui.QPainter(self.picture)
        w = 0.4
        for x, o, h, l, c in self.data:
            p.setPen(pg.mkPen("k"))
            p.drawLine(QtCore.QPointF(x, l), QtCore.QPointF(x, h))
            brush = pg.mkBrush("g" if o > c else "r")
            p.setBrush(brush)
            p.setPen(pg.mkPen(brush.color()))
            p.drawRect(QtCore.QRectF(x - w, o, w * 2, c - o))
        p.end()

    def paint(self, p, *args):
        p.drawPicture(0, 0, self.picture)

    def boundingRect(self):
        return QtCore.QRectF(self.picture.boundingRect())


class DateAxis(pg.AxisItem):
    def __init__(self, dates, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dates = dates

    def tickStrings(self, values, scale, spacing):
        strings = []
        if not values:
            return []
        v_min, v_max = self.axis.vb.viewRange()[0]
        span = v_max - v_min
        if span > 365 * 2:
            fmt = "%Y"
        elif span > 30 * 6:
            fmt = "%Y-%m"
        else:
            fmt = "%m-%d"
        for v in values:
            v = int(v)
            if 0 <= v < len(self.dates):
                strings.append(self.dates.iloc[v].strftime(fmt))
            else:
                strings.append("")
        return strings


class StockChartWindow(QtWidgets.QMainWindow):
    def __init__(self, raw_df):
        super().__init__()
        self.raw_df = self.standardize_df(raw_df)
        self.df = None
        self.setWindowTitle("全功能股票图表分析 (UI统一版)")
        self.setGeometry(100, 80, 1600, 800)
        self.central_frame = QWidget()
        self.main_layout = QHBoxLayout(self.central_frame)
        self.layout_widget = pg.GraphicsLayoutWidget()
        self.main_layout.addWidget(self.layout_widget)
        self.setCentralWidget(self.central_frame)

        self.plots = {}
        self.plot_items = {}
        self.sma_param_widgets = []
        self.price_grid_items = []

        # 【需求1】简化颜色管理
        # 【优化】将网格默认颜色修改为粉红色
        self.grid_color = pg.mkColor("pink")

        self.params = {
            "sma_periods": [5, 20],
            "boll_period": 20,
            "donchian_period": 20,
            "macd_params": {"fast": 12, "slow": 26, "signal": 9},
            "rsi_params": {"n": 14},
            "kdj_params": {"n": 9, "k_period": 3, "d_period": 3},
            "cci_params": {"n": 14},
            "atr_params": {"n": 14},
        }
        self.main_indicator_names = ["SMA均线", "布林带(Boll)", "唐奇安通道"]
        self.sub_indicator_names = [
            "SMA差",
            "成交量",
            "MACD",
            "RSI",
            "KDJ",
            "CCI",
            "ATR",
            "BBW",
        ]

        self.plot_visibility = {
            "SMA均线": True,
            "布林带(Boll)": False,
            "唐奇安通道": False,
        }
        self.plot_visibility.update(
            {name: (name == "成交量") for name in self.sub_indicator_names}
        )

        self.setup_docks()
        self.recalculate_and_redraw_all()

        if not self.df.empty:
            start = max(0, len(self.df) - 200)
            end = len(self.df)
            self.plots["main"].setXRange(start, end, padding=0)

    def standardize_df(self, df):
        df = df.rename(
            columns={
                "date": "Date",
                "open": "Open",
                "high": "High",
                "low": "Low",
                "close": "Close",
                "volume": "Volume",
            }
        )
        required_cols = ["Date", "Open", "High", "Low", "Close", "Volume"]
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"错误：DataFrame缺少必需列: {col}")
        df["Date"] = pd.to_datetime(df["Date"])
        return df

    def recalculate_and_redraw_all(self):
        view_range = None
        if "main" in self.plots and self.plots["main"].getViewBox():
            view_range = self.plots["main"].getViewBox().viewRange()
        self.df = ti.process_stock_data(self.raw_df.copy(), self.params)
        self.df["x"] = self.df.index
        self.buy_idx, self.sell_idx = ti.find_macd_cross(
            self.df["macd"], self.df["signal"]
        )
        self.clear_plots_content()
        self.setup_plots_and_legend()
        self.plot_data()
        self.setup_interaction()
        if view_range:
            self.plots["main"].getViewBox().setRange(
                xRange=view_range[0], yRange=view_range[1], padding=0
            )
        if not self.df.empty:
            self.update_legend_text(len(self.df) - 1)
        self.draw_price_grid()

    def clear_plots_content(self):
        for plot in self.plots.values():
            plot.clear()
        self.plot_items.clear()
        if hasattr(self, "legend"):
            self.legend.clear()
        self.clear_price_grid()

    def setup_plots_and_legend(self):
        self.layout_widget.clear()
        self.plots.clear()
        self.layout_widget.ci.setSpacing(0)

        self.date_axis = DateAxis(dates=self.df["Date"], orientation="bottom")
        self.plots["main"] = self.layout_widget.addPlot(
            row=0, col=0, axisItems={"bottom": self.date_axis}
        )
        main_vb = self.plots["main"].getViewBox()
        if not self.df.empty:
            main_vb.disableAutoRange(axis=pg.ViewBox.YAxis)
            padding = (self.df["High"].max() - self.df["Low"].min()) * 0.05
            main_vb.setYRange(
                self.df["Low"].min() - padding,
                self.df["High"].max() + padding,
                padding=0,
            )
            main_vb.setLimits(xMin=-10, xMax=len(self.df) + 10, minXRange=50)
        self.plots["main"].setMinimumHeight(300)
        self.plots["main"].showGrid(x=True, y=True, alpha=0.3)
        self.plots["main"].getAxis("left").setWidth(60)
        self.plots["main"].getAxis("left").setLabel("价格", color="#000080")
        self.plots["main"].showAxis("right")
        self.plots["main"].getAxis("right").hide()
        self.legend = pg.LegendItem(offset=(80, 30))
        self.legend.setParentItem(main_vb)
        self.legend.anchor((0, 0), (0, 0))

        main_vb.sigXRangeChanged.connect(self.update_sub_plots_y_range)

        for i, name in enumerate(self.sub_indicator_names):
            self.layout_widget.nextRow()
            plot = self.layout_widget.addPlot(row=i + 1, col=0)
            # 【需求2】副图坐标轴和标签统一放左侧
            plot.getAxis("bottom").hide()
            plot.getAxis("right").hide()
            plot.showAxis("left")
            plot.getAxis("left").setWidth(60)
            plot.getAxis("left").setLabel(name, color="#000080")  # 将名字设置为左轴标签

            plot.setMaximumHeight(150)
            plot.showGrid(x=True, y=True, alpha=0.3)
            plot.setXLink(self.plots["main"])
            self.plots[name] = plot
            plot.hide()

    def plot_data(self):
        if self.df.empty:
            return
        for item in self.date_axis.childItems():
            if isinstance(item, pg.TextItem):
                item.setAngle(-60)

        self.plots["main"].addItem(
            CandlestickItem(self.df[["x", "Open", "High", "Low", "Close"]].values)
        )
        for idx in self.buy_idx:
            buy_item = pg.TextItem(
                html="<div style='background-color:rgba(255,0,255,180); color:white; border-radius:3px; padding:2px;'>B</div>",
                anchor=(0.5, 1),
            )
            buy_item.setPos(self.df.loc[idx, "x"], self.df.loc[idx, "Low"] * 0.99)
            self.plots["main"].addItem(buy_item)
        for idx in self.sell_idx:
            sell_item = pg.TextItem(
                html="<div style='background-color:rgba(0,255,255,180); color:black; border-radius:3px; padding:2px;'>S</div>",
                anchor=(0.5, 0),
            )
            sell_item.setPos(self.df.loc[idx, "x"], self.df.loc[idx, "High"] * 1.01)
            self.plots["main"].addItem(sell_item)
        if self.plot_visibility.get("SMA均线", False):
            self.plot_items["SMA均线"] = []
            for i, period in enumerate(self.params["sma_periods"]):
                try:
                    color = pg.intColor(
                        i, hues=len(self.params["sma_periods"]) + 3, sat=200, v=200
                    )
                except TypeError:
                    color = pg.intColor(
                        i, len(self.params["sma_periods"]) + 3, 200, 200
                    )
                item = self.plots["main"].plot(
                    self.df["x"],
                    self.df[f"sma_{period}"],
                    pen=pg.mkPen(color, width=1.5),
                )
                self.plot_items["SMA均线"].append(item)
                self.legend.addItem(item, name=f"SMA({period})")
        if self.plot_visibility.get("布林带(Boll)", False):
            boll_upper = self.plots["main"].plot(
                self.df["x"],
                self.df["boll_upper"],
                pen=pg.mkPen("#9467bd", width=1, style=QtCore.Qt.PenStyle.DashLine),
            )
            boll_lower = self.plots["main"].plot(
                self.df["x"],
                self.df["boll_lower"],
                pen=pg.mkPen("#9467bd", width=1, style=QtCore.Qt.PenStyle.DashLine),
            )
            boll_mid = self.plots["main"].plot(
                self.df["x"], self.df["boll_mid"], pen=pg.mkPen("gray", width=1)
            )
            boll_fill = FillBetweenItem(
                boll_upper, boll_lower, brush=pg.mkBrush(148, 103, 189, 40)
            )
            self.plots["main"].addItem(boll_fill)
            self.plot_items["布林带(Boll)"] = [
                boll_upper,
                boll_mid,
                boll_lower,
                boll_fill,
            ]
            self.legend.addItem(boll_upper, name=f"Boll({self.params['boll_period']})")
            self.legend.addItem(boll_mid, name="Mid")
            self.legend.addItem(boll_lower, name="Low")
        if self.plot_visibility.get("唐奇安通道", False):
            don_upper = self.plots["main"].plot(
                self.df["x"],
                self.df["donchian_upper"],
                pen=pg.mkPen("#2ca02c", width=1.2, style=QtCore.Qt.PenStyle.DotLine),
            )
            don_mid = self.plots["main"].plot(
                self.df["x"],
                self.df["donchian_mid"],
                pen=pg.mkPen("#d62728", width=1, style=QtCore.Qt.PenStyle.DotLine),
            )
            don_lower = self.plots["main"].plot(
                self.df["x"],
                self.df["donchian_lower"],
                pen=pg.mkPen("#2ca02c", width=1.2, style=QtCore.Qt.PenStyle.DotLine),
            )
            don_fill = FillBetweenItem(
                don_upper, don_lower, brush=pg.mkBrush(44, 160, 44, 40)
            )
            self.plots["main"].addItem(don_fill)
            self.plot_items["唐奇安通道"] = [don_upper, don_mid, don_lower, don_fill]
            self.legend.addItem(
                don_upper, name=f"Donchian({self.params['donchian_period']})"
            )
            self.legend.addItem(don_mid, name="Mid")
            self.legend.addItem(don_lower, name="Low")
        for name in self.sub_indicator_names:
            if self.plot_visibility.get(name, False):
                self.plots[name].show()
                plot_map = {
                    "SMA差": ("sma_diff", "k"),
                    "成交量": ("Volume", None),
                    "MACD": (["hist", "macd", "signal"], None),
                    "RSI": ("rsi", "orange"),
                    "KDJ": (["kdj_k", "kdj_d", "kdj_j"], ["b", "orange", "g"]),
                    "CCI": ("cci", "brown"),
                    "ATR": ("atr", "purple"),
                    "BBW": ("bbw", "black"),
                }
                keys, colors = plot_map.get(name, (None, None))
                if not keys:
                    continue
                if name == "成交量":
                    self.plots[name].addItem(
                        pg.BarGraphItem(
                            x=self.df["x"],
                            height=self.df["Volume"],
                            width=0.8,
                            brushes=[
                                "r" if c >= o else "g"
                                for c, o in zip(self.df["Close"], self.df["Open"])
                            ],
                        )
                    )
                elif name == "MACD":
                    self.plots[name].addItem(
                        pg.BarGraphItem(
                            x=self.df["x"],
                            height=self.df["hist"],
                            width=0.8,
                            brushes=["r" if h > 0 else "g" for h in self.df["hist"]],
                        )
                    )
                    self.plots[name].plot(self.df["x"], self.df["macd"], pen="m")
                    self.plots[name].plot(self.df["x"], self.df["signal"], pen="b")
                elif name == "RSI":
                    self.plots[name].plot(self.df["x"], self.df[keys], pen=colors)
                    self.plots[name].addItem(pg.InfiniteLine(70, angle=0))
                    self.plots[name].addItem(pg.InfiniteLine(30, angle=0))
                elif name == "KDJ":
                    [
                        self.plots[name].plot(self.df["x"], self.df[k], pen=c)
                        for k, c in zip(keys, colors)
                    ]
                else:
                    self.plots[name].plot(self.df["x"], self.df[keys], pen=colors)

    def setup_docks(self):
        self.dock = QDockWidget("工具面板", self)
        self.dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetMovable)
        self.dock.setAllowedAreas(
            QtCore.Qt.DockWidgetArea.LeftDockWidgetArea
            | QtCore.Qt.DockWidgetArea.RightDockWidgetArea
        )
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabPosition(QTabWidget.TabPosition.South)
        display_page = self.create_display_page()
        param_page = self.create_param_page()
        grid_page = self.create_grid_page()
        self.tab_widget.addTab(display_page, "显示开关")
        self.tab_widget.addTab(param_page, "参数配置")
        self.tab_widget.addTab(grid_page, "价格网格")
        self.dock.setWidget(self.tab_widget)
        self.addDockWidget(QtCore.Qt.DockWidgetArea.RightDockWidgetArea, self.dock)

    def create_display_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        main_display_group = QGroupBox("主图指标")
        main_display_layout = QVBoxLayout(main_display_group)
        for name in self.main_indicator_names:
            cb = QCheckBox(name)
            cb.setChecked(self.plot_visibility.get(name, False))
            cb.toggled.connect(lambda state, n=name: self.toggle_visibility(n, state))
            main_display_layout.addWidget(cb)
        layout.addWidget(main_display_group)
        sub_display_group = QGroupBox("副图指标")
        sub_display_layout = QVBoxLayout(sub_display_group)
        for name in self.sub_indicator_names:
            cb = QCheckBox(name)
            cb.setChecked(self.plot_visibility.get(name, False))
            cb.toggled.connect(lambda state, n=name: self.toggle_visibility(n, state))
            sub_display_layout.addWidget(cb)
        layout.addWidget(sub_display_group)
        layout.addStretch()
        return page

    def create_param_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)
        main_group = QGroupBox("主图指标")
        main_layout = QVBoxLayout(main_group)
        sma_group = QGroupBox("SMA均线")
        self.sma_layout = QVBoxLayout(sma_group)
        self.update_sma_widgets()
        sma_btn_layout = QHBoxLayout()
        add_sma_btn = QPushButton("添加")
        remove_sma_btn = QPushButton("移除")
        add_sma_btn.clicked.connect(self.add_sma)
        remove_sma_btn.clicked.connect(self.remove_sma)
        sma_btn_layout.addWidget(add_sma_btn)
        sma_btn_layout.addWidget(remove_sma_btn)
        self.sma_layout.addLayout(sma_btn_layout)
        main_layout.addWidget(sma_group)
        boll_layout = QHBoxLayout()
        self.boll_spinbox = QSpinBox()
        self.boll_spinbox.setRange(2, 200)
        self.boll_spinbox.setValue(self.params["boll_period"])
        boll_layout.addWidget(QLabel("Boll周期:"))
        boll_layout.addWidget(self.boll_spinbox)
        main_layout.addLayout(boll_layout)
        donchian_layout = QHBoxLayout()
        self.donchian_spinbox = QSpinBox()
        self.donchian_spinbox.setRange(2, 200)
        self.donchian_spinbox.setValue(self.params["donchian_period"])
        donchian_layout.addWidget(QLabel("Donchian周期:"))
        donchian_layout.addWidget(self.donchian_spinbox)
        main_layout.addLayout(donchian_layout)
        layout.addWidget(main_group)
        sub_group = QGroupBox("副图指标")
        sub_layout = QVBoxLayout(sub_group)
        self.param_spinboxes = {}
        macd_l = QHBoxLayout()
        p = self.params["macd_params"]
        self.param_spinboxes["macd"] = [QSpinBox(), QSpinBox(), QSpinBox()]
        [s.setRange(1, 200) for s in self.param_spinboxes["macd"]]
        self.param_spinboxes["macd"][0].setValue(p["fast"])
        self.param_spinboxes["macd"][1].setValue(p["slow"])
        self.param_spinboxes["macd"][2].setValue(p["signal"])
        macd_l.addWidget(QLabel("MACD(f,s,sig):"))
        [macd_l.addWidget(s) for s in self.param_spinboxes["macd"]]
        sub_layout.addLayout(macd_l)
        rsi_l = QHBoxLayout()
        p = self.params["rsi_params"]
        self.param_spinboxes["rsi"] = QSpinBox()
        self.param_spinboxes["rsi"].setRange(2, 200)
        self.param_spinboxes["rsi"].setValue(p["n"])
        rsi_l.addWidget(QLabel("RSI周期:"))
        rsi_l.addWidget(self.param_spinboxes["rsi"])
        sub_layout.addLayout(rsi_l)
        kdj_l = QHBoxLayout()
        p = self.params["kdj_params"]
        self.param_spinboxes["kdj"] = [QSpinBox(), QSpinBox(), QSpinBox()]
        [s.setRange(1, 200) for s in self.param_spinboxes["kdj"]]
        self.param_spinboxes["kdj"][0].setValue(p["n"])
        self.param_spinboxes["kdj"][1].setValue(p["k_period"])
        self.param_spinboxes["kdj"][2].setValue(p["d_period"])
        kdj_l.addWidget(QLabel("KDJ(n,k,d):"))
        [kdj_l.addWidget(s) for s in self.param_spinboxes["kdj"]]
        sub_layout.addLayout(kdj_l)
        cci_l = QHBoxLayout()
        p = self.params["cci_params"]
        self.param_spinboxes["cci"] = QSpinBox()
        self.param_spinboxes["cci"].setRange(2, 200)
        self.param_spinboxes["cci"].setValue(p["n"])
        cci_l.addWidget(QLabel("CCI周期:"))
        cci_l.addWidget(self.param_spinboxes["cci"])
        sub_layout.addLayout(cci_l)
        atr_l = QHBoxLayout()
        p = self.params["atr_params"]
        self.param_spinboxes["atr"] = QSpinBox()
        self.param_spinboxes["atr"].setRange(2, 200)
        self.param_spinboxes["atr"].setValue(p["n"])
        atr_l.addWidget(QLabel("ATR周期:"))
        atr_l.addWidget(self.param_spinboxes["atr"])
        sub_layout.addLayout(atr_l)
        layout.addWidget(sub_group)
        apply_btn = QPushButton("应用参数更改")
        apply_btn.clicked.connect(self.apply_param_changes)
        layout.addWidget(apply_btn)
        layout.addStretch()
        return page

    def create_grid_page(self):
        page = QWidget()
        grid_layout = QVBoxLayout(page)
        grid_layout.setSpacing(10)
        base_price_layout = QHBoxLayout()
        self.base_price_input = QDoubleSpinBox()
        self.base_price_input.setRange(0, 100000)
        self.base_price_input.setValue(self.raw_df["Close"].iloc[-1])
        self.base_price_input.setDecimals(3)
        base_price_layout.addWidget(QLabel("基准价格:"))
        base_price_layout.addWidget(self.base_price_input)
        percent_layout = QHBoxLayout()
        self.percent_input = QDoubleSpinBox()
        self.percent_input.setRange(0.01, 100)
        self.percent_input.setValue(3.0)
        self.percent_input.setSuffix(" %")
        percent_layout.addWidget(QLabel("基准涨跌幅:"))
        percent_layout.addWidget(self.percent_input)
        power_layout = QHBoxLayout()
        self.power_input = QSpinBox()
        self.power_input.setRange(1, 20)
        self.power_input.setValue(10)
        power_layout.addWidget(QLabel("网格层数:"))
        power_layout.addWidget(self.power_input)

        # 【需求1】简化颜色选择
        color_layout = QHBoxLayout()
        self.grid_color_btn = QPushButton("网格颜色")
        self.update_color_button_style()
        self.grid_color_btn.clicked.connect(self.pick_grid_color)
        color_layout.addWidget(self.grid_color_btn)

        grid_btn_layout = QHBoxLayout()
        gen_btn = QPushButton("生成/更新")
        clear_btn = QPushButton("清除")
        gen_btn.clicked.connect(self.draw_price_grid)
        clear_btn.clicked.connect(self.clear_price_grid)
        grid_btn_layout.addWidget(gen_btn)
        grid_btn_layout.addWidget(clear_btn)
        self.grid_display = QLabel()
        self.grid_display.setWordWrap(True)
        self.grid_display.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop)
        grid_layout.addLayout(base_price_layout)
        grid_layout.addLayout(percent_layout)
        grid_layout.addLayout(power_layout)
        grid_layout.addLayout(color_layout)
        grid_layout.addLayout(grid_btn_layout)
        grid_layout.addWidget(QLabel("价格水平预览:"))
        grid_layout.addWidget(self.grid_display)
        grid_layout.addStretch()
        return page

    def toggle_visibility(self, name, state):
        self.plot_visibility[name] = bool(state)
        self.recalculate_and_redraw_all()

    def pick_grid_color(self):
        color = QColorDialog.getColor(self.grid_color, self, "选择网格颜色")
        if color.isValid():
            self.grid_color = color
            self.update_color_button_style()
            self.draw_price_grid()

    def update_color_button_style(self):
        color = self.grid_color
        text_color = "white" if color.lightness() < 128 else "black"
        self.grid_color_btn.setStyleSheet(
            f"background-color: {color.name()}; color: {text_color};"
        )

    def draw_price_grid(self):
        self.clear_price_grid()
        base_price = self.base_price_input.value()
        if base_price <= 0:
            return
        percent = self.percent_input.value() / 100.0
        powers = self.power_input.value()
        up_multiplier = 1 + percent
        down_multiplier = 1 - percent
        up_prices, down_prices = [], []

        # 【需求1】统一使用 self.grid_color
        color = self.grid_color

        # --- 绘制基准线 (视觉强化) ---
        pen = pg.mkPen(color, width=2.5, style=QtCore.Qt.PenStyle.SolidLine)
        base_line = pg.InfiniteLine(pos=base_price, angle=0, pen=pen, movable=True)
        self.plots["main"].addItem(base_line)
        self.price_grid_items.append(base_line)
        # 【优化】价格显示保留三位小数
        html = f"<div style='background-color:rgba({color.red()},{color.green()},{color.blue()},180); color:white; padding: 2px 5px; border-radius: 3px;'>基准: {base_price:.3f}</div>"
        label = pg.TextItem(html=html, anchor=(0, 1))
        label.setParentItem(base_line)
        self.price_grid_items.append(label)

        def create_base_mover(line, lbl):
            def move():
                pos = line.value()
                # 【优化】价格显示保留三位小数
                new_html = f"<div style='background-color:rgba({color.red()},{color.green()},{color.blue()},180); color:white; padding: 2px 5px; border-radius: 3px;'>基准: {pos:.3f}</div>"
                lbl.setHtml(new_html)
                lbl.setPos(line.getXPos(), pos)

            return move

        base_line.sigPositionChanged.connect(create_base_mover(base_line, label))

        for i in range(1, powers + 1):
            # --- 上涨网格 ---
            up_price = base_price * (up_multiplier**i)
            up_prices.append(up_price)
            up_pen = pg.mkPen(color, width=1.5, style=QtCore.Qt.PenStyle.DashLine)
            up_line = pg.InfiniteLine(pos=up_price, angle=0, pen=up_pen, movable=True)
            # 【优化】价格显示保留三位小数
            up_html = f"<div style='background-color:rgba({color.red()},{color.green()},{color.blue()},150); color:white; padding: 2px 5px; border-radius: 3px;'>P{i}: {up_price:.3f}</div>"
            up_label = pg.TextItem(html=up_html, anchor=(0, 1))
            up_label.setParentItem(up_line)
            self.plots["main"].addItem(up_line)
            self.price_grid_items.extend([up_line, up_label])

            def create_mover(line, lbl, prefix, clr):
                def move():
                    pos = line.value()
                    # 【优化】价格显示保留三位小数
                    new_html = f"<div style='background-color:rgba({clr.red()},{clr.green()},{clr.blue()},150); color:white; padding: 2px 5px; border-radius: 3px;'>{prefix}: {pos:.3f}</div>"
                    lbl.setHtml(new_html)
                    lbl.setPos(line.getXPos(), pos)

                return move

            up_line.sigPositionChanged.connect(
                create_mover(up_line, up_label, f"P{i}", color)
            )

            # --- 下跌网格 ---
            down_price = base_price * (down_multiplier**i)
            down_prices.insert(0, down_price)
            down_pen = pg.mkPen(color, width=1.5, style=QtCore.Qt.PenStyle.DashLine)
            down_line = pg.InfiniteLine(
                pos=down_price, angle=0, pen=down_pen, movable=True
            )
            # 【优化】价格显示保留三位小数
            down_html = f"<div style='background-color:rgba({color.red()},{color.green()},{color.blue()},150); color:white; padding: 2px 5px; border-radius: 3px;'>S{i}: {down_price:.3f}</div>"
            down_label = pg.TextItem(html=down_html, anchor=(0, 1))
            down_label.setParentItem(down_line)
            self.plots["main"].addItem(down_line)
            self.price_grid_items.extend([down_line, down_label])
            down_line.sigPositionChanged.connect(
                create_mover(down_line, down_label, f"S{i}", color)
            )
        self.update_grid_display(up_prices, down_prices)

    def clear_price_grid(self):
        for item in self.price_grid_items:
            try:
                self.plots["main"].removeItem(item)
            except Exception:
                pass
        self.price_grid_items.clear()
        self.grid_display.clear()

    def update_grid_display(self, up_prices, down_prices):
        html = "<style>td { padding: 1px 5px; }</style><table>"
        html += f"<tr><td colspan='2' style='color:{self.grid_color.name()}; font-weight:bold;'>--- 上方压力 ---</td></tr>"
        # 【优化】价格显示保留三位小数
        for price in reversed(up_prices):
            html += f"<tr><td style='color:{self.grid_color.name()};'><b>→</b></td><td>{price:.3f}</td></tr>"
        html += f"<tr><td colspan='2' style='color:{self.grid_color.name()}; font-weight:bold;'>--- 下方支撑 ---</td></tr>"
        # 【优化】价格显示保留三位小数
        for price in reversed(down_prices):
            html += f"<tr><td style='color:{self.grid_color.name()};'><b>→</b></td><td>{price:.3f}</td></tr>"
        html += "</table>"
        self.grid_display.setText(html)

    def update_sub_plots_y_range(self, *args):
        x_min, x_max = self.plots["main"].getViewBox().viewRange()[0]
        start_idx = max(0, int(x_min))
        end_idx = min(len(self.df), int(x_max) + 1)
        if start_idx >= end_idx:
            return
        visible_df = self.df.iloc[start_idx:end_idx]
        for name in self.sub_indicator_names:
            if self.plot_visibility.get(name, False):
                plot = self.plots[name]
                data_keys = {
                    "SMA差": ["sma_diff"],
                    "成交量": ["Volume"],
                    "MACD": ["macd", "signal", "hist"],
                    "RSI": ["rsi"],
                    "KDJ": ["kdj_k", "kdj_d", "kdj_j"],
                    "CCI": ["cci"],
                    "ATR": ["atr"],
                    "BBW": ["bbw"],
                }.get(name, [])
                if not data_keys:
                    continue
                min_val, max_val = np.inf, -np.inf
                for key in data_keys:
                    min_val = min(min_val, visible_df[key].min())
                    max_val = max(max_val, visible_df[key].max())
                if np.isinf(min_val) or np.isinf(max_val) or min_val == max_val:
                    continue
                padding = (max_val - min_val) * 0.1
                plot.setYRange(min_val - padding, max_val + padding, padding=0)

    def update_sma_widgets(self):
        for layout, label, spinbox in self.sma_param_widgets:
            label.deleteLater()
            spinbox.deleteLater()
            layout.deleteLater()
        self.sma_param_widgets.clear()
        for i, period in enumerate(self.params["sma_periods"]):
            h_layout = QHBoxLayout()
            label = QLabel(f"均线 {i+1}:")
            spinbox = QSpinBox()
            spinbox.setRange(1, 500)
            spinbox.setValue(period)
            h_layout.addWidget(label)
            h_layout.addWidget(spinbox)
            self.sma_layout.insertLayout(i, h_layout)
            self.sma_param_widgets.append((h_layout, label, spinbox))

    def add_sma(self):
        self.params["sma_periods"].append(
            self.params["sma_periods"][-1] + 5 if self.params["sma_periods"] else 10
        )
        self.update_sma_widgets()

    def remove_sma(self):
        if len(self.params["sma_periods"]) > 1:
            self.params["sma_periods"].pop()
            self.update_sma_widgets()

    def apply_param_changes(self):
        self.params["sma_periods"] = [
            widget[2].value() for widget in self.sma_param_widgets
        ]
        self.params["boll_period"] = self.boll_spinbox.value()
        self.params["donchian_period"] = self.donchian_spinbox.value()
        macd_vals = [s.value() for s in self.param_spinboxes["macd"]]
        self.params["macd_params"] = {
            "fast": macd_vals[0],
            "slow": macd_vals[1],
            "signal": macd_vals[2],
        }
        self.params["rsi_params"]["n"] = self.param_spinboxes["rsi"].value()
        kdj_vals = [s.value() for s in self.param_spinboxes["kdj"]]
        self.params["kdj_params"] = {
            "n": kdj_vals[0],
            "k_period": kdj_vals[1],
            "d_period": kdj_vals[2],
        }
        self.params["cci_params"]["n"] = self.param_spinboxes["cci"].value()
        self.params["atr_params"]["n"] = self.param_spinboxes["atr"].value()
        self.recalculate_and_redraw_all()

    def setup_interaction(self):
        self.v_lines = [
            pg.InfiniteLine(
                angle=90,
                movable=False,
                pen=pg.mkPen("gray", style=QtCore.Qt.PenStyle.DashLine),
            )
            for _ in self.plots
        ]
        self.h_lines = [
            pg.InfiniteLine(
                angle=0,
                movable=False,
                pen=pg.mkPen("gray", style=QtCore.Qt.PenStyle.DashLine),
            )
            for _ in self.plots
        ]
        for i, p in enumerate(self.plots.values()):
            p.addItem(self.v_lines[i], ignoreBounds=True)
            p.addItem(self.h_lines[i], ignoreBounds=True)
        self.info_text = pg.TextItem()
        self.plots["main"].addItem(self.info_text)
        self.proxy = pg.SignalProxy(
            self.plots["main"].scene().sigMouseMoved,
            rateLimit=60,
            slot=self.mouse_moved,
        )

    def mouse_moved(self, event):
        pos = event[0]
        if not self.plots["main"].sceneBoundingRect().contains(pos):
            for v_line, h_line in zip(self.v_lines, self.h_lines):
                v_line.hide()
                h_line.hide()
            self.info_text.hide()
            return
        for v_line, h_line in zip(self.v_lines, self.h_lines):
            v_line.show()
            h_line.show()
        self.info_text.show()
        mouse_point = self.plots["main"].vb.mapSceneToView(pos)
        idx = np.abs(self.df["x"] - mouse_point.x()).argmin()
        if idx >= len(self.df):
            return
        self.update_crosshair_and_info(idx, mouse_point)
        self.update_legend_text(idx)

    def update_crosshair_and_info(self, idx, mouse_point):
        data_point = self.df.iloc[idx]
        for v_line, p in zip(self.v_lines, self.plots.values()):
            v_line.setPos(data_point["x"])
        for h_line, p in zip(self.h_lines, self.plots.values()):
            h_line.setPos(p.vb.mapSceneToView(mouse_point).y())
        html = f"""<div style='background-color: rgba(230, 230, 230, 0.85); color: black; padding: 5px; border-radius: 5px; border: 1px solid grey; font-size: 11px;'><table style='border-collapse: collapse; white-space: nowrap;'><tr style='text-align: center;'><td style='padding-right: 10px;'><b>日期</b></td><td><b>开</b></td><td><b>高</b></td><td><b>低</b></td><td><b>收</b></td><td><b>成交量</b></td></tr><tr style='text-align: center; font-weight: bold;'><td style='padding-right: 10px;'>{data_point['Date'].strftime('%Y-%m-%d')}</td><td style='padding: 0 5px;'>{data_point['Open']:.2f}</td><td style='padding: 0 5px;'>{data_point['High']:.2f}</td><td style='padding: 0 5px;'>{data_point['Low']:.2f}</td><td style='padding: 0 5px;'>{data_point['Close']:.2f}</td><td style='padding: 0 5px;'>{int(data_point['Volume']/10000)}万</td></tr></table><hr style='margin: 3px 0; border: none; border-top: 1px solid #cccccc;'><table style='border-collapse: collapse; white-space: nowrap;'><tr style='text-align: center;'><td><b>SMA差</b></td><td><b>MACD</b></td><td><b>RSI</b></td><td><b>K</b></td><td><b>D</b></td><td><b>J</b></td></tr><tr style='text-align: center; font-weight: bold;'><td style='padding: 0 8px;'>{data_point['sma_diff']:.2f}</td><td style='padding: 0 8px;'>{data_point['macd']:.2f}</td><td style='padding: 0 8px;'>{data_point['rsi']:.2f}</td><td style='padding: 0 8px; color: blue;'>{data_point['kdj_k']:.1f}</td><td style='padding: 0 8px; color: orange;'>{data_point['kdj_d']:.1f}</td><td style='padding: 0 8px; color: green;'>{data_point['kdj_j']:.1f}</td></tr></table></div>"""
        self.info_text.setHtml(html)
        view_box = self.plots["main"].getViewBox()
        view_x_range, view_y_range = view_box.viewRange()
        h_anchor = 0 if data_point["x"] < (view_x_range[0] + view_x_range[1]) / 2 else 1
        v_anchor = 0 if mouse_point.y() < (view_y_range[0] + view_y_range[1]) / 2 else 1
        self.info_text.setAnchor((h_anchor, v_anchor))
        self.info_text.setPos(mouse_point)

    def update_legend_text(self, idx):
        if idx >= len(self.df):
            return
        data_point = self.df.iloc[idx]
        item_map = {}
        if "SMA均线" in self.plot_items and self.plot_visibility.get("SMA均线", False):
            for i, p in enumerate(self.params["sma_periods"]):
                if i < len(self.plot_items["SMA均线"]):
                    item_map[self.plot_items["SMA均线"][i]] = (f"SMA({p})", f"sma_{p}")
        if "布林带(Boll)" in self.plot_items and self.plot_visibility.get(
            "布林带(Boll)", False
        ):
            item_map.update(
                {
                    self.plot_items["布林带(Boll)"][0]: ("Boll Up", "boll_upper"),
                    self.plot_items["布林带(Boll)"][1]: ("Boll Mid", "boll_mid"),
                    self.plot_items["布林带(Boll)"][2]: ("Boll Low", "boll_lower"),
                }
            )
        if "唐奇安通道" in self.plot_items and self.plot_visibility.get(
            "唐奇安通道", False
        ):
            item_map.update(
                {
                    self.plot_items["唐奇安通道"][0]: ("Donchian Up", "donchian_upper"),
                    self.plot_items["唐奇安通道"][1]: ("Donchian Mid", "donchian_mid"),
                    self.plot_items["唐奇安通道"][2]: (
                        "Donchian Low",
                        "donchian_lower",
                    ),
                }
            )
        for sample, label in self.legend.items:
            if sample.item in item_map:
                prefix, key = item_map[sample.item]
                if key in data_point:
                    label.setText(
                        f"{prefix}: {data_point[key]:.2f}",
                        color=sample.item.opts["pen"].color(),
                    )


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    pg.setConfigOption("background", "w")
    pg.setConfigOption("foreground", "k")
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(script_dir, "stock", "601898.csv")
        raw_df = pd.read_csv(file_path)
    except (FileNotFoundError, NameError):
        print("错误：无法找到股票文件。正在生成模拟数据进行演示...")
        dates = pd.to_datetime(pd.date_range(end=pd.Timestamp.now(), periods=500).date)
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
                "date": dates,
                "open": open_prices,
                "close": close_prices,
                "high": high_prices,
                "low": low_prices,
                "volume": volumes,
            }
        )
    window = StockChartWindow(raw_df)
    window.show()
    sys.exit(app.exec())
