"""
微信 PC 客户端聊天消息监控模块

通过 Windows UI Automation 读取微信窗口中的聊天消息列表。
"""

import time
import logging
from dataclasses import dataclass, field
from typing import List, Optional, Callable

logger = logging.getLogger(__name__)


@dataclass
class ChatMessage:
    """表示一条聊天消息"""
    sender: str
    content: str
    timestamp: str = ""

    def __str__(self):
        parts = []
        if self.timestamp:
            parts.append(f"[{self.timestamp}]")
        parts.append(f"{self.sender}: {self.content}")
        return " ".join(parts)

    def __eq__(self, other):
        if not isinstance(other, ChatMessage):
            return False
        return self.sender == other.sender and self.content == other.content

    def __hash__(self):
        return hash((self.sender, self.content))


class WeChatMonitor:
    """
    微信聊天消息监控器

    使用 pywinauto 连接微信 PC 客户端窗口，
    通过 UI Automation 读取聊天消息列表控件中的内容。

    用法:
        monitor = WeChatMonitor()
        monitor.connect()
        messages = monitor.get_messages()
    """

    # 微信主窗口的类名和标题（可能随版本变化）
    WECHAT_CLASS = "WeChatMainWndForPC"
    WECHAT_PROCESS = "WeChat.exe"

    def __init__(self):
        self._app = None
        self._main_window = None
        self._seen_messages: set = set()
        self._callbacks: List[Callable] = []

    def connect(self) -> bool:
        """
        连接到正在运行的微信客户端窗口。

        Returns:
            True 如果连接成功，False 如果找不到微信窗口。
        """
        try:
            from pywinauto import Application
        except ImportError:
            logger.error(
                "请先安装 pywinauto: pip install pywinauto"
            )
            return False

        try:
            # 尝试通过进程名连接
            self._app = Application(backend="uia").connect(
                path=self.WECHAT_PROCESS
            )
            logger.info("已通过进程名连接到微信")
        except Exception:
            try:
                # 备选：通过窗口类名连接
                self._app = Application(backend="uia").connect(
                    class_name=self.WECHAT_CLASS
                )
                logger.info("已通过窗口类名连接到微信")
            except Exception as e:
                logger.error(f"无法连接到微信窗口: {e}")
                logger.error("请确保微信 PC 客户端已启动并登录")
                return False

        try:
            self._main_window = self._app.window(
                class_name=self.WECHAT_CLASS
            )
            # 验证窗口存在
            if not self._main_window.exists():
                logger.error("找到微信进程但无法获取主窗口")
                return False
            logger.info(f"已连接到微信主窗口: {self._main_window.window_text()}")
            return True
        except Exception as e:
            logger.error(f"获取微信主窗口失败: {e}")
            return False

    def get_chat_title(self) -> str:
        """获取当前聊天窗口的标题（联系人/群名称）"""
        if not self._main_window:
            return ""
        try:
            # 聊天窗口标题通常在窗口顶部的文本控件中
            title = self._main_window.window_text()
            return title
        except Exception:
            return ""

    def get_messages(self) -> List[ChatMessage]:
        """
        获取当前聊天窗口中可见的所有消息。

        Returns:
            ChatMessage 列表
        """
        if not self._main_window:
            logger.warning("未连接到微信窗口，请先调用 connect()")
            return []

        messages = []
        try:
            # 微信的消息列表是一个 List 控件
            # 尝试多种方式定位消息列表
            msg_list = self._find_message_list()
            if msg_list is None:
                logger.warning("未找到消息列表控件，请确保已打开聊天窗口")
                return []

            # 遍历消息列表中的子项
            items = msg_list.children()
            for item in items:
                msg = self._parse_message_item(item)
                if msg:
                    messages.append(msg)

        except Exception as e:
            logger.error(f"读取消息失败: {e}")

        return messages

    def get_new_messages(self) -> List[ChatMessage]:
        """
        获取自上次调用以来的新消息（增量模式）。

        Returns:
            新的 ChatMessage 列表
        """
        all_messages = self.get_messages()
        new_messages = []

        for msg in all_messages:
            msg_key = (msg.sender, msg.content)
            if msg_key not in self._seen_messages:
                self._seen_messages.add(msg_key)
                new_messages.append(msg)

        return new_messages

    def on_new_message(self, callback: Callable[[ChatMessage], None]):
        """注册新消息回调函数"""
        self._callbacks.append(callback)

    def start_monitoring(self, interval: float = 2.0):
        """
        开始持续监控聊天消息。

        Args:
            interval: 轮询间隔（秒）
        """
        logger.info(f"开始监控微信消息，轮询间隔: {interval}秒")
        logger.info("按 Ctrl+C 停止监控")

        # 首次获取，标记所有现有消息为已读
        existing = self.get_messages()
        for msg in existing:
            self._seen_messages.add((msg.sender, msg.content))
        logger.info(f"已加载 {len(existing)} 条历史消息")

        try:
            while True:
                new_messages = self.get_new_messages()
                for msg in new_messages:
                    # 触发所有回调
                    for callback in self._callbacks:
                        try:
                            callback(msg)
                        except Exception as e:
                            logger.error(f"回调执行失败: {e}")
                time.sleep(interval)
        except KeyboardInterrupt:
            logger.info("监控已停止")

    def _find_message_list(self):
        """
        在微信窗口中查找消息列表控件。

        微信不同版本的控件结构可能不同，这里尝试多种策略。
        """
        try:
            # 策略1: 通过控件名称查找
            # 微信的消息列表控件通常名为 "消息" 或 "Message"
            for name in ["消息", "Message", "msg_list"]:
                try:
                    ctrl = self._main_window.child_window(
                        title=name, control_type="List"
                    )
                    if ctrl.exists(timeout=1):
                        logger.debug(f"通过名称 '{name}' 找到消息列表")
                        return ctrl
                except Exception:
                    continue

            # 策略2: 通过控件类型查找所有 List 控件
            lists = self._main_window.descendants(control_type="List")
            for lst in lists:
                try:
                    children = lst.children()
                    # 消息列表通常有多个子项
                    if len(children) > 0:
                        # 检查子项是否像聊天消息（包含文本内容）
                        first_text = children[0].window_text()
                        if first_text:
                            logger.debug("通过遍历 List 控件找到消息列表")
                            return lst
                except Exception:
                    continue

            # 策略3: 查找包含 ListItem 的控件
            list_items = self._main_window.descendants(
                control_type="ListItem"
            )
            if list_items:
                parent = list_items[0].parent()
                logger.debug("通过 ListItem 的父控件找到消息列表")
                return parent

        except Exception as e:
            logger.error(f"查找消息列表时出错: {e}")

        return None

    def _parse_message_item(self, item) -> Optional[ChatMessage]:
        """
        解析单个消息列表项，提取发送者和内容。

        Args:
            item: pywinauto 控件对象

        Returns:
            ChatMessage 或 None
        """
        try:
            text = item.window_text()
            if not text or not text.strip():
                return None

            # 微信消息的文本格式通常是 "发送者\n消息内容"
            # 或者纯时间戳行
            lines = text.strip().split("\n")

            # 过滤掉纯时间戳（如 "14:30", "昨天 20:00"）
            if len(lines) == 1 and self._is_timestamp(lines[0]):
                return None

            if len(lines) >= 2:
                sender = lines[0].strip()
                content = "\n".join(lines[1:]).strip()
                # 如果第一行是时间戳，跳过它
                if self._is_timestamp(sender) and len(lines) >= 3:
                    sender = lines[1].strip()
                    content = "\n".join(lines[2:]).strip()
                return ChatMessage(sender=sender, content=content)
            elif len(lines) == 1:
                # 单行消息，可能是系统消息
                return ChatMessage(sender="系统", content=lines[0].strip())

        except Exception as e:
            logger.debug(f"解析消息项失败: {e}")

        return None

    @staticmethod
    def _is_timestamp(text: str) -> bool:
        """简单判断文本是否是时间戳"""
        text = text.strip()
        # 常见的时间格式
        import re
        patterns = [
            r"^\d{1,2}:\d{2}$",                    # 14:30
            r"^昨天\s+\d{1,2}:\d{2}$",              # 昨天 20:00
            r"^前天\s+\d{1,2}:\d{2}$",              # 前天 10:00
            r"^星期[一二三四五六日]\s+\d{1,2}:\d{2}$",  # 星期一 09:00
            r"^\d{4}[/-]\d{1,2}[/-]\d{1,2}",       # 2024-01-01 or 2024/1/1
            r"^\d{1,2}月\d{1,2}日",                  # 1月15日
        ]
        for pattern in patterns:
            if re.match(pattern, text):
                return True
        return False
