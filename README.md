# 微信聊天消息监控工具

通过 Windows UI Automation 技术，实时监控微信 PC 客户端聊天窗口中的消息内容。

## 原理

利用 Windows 的 UI 自动化接口（UIAutomation），读取微信桌面客户端窗口中的控件树，
从中提取聊天消息列表的文本内容。无需修改微信程序本身，仅通过操作系统提供的辅助功能接口读取界面信息。

## 环境要求

- Windows 10/11
- 微信 PC 客户端（已登录并打开聊天窗口）
- Python 3.8+

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

1. 打开微信 PC 客户端，进入你想监控的聊天窗口
2. 运行监控脚本：

```bash
python main.py
```

3. 程序会自动检测微信窗口并开始监控聊天内容
4. 新消息会实时打印到终端，并保存到日志文件

### 可选参数

```bash
# 指定轮询间隔（秒），默认 2 秒
python main.py --interval 5

# 指定日志输出文件
python main.py --output chat_log.txt

# 仅打印新消息（增量模式）
python main.py --incremental
```

## 项目结构

```
weixing-monitor/
├── main.py              # 主入口脚本
├── monitor/
│   ├── __init__.py
│   ├── wechat.py        # 微信窗口检测与消息提取
│   └── utils.py         # 工具函数
├── config.py            # 配置文件
├── requirements.txt     # 依赖
└── README.md
```

## 注意事项

- 本工具仅用于个人学习和研究目的
- 监控他人聊天内容可能涉及隐私问题，请确保合法合规使用
- 微信客户端版本更新可能导致控件结构变化，届时需要调整代码
