// 123.cpp
#include <pybind11/embed.h> // 注意是 embed.h
#include <iostream>

namespace py = pybind11;

int main()
{
    py::scoped_interpreter guard{}; // 启动并管理 Python 解释器

    try
    {
        py::exec(R"(
            import sys
            print("Hello from embedded Python!")
            print(f"Python version: {sys.version}")
        )");

        // 你还可以在 C++ 和嵌入的 Python 之间传递变量
        auto locals = py::dict();
        locals["x"] = py::int_(5);
        py::exec("y = x * 10", py::globals(), locals);
        int result = locals["y"].cast<int>();
        std::cout << "Result computed in Python: " << result << std::endl;
    }
    catch (py::error_already_set &e)
    {
        std::cout << "Python error: " << e.what() << std::endl;
    }

    return 0;
}