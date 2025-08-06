// factor_ic_part3.cpp
#include <iostream>
#include <vector>
#include <map>
#include <cmath>
#include <numeric>
#include <string>
#include "factor_ic_part2.cpp" // 直接复用前一部分的代码

using namespace std;

// ========= 计算均值 =========
double mean(const vector<double> &v)
{
    if (v.empty())
        return NAN;
    return accumulate(v.begin(), v.end(), 0.0) / v.size();
}

// ========= 计算标准差 =========
double stdev(const vector<double> &v)
{
    if (v.size() < 2)
        return NAN;
    double m = mean(v);
    double s = 0.0;
    for (auto &x : v)
        s += (x - m) * (x - m);
    return sqrt(s / (v.size() - 1));
}

// ========= IC 打分 =========
map<string, string> ic_score(double ic_mean, double ic_ir)
{
    string eff = "无效";
    if (fabs(ic_mean) >= 0.1)
        eff = "强";
    else if (fabs(ic_mean) >= 0.05)
        eff = "中";
    else if (fabs(ic_mean) >= 0.02)
        eff = "弱";

    string stab = "不稳定";
    if (fabs(ic_ir) >= 1.0)
        stab = "优秀";
    else if (fabs(ic_ir) >= 0.5)
        stab = "合格";
    else if (fabs(ic_ir) >= 0.3)
        stab = "稍微稳定";

    string pos = "没有方向";
    if (ic_mean >= 0.01)
        pos = "正向";
    else if (ic_mean <= -0.01)
        pos = "反向";

    return {{"有效性", eff}, {"稳定性", stab}, {"方向", pos}};
}

// ========= 主入口：计算IC统计 =========
void calc_factor_ic(const vector<Row> &data,
                    const map<pair<string, string>, double> &factor,
                    int freq = 20)
{
    auto ics = ic_series(data, factor, freq);

    vector<double> vals;
    for (auto &kv : ics)
        vals.push_back(kv.second);

    double ic_mean = mean(vals);
    double ic_std = stdev(vals);
    double ic_ir = (!isnan(ic_std) && ic_std > 1e-12) ? ic_mean / ic_std : NAN;

    cout << "IC 均值=" << ic_mean
         << "  IC 标准差=" << ic_std
         << "  IC_IR=" << ic_ir << endl;

    auto score = ic_score(ic_mean, ic_ir);
    cout << "有效性=" << score["有效性"]
         << "  稳定性=" << score["稳定性"]
         << "  方向=" << score["方向"] << endl;
}

// ========= 主程序 =========
int main()
{
    string db_path = "stocks.duckdb"; // TODO 改成实际路径
    auto data = get_data(db_path, "2015-01-01", "2017-01-01");

    cout << "读取数据: " << data.size() << " 条" << endl;

    auto mv = get_movement(data, 10);

    calc_factor_ic(data, mv, 20);

    return 0;
}
