#include <vector>
#include <cmath>
#include <pybind11/pybind11.h>
#include <pybind11/numpy.h>
#include <pybind11/stl.h>

namespace py = pybind11;

struct BacktestResult
{
    std::vector<int> state_arr;
    std::vector<double> hold_position_arr;
    std::vector<double> comm_arr;
    std::vector<double> buy_cost_arr;
    std::vector<double> hold_cost_arr;
    std::vector<double> cash_arr;
    std::vector<double> gross_pnl_arr;
    std::vector<double> net_pnl_arr;
    std::vector<double> hold_value_arr;
    std::vector<double> total_value_arr;
};

BacktestResult run_backtest(
    const std::vector<double> &open_arr,
    const std::vector<double> &close_arr,
    const std::vector<double> &pre_close_arr,
    const std::vector<bool> &buy_arr,
    const std::vector<bool> &sell_arr,
    double init_cash,
    double buy_comm,
    double sell_comm)
{
    int n = open_arr.size();
    double cash = init_cash;
    int hold_pos = 0;
    double buy_price_recent = 0.0;
    double last_buy_comm = 0.0;
    double hold_cost = 0.0;
    double buy_cost = 0.0;

    BacktestResult result;
    result.state_arr.resize(n, 0);
    result.hold_position_arr.resize(n, 0.0);
    result.comm_arr.resize(n, 0.0);
    result.buy_cost_arr.resize(n, 0.0);
    result.hold_cost_arr.resize(n, 0.0);
    result.cash_arr.resize(n, 0.0);
    result.gross_pnl_arr.resize(n, 0.0);
    result.net_pnl_arr.resize(n, 0.0);
    result.hold_value_arr.resize(n, 0.0);
    result.total_value_arr.resize(n, 0.0);

    for (int i = 0; i < n; ++i)
    {
        double comm = 0.0, gross_pnl = 0.0, net_pnl = 0.0;
        int state = 0;

        if (buy_arr[i] && hold_pos == 0)
        {
            double used_buy_price = pre_close_arr[i];
            double buy_price = open_arr[i];
            int buy_size = static_cast<int>((cash * 0.98) / (used_buy_price * 100)) * 100;
            comm = buy_price * buy_size * buy_comm;
            buy_cost = buy_price * buy_size;
            hold_cost = buy_cost + comm;

            if (buy_size > 0 && cash >= hold_cost)
            {
                cash -= hold_cost;
                hold_pos = buy_size;
                buy_price_recent = buy_price;
                last_buy_comm = comm;
                state = 1;
            }
            else
            {
                comm = 0.0;
                buy_cost = 0.0;
                hold_cost = 0.0;
            }
        }
        else if (sell_arr[i] && hold_pos > 0)
        {
            double sell_price = open_arr[i];
            comm = hold_pos * sell_price * sell_comm;
            cash += hold_pos * sell_price - comm;
            gross_pnl = (sell_price - buy_price_recent) * hold_pos;
            net_pnl = gross_pnl - last_buy_comm - comm;
            hold_pos = 0;
            last_buy_comm = 0.0;
            state = 2;
        }
        else if (i == n - 1 && hold_pos > 0)
        {
            double close_last = close_arr[i];
            gross_pnl = (close_last - buy_price_recent) * hold_pos;
            net_pnl = gross_pnl - buy_price_recent * hold_pos * buy_comm;
            state = 3;
        }

        double hold_value = hold_pos * close_arr[i];
        double total_value = cash + hold_value;

        result.state_arr[i] = state;
        result.hold_position_arr[i] = hold_pos;
        result.comm_arr[i] = comm;
        result.buy_cost_arr[i] = buy_cost;
        result.hold_cost_arr[i] = hold_cost;
        result.cash_arr[i] = cash;
        result.gross_pnl_arr[i] = gross_pnl;
        result.net_pnl_arr[i] = net_pnl;
        result.hold_value_arr[i] = hold_value;
        result.total_value_arr[i] = total_value;
    }

    return result;
}

// Python绑定
PYBIND11_MODULE(cpp_cerebro, m)
{
    py::class_<BacktestResult>(m, "BacktestResult")
        .def_readonly("state_arr", &BacktestResult::state_arr)
        .def_readonly("hold_position_arr", &BacktestResult::hold_position_arr)
        .def_readonly("comm_arr", &BacktestResult::comm_arr)
        .def_readonly("buy_cost_arr", &BacktestResult::buy_cost_arr)
        .def_readonly("hold_cost_arr", &BacktestResult::hold_cost_arr)
        .def_readonly("cash_arr", &BacktestResult::cash_arr)
        .def_readonly("gross_pnl_arr", &BacktestResult::gross_pnl_arr)
        .def_readonly("net_pnl_arr", &BacktestResult::net_pnl_arr)
        .def_readonly("hold_value_arr", &BacktestResult::hold_value_arr)
        .def_readonly("total_value_arr", &BacktestResult::total_value_arr);

    m.def("run_backtest", &run_backtest, "High performance backtest engine");
}
