import logging
from pathlib import Path

# 等级名称	数值	用途示例
# NOTSET	0	默认等级，不建议手动使用
# DEBUG	10	调试信息，如变量、流程细节等
# INFO	20	正常运行信息，如加载完成、启动成功
# WARNING	30	警告，程序能跑但有异常情况
# ERROR	40	错误，某个操作失败
# CRITICAL	50	严重错误，如服务中断、崩溃等
# logging.debug("调试")       # 最低级别
# logging.info("信息")
# logging.warning("警告")
# logging.error("错误")
# logging.critical("致命错误")  # 最高级别


current_file = Path(__file__)
logs = current_file.parent / "logging_eg.log"
# logging.basicConfig(filename=logs, level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(message)s")
# # 文件输出 handler(处理程序)
# file_handler = logging.FileHandler(logs, encoding="utf-8")
# # 控制台输出 handler
# console_handler = logging.StreamHandler()
# handlers = [file_handler, console_handler]
# logging.basicConfig(level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s ", handlers=handlers)

# %(asctime)s: 当前时间（默认格式是 YYYY-MM-DD HH:MM:SS,sss）。
# %(levelname)s: 日志的级别（例如：DEBUG, INFO, WARNING, ERROR, CRITICAL）。
# %(message)s: 日志消息。
# %(name)s: 日志记录器的名字（通常是日志模块的名称）。
# %(filename)s: 当前日志记录的文件名。
# %(lineno)d: 当前日志记录所在的行号。
# %(funcName)s: 日志记录发生时的函数名。
# %(thread)d: 当前线程的ID。
# %(threadName)s: 当前线程的名称。
# %(process)d: 当前进程的ID。
# %(processName)s: 当前进程的名称。
# logging.debug("调试")  # 最低级别
# logging.info("信息")
# logging.warning("警告")
# logging.error("错误")
# logging.critical("致命错误")  # 最高级别
# eg2
# logging.basicConfig(level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(user)s %(text)s- %(message)s")
# logger = logging.getLogger()#创建日志记录器
# logger.debug("This is a debug message", extra={"user": "admin", "text": "你好"})
# eg3
# 创建一个名为 'my_logger' 的日志记录器
logger = logging.getLogger("my_logger")
logger.setLevel(logging.DEBUG)

# 创建控制台输出的日志处理器
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)

# 创建日志格式
formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
ch.setFormatter(formatter)

# 添加处理器
logger.addHandler(ch)

# 记录日志
logger.debug("This is a debug message")
