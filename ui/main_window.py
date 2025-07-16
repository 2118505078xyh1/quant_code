# ui/main_window.py

import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtWidgets, QtCore
import config
from .widgets import CandlestickItem, DateAxis
from . import panels
from core.data_handler import (
    calculate_indicators,
    find_macd_cross,
    standardize_dataframe,
)
from core.backtesting import Cerebro
from core.strategies import SingleMAStrategy, DoubleMAStrategy


class StockChartWindow(QtWidgets.QMainWindow):
    def __init__(self, raw_df):
        super().__init__()
        self.raw_df = standardize_dataframe(raw_df)
        self.params = config.DEFAULT_CHART_PARAMS.copy()
        self.grid_color = pg.mkColor("#FF1493")  # DeepPink

        # --- 【终极修复】预定义一个颜色列表，不再依赖任何pyqtgraph颜色生成函数 ---
        self.sma_color_list = [
            "#1f77b4",  # 蓝色
            "#ff7f0e",  # 橙色
            "#2ca02c",  # 绿色
            "#d62728",  # 红色
            "#9467bd",  # 紫色
            "#8c564b",  # 棕色
            "#e377c2",  # 粉色
            "#7f7f7f",  # 灰色
            "#bcbd22",  # 黄绿色
            "#17becf",  # 青色
        ]
        # --------------------------------------------------------------------

        self.setWindowTitle("全功能股票图表分析 (重构版)")
        self.setGeometry(100, 80, 1600, 900)

        self.central_widget = QtWidgets.QWidget()
        self.main_layout = QtWidgets.QHBoxLayout(self.central_widget)
        self.setCentralWidget(self.central_widget)

        self.layout_widget = pg.GraphicsLayoutWidget()
        self.main_layout.addWidget(self.layout_widget)

        self.plots = {}
        self.plot_items = {}
        self.price_grid_items = []
        self.sma_param_widgets = []

        self.setup_plots()
        self.setup_docks()
        self.setup_interaction()
        self.redraw_all()

        if not self.raw_df.empty:
            start_idx = max(0, len(self.raw_df) - 200)
            self.plots["main"].setXRange(start_idx, len(self.raw_df))

    def setup_plots(self):
        self.layout_widget.clear()
        self.plots.clear()

        self.date_axis = DateAxis(self.raw_df["Date"], orientation="bottom")
        self.plots["main"] = self.layout_widget.addPlot(
            row=0, col=0, axisItems={"bottom": self.date_axis}
        )
        self.plots["main"].setMinimumHeight(300)
        self.plots["main"].showGrid(x=True, y=True, alpha=0.3)
        self.plots["main"].getAxis("left").setWidth(60)
        self.plots["main"].getAxis("left").setLabel("价格", color="#000080")
        self.legend = pg.LegendItem(offset=(80, 30))
        self.legend.setParentItem(self.plots["main"].getViewBox())

        for i, name in enumerate(config.SUB_INDICATOR_NAMES):
            self.layout_widget.nextRow()
            plot = self.layout_widget.addPlot(row=i + 1, col=0)
            plot.setMaximumHeight(150)
            plot.setXLink(self.plots["main"])
            plot.showGrid(x=True, y=True, alpha=0.3)
            plot.getAxis("left").setLabel(name, color="#000080")
            plot.getAxis("left").setWidth(60)
            self.plots[name] = plot

    def setup_docks(self):
        dock = QtWidgets.QDockWidget("工具面板", self)
        tab_widget = QtWidgets.QTabWidget()
        tab_widget.setTabPosition(QtWidgets.QTabWidget.TabPosition.South)
        tab_widget.addTab(panels.create_display_panel(self), "显示开关")
        tab_widget.addTab(panels.create_param_panel(self), "参数配置")
        tab_widget.addTab(panels.create_grid_panel(self), "价格网格")
        tab_widget.addTab(panels.create_backtest_panel(self), "策略回测")
        dock.setWidget(tab_widget)
        self.addDockWidget(QtCore.Qt.DockWidgetArea.RightDockWidgetArea, dock)

    def setup_interaction(self):
        self.v_lines = {
            name: pg.InfiniteLine(
                angle=90,
                movable=False,
                pen=pg.mkPen("gray", style=QtCore.Qt.PenStyle.DashLine),
            )
            for name in self.plots
        }
        self.h_lines = {
            name: pg.InfiniteLine(
                angle=0,
                movable=False,
                pen=pg.mkPen("gray", style=QtCore.Qt.PenStyle.DashLine),
            )
            for name in self.plots
        }
        for name, plot in self.plots.items():
            plot.addItem(self.v_lines[name], ignoreBounds=True)
            plot.addItem(self.h_lines[name], ignoreBounds=True)
        self.info_text = pg.TextItem(anchor=(0, 1))
        self.plots["main"].addItem(self.info_text)
        self.proxy = pg.SignalProxy(
            self.plots["main"].scene().sigMouseMoved,
            rateLimit=60,
            slot=self.mouse_moved,
        )

    def redraw_all(self):
        self.df = calculate_indicators(self.raw_df, self.params)
        self.df["x"] = np.arange(len(self.df))
        self.buy_idx, self.sell_idx = find_macd_cross(
            self.df.get("macd"), self.df.get("signal")
        )

        self.date_axis.dates = self.df["Date"]
        for plot in self.plots.values():
            plot.clear()
        self.legend.clear()

        self.plots["main"].addItem(
            CandlestickItem(self.df[["x", "Open", "High", "Low", "Close"]].values)
        )
        for idx in self.buy_idx:
            buy_item = pg.TextItem(
                html="<div style='background-color:rgba(255,0,255,180); border-radius:3px; color:white; padding:2px;'>B</div>",
                anchor=(0.5, 1),
            )
            buy_item.setPos(self.df.at[idx, "x"], self.df.at[idx, "Low"] * 0.99)
            self.plots["main"].addItem(buy_item)
        for idx in self.sell_idx:
            sell_item = pg.TextItem(
                html="<div style='background-color:rgba(0,255,255,180); border-radius:3px; padding:2px;'>S</div>",
                anchor=(0.5, 0),
            )
            sell_item.setPos(self.df.at[idx, "x"], self.df.at[idx, "High"] * 1.01)
            self.plots["main"].addItem(sell_item)

        for name, cb in self.display_checkboxes.items():
            if cb.isChecked():
                self.draw_indicator(name)
            elif name in self.plots:
                self.plots[name].hide()

    def draw_indicator(self, name):
        if name not in config.SUB_INDICATOR_NAMES:
            plot = self.plots["main"]
        else:
            plot = self.plots[name]
            plot.show()

        if name == "SMA均线":
            for i, period in enumerate(self.params["sma_periods"]):
                # --- 【终极修复】从预定义的颜色列表中取颜色，通过取模运算循环使用 ---
                color = self.sma_color_list[i % len(self.sma_color_list)]
                # -------------------------------------------------------------
                item = plot.plot(
                    self.df["x"],
                    self.df[f"sma_{period}"],
                    pen=pg.mkPen(color, width=1.5),
                    name=f"SMA({period})",
                )
                self.legend.addItem(item, name=f"SMA({period})")
        elif name == "成交量":
            brushes = [
                "r" if c >= o else "g"
                for c, o in zip(self.df["Close"], self.df["Open"])
            ]
            plot.addItem(
                pg.BarGraphItem(
                    x=self.df["x"], height=self.df["Volume"], width=0.8, brushes=brushes
                )
            )
        elif name == "MACD":
            plot.addItem(
                pg.BarGraphItem(
                    x=self.df["x"],
                    height=self.df["hist"],
                    width=0.8,
                    brushes=["r" if h > 0 else "g" for h in self.df["hist"]],
                )
            )
            plot.plot(self.df["x"], self.df["macd"], pen="m")
            plot.plot(self.df["x"], self.df["signal"], pen="c")
        elif name == "RSI":
            plot.plot(self.df["x"], self.df["rsi"], pen="orange")
            plot.addItem(pg.InfiniteLine(70, angle=0, pen="r"))
            plot.addItem(pg.InfiniteLine(30, angle=0, pen="g"))
        elif name == "SMA差":
            plot.plot(self.df["x"], self.df["sma_diff"], pen="k")

    def apply_param_changes(self):
        self.params["sma_periods"] = sorted(
            [w[2].value() for w in self.sma_param_widgets]
        )
        self.params["boll_period"] = self.param_widgets["boll_period"].value()
        self.params["donchian_period"] = self.param_widgets["donchian_period"].value()
        macd_p = self.param_widgets["macd_params"]
        self.params["macd_params"] = {
            "fast": macd_p[0].value(),
            "slow": macd_p[1].value(),
            "signal": macd_p[2].value(),
        }
        self.params["rsi_params"] = {"n": self.param_widgets["rsi_params"].value()}
        self.redraw_all()

    def update_sma_widgets(self):
        for layout, label, spinbox in self.sma_param_widgets:
            layout.setParent(None)
            label.deleteLater()
            spinbox.deleteLater()
        self.sma_param_widgets.clear()
        for i, period in enumerate(self.params["sma_periods"]):
            h_layout = QtWidgets.QHBoxLayout()
            label = QtWidgets.QLabel(f"均线 {i+1}:")
            spinbox = QtWidgets.QSpinBox()
            spinbox.setRange(1, 500)
            spinbox.setValue(period)
            h_layout.addWidget(label)
            h_layout.addWidget(spinbox)
            self.sma_layout.insertLayout(i, h_layout)
            self.sma_param_widgets.append((h_layout, label, spinbox))

    def add_sma(self):
        self.params["sma_periods"].append(60)
        self.update_sma_widgets()

    def remove_sma(self):
        if len(self.params["sma_periods"]) > 1:
            self.params["sma_periods"].pop()
            self.update_sma_widgets()

    def pick_grid_color(self):
        color = QtWidgets.QColorDialog.getColor(self.grid_color, self, "选择网格颜色")
        if color.isValid():
            self.grid_color = color
            self.update_color_button_style()
            self.draw_price_grid()

    def update_color_button_style(self):
        text_color = "white" if self.grid_color.lightness() < 128 else "black"
        self.grid_color_btn.setStyleSheet(
            f"background-color: {self.grid_color.name()}; color: {text_color};"
        )

    def draw_price_grid(self):
        self.clear_price_grid()
        base_price = self.grid_base_price.value()
        if base_price <= 0:
            return
        percent = self.grid_percent.value() / 100.0
        powers = self.grid_power.value()
        up_multiplier = 1 + percent
        down_multiplier = 1 - percent

        pen = pg.mkPen(self.grid_color, width=2.5, style=QtCore.Qt.PenStyle.SolidLine)
        base_line = pg.InfiniteLine(pos=base_price, angle=0, pen=pen, movable=True)
        self.plots["main"].addItem(base_line)
        self.price_grid_items.append(base_line)

        grid_pen = pg.mkPen(
            self.grid_color, width=1.5, style=QtCore.Qt.PenStyle.DashLine
        )
        for i in range(1, powers + 1):
            up_price = base_price * (up_multiplier**i)
            up_line = pg.InfiniteLine(pos=up_price, angle=0, pen=grid_pen, movable=True)
            self.plots["main"].addItem(up_line)
            self.price_grid_items.append(up_line)

            down_price = base_price * (down_multiplier**i)
            down_line = pg.InfiniteLine(
                pos=down_price, angle=0, pen=grid_pen, movable=True
            )
            self.plots["main"].addItem(down_line)
            self.price_grid_items.append(down_line)

    def clear_price_grid(self):
        for item in self.price_grid_items:
            try:
                self.plots["main"].removeItem(item)
            except Exception:
                pass
        self.price_grid_items.clear()
        if hasattr(self, "grid_display"):
            self.grid_display.clear()

    def update_bt_strategy_params_ui(self):
        while self.bt_strategy_params_layout.count():
            item = self.bt_strategy_params_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.bt_param_widgets = {}
        strategy_name = self.bt_strategy_combo.currentText()

        if strategy_name == "双均线策略":
            l_s = QtWidgets.QHBoxLayout()
            l_s.addWidget(QtWidgets.QLabel("短期均线:"))
            s = QtWidgets.QSpinBox()
            s.setRange(1, 200)
            s.setValue(5)
            l_s.addWidget(s)
            self.bt_param_widgets["short_maperiod"] = s
            self.bt_strategy_params_layout.addLayout(l_s)
            l_l = QtWidgets.QHBoxLayout()
            l_l.addWidget(QtWidgets.QLabel("长期均线:"))
            s = QtWidgets.QSpinBox()
            s.setRange(2, 500)
            s.setValue(20)
            l_l.addWidget(s)
            self.bt_param_widgets["long_maperiod"] = s
            self.bt_strategy_params_layout.addLayout(l_l)
        elif strategy_name == "单均线策略":
            l = QtWidgets.QHBoxLayout()
            l.addWidget(QtWidgets.QLabel("均线周期:"))
            s = QtWidgets.QSpinBox()
            s.setRange(1, 200)
            s.setValue(20)
            l.addWidget(s)
            self.bt_param_widgets["maperiod"] = s
            self.bt_strategy_params_layout.addLayout(l)

    def run_backtest(self):
        self.bt_results_text.setText("准备数据并运行回测...")
        QtWidgets.QApplication.processEvents()

        strategy_name = self.bt_strategy_combo.currentText()
        strategy_params = {
            name: widget.value() for name, widget in self.bt_param_widgets.items()
        }

        strategy_map = {"单均线策略": SingleMAStrategy, "双均线策略": DoubleMAStrategy}
        strategy_class = strategy_map[strategy_name]

        bt_params = config.DEFAULT_CHART_PARAMS.copy()
        req_periods = list(strategy_params.values())
        bt_params["sma_periods"] = sorted(
            list(set(bt_params.get("sma_periods", []) + req_periods))
        )

        bt_data = calculate_indicators(self.raw_df, bt_params)

        cerebro = Cerebro(
            data=bt_data,
            strategy_class=strategy_class,
            strategy_params=strategy_params,
            cash=self.bt_cash_input.value(),
            commission=self.bt_comm_input.value(),
            start_date=self.bt_start_date.date().toPyDate(),
            end_date=self.bt_end_date.date().toPyDate(),
        )

        try:
            report, value_df = cerebro.run()
            self.bt_results_text.setText(report)
            if self.bt_show_plot_check.isChecked() and value_df is not None:
                cerebro.plot_results(value_df)
        except Exception as e:
            import traceback

            self.bt_results_text.setText(f"回测发生错误:\n{traceback.format_exc()}")

    def mouse_moved(self, event):
        pos = event[0]
        if not self.plots["main"].sceneBoundingRect().contains(pos):
            for line in self.v_lines.values():
                line.hide()
            for line in self.h_lines.values():
                line.hide()
            self.info_text.hide()
            return

        for line in self.v_lines.values():
            line.show()
        for line in self.h_lines.values():
            line.show()
        self.info_text.show()

        mouse_point = self.plots["main"].vb.mapSceneToView(pos)
        idx = int(mouse_point.x())
        if not 0 <= idx < len(self.df):
            return

        for name, plot in self.plots.items():
            self.v_lines[name].setPos(self.df.at[idx, "x"])
            y_pos = plot.vb.mapSceneToView(pos).y()
            self.h_lines[name].setPos(y_pos)

        data_point = self.df.iloc[idx]
        text = (
            f"Date: {data_point['Date'].strftime('%Y-%m-%d')}\n"
            f"O: {data_point['Open']:.2f}, H: {data_point['High']:.2f}, "
            f"L: {data_point['Low']:.2f}, C: {data_point['Close']:.2f}"
        )
        self.info_text.setText(text)
        self.info_text.setPos(mouse_point.x(), mouse_point.y())
