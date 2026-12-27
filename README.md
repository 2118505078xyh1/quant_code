# quant_code — A 股量化研究工具（早期自用版）

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

一个面向 **A 股** 的个人量化研究代码库，覆盖从数据抓取到策略评估的完整研究流程：
**行情 / 财务数据抓取 → DuckDB 存储 → 因子计算与 IC / IR 评价 → 策略回测 → 绩效归因 → 报告与可视化 → 桌面看盘界面**。

研究工作以 **日线** 为主，同时在脚本中保留了小时、周、月、年等不同时间尺度的实验。

> ⚠️ 本项目仅用于个人量化研究与学习，**不构成任何投资建议**。历史回测不代表未来收益，据此交易风险自负。

## 功能总览

| 模块 | 目录 | 说明 |
|---|---|---|
| 数据抓取 | `clawler/`、`stock_gain/` | 基于 akshare / 新浪 / 东方财富 / 腾讯 / 同花顺的行情、财务、ETF、指数数据抓取，含**异步 + 多线程**示例；增量更新日线（`stock_gain/update_daily_data.py`） |
| 数据存储 | `easy_duckdb/`、`path_all.py` | DuckDB（`quant_data.duckdb`）+ parquet 分区；大表创建与读取、财务数据读取、行情去重与校验 |
| 股票池与选股 | `stock_chose/` | 沪深 300 / 500 / 1000 等指数成分与全市场代码；按 PE / PB / 市值 / 价格等条件初筛，输出候选股票池 CSV |
| 因子计算 | `strategy_factors/`、`factor_calculation/` | 技术、量价、财务、多因子；C++（pybind11）实现的批量因子 / IC 计算（`factor_ic_part1~3.cpp`、`part0.cpp`、`part4.cpp`） |
| 因子评价 | `strategy_factors/info_coefficient.py`、`info_ratio.py` | IC 序列、IC 均值 / IR / IC_IR 评分；分组回测与信息比率 |
| 策略与回测 | `core/`、`strategy_engine/`、`strategy/`、`backtesting_engine.py` | 事件驱动回测框架（参考 backtrader 的 `Cerebro` 风格）；内置 SMA / DMA / 多因子 / 海龟等策略及参数优化示例；`CerebroEngine.cpp`、`cpp_cerebro.cpp` 为 C++ 加速版引擎 |
| 绩效评估 | `strategy_metrics/` | 年化收益、夏普、卡玛、最大回撤、Alpha、Beta、胜率、盈亏比等；含纯 Python / C++ / GPU / 多进程实现 |
| 报告与绘图 | `strategy_report/`、`draw/` | HTML 回测报告、日志、策略净值绘图 |
| 桌面 GUI | `ui/`、`main.py`、`stock_chart_app.py` | PyQt6 + pyqtgraph 看盘界面：K 线、SMA / BOLL / 唐奇安通道、成交量、MACD / RSI / KDJ / CCI / ATR 等副图指标，以及均线策略回测面板 |

## 目录结构

```
quant_code/
├── main.py                     # 桌面看盘界面入口（PyQt6 + pyqtgraph）
├── clawler/                    # 行情 / 财务 / ETF / 指数抓取（多数据源）
│   ├── easy_stock/             #   新浪、akshare、东财、腾讯 单源实现
│   ├── easy_finance/           #   财务三表：akshare / 新浪 / 同花顺 / 东财
│   ├── data_daily-k.py         #   日线抓取（异步 + 线程池）
│   ├── data_finance.py         #   财务抓取
│   └── duckdb_update.py        #   抓取结果写入 DuckDB
├── stock_gain/                 # 日线增量更新、重下、去重、格式修复
├── easy_duckdb/                # DuckDB 建表 / 大表 / 财务读取
├── stock_chose/                # 指数成分、条件选股、因子大全
├── strategy_factors/           # 因子与 IC/IR 评价 + C++ 加速
├── factor_calculation/         # 正向 / 反向因子实验
├── strategy/                   # SMA / DMA / 多因子 / 海龟 策略实现与优化
│   ├── SMA_strategy/
│   ├── DMA_strategy/
│   └── Multi_Factors_strategy/
├── strategy_engine/            # 事件驱动回测引擎（Cerebro）
├── core/                       # 旧版回测 / 数据处理器 / 策略基类
├── backtesting_engine.py       # 单文件策略回测示例
├── strategy_metrics/           # 绩效指标、评分、C++/GPU/多进程版本
├── strategy_report/            # HTML 报告 / 日志 / 绘图
├── ui/                         # PyQt6 看盘界面（K 线 + 指标 + 回测）
├── draw/                       # 绘图示例
├── path_all.py                 # 默认数据路径（项目同级 ../data）
├── config.py                   # 图表与回测默认参数
├── pyproject.toml              # black / isort / mypy / pytest 配置
├── requirement.txt             # 环境依赖清单（pip freeze 导出）
└── setup.py                    # cpp_performance 的 pybind11 扩展构建
```

## 环境与依赖

- **Python ≥ 3.10**（项目以 Windows + conda 环境开发；预编译的 `.pyd` 为 CPython 3.13 / win_amd64）
- 核心依赖：`pandas`、`numpy`、`duckdb`、`pyarrow`、`akshare`、`requests`、`beautifulsoup4`、`lxml`、`mini-racer`、`matplotlib`、`pyqtgraph`、`PyQt6`
- 可选 / 实验性：`backtrader`、`tushare`、`vnpy` 系列、`ta-lib`、`scikit-learn`、`scipy`、`statsmodels`

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

pip install pandas numpy duckdb pyarrow akshare requests beautifulsoup4 lxml mini-racer matplotlib pyqtgraph PyQt6
# 或直接安装完整清单（requirement.txt 是整机 pip freeze 导出，包含较多实验性包，按需裁剪）
pip install -r requirement.txt
```

## 数据准备

默认数据目录定义在 `path_all.py`：

```
<项目上级目录>/data/
├── quant_data.duckdb          # DuckDB 主库
├── stocks_data/               # 股票日线 parquet 分区
└── stocks_data_finance/       # 财务数据 parquet 分区
```

可写环境变量或直接修改 `path_all.py` / `clawler/path_local_clawler.py` 切换数据根目录。

### 数据表字段

**日线行情（18 列）**：`date`、`code`、`open`、`close`、`high`、`low`、`pre_close`、`hfq_open`、`hfq_close`、`hfq_high`、`hfq_low`、`volume`、`value`、`turnover`、`amplitude`、`pct_change`、`chg`、`outstanding_shares`、`outstanding_market`

**财务指标（24 列）**：`report_date`、`report_code`、`营业总收入`、`营业成本`、`营业总收入增长率`、`净利润`、`扣非净利润`、`归母净利润`、`归属母公司净利润增长率`、`股东权益合计(净资产)`、`经营现金流量净额`、`基本每股收益`、`每股净资产`、`每股现金流`、`每股资本公积金`、`每股盈余公积金`、`每股公积金`、`每股未分配利润`、`每股经营现金流`、`毛利率`、`销售净利率`、`净资产收益率(ROE)`、`总资产报酬率(ROA)`、`资产负债率`

### 常用入口

```bash
python clawler/data_daily-k.py         # 抓取 / 更新日线
python clawler/data_finance.py         # 抓取财务数据
python stock_gain/update_daily_data.py # 稳健增量更新日线（原子写入 + 校验）
```

> 抓取脚本依赖第三方公开数据源，接口和字段可能随数据源调整而变化；网络相关脚本默认使用公开行情接口，不需要账号或密钥。

## 快速开始

### 1. 桌面看盘界面

```bash
python main.py
```

默认读取项目下 `stock/601898.csv`（不存在时自动生成模拟数据，便于直接体验）。界面提供 K 线、SMA / BOLL / 唐奇安通道、成交量、MACD / RSI / KDJ / CCI / ATR 等指标，以及基于 `core.backtesting.Cerebro` 的均线策略回测。

### 2. 因子与 IC / IR 评价

```python
import pandas as pd
from strategy_factors.info_coefficient import calc_factor_ic

df = pd.read_parquet("../data/stocks_data")   # 含 date / code / close / hfq_close 等列
result = calc_factor_ic(df, "factor_col", freq=20)
```

`strategy_factors/factor_ic_part1~3.cpp` 是 pybind11 加速版本，编译方式见 `strategy_factors/编译命令.md`。

### 3. 事件驱动回测

```python
from strategy_engine.cerebro import Cerebro
from strategy.DMA_strategy.DMA_3_0 import Engine

# 策略类实现 generate_signal() -> DataFrame 信号列；
# 在 Cerebro 中 add_strategy 后 run 即可得到净值、交易明细与绩效
```

`strategy/SMA_strategy/`、`strategy/DMA_strategy/`、`strategy/Multi_Factors_strategy/` 下每个脚本末尾都带有 `if __name__ == "__main__":` 的可运行示例。

### 4. C++ 扩展

```bash
# cpp_performance 扩展
python setup.py build_ext --inplace

# 其它 C++ 因子 / 引擎按文件头注释用 g++ + pybind11 编译：
#   g++ -O3 -Wall -std=c++17 -shared -DMS_WIN64 xxx.cpp -o xxx.pyd $(python -m pybind11 --includes)
```

## 说明与已知限制

- 本项目是**个人研究脚本的集合**，入口较多、命名偏实验性，模块之间不是严格的包依赖关系；请按需阅读和复用。
- 数据目录默认取仓库同级的 `data/`（见 `path_all.py` 与各脚本内的 `_DATA_ROOT`），换机器时把数据放到同级 `data/` 或修改对应路径即可。
- 构建产物（`.pyd` / `.exe` / `.obj` / `__pycache__` 等）不再纳入版本管理；C++ 扩展需按上文说明在本机重新编译。
- 尚未提供完善的自动化测试与命令行统一入口。
- 部分子目录（如 `clawler/easy_stock/`、`strategy/`）中不同版本的脚本功能有所重叠，保留用于对照实验。

## 后续方向

- 统一数据更新与回测入口，补齐自动化测试
- 完善因子看板与实盘 / 模拟交易接口
- 完善文档与使用示例，方便按需复用各模块

## 许可证

本项目以 **GNU General Public License v3.0（GPL-3.0）** 发布，详见 [`LICENSE`](LICENSE)。
你可以自由使用、修改、分发，但衍生作品必须以相同许可证开源。
