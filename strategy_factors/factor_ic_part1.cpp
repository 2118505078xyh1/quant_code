// factor_ic_part1.cpp
#include <iostream>
#include <vector>
#include <string>
#include <map>
#include <algorithm>
#include <cmath>
#include <pybind11/embed.h>
#include <pybind11/pybind11.h>
#include <pybind11/numpy.h>
#include <pybind11/stl.h>
// gcc -I"<python_root>/AppData/Local/Programs/Python/Python39/Lib/site-packages/pybind11/include" -fdiagnostics-color=always -g factor_ic_part1.cpp -o factor_ic_part1.exe
namespace py = pybind11;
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
    // 启动 Python 解释器
    static py::scoped_interpreter guard{};

    // 导入 Python 模块
    py::object py_module = py::module_::import("db_reader");
    py::object py_get_data = py_module.attr("get_data");

    // 调用 Python 函数 -> 返回 pandas.DataFrame
    py::object df = py_get_data(db_path, start_date, end_date);

    // 转换 DataFrame -> list[dict]
    py::list records = df.attr("to_dict")(py::str("records"));

    vector<Row> rows;
    rows.reserve(len(records));

    for (auto item : records)
    {
        py::dict d = py::reinterpret_borrow<py::dict>(item);
        Row r;
        r.date = d["date"].cast<string>();
        r.code = d["code"].cast<string>();
        r.hfq_close = d["hfq_close"].cast<double>();
        r.PE = d["PE"].cast<double>();
        r.PB = d["PB"].cast<double>();
        r.ROE_TTM = d["ROE_TTM"].cast<double>();
        r.GPM = d["GPM"].cast<double>();
        r.NPM = d["NPM"].cast<double>();
        r.DAR = d["DAR"].cast<double>();
        r.CFP = d["CFP"].cast<double>();
        rows.push_back(r);
    }

    return rows;
}

// ========= 计算 n 日动量 =========
map<pair<string, string>, double> get_movement(vector<Row> &data, int period, bool past = true)
{
    map<pair<string, string>, double> mv;

    // 按 code 分组
    map<string, vector<Row>> grouped;
    for (auto &r : data)
        grouped[r.code].push_back(r);

    // 每个股票内部按日期排序 + shift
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

// ========= 主程序 =========
int main()
{
    string db_path = "stocks.duckdb"; // TODO: 改成你的数据库路径
    auto data = get_data(db_path, "2015-01-01", "2020-01-01");
    cout << "读取到数据条数: " << data.size() << endl;

    auto mv = get_movement(data, 10);
    cout << "10日动量个数: " << mv.size() << endl;

    // 打印前几个
    int cnt = 0;
    for (auto &kv : mv)
    {
        cout << kv.first.first << " " << kv.first.second << " MV10=" << kv.second << endl;
        if (++cnt >= 5)
            break;
    }

    return 0;
}
