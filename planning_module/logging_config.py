"""
日志配置模块
"""
import logging
import sys
from pathlib import Path
from datetime import datetime

_logging_initialized = False


def setup_logging(
    log_level=logging.INFO,
    log_to_file=True,
    log_to_console=True,
    log_dir="logs",
    log_filename=None
):
    """
    配置日志系统

    Args:
        log_level: 日志级别
        log_to_file: 是否输出到文件
        log_to_console: 是否输出到控制台
        log_dir: 日志目录
        log_filename: 日志文件名
    """
    global _logging_initialized

    if _logging_initialized:
        return

    handlers = []
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    formatter = logging.Formatter(log_format)

    # 控制台handler
    if log_to_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        handlers.append(console_handler)

    # 文件handler
    if log_to_file:
        log_path = Path(log_dir)
        log_path.mkdir(parents=True, exist_ok=True)

        if log_filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_filename = f"planning_module_{timestamp}.log"

        log_file = log_path / log_filename
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        handlers.append(file_handler)

        print(f"日志文件: {log_file}")

    # 配置根日志记录器
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=handlers
    )

    # 设置模块日志级别
    planning_logger = logging.getLogger('planning_module')
    planning_logger.setLevel(log_level)

    # 降低第三方库的日志级别
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('httpcore').setLevel(logging.WARNING)
    logging.getLogger('pymilvus').setLevel(logging.WARNING)
    logging.getLogger('openai').setLevel(logging.WARNING)

    _logging_initialized = True
    logging.info("Planning module logging initialized")
