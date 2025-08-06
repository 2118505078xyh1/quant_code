// factor_ic_part4.cpp
#include <iostream>
#include <vector>
#include <map>
#include <cmath>
#include <numeric>
#include <string>
#include <algorithm>
#include "factor_ic_part2.cpp" // 包含 Row, get_data, get_movement, ic_series
#include "factor_ic_part3.cpp" // 包含 mean, stdev, ic_score

using namespace std;

// ========= 子区间切分 =========
vector<pair<string, string>> split_periods(const vector<Row> &data, int year_len)
{
    vector<int> years;
    for (auto &r : data)
    {
        int y = stoi(r.date.substr(0, 4));
        years.push_back(y);
    }
    sort(years.begin(), years.end());
    years.erase(unique(years.begin(), years.end()), years.end());

    vector<pair<string, string>> periods;
    for (size_t i = 0; i < years.size(); i += year_len)
    {
        int y1 = years[i];
        int y2 = years[min(i + year_len - 1, years.size() - 1)];
        periods.push_back({to_string(y1) + "-01-01", to_string(y2) + "-12-31"});
    }
    return periods;
}

// ========= 主入口函数 =========
void calc_factor_ic(const vector<Row> &data, int freq = 20, int year_len = 0)
{
    // 整体
    auto ics = ic_series(data, freq);

    vector<double> vals;
    for (auto &kv : ics)
        vals.push_back(kv.second);

    double ic_mean = mean(vals);
    double ic_std = stdev(vals);
    double ic_ir = (!isnan(ic_std) && ic_std > 1e-12) ? ic_mean / ic_std : NAN;

    cout << "整体 IC 均值=" << ic_mean
         << "  IC 标准差=" << ic_std
         << "  IC_IR=" << ic_ir << endl;

    auto score = ic_score(ic_mean, ic_ir);
    cout << "整体 有效性=" << score["有效性"]
         << " 稳定性=" << score["稳定性"]
         << " 方向=" << score["方向"] << endl;

    // 子区间
    if (year_len > 0)
    {
        auto periods = split_periods(data, year_len);
        cout << "===== 子区间 IC (每 " << year_len << " 年) =====" << endl;
        for (auto &p : periods)
        {
            string s = p.first, e = p.second;

            // 按时间过滤数据
            vector<Row> sub;
            copy_if(data.begin(), data.end(), back_inserter(sub),
                    [&](const Row &r)
                    { return r.date >= s && r.date <= e; });

            if (sub.empty())
                continue;

            auto sub_ics = ic_series(sub, freq);
            vector<double> sub_vals;
            for (auto &kv : sub_ics)
                sub_vals.push_back(kv.second);

            double ic_mean2 = mean(sub_vals);
            double ic_std2 = stdev(sub_vals);
            double ic_ir2 = (!isnan(ic_std2) && ic_std2 > 1e-12) ? ic_mean2 / ic_std2 : NAN;

            auto score2 = ic_score(ic_mean2, ic_ir2);
            cout << s << " ~ " << e
                 << "  IC=" << ic_mean2
                 << "  IC_IR=" << ic_ir2
                 << "  有效性=" << score2["有效性"]
                 << " 稳定性=" << score2["稳定性"]
                 << " 方向=" << score2["方向"] << endl;
        }
    }
}

// ========= 主程序 =========
int main()
{
    string db_path = "stocks.duckdb"; // TODO 改成实际路径
    auto data = get_data(db_path, "2015-01-01", "2020-01-01");

    cout << "读取数据: " << data.size() << " 条" << endl;

    auto mv = get_movement(data, 10); // 10日动量因子

    calc_factor_ic(data, 20, 1); // freq=20，year_len=1

    return 0;
}
