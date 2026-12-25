# 游戏服务巡检工具

面向运维实习岗位的离线演示项目。读取本地模拟的服务指标和 JSONL 日志，按阈值识别异常，生成 Markdown 巡检报告。无需连接真实游戏服务器。

## 运行环境

Python 3.9 或更新版本，仅使用标准库。

## 快速开始

在项目目录执行

~~~powershell
cd game_ops
python inspect_ops.py
python -m unittest discover -s tests
~~~

Windows 若使用 Python Launcher，可将 python 替换为 py -3。报告输出到 reports/inspection.md。

自定义输入与阈值

~~~powershell
python inspect_ops.py --services data/services.json --logs data/events.jsonl --latency-limit 250 --output reports/custom.md
~~~

## 巡检规则

- 服务状态不是 running 时标记待跟进。
- 延迟超过指定阈值时标记待跟进，默认 300 毫秒。
- 磁盘使用率达到 85% 时标记待跟进。
- 同一服务在输入日志中出现至少 3 条 ERROR 时标记待跟进。

日志按服务和消息聚合。错误计数覆盖整个输入文件，没有时间窗口。输入示例为虚构数据，阈值仅用于演示。

## 文件说明

- inspect_ops.py 为命令行入口、数据校验、规则判断与报告生成。
- data/services.json 为服务指标样本。
- data/events.jsonl 为每行一条的日志样本。
- tests/test_inspect_ops.py 包含正常、异常和阈值边界测试。

## 面试演示

1. 运行脚本，查看 login、game-world 和 matchmaking 的不同状态。
2. 修改样本中的延迟或磁盘使用率，重新生成报告并解释变化。
3. 运行单元测试，说明如何验证规则和边界。
4. 介绍后续接入方式，包括由团队提供经过授权的指标导出文件、按时间窗口统计日志，以及人工确认告警。

## AI 辅助使用说明

可用 AI 辅助解释脱敏日志或提出规则建议。将建议与原始样本、文档和测试结果核对后再采用。此项目没有调用 AI 接口，也不需要账号凭据。

## 日志告警与群机器人

log_alert.py 支持 Nginx access log 中的 HTTP 5xx，以及带有 path 字段的应用 ERROR 日志。按接口路径汇总，忽略查询参数，展示前五项。统计范围为整个输入文件，错误总数严格大于阈值才触发告警。无法解析的行会计数并跳过。

### 本地预览

在 game_ops 目录执行

~~~powershell
python log_alert.py
python log_alert.py --kind app --log data/app.log --threshold 1
python log_alert.py --log data/nginx-access.log --threshold 2 --provider wecom
~~~

示例 Nginx 日志包含 4 次 5xx，其中 /api/login 出现 3 次。默认只打印消息，不发送。

### 发送到群机器人

先在对应平台创建群机器人，并将 Webhook 地址设置到当前 PowerShell 会话。以下任选一种，替换引号内的占位内容。请勿把真实地址提交到 Git 或公开截图。

~~~powershell
$env:FEISHU_WEBHOOK_URL = "你的飞书机器人地址"
python log_alert.py --provider feishu --send
~~~

~~~powershell
$env:WECOM_WEBHOOK_URL = "你的企业微信机器人地址"
python log_alert.py --provider wecom --send
~~~

~~~powershell
$env:DINGTALK_WEBHOOK_URL = "你的钉钉机器人地址"
python log_alert.py --provider dingtalk --send
~~~

机器人须允许对应消息格式。钉钉若启用加签，本示例尚未实现签名，请根据团队机器人配置选用适合的接入方式。平台拒绝或请求失败时脚本返回非零退出码。真实发送需要有效机器人地址和网络，测试使用模拟请求。

当前版本每次运行重新统计整个文件，重复执行可能重复发送。生产使用前应增加时间窗口、去重和告警冷却，并根据实际日志格式调整解析规则。日志路径可能包含业务信息，请使用脱敏样本进行演示。

运行全部测试

~~~powershell
python -m unittest discover -s tests -v
~~~
