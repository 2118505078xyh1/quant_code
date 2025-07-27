from setuptools import setup, Extension
from pybind11.setup_helpers import Pybind11Extension, build_ext

part_name = "cpp_performance"
moudle_name = part_name
cpp_name = part_name + ".cpp"
ext_modules = [Pybind11Extension(moudle_name, [cpp_name])]

setup(name=moudle_name, ext_modules=ext_modules, cmdclass={"build_ext": build_ext})

# python setup.py build_ext --inplace
