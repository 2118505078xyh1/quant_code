# ui/panels.py


from pyqtgraph.Qt import QtWidgets, QtGui  # <--- 【关键修复】 在这里导入 QtGui
import config  # 导入全局配置文件


def create_display_panel(parent):
    """创建"显示开关"面板"""
    page = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(page)

    parent.display_checkboxes = {}

    # 主图指标开关
    main_group = QtWidgets.QGroupBox("主图指标")
    main_layout = QtWidgets.QVBoxLayout(main_group)
    for name in config.MAIN_INDICATOR_NAMES:
        cb = QtWidgets.QCheckBox(name)
        cb.setChecked(name == "SMA均线")
        # 连接信号到主窗口的 redraw_all 方法
        cb.toggled.connect(parent.redraw_all)
        parent.display_checkboxes[name] = cb
        main_layout.addWidget(cb)
    layout.addWidget(main_group)

    # 副图指标开关
    sub_group = QtWidgets.QGroupBox("副图指标")
    sub_layout = QtWidgets.QVBoxLayout(sub_group)
    for name in config.SUB_INDICATOR_NAMES:
        cb = QtWidgets.QCheckBox(name)
        cb.setChecked(name == "成交量")
        cb.toggled.connect(parent.redraw_all)
        parent.display_checkboxes[name] = cb
        sub_layout.addWidget(cb)
    layout.addWidget(sub_group)

    layout.addStretch()
    return page


def create_param_panel(parent):
    """创建"参数配置"面板"""
    page = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(page)
    parent.param_widgets = {}  # 用于存储所有参数控件

    # --- 主图指标参数 ---
    main_group = QtWidgets.QGroupBox("主图指标参数")
    main_layout = QtWidgets.QVBoxLayout(main_group)

    # SMA均线
    sma_group = QtWidgets.QGroupBox("SMA均线")
    parent.sma_layout = QtWidgets.QVBoxLayout(sma_group)  # 主窗口需要访问它来增删控件
    main_layout.addWidget(sma_group)
    parent.update_sma_widgets()  # 初始化SMA控件

    sma_btn_layout = QtWidgets.QHBoxLayout()
    add_btn = QtWidgets.QPushButton("添加均线")
    add_btn.clicked.connect(parent.add_sma)
    remove_btn = QtWidgets.QPushButton("移除均线")
    remove_btn.clicked.connect(parent.remove_sma)
    sma_btn_layout.addWidget(add_btn)
    sma_btn_layout.addWidget(remove_btn)
    parent.sma_layout.addLayout(sma_btn_layout)

    # 布林带
    boll_layout = QtWidgets.QHBoxLayout()
    boll_layout.addWidget(QtWidgets.QLabel("Boll周期:"))
    s = QtWidgets.QSpinBox()
    s.setRange(2, 200)
    s.setValue(parent.params["boll_period"])
    parent.param_widgets["boll_period"] = s
    boll_layout.addWidget(s)
    main_layout.addLayout(boll_layout)

    # 唐奇安通道
    don_layout = QtWidgets.QHBoxLayout()
    don_layout.addWidget(QtWidgets.QLabel("Donchian周期:"))
    s = QtWidgets.QSpinBox()
    s.setRange(2, 200)
    s.setValue(parent.params["donchian_period"])
    parent.param_widgets["donchian_period"] = s
    don_layout.addWidget(s)
    main_layout.addLayout(don_layout)

    layout.addWidget(main_group)

    # --- 副图指标参数 ---
    sub_group = QtWidgets.QGroupBox("副图指标参数")
    sub_layout = QtWidgets.QVBoxLayout(sub_group)

    # MACD
    macd_l = QtWidgets.QHBoxLayout()
    macd_l.addWidget(QtWidgets.QLabel("MACD (f,s,sig):"))
    p = parent.params["macd_params"]
    s_f = QtWidgets.QSpinBox()
    s_f.setRange(1, 200)
    s_f.setValue(p["fast"])
    macd_l.addWidget(s_f)
    s_s = QtWidgets.QSpinBox()
    s_s.setRange(1, 200)
    s_s.setValue(p["slow"])
    macd_l.addWidget(s_s)
    s_g = QtWidgets.QSpinBox()
    s_g.setRange(1, 200)
    s_g.setValue(p["signal"])
    macd_l.addWidget(s_g)
    parent.param_widgets["macd_params"] = [s_f, s_s, s_g]
    sub_layout.addLayout(macd_l)

    # RSI
    rsi_l = QtWidgets.QHBoxLayout()
    rsi_l.addWidget(QtWidgets.QLabel("RSI周期:"))
    s = QtWidgets.QSpinBox()
    s.setRange(2, 200)
    s.setValue(parent.params["rsi_params"]["n"])
    parent.param_widgets["rsi_params"] = s
    rsi_l.addWidget(s)
    sub_layout.addLayout(rsi_l)

    layout.addWidget(sub_group)

    # 应用按钮
    apply_btn = QtWidgets.QPushButton("应用参数更改")
    apply_btn.clicked.connect(parent.apply_param_changes)
    layout.addWidget(apply_btn)

    layout.addStretch()
    return page


def create_grid_panel(parent):
    """创建"价格网格"面板"""
    page = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(page)

    # 网格参数
    l1 = QtWidgets.QHBoxLayout()
    l1.addWidget(QtWidgets.QLabel("基准价格:"))
    parent.grid_base_price = QtWidgets.QDoubleSpinBox()
    parent.grid_base_price.setRange(0, 1e6)
    parent.grid_base_price.setDecimals(3)
    parent.grid_base_price.setValue(parent.raw_df["Close"].iloc[-1])
    l1.addWidget(parent.grid_base_price)
    layout.addLayout(l1)
    l2 = QtWidgets.QHBoxLayout()
    l2.addWidget(QtWidgets.QLabel("基准涨跌幅(%):"))
    parent.grid_percent = QtWidgets.QDoubleSpinBox()
    parent.grid_percent.setRange(0.01, 100)
    parent.grid_percent.setValue(3.0)
    l2.addWidget(parent.grid_percent)
    layout.addLayout(l2)
    l3 = QtWidgets.QHBoxLayout()
    l3.addWidget(QtWidgets.QLabel("网格层数:"))
    parent.grid_power = QtWidgets.QSpinBox()
    parent.grid_power.setRange(1, 20)
    parent.grid_power.setValue(10)
    l3.addWidget(parent.grid_power)
    layout.addLayout(l3)

    # 颜色选择
    parent.grid_color_btn = QtWidgets.QPushButton("网格颜色")
    parent.grid_color_btn.clicked.connect(parent.pick_grid_color)
    layout.addWidget(parent.grid_color_btn)
    parent.update_color_button_style()

    # 操作按钮
    btn_layout = QtWidgets.QHBoxLayout()
    gen_btn = QtWidgets.QPushButton("生成/更新网格")
    gen_btn.clicked.connect(parent.draw_price_grid)
    btn_layout.addWidget(gen_btn)
    clear_btn = QtWidgets.QPushButton("清除网格")
    clear_btn.clicked.connect(parent.clear_price_grid)
    btn_layout.addWidget(clear_btn)
    layout.addLayout(btn_layout)

    # 预览
    parent.grid_display = QtWidgets.QLabel()
    parent.grid_display.setWordWrap(True)
    layout.addWidget(QtWidgets.QLabel("价格水平预览:"))
    layout.addWidget(parent.grid_display)

    layout.addStretch()
    return page


def create_backtest_panel(parent):
    """创建"策略回测"面板"""
    page = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(page)

    # 策略选择
    group_strategy = QtWidgets.QGroupBox("策略选择")
    layout_strategy = QtWidgets.QVBoxLayout(group_strategy)
    parent.bt_strategy_combo = QtWidgets.QComboBox()
    parent.bt_strategy_combo.addItems(["双均线策略", "单均线策略"])
    parent.bt_strategy_combo.currentIndexChanged.connect(
        parent.update_bt_strategy_params_ui
    )
    layout_strategy.addWidget(parent.bt_strategy_combo)

    parent.bt_strategy_params_container = QtWidgets.QWidget()
    parent.bt_strategy_params_layout = QtWidgets.QVBoxLayout(
        parent.bt_strategy_params_container
    )
    layout_strategy.addWidget(parent.bt_strategy_params_container)
    layout.addWidget(group_strategy)

    # 回测设置
    group_settings = QtWidgets.QGroupBox("回测设置")
    layout_settings = QtWidgets.QVBoxLayout(group_settings)

    l_cash = QtWidgets.QHBoxLayout()
    l_cash.addWidget(QtWidgets.QLabel("初始资金:"))
    parent.bt_cash_input = QtWidgets.QDoubleSpinBox()
    parent.bt_cash_input.setRange(1000, 1e9)
    parent.bt_cash_input.setValue(config.DEFAULT_BACKTEST_PARAMS["initial_cash"])
    parent.bt_cash_input.setGroupSeparatorShown(True)
    l_cash.addWidget(parent.bt_cash_input)
    layout_settings.addLayout(l_cash)
    l_comm = QtWidgets.QHBoxLayout()
    l_comm.addWidget(QtWidgets.QLabel("手续费率:"))
    parent.bt_comm_input = QtWidgets.QDoubleSpinBox()
    parent.bt_comm_input.setRange(0, 0.1)
    parent.bt_comm_input.setDecimals(4)
    parent.bt_comm_input.setValue(config.DEFAULT_BACKTEST_PARAMS["commission_rate"])
    l_comm.addWidget(parent.bt_comm_input)
    layout_settings.addLayout(l_comm)

    l_date = QtWidgets.QHBoxLayout()
    parent.bt_start_date = QtWidgets.QDateEdit(calendarPopup=True)
    parent.bt_end_date = QtWidgets.QDateEdit(calendarPopup=True)
    min_date = parent.raw_df["Date"].min().date()
    max_date = parent.raw_df["Date"].max().date()
    parent.bt_start_date.setDateRange(min_date, max_date)
    parent.bt_start_date.setDate(min_date)
    parent.bt_end_date.setDateRange(min_date, max_date)
    parent.bt_end_date.setDate(max_date)
    l_date.addWidget(QtWidgets.QLabel("从:"))
    l_date.addWidget(parent.bt_start_date)
    l_date.addWidget(QtWidgets.QLabel("至:"))
    l_date.addWidget(parent.bt_end_date)
    layout_settings.addLayout(l_date)
    layout.addWidget(group_settings)

    # 控制与执行
    parent.bt_show_plot_check = QtWidgets.QCheckBox("显示净值曲线图", checked=True)
    layout.addWidget(parent.bt_show_plot_check)
    parent.bt_run_button = QtWidgets.QPushButton("🚀 运行回测")
    parent.bt_run_button.clicked.connect(parent.run_backtest)
    layout.addWidget(parent.bt_run_button)

    # 结果显示
    parent.bt_results_text = QtWidgets.QTextEdit()
    parent.bt_results_text.setReadOnly(True)
    parent.bt_results_text.setFont(QtGui.QFont("Courier New", 9))
    layout.addWidget(QtWidgets.QLabel("回测报告:"))
    layout.addWidget(parent.bt_results_text)

    parent.update_bt_strategy_params_ui()
    return page
