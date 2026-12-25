import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def evaluate(services, events, latency_limit=300):
    """Evaluate supplied operational measurements without contacting services."""
    counts = Counter(e["service"] for e in events if e["level"] == "ERROR")
    results = []
    for service in services:
        issues = []
        if service["state"] != "running":
            issues.append("服务未运行")
        if service["latency_ms"] > latency_limit:
            issues.append("响应延迟超过阈值")
        if service["disk_percent"] >= 85:
            issues.append("磁盘使用率达到 85%")
        if counts[service["name"]] >= 3:
            issues.append("样本中错误日志达到 3 条")
        results.append({"name": service["name"], "issues": issues,
                        "status": "需跟进" if issues else "正常",
                        "error_count": counts[service["name"]]})
    return results


def read_events(path):
    events = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
            if not isinstance(event, dict) or not all(
                isinstance(event.get(key), str) for key in ("service", "level", "message")
            ):
                raise ValueError("缺少字符串字段")
            events.append(event)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"日志第 {number} 行格式错误") from exc
    return events


def make_report(results, events):
    lines = ["# 游戏服务巡检报告", "",
             "生成时间（UTC）：" + datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "", "| 服务 | 状态 | 错误日志数 | 待跟进事项 |",
             "| --- | --- | ---: | --- |"]
    for result in results:
        lines.append(f"| {result['name']} | {result['status']} | {result['error_count']} | "
                     + ("；".join(result["issues"]) or "无") + " |")
    lines.extend(["", "## 日志摘要", ""])
    messages = Counter((e["service"], e["message"]) for e in events if e["level"] == "ERROR")
    for (service, message), count in messages.most_common():
        lines.append(f"- {service}：{message}（{count} 条）")
    if not messages:
        lines.append("- 无 ERROR 日志")
    lines.extend(["", "说明：基于输入样本和固定阈值生成，请人工核对后跟进。", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="离线游戏服务巡检报告")
    parser.add_argument("--services", type=Path, default=ROOT / "data/services.json")
    parser.add_argument("--logs", type=Path, default=ROOT / "data/events.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/inspection.md")
    parser.add_argument("--latency-limit", type=int, default=300)
    args = parser.parse_args()
    try:
        services = json.loads(args.services.read_text(encoding="utf-8-sig"))
        if not isinstance(services, list) or args.latency_limit <= 0:
            raise ValueError("服务数据须为数组，延迟阈值须大于 0")
        for s in services:
            if (not isinstance(s, dict) or not isinstance(s.get("name"), str)
                or not isinstance(s.get("state"), str)
                or type(s.get("latency_ms")) not in (int, float) or s["latency_ms"] < 0
                or type(s.get("disk_percent")) not in (int, float)
                or not 0 <= s["disk_percent"] <= 100):
                raise ValueError("服务字段格式错误")
        events = read_events(args.logs)
        report = make_report(evaluate(services, events, args.latency_limit), events)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"运行失败：{exc}\n")
    print(f"报告已生成：{args.output}")


if __name__ == "__main__":
    main()

