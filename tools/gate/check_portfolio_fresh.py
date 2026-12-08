#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_portfolio_fresh.py —— PORTFOLIO.md 与 Gitee 的**实时一致**判据。

## 为什么存在（R1 收口，2026-12-01）

`build_portfolio.py` 是「Gitee API → PORTFOLIO.md」的单向生成器，但**它的产物过期时不判红**。
实测代价：PORTFOLIO 停在第 78 仓，而 Gitee 已 79（多出 `four-repo-env`），
差异是靠 `facts_read.py` 事后发现的，不是门禁拦的。

本判据把「过期」变成退出码。

## 为什么不在 pre-commit（而放 pre-push / CI）

它需要**联网**。pre-commit 的纪律是「秒级、离线、只碰暂存改动」
（调研共识：pre-commit 该放 formatter/linter 级别的东西，全量与网络检查归 CI；
把重检查塞进 pre-commit 的结果是「大家开始 --no-verify」）。
所以本判据挂在 **pre-push**（每次推送跑一次）与 **CI**（权威、不可绕过）。

## 与 g04 的关系

g04 判「推送就绪」（远端同步状态），本判据判「生成物新鲜度」。
两者都需要 `ls-remote` / HTTP —— 它们**同一个层**，此前 allin 只有 commit 与 CI 两层，
中间那层是空的，于是 g04 被排除在 pre-commit 之外就成了「没人跑」。

## 网络不可达时怎么办

**不阻塞**，但**响亮说明**：输出 `UNVERIFIED` 并 exit 0（附原因）。
理由：换机 / 离线 / Gitee 抖动都不该挡住推送；真正的底线在 CI（那里网络失败即红）。
这与 `g04` 的 `UNVERIFIED` 语义一致。

用法：
    python tools/gate/check_portfolio_fresh.py            # 判（联网）
    python tools/gate/check_portfolio_fresh.py --strict    # 网络失败也算红（CI 用）

退出码：0 = 一致 / UNVERIFIED；1 = 过期（声明数或名单不一致）；3 = 环境错误（--strict 下网络失败）
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
PORTFOLIO = ROOT / "PORTFOLIO.md"
API = "https://gitee.com/api/v5"
OWNER = "siwpan98"        # 与 build_portfolio.py 默认一致；可用 --owner 覆盖
TIMEOUT = 20


def _fetch(owner: str) -> list[str]:
    """拉 Gitee 全量仓名（与 build_portfolio.py 同一接口、同一分页）。"""
    names: list[str] = []
    for page in range(1, 20):
        url = f"{API}/users/{owner}/repos?type=all&sort=full_name&per_page=100&page={page}"
        req = urllib.request.Request(url, headers={"User-Agent": "allin-portfolio-freshness"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            batch = json.loads(r.read().decode("utf-8"))
        if not batch:
            break
        # 用 path 而不是 name：Gitee API 的 path 是 URL 片段（英文，与 build_portfolio.py
        # 写进 PORTFOLIO 的口径一致），name 是**显示名**（可能中文）。
        # 2026-12-01 踩到：按 name 取会拿回「sfx下载 / 地下城 / 小说阅读器 / 魔塔」，
        # 与 PORTFOLIO 里的 sfx-download / dungeon / novel-reader / magic-tower 判成
        # 「4 个仓缺失」—— 其实是同一批仓的两种名字。
        names.extend(x.get("path") or x["name"] for x in batch)
        if len(batch) < 100:
            break
    return names


def _declared(text: str) -> tuple[int | None, set[str]]:
    """从 PORTFOLIO.md 抽声明数与名单（只取表格第一列的链接，避免描述文字误伤）。"""
    m = re.search(r"共\s*(\d+)\s*个仓库", text)
    declared = int(m.group(1)) if m else None
    listed = set(re.findall(r"\[[^/\]]+/([A-Za-z0-9_.-]+)\]\(https://gitee\.com/", text))
    return declared, listed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="portfolio-fresh", description="PORTFOLIO.md 与 Gitee 实时一致")
    ap.add_argument("--owner", default=OWNER)
    ap.add_argument("--strict", action="store_true", help="网络失败也算红（CI 用）")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    if not PORTFOLIO.is_file():
        print("[env] 缺 PORTFOLIO.md", file=sys.stderr)
        return 3

    text = PORTFOLIO.read_text(encoding="utf-8")
    declared, listed = _declared(text)

    try:
        live = set(_fetch(args.owner))
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as exc:
        msg = f"UNVERIFIED (not a pass) —— 拉不到 Gitee 仓列表：{exc}"
        print(f"== {msg}")
        print("   换机/离线/远端抖动都不该挡推送；真正的底线在 CI（用 --strict 让它在那里判红）。")
        return 3 if args.strict else 0

    problems: list[str] = []
    if declared is not None and declared != len(live):
        problems.append(f"声明数 {declared} ≠ Gitee 实际 {len(live)}")
    only_live = sorted(live - listed)
    only_file = sorted(listed - live)
    if only_live:
        problems.append(f"Gitee 有但 PORTFOLIO 缺：{only_live[:8]}")
    if only_file:
        problems.append(f"PORTFOLIO 有但 Gitee 没有：{only_file[:8]}")

    if problems:
        print("== PORTFOLIO 过期（not fresh）")
        for p in problems:
            print(f"   - {p}")
        print("   重跑：python tools/build_portfolio.py --apply")
        print("   注意：仓数变化会连带 system-architecture.svg 与 SPEC-204 的仓数声明。")
        return 1

    if not args.quiet:
        print(f"== PORTFOLIO 与 Gitee 一致（{len(live)} 仓）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
