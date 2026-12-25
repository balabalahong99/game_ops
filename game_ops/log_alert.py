"""Analyze local operational logs and optionally send a chat webhook alert."""
import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
ACCESS = re.compile(r'^\S+ \S+ \S+ \[[^\]]+\] "([^"]*)" (\d{3})(?:\s|$)')
APP = re.compile(r'^\S+\s+(ERROR|WARN|INFO)\s+.*?\bpath=(/\S*)')
ENV_NAMES = {"feishu": "FEISHU_WEBHOOK_URL", "wecom": "WECOM_WEBHOOK_URL",
             "dingtalk": "DINGTALK_WEBHOOK_URL"}


def endpoint(target):
    # Exclude query strings and fragments from alert messages.
    return target.split("?", 1)[0].split("#", 1)[0] or "/"


def analyze(lines, kind):
    counts = Counter()
    paths = Counter()
    skipped = 0
    for line in lines:
        if not line.strip():
            continue
        match = (ACCESS if kind == "nginx" else APP).match(line)
        if not match:
            skipped += 1
            continue
        if kind == "nginx":
            request, status = match.groups()
            parts = request.split()
            if len(parts) < 2:
                skipped += 1
                continue
            failed = 500 <= int(status) <= 599
            label = "5xx"
            path = endpoint(parts[1])
        else:
            level, path = match.groups()
            failed = level == "ERROR"
            label = "ERROR"
            path = endpoint(path)
        if failed:
            counts[label] += 1
            paths[path] += 1
    return counts, paths, skipped


def message(counts, paths, skipped, threshold):
    total = sum(counts.values())
    lines = ["游戏服务日志告警", f"错误总数：{total}（阈值 {threshold}）",
             f"5xx：{counts['5xx']}，ERROR：{counts['ERROR']}",
             f"无法解析的行数：{skipped}", "高频报错接口："]
    lines.extend(f"{path}：{count}" for path, count in paths.most_common(5))
    if not paths:
        lines.append("无")
    return "\n".join(lines)


def payload_for(provider, content):
    if provider == "feishu":
        return {"msg_type": "text", "content": {"text": content}}
    if provider == "wecom":
        return {"msgtype": "text", "text": {"content": content}}
    if provider == "dingtalk":
        return {"msgtype": "text", "text": {"content": content}}
    raise ValueError("未知消息平台")


def send_alert(provider, content, url):
    if urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
        raise ValueError("Webhook 地址须为 HTTPS URL")
    body = json.dumps(payload_for(provider, content), ensure_ascii=False).encode("utf-8")
    req = Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))
    except Exception:
        # Avoid exposing webhook URLs in exception messages.
        raise RuntimeError("Webhook 请求失败，请检查网络和平台配置") from None
    code = result.get("code", result.get("errcode")) if isinstance(result, dict) else None
    if code != 0:
        raise RuntimeError("平台未确认消息成功，请检查机器人配置")


def main():
    parser = argparse.ArgumentParser(description="本地日志统计与机器人告警")
    parser.add_argument("--log", type=Path, default=ROOT / "data/nginx-access.log")
    parser.add_argument("--kind", choices=["nginx", "app"], default="nginx")
    parser.add_argument("--threshold", type=int, default=3, help="错误数大于此值才告警")
    parser.add_argument("--provider", choices=list(ENV_NAMES), default="feishu")
    parser.add_argument("--send", action="store_true", help="超阈值时实际发送消息")
    args = parser.parse_args()
    if args.threshold < 0:
        parser.error("阈值不能为负数")
    try:
        with args.log.open(encoding="utf-8-sig") as file:
            counts, paths, skipped = analyze(file, args.kind)
        content = message(counts, paths, skipped, args.threshold)
        print(content)
        if sum(counts.values()) <= args.threshold:
            print("未超过阈值，无需发送。")
        elif not args.send:
            print("已超过阈值，当前为预览模式。")
        else:
            url = os.environ.get(ENV_NAMES[args.provider], "")
            if not url:
                raise ValueError(f"请设置环境变量 {ENV_NAMES[args.provider]}")
            send_alert(args.provider, content, url)
            print("告警已发送。")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"运行失败：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
