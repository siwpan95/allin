#!/usr/bin/env python3
"""交接卷按机索引生成器（2026-12-07）

扫 docs/记录/交接/<YYYY-MM>.md 的 `## ` 节标题，按 @机名 分组输出索引表，
写入 README.md 的 <!-- handoff-index:start/end --> 标记块。

--check：索引块与现行内容不一致则 exit 1（供门禁 / 推送前自检）
--write：重写索引块
"""
from __future__ import annotations

import argparse
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HANDOFF = os.path.join(ROOT, "docs", "记录", "交接")
README = os.path.join(HANDOFF, "README.md")
START = "<!-- handoff-index:start -->"
END = "<!-- handoff-index:end -->"

SEC_RE = re.compile(r"^## (.+)$")
MACHINE_RE = re.compile(r"@(跨机|DESKTOP-[\w-]+|SIWPAN[\w-]*)", re.IGNORECASE)
STATUS_RE = re.compile(r"\*\*状态\*\*[：:]\s*(open|acked|closed|superseded)", re.IGNORECASE)


def sections(volume_path: str):
    with io.open(volume_path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    out = []
    for i, line in enumerate(lines):
        m = SEC_RE.match(line)
        if not m:
            continue
        title = m.group(1).strip()
        mm = MACHINE_RE.search(title)
        machine = ("@" + mm.group(1)) if mm else "@未标注"
        status = "—"
        for j in range(i + 1, min(i + 40, len(lines))):
            sm = STATUS_RE.search(lines[j])
            if sm:
                status = sm.group(1)
                break
        out.append({"machine": machine, "title": title, "status": status})
    return out


def build_block() -> str:
    volumes = sorted(f for f in os.listdir(HANDOFF) if re.fullmatch(r"\d{4}-\d{2}\.md", f))
    grouped: dict[str, list] = {}
    for vol in volumes:
        for s in sections(os.path.join(HANDOFF, vol)):
            grouped.setdefault(s["machine"], []).append((vol, s))
    lines = ["### 现役索引（按机器分组；状态取自各节「**状态**」行，旧节无状态行记 —）", ""]
    for machine in sorted(grouped.keys()):
        lines.append("#### `%s`" % machine)
        lines.append("")
        lines.append("| 卷 | 节 | 状态 |")
        lines.append("| --- | --- | --- |")
        for vol, s in grouped[machine]:
            t = s["title"].replace("|", "\\|")
            if len(t) > 80:
                t = t[:78] + "…"
            lines.append("| %s | %s | %s |" % (vol, t, s["status"]))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def update(mode: str) -> int:
    with io.open(README, encoding="utf-8") as fh:
        text = fh.read()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    new = pattern.sub(lambda _m: START + "\n" + build_block() + END, text)
    if mode == "check":
        if new != text:
            print("[handoff-index] README 索引块已过期：运行 python tools/build_handoff_index.py --write")
            return 1
        print("[handoff-index] clean")
        return 0
    if new == text:
        print("[handoff-index] no change")
        return 0
    with io.open(README, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(new)
    print("[handoff-index] written")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description="交接卷按机索引生成器")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true", help="重写 README 索引块")
    g.add_argument("--check", action="store_true", help="校验索引块是否最新（默认）")
    args = ap.parse_args()
    sys.exit(update("write" if args.write else "check"))


if __name__ == "__main__":
    main()
