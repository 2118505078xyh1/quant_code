#include <iostream>
#include <pybind11/embed.h>
#include <pybind11/numpy.h>
#include <pybind11/stl.h>
namespace py = pybind11;

int main()
{
    py::scoped_interpreter guard{}; // 启动 Python 解释器

    try
    {
        py::object py_module = py::module_::import("db_reader"); // 导入 Python 模块
        py::object get_data = py_module.attr("get_data");        // 获取函数

        py::object df = get_data("stocks.db", "2015-01-01", "2025-07-25");

        std::cout << "DataFrame 前几行:\n"
                  << std::string(py::str(df.attr("head")(3))) << std::endl;
    }
    catch (const py::error_already_set &e)
    {
        std::cerr << "Python Error: " << e.what() << std::endl;
        return 1;
    }
    return 0;
}
