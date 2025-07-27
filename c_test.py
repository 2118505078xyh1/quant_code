import numpy as np
import cerebro_cpp

n = 100
open_arr = np.random.uniform(10, 20, size=n).tolist()
close_arr = np.random.uniform(10, 20, size=n).tolist()
pre_close_arr = np.random.uniform(10, 20, size=n).tolist()
buy_arr = [i % 10 == 0 for i in range(n)]
sell_arr = [i % 15 == 0 for i in range(n)]

res = cerebro_cpp.run_backtest(open_arr, close_arr, pre_close_arr, buy_arr, sell_arr, 100000.0, 0.001, 0.001)

print(res.state_arr[:10])
print(res.total_value_arr[-5:])
