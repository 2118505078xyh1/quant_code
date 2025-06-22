import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import time
import os
class Cerebro:
    def __init__(self,df,start_date,end_date,logtxt_path,html_path,time_init, strategy_params={},isdraw=True, cash=1000000, commission=0.0002):
        self.init_df=df
        self.start_date = start_date
        self.end_date = end_date 
        self.log_path=logtxt_path
        self.html_path=html_path
        self.init_time=time_init
        self.strategy_params = strategy_params # 存储策略参数字典，例如 {'maperiod': 30} 
        self.isdraw=isdraw
        self.init_cash = cash
        self.init_comm = commission  
        self.cash = cash      
        self.position = 0
        self.first_position = 0 
        self.first_cash = 0 
        self.first_index=0
        self.pl_list=[]
        self.value=0
        self.history = []
        self.value_curve = []
    def _prepare_data(self):
        """回测前，使用外部传入的参数计算指标。"""
        # 从参数字典中获取均线周期
        short_maperiod = self.strategy_params.get('short_maperiod', 5) # 默认值为5 
        long_maperiod = self.strategy_params.get('long_maperiod', 20) # 默认值为20       
        # 使用 rolling 是 Pandas 中最高效的计算移动平均线的方法
        self.init_df['short_ma'] = self.init_df['close'].rolling(window=short_maperiod).mean() 
        self.init_df['long_ma'] = self.init_df['close'].rolling(window=long_maperiod).mean() 
        self.init_df['signal']=0
        buy_condition  = ((self.init_df['short_ma']>self.init_df['long_ma']).shift(1)).fillna(0).astype(bool)
        sell_condition  = (self.init_df['short_ma']<self.init_df['long_ma']).shift(1).fillna(0).astype(bool)
        self.init_df.loc[buy_condition,'signal']=1
        self.init_df.loc[sell_condition,'signal']=-1
        self.init_df['pre_close']=self.init_df['close'].shift(1)
        self.df=self.init_df[self.start_date:self.end_date].copy()
        self.df.reset_index(inplace=True)
        self.dates = self.df['date'].tolist()
        self.opens = self.df['open'].to_numpy()
        self.closes = self.df['close'].to_numpy()
        self.pre_closes = self.df['pre_close'].to_numpy()
        self.indicators=self.df['signal'].to_numpy()
        cond = (self.df['signal'] > 0).fillna(False).astype(bool)
        self.start_index = self.df.loc[cond].first_valid_index() or 0
    def _execute_buy(self,i,buy_size):
        date=self.dates[i].date()
        close = self.closes[i]
        buy_price = self.opens[i]                
        buy_comm = buy_price * buy_size * self.init_comm 
        cost= buy_price * buy_size + buy_comm
        if close <= 0 or buy_price<=0 or buy_size <= 0 : return # 避免错误  
        if self.cash<cost:
           self.history.append(f"{date}: 交易失败, 现金{self.cash:.2f}不足,少于交易金额 {cost:.2f}")
           return
        self.buy_price=buy_price
        self.cash -= cost    
        self.value+=buy_price*close+self.cash
        self.position+=buy_size
        if self.first_position == 0 :
            self.first_position = self.position
            self.first_cash = round(self.cash,5) 
        self.history.append(f"{date}: buy {self.position}股@ { self.buy_price:.2f}价格, 手续费 {buy_comm:.2f}, 收盘后净值 {self.value:.2f}")
    def _execute_sell(self, i):
        date=self.dates[i].date()
        sell_price = self.opens[i]
        if  self.position == 0 or sell_price <= 0: return # 避免错误
        sell_comm = self.position * sell_price * self.init_comm     
        self.cash += (self.position*sell_price - sell_comm)
        self.value=self.cash
        pnl =(sell_price-self.buy_price)*self.position
        pnlcomm=(sell_price-self.buy_price)*self.position-(self.buy_price+sell_price)*self.position*self.init_comm
        self.pl_list.append(pnlcomm)
        self.history.append(f"{date}: sell {self.position}股@ {sell_price:.2f}价格, 手续费 {sell_comm:.2f}, 清仓后净值 {self.value:.2f}\n{date}:毛盈亏 {pnl:.2f},净盈亏 {pnlcomm:.2f}")
        self.position = 0       
    def run(self):
        self._prepare_data()          
        for i in range(self.start_index, len(self.df)):
            prev_close = self.pre_closes[i]
            signal=self.indicators[i]            
            if signal == 1 and self.position==0 : 
                buy_size = int((self.cash * 0.98) / prev_close) 
                self._execute_buy(i,buy_size)     
            elif signal == -1 and self.position!=0:
                self._execute_sell(i)
            if self.first_position:
                bench_value = self.first_cash + self.first_position * self.closes[i]
                current_value = self.cash + self.position * self.closes[i]
                self.value_curve.append((self.dates[i], current_value ,bench_value))       
            if i==len(self.df)-1:
                date=self.dates[i].date()
                pnlcomm_last=(self.closes[i]-self.buy_price)*self.position-self.buy_price*self.position*self.init_comm
                self.pl_list.append(pnlcomm_last)
                self.history.append(f"{date}: 持有 {self.position}股@ {self.closes[i]:.2f}价格, 净盈亏 {pnlcomm_last:.2f} 期末总资金 {current_value:.2f}")
        self.print_results()
        self.plot_results()
        self.generate_html_report()
    def print_results(self):
        """打印最终的回测结果和性能指标"""
        value_df = pd.DataFrame(self.value_curve, columns=['date','value','bench_value'])
        value_df.set_index('date', inplace=True)  
        end_value = value_df['value'].iloc[-1]
        end_bench_value=value_df['bench_value'].iloc[-1]
        pnl_comm=end_value-self.init_cash 
        num_days = (value_df.index[-1] - value_df.index[0]).days
        num_years = num_days / 365.25
        total_return = (end_value/ self.init_cash) - 1 
        self.cagr = ((1 + total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0
        bench_total_return = (end_bench_value/ self.init_cash) - 1 
        bench_cagr = ((1 + bench_total_return) ** (1 / num_years)) - 1 if num_years > 0 else 0
        excess_cagr=self.cagr-bench_cagr
        rolling_max = value_df['value'].cummax()
        drawdown = (value_df['value'] - rolling_max) / rolling_max
        self.max_dd = drawdown.min()
        daily_returns = value_df['value'].pct_change().dropna()
        self.sharpe = ((daily_returns.mean())/ daily_returns.std()) * np.sqrt(252) if daily_returns.std() != 0 else 0
        self.calmar = -self.cagr/self.max_dd if self.max_dd!=0 else 0
        trades_time=len(self.pl_list)
        p_list=[]
        l_list=[]
        for _ in self.pl_list:
            if _>0:
                p_list.append(_)
            elif _<0:
                l_list.append(_)
        self.win_ratio=len(p_list)/trades_time if trades_time!=0 else 0      
        average_l  = -sum(l_list)/len(l_list)if len(l_list)!=0 else 0  
        self.pl_ratio=((sum(p_list)/len(p_list) if len(p_list)!=0 else 0 )/average_l) if average_l!=0 else 0
        trade_frequency=trades_time/num_years # 交易频率(Trade Frequency)
        diff_t=time.time()-self.init_time 
        if not self.value_curve or not self.log_path :
            return    
        print(f"\n{'='*20}回测结果及分析{'='*20}")
        print(f"策略: {(self.strategy_params.get('short_maperiod', 'N/A'),self.strategy_params.get('long_maperiod', 'N/A'))}日DMA均线")
        print(f"回测周期: {value_df.index[0].strftime('%Y-%m-%d')} --- {value_df.index[-1].strftime('%Y-%m-%d')}")
        print(f"初始总资金: {self.init_cash:.2f}\t\t最终总资金: {end_value:.2f}")
        print(f"净盈亏: {pnl_comm:.2f}\t\t回测用时: {diff_t:.2f}s")
        print(f"总收益率: {total_return:.2%}\t\t年化复合增长率(CAGR): {self.cagr:.2%}")
        print(f"基准总收益率: {bench_total_return:.2%}\t\t基准年化复合增长率: {bench_cagr:.2%}")
        print(f"超额年化收益率: {excess_cagr:.2%}\t\t最大回撤(max_dd): {self.max_dd:.2%}")
        print(f"年化夏普比率(sharpe): {self.sharpe:.2f}\t卡玛比率(calmar): {self.calmar:.2f}")
        print(f"盈亏比(pl_ratio): {self.pl_ratio:.2f}\t\t胜率(win_ratio): {self.win_ratio:.2%}") 
        print(f"交易次数: {trades_time}\t\t\t交易频率: {trade_frequency:.2f}次")   
        with open(self.log_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(self.history))
            print(f"交易历史已保存至 {self.log_path}")
    def plot_results(self):
        """绘制净值曲线和回撤"""   
        if not self.value_curve:
            return
        plt.style.use('seaborn-v0_8-whitegrid')
        try:
            plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
        except:
            plt.rcParams["font.sans-serif"] = ["SimHei"]
        plt.rcParams["axes.unicode_minus"] = False
        value_df = pd.DataFrame(self.value_curve, columns=['date','value','bench_value'])
        value_df.set_index(pd.to_datetime(value_df['date']), inplace=True) 
        rolling_max = value_df['value'].cummax()
        drawdown = (value_df['value'] - rolling_max) / rolling_max    
        fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(10, 6), gridspec_kw={'height_ratios': [5, 1]})      
        ax1.plot(value_df.index, value_df['value'], label='策略净值', color='red')
        ax1.plot(value_df.index, value_df['bench_value'], label='基准净值', color='b')
        ax1.set_title(f"策略资产净值曲线 (MA={(self.strategy_params.get('short_maperiod', 'N/A'),self.strategy_params.get('long_maperiod', 'N/A'))})", fontsize=16)
        ax1.set_ylabel('资产净值')
        ax1.legend()
        ax2.fill_between(drawdown.index, drawdown, 0, color='indianred', alpha=0.5)
        ax2.set_title('回撤曲线', fontsize=16)
        ax2.set_ylabel('回撤比例')
        ax2.set_xlabel('日期')
        ax2.yaxis.set_major_formatter(plt.FuncFormatter('{:.0%}'.format))
        plt.tight_layout()  
        if  self.isdraw:    
            plt.show()
    def generate_html_report(self):
        if not self.html_path:return
        logs = self.history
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
            <h1>策略回测报告</h1>
            <table>
                <tr><th>指标</th><th>数值</th></tr>
                <tr><td>年化收益率 (CAGR)</td><td>{self.cagr}</td></tr>
                <tr><td>最大回撤(Max Drawdown)</td><td>{self.max_dd:.2%}</td></tr>    
                <tr><td>夏普比率(Sharpe)</td><td>{self.sharpe:.2f}</td></tr>
                <tr><td>卡玛比率(Calmar)</td><td>{self.calmar:.2f}</td></tr>
                <tr><td>盈亏比</td><td>{self.pl_ratio:.2f}</td></tr>  
                <tr><td>胜率</td><td>{self.win_ratio:.2%}</td></tr>
            </table>
            <h2>交易日志</h2>
            <div class="log">{'<br>'.join(logs)}</div>
        </body>
        </html>
        """
        with open(self.html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        print(f"回测报告已保存到: {self.html_path}")

# --- 主程序入口 ---
if __name__ == '__main__':
    time_init=time.time()
    csv_file = './股指/纳斯达克-19910812-20250606.csv'
    csv_file = './股指/上证指数-19901219-20250609.csv'
    csv_file = './stock/601898.csv'
    df = pd.read_csv(csv_file, parse_dates=['date'], index_col='date')
    DATA_ROOT = '<data_root>/stock_data_parquet/'                  
    df = pd.read_parquet(DATA_ROOT,engine='pyarrow',filters=[('code', '==', '601898')],)
    df.set_index('date',inplace=True)
    df.sort_index(inplace=True)
  
    start_date = pd.to_datetime("2015-01-01")
    end_date = pd.to_datetime("2027-01-01")
    file_path=__file__
   
    file_dir=os.path.dirname(file_path)
    log_path=file_dir+'/2.2DMAlog2.txt'
    # html_path=file_dir+'/2.2DMAlog2.html'
    # log_path=''
    html_path=''
    initial_cash = 1000000
    commission_rate = 0.0003  
    isdraw=False
    # *定义策略参数字典
    # 向 Cerebro 传递策略类和参数字典
    strategy_params = {'short_maperiod': 2,'long_maperiod': 23}
    cerebro = Cerebro(df,start_date,end_date,log_path,html_path,time_init,
                        strategy_params=strategy_params,
                        isdraw=isdraw,
                        cash=initial_cash, 
                    commission=commission_rate,)
    cerebro.run() 

    # 循环测试不同的均线周期
    # for period in [10, 20, 30, 50, 60]:
    #     print(f"\n\n{'='*20} 测试均线周期: {period} {'='*20}")     
    #     strategy_params = {'maperiod': period}      
    #     cerebro = Cerebro(main_df, 
    #                       strategy_class=SimpleMAStrategy, 
    #                       strategy_params=strategy_params,
    #                       cash=initial_cash, 
    #                   commission=commission_rate,draw=False)
    #     cerebro.run()

    from joblib import Parallel, delayed
    time_mul=time.time()

    def run_dma_period(short_period, long_period, df, start_date, end_date, cash, comm):
        strategy_params = {'short_maperiod': short_period, 'long_maperiod': long_period}
        cerebro = Cerebro(df.copy(), start_date, end_date, '', '', time.time(),
                        strategy_params=strategy_params,
                        isdraw=False,
                        cash=cash,
                        commission=comm)
        cerebro.run()
        return {
            'short': short_period,
            'long': long_period,
            'cagr': cerebro.cagr,  # 你可以返回score_strategy()得分也行
            'sharpe': cerebro.sharpe,
            'calmar': cerebro.calmar
        }
    
    short_list = [2, 5, 10,15]
    long_list = [20, 30, 60]
    param_grid = [(s, l) for s in short_list for l in long_list if s < l]
    results = Parallel(n_jobs=-1)(delayed(run_dma_period)(s, l, df, start_date, end_date, initial_cash, commission_rate)
                                for s, l in param_grid)
    result_df = pd.DataFrame(results).sort_values(by='sharpe', ascending=False)
    print(result_df,'\n',f'用时{time.time()-time_mul:.2f}s')