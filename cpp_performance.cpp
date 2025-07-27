#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <cmath>
#include <vector>
#include <string>
#include <algorithm>
#include <numeric>
#include <map>

namespace py = pybind11;

std::map<std::string, double> calculate_metrics_cpp(
    const std::vector<double> &total_values,
    const std::vector<double> &bench_values,
    const std::vector<double> &net_pnls,
    const std::vector<std::string> &states,
    int start_value,
    double risk_free_rate_annual = 0.0)
{
    size_t n = total_values.size();
    if (n < 2)
    {
        return {};
    }

    double end_value = total_values.back();
    double total_return = (end_value / start_value) - 1.0;

    double num_years = n / 252.0; // 假设每天都有交易，按252个交易日一年计算
    double cagr = std::pow(1 + total_return, 1.0 / num_years) - 1.0;

    double bench_return = (bench_values.back() / start_value) - 1.0;
    double bench_cagr = std::pow(1 + bench_return, 1.0 / num_years) - 1.0;

    // --- 最大回撤 ---
    std::vector<double> rolling_max(n);
    rolling_max[0] = total_values[0];
    for (size_t i = 1; i < n; ++i)
    {
        rolling_max[i] = std::max(rolling_max[i - 1], total_values[i]);
    }

    double max_drawdown = 0.0;
    for (size_t i = 0; i < n; ++i)
    {
        double dd = (total_values[i] - rolling_max[i]) / rolling_max[i];
        if (dd < max_drawdown)
            max_drawdown = dd;
    }

    // --- 日收益率 ---
    std::vector<double> daily_returns;
    for (size_t i = 1; i < n; ++i)
    {
        daily_returns.push_back(total_values[i] / total_values[i - 1] - 1.0);
    }

    double avg_daily_return = std::accumulate(daily_returns.begin(), daily_returns.end(), 0.0) / daily_returns.size();

    double std_dev = 0.0;
    for (double r : daily_returns)
    {
        std_dev += (r - avg_daily_return) * (r - avg_daily_return);
    }
    std_dev = std::sqrt(std_dev / (daily_returns.size() - 1 + 1e-10));

    double risk_free_daily = std::pow(1 + risk_free_rate_annual, 1.0 / 252.0) - 1.0;
    double sharpe = (avg_daily_return - risk_free_daily) / (std_dev + 1e-10) * std::sqrt(252.0);

    // --- 交易统计 ---
    std::vector<double> profits, losses;
    for (size_t i = 0; i < net_pnls.size(); ++i)
    {
        if (states[i] == "Sell" || states[i] == "Hold_last")
        {
            if (net_pnls[i] > 0)
                profits.push_back(net_pnls[i]);
            else if (net_pnls[i] < 0)
                losses.push_back(net_pnls[i]);
        }
    }

    double avg_profit = profits.empty() ? 0.0 : std::accumulate(profits.begin(), profits.end(), 0.0) / profits.size();
    double avg_loss = losses.empty() ? 0.0 : std::accumulate(losses.begin(), losses.end(), 0.0) / losses.size();
    double pl_ratio = (avg_loss != 0.0) ? std::abs(avg_profit / avg_loss) : 0.0;

    int num_trades = static_cast<int>(profits.size() + losses.size());
    double win_ratio = (num_trades > 0) ? (double)profits.size() / num_trades : 0.0;
    double trade_frequency = (num_years > 0) ? num_trades / num_years : 0.0;

    // --- Calmar ---
    double calmar = cagr / (std::abs(max_drawdown) + 1e-10);

    return {
        {"total_return", total_return},
        {"cagr", cagr},
        {"benchmark_return", bench_return},
        {"benchmark_cagr", bench_cagr},
        {"max_drawdown", max_drawdown},
        {"sharpe_ratio", sharpe},
        {"calmar_ratio", calmar},
        {"pl_ratio", pl_ratio},
        {"win_ratio", win_ratio},
        {"num_trades", static_cast<double>(num_trades)},
        {"trade_frequency", trade_frequency},
        {"start_value", static_cast<double>(start_value)},
        {"end_value", end_value},
        {"duration_years", num_years}};
}

PYBIND11_MODULE(cpp_performance, m)
{
    m.def("calculate_metrics_cpp", &calculate_metrics_cpp, "性能指标计算函数");
}
