"""
微信聊天消息监控 — 主入口

用法:
    python main.py                       # 默认监控
    python main.py --interval 5          # 5秒轮询
    python main.py --output chat.txt     # 保存到文件
    python main.py --incremental         # 仅打印新消息
"""

import argparse
import logging
import sys

from monitor import WeChatMonitor
from monitor.utils import setup_logging, create_file_logger, default_output_path
import config

logger = logging.getLogger("main")


def print_message(msg):
    """新消息的默认处理：打印到终端"""
    print(f"  💬 {msg}")


def main():
    parser = argparse.ArgumentParser(description="微信聊天消息监控工具")
    parser.add_argument(
        "--interval",
        type=float,
        default=config.POLL_INTERVAL,
        help=f"轮询间隔秒数 (默认: {config.POLL_INTERVAL})",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=config.OUTPUT_FILE,
        help="聊天记录输出文件路径",
    )
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="增量模式：仅显示新消息",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default=config.LOG_LEVEL,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="日志级别",
    )
    args = parser.parse_args()

    setup_logging(args.log_level)

    # 如果指定了输出文件，添加文件日志
    file_logger = None
    if args.output:
        chat_logger = logging.getLogger("chat")
        file_handler = create_file_logger(args.output)
        chat_logger.addHandler(file_handler)
        logger.info(f"聊天记录将保存到: {args.output}")

        def log_to_file(msg):
            logging.getLogger("chat").info(str(msg))

        file_logger = log_to_file

    # 连接微信
    monitor = WeChatMonitor()
    logger.info("正在连接微信客户端...")

    if not monitor.connect():
        logger.error("连接微信失败，请确保：")
        logger.error("  1. 微信 PC 客户端已启动并登录")
        logger.error("  2. 已打开一个聊天窗口")
        logger.error("  3. 以管理员权限运行本脚本（如有需要）")
        sys.exit(1)

    chat_title = monitor.get_chat_title()
    logger.info(f"当前窗口: {chat_title}")

    # 注册回调
    monitor.on_new_message(print_message)
    if file_logger:
        monitor.on_new_message(file_logger)

    # 非增量模式下先打印所有现有消息
    if not args.incremental:
        logger.info("--- 当前聊天记录 ---")
        messages = monitor.get_messages()
        for msg in messages:
            print(f"  {msg}")
        logger.info(f"--- 共 {len(messages)} 条消息 ---")

    # 开始持续监控
    logger.info("开始监控新消息...")
    monitor.start_monitoring(interval=args.interval)


if __name__ == "__main__":
    main()
