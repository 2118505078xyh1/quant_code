import pandas as pd
from typing import Union
from pathlib import Path


def generate_html_report(his_series: pd.Series, html_path: Union[Path, str], strategy_name: str, dict_all: dict):
    """结果生成html文件"""
    strategy_cagr = f'{dict_all.get("strategy_cagr", ""):.2%}'
    bench_cagr = f'{dict_all.get("bench_cagr", ""):.2%}'
    max_drawdown = f'{dict_all.get("strategy_max_dd", ""):.2%}'
    strategy_sharpe = f'{dict_all.get("strategy_sharpe", ""):.2f}'
    excess_sharpe = f'{dict_all.get("excess_sharpe", ""):.2f}'
    Alpha = f'{dict_all.get("alpha", ""):.2f}'
    calmar_ratio = f'{dict_all.get("strategy_calmar", ""):.2f}'
    pl_ratio = f'{dict_all.get("pl_ratio", ""):.2f}'
    win_ratio = f'{dict_all.get("win_ratio", ""):.2%}'
    html_content = f"""
    <html>
    <head>
        <meta charset="UTF-8">
        <title>回测报告</title>
        <style>
            body {{ font-family: Arial, sans-serif; padding: 20px; }}
            h1 {{ color: #2c3e50; }}
            table {{ border-collapse: collapse; width: 60%; margin-bottom: 30px; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: center; }}
            th {{ background-color: #3498db; color: white; }}
            .log {{ white-space: pre-wrap; background: #f5f5f5; padding: 10px; border: 1px solid #ddd; max-height: 300px; overflow-y: scroll; }}
        </style>
    </head>
    <body>
        <h1>策略回测报告{strategy_name}</h1>
        <table>
            <tr><th>指标</th><th>数值</th></tr>
            <tr><td>年化收益率(CAGR)</td><td>{strategy_cagr}</td></tr>
            <tr><td>基准年化收益率</td><td>{bench_cagr}</td></tr>
            <tr><td>最大回撤(Max Drawdown)</td><td>{max_drawdown}</td></tr>    
            <tr><td>夏普比率(Sharpe)</td><td>{strategy_sharpe}</td></tr>
            <tr><td>信息比率(IR)</td><td>{excess_sharpe}</td></tr>
            <tr><td>Alpha</td><td>{Alpha}</td></tr>
            <tr><td>卡玛比率(Calmar)</td><td>{calmar_ratio}</td></tr>
            <tr><td>盈亏比</td><td>{pl_ratio}</td></tr>  
            <tr><td>胜率</td><td>{win_ratio}</td></tr>
        </table>
        <h2>交易日志</h2>
        <div class="log">{'<br>'.join(his_series.to_numpy())}</div>
    </body>
    </html>
    """
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        print(f"回测报告已保存至html文件,位置 {html_path}")
