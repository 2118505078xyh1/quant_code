// factor_ic_part2.cpp
#include <duckdb.hpp>
#include <iostream>
#include <vector>
#include <string>
#include <map>
#include <algorithm>
#include <cmath>
#include <numeric>

using namespace duckdb;
using namespace std;

// ========= 行结构体 =========
struct Row
{
    string date;
    string code;
    double hfq_close;
    double PE, PB, ROE_TTM, GPM, NPM, DAR, CFP;
};

// ========= 从DuckDB读取数据 =========
vector<Row> get_data(const string &db_path, const string &start_date, const string &end_date)
{
    DuckDB db(db_path);
    Connection con(db);

    string query = "SELECT date, code, hfq_close, PE, PB, ROE_TTM, GPM, NPM, DAR, CFP "
                   "FROM stocks_data_all "
                   "WHERE date BETWEEN DATE '" +
                   start_date + "' AND DATE '" + end_date + "'";
    auto result = con.Query(query);

    vector<Row> rows;
    for (auto &row : *result)
    {
        Row r;
        r.date = row.GetValue<string>(0);
        r.code = row.GetValue<string>(1);
        r.hfq_close = row.GetValue<double>(2);
        r.PE = row.GetValue<double>(3);
        r.PB = row.GetValue<double>(4);
        r.ROE_TTM = row.GetValue<double>(5);
        r.GPM = row.GetValue<double>(6);
        r.NPM = row.GetValue<double>(7);
        r.DAR = row.GetValue<double>(8);
        r.CFP = row.GetValue<double>(9);
        rows.push_back(r);
    }
    return rows;
}

// ========= 计算 Spearman 相关系数 =========
double spearman_corr(const vector<double> &x, const vector<double> &y)
{
    int n = x.size();
    if (n != (int)y.size() || n <= 1)
        return NAN;

    // 排序得到 rank
    auto rank = [](const vector<double> &arr)
    {
        int n = arr.size();
        vector<int> idx(n);
        iota(idx.begin(), idx.end(), 0);
        sort(idx.begin(), idx.end(), [&](int i, int j)
             { return arr[i] < arr[j]; });
        vector<double> rk(n);
        for (int i = 0; i < n; i++)
            rk[idx[i]] = i + 1;
        return rk;
    };
    vector<double> rx = rank(x);
    vector<double> ry = rank(y);

    // 计算皮尔逊相关系数
    double mean_rx = accumulate(rx.begin(), rx.end(), 0.0) / n;
    double mean_ry = accumulate(ry.begin(), ry.end(), 0.0) / n;
    double num = 0, dx = 0, dy = 0;
    for (int i = 0; i < n; i++)
    {
        num += (rx[i] - mean_rx) * (ry[i] - mean_ry);
        dx += pow(rx[i] - mean_rx, 2);
        dy += pow(ry[i] - mean_ry, 2);
    }
    return num / sqrt(dx * dy);
}

// ========= 计算 n 日动量 =========
map<pair<string, string>, double> get_movement(vector<Row> &data, int period, bool past = true)
{
    map<pair<string, string>, double> mv;
    map<string, vector<Row>> grouped;
    for (auto &r : data)
        grouped[r.code].push_back(r);

    for (auto &kv : grouped)
    {
        auto &vec = kv.second;
        sort(vec.begin(), vec.end(), [](auto &a, auto &b)
             { return a.date < b.date; });
        for (int i = period; i < vec.size(); i++)
        {
            double prev = vec[i - period].hfq_close;
            double now = vec[i].hfq_close;
            double val = (now / prev - 1.0);
            mv[{vec[i].date, vec[i].code}] = val;
        }
    }
    return mv;
}

// ========= IC 时间序列计算 =========
vector<pair<string, double>> ic_series(const vector<Row> &data,
                                       const map<pair<string, string>, double> &factor,
                                       int freq = 20)
{
    // 提取所有日期
    vector<string> dates;
    for (auto &r : data)
        dates.push_back(r.date);
    sort(dates.begin(), dates.end());
    dates.erase(unique(dates.begin(), dates.end()), dates.end());

    vector<pair<string, double>> ics;

    for (int i = 0; i + freq < (int)dates.size(); i += freq)
    {
        string d0 = dates[i];
        string d1 = dates[i + freq];

        // 收集当天因子值 + 下一期收益
        map<string, double> fval, ret;
        for (auto &r : data)
        {
            if (r.date == d0)
            {
                auto key = make_pair(r.date, r.code);
                if (factor.count(key))
                    fval[r.code] = factor.at(key);
            }
        }
        for (auto &r : data)
        {
            if (r.date == d1)
            {
                auto key = make_pair(r.date, r.code);
                auto prev_key = make_pair(d0, r.code);
                if (factor.count(prev_key))
                {
                    ret[r.code] = (r.hfq_close / factor.at(prev_key)) - 1.0; // ⚠️ 简化：这里假设 factor 里有收盘价
                }
            }
        }

        // 对齐
        vector<double> xs, ys;
        for (auto &kv : fval)
        {
            if (ret.count(kv.first))
            {
                xs.push_back(kv.second);
                ys.push_back(ret[kv.first]);
            }
        }
        if (xs.size() > 2)
        {
            double rho = spearman_corr(xs, ys);
            ics.push_back({d1, rho});
        }
    }
    return ics;
}

// ========= 主程序 =========
int main()
{
    string db_path = "stocks.duckdb"; // TODO: 改路径
    auto data = get_data(db_path, "2015-01-01", "2017-01-01");
    cout << "读取数据: " << data.size() << endl;

    auto mv = get_movement(data, 10);
    auto ics = ic_series(data, mv, 20);

    cout << "IC时间序列 (前5个):" << endl;
    for (int i = 0; i < min(5, (int)ics.size()); i++)
    {
        cout << ics[i].first << " IC=" << ics[i].second << endl;
    }

    return 0;
}
