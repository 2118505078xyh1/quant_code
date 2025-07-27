#include "CerebroEngine.hpp"
#include <iostream>
#include <cmath>

CerebroEngine::CerebroEngine(double initial_cash, double commission_rate)
    : initial_cash(initial_cash), cash(initial_cash), commission_rate(commission_rate), current_day_index(0) {}

void CerebroEngine::set_strategy(StrategyInterface *strategy_ptr)
{
    strategy = strategy_ptr;
}

void CerebroEngine::add_data(const std::vector<PriceData> &data_vec)
{
    data = data_vec;
}

void CerebroEngine::run()
{
    size_t n = data.size();
    for (current_day_index = 0; current_day_index < n; ++current_day_index)
    {
        const auto &today = data[current_day_index];
        double price = today.close;

        strategy->on_data(this);

        double hold_value = price * shares;
        double total_value = cash + hold_value;
        double buy_cost = buy_costs[current_day_index];
        double hold_cost = hold_costs[current_day_index];

        records.emplace_back(
            DailyRecord{today.date, cash, hold_value, total_value, buy_cost, hold_cost});
    }
}

const PriceData &CerebroEngine::get_today_data() const
{
    return data[current_day_index];
}

void CerebroEngine::buy(double pct)
{
    double price = get_today_data().close;
    double cost = cash * pct;
    if (cost <= 0 || price <= 0)
        return;

    double shares_to_buy = cost / price;
    double commission = cost * commission_rate;

    cash -= cost + commission;
    shares += shares_to_buy;

    buy_costs.push_back(cost);
    hold_costs.push_back(0.0);
}

void CerebroEngine::sell(double pct)
{
    double price = get_today_data().close;
    double hold_value = shares * price;
    double sell_value = hold_value * pct;

    if (sell_value <= 0 || price <= 0)
        return;

    double shares_to_sell = sell_value / price;
    if (shares_to_sell > shares)
        shares_to_sell = shares;

    double actual_sell = shares_to_sell * price;
    double commission = actual_sell * commission_rate;

    cash += actual_sell - commission;
    shares -= shares_to_sell;

    buy_costs.push_back(0.0);
    hold_costs.push_back(hold_value * pct);
}

const std::vector<DailyRecord> &CerebroEngine::get_records() const
{
    return records;
}
