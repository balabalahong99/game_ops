# game_ops

游戏服务巡检与日志告警脚本，面向运维场景的离线演示工具。仅使用 Python 标准库，读取本地模拟的服务指标和日志样本，按阈值识别异常，输出 Markdown 巡检报告，并支持把 HTTP 5xx / 应用 ERROR 日志汇总后推送到飞书、企业微信、钉钉群机器人。

> 示例数据均为虚构，无需连接真实游戏服务器，也无需账号凭据。

## 功能

- 服务巡检：检查服务状态、延迟阈值（默认 300ms）、磁盘使用率（默认 85%）和输入日志中的 ERROR 数量（默认 3 条），生成 `reports/inspection.md`
- 日志告警：解析 Nginx access log 的 5xx 与带 `path` 字段的应用 ERROR 日志，按接口路径聚合（忽略查询参数），展示前五项
- 群机器人通知：可选推送到飞书 / 企业微信 / 钉钉 Webhook，默认只打印消息不发送
- 单元测试：覆盖正常、异常与阈值边界

## 目录结构

```
game_ops/
├── inspect_ops.py          # 服务巡检入口
├── log_alert.py            # 日志告警与群机器人推送
├── data/                   # 模拟指标与日志样本
├── reports/inspection.md   # 巡检报告输出
└── tests/                  # unittest 测试
```

## 快速开始

要求 Python 3.9+，在仓库根目录执行：

```powershell
cd game_ops
python inspect_ops.py
python -m unittest discover -s tests -v
```

巡检自定义输入与阈值：

```powershell
python inspect_ops.py --services data/services.json --logs data/events.jsonl --latency-limit 250 --output reports/custom.md
```

日志告警本地预览：

```powershell
python log_alert.py
python log_alert.py --kind app --log data/app.log --threshold 1
python log_alert.py --log data/nginx-access.log --threshold 2 --provider wecom
```

发送到群机器人（先在当前 PowerShell 会话设置 Webhook，详见 [game_ops/README.md](game_ops/README.md)）：

```powershell
$env:FEISHU_WEBHOOK_URL = "你的飞书机器人地址"
python log_alert.py --provider feishu --send
```

## 说明与限制

- 统计范围为整个输入文件，没有时间窗口；重复执行可能重复发送告警，生产使用前应增加时间窗口、去重和告警冷却
- 钉钉加签暂未实现
- 请勿把真实 Webhook 地址提交到 Git

完整规则、参数与面试演示步骤见 [game_ops/README.md](game_ops/README.md)。