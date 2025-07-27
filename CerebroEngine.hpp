// CerebroEngine.hpp
#pragma once
#include <vector>
#include <string>
#include <unordered_map>
#include <memory>

struct Bar
{
    std::string date;
    double open;
    double close;
    double pre_close;
    bool buy;
    bool sell;
};

struct DailyResult
{
    std::string date;
    std::string state;
    int hold_position = 0;
    double comm = 0;
    double buy_cost = 0;
    double hold_cost = 0;
    double cash = 0;
    double hold_value = 0;
    double gross_pnl = 0;
    double net_pnl = 0;
    double total_value = 0;
};

class CerebroEngine
{
public:
    void add_cash_and_comm(double cash, double buy_comm, double sell_comm);
    void add_data(std::vector<Bar> &data);
    void run();
    const std::vector<DailyResult> &get_results() const;

private:
    double init_cash = 0;
    double cash = 0;
    double buy_comm_rate = 0;
    double sell_comm_rate = 0;
    double buy_price_recent = 0;
    int hold_position = 0;

    std::vector<Bar> bars;
    std::vector<DailyResult> results;

    void record_daily(const Bar &bar, const std::string &state, double comm, double buy_cost, double hold_cost, double g_pnl, double n_pnl);
    bool execute_buy(double price, int size, double &comm, double &buy_cost, double &hold_cost);
    void execute_sell(double price, double &comm, double &g_pnl, double &n_pnl);
};
