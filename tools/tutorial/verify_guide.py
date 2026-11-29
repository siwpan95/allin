#!/usr/bin/env python
"""**已退役**（2026-11-29）：指南的逐条执行搬到 `agent guide run`。

为什么退役（不是坏了，是归属变了）：
- 旧指南 `docs/新人开发上手指南.md` 把「用」和「开发」混在一页，已拆成两册 HTML
  （`agent/docs/guide/use.html` 三仓 / `dev.html` 四仓）；
- 那两册的命令带 `data-run` / `data-expect`，由 `python -m agent guide run --full` 执行；
- 指南归 `agent`（总入口）维护。脚本留在 `allin` 里就成了「两处各跑一遍」，
  正是这次退役要消掉的那种重复。

保留本文件而不是删除：它记录了「指南命令必须被执行」这条纪律的来处，
也留下了 `EXPECT` 的取舍——只断言输出里的一个子串，不写死整段输出，
否则每次版本号变化都要改一次期望。

要跑指南校验，去 agent 仓：

    python -m agent guide check          # 产物是否过期、链接是否断
    python -m agent guide run --full     # 逐条执行开发册里的命令

"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "新人开发上手指南.md"
ROOT = GUIDE.parents[1]


def _env() -> dict:
    import os
    env = dict(os.environ)
    for cand in (ROOT / ".venv" / "Scripts", ROOT / ".venv" / "bin"):
        if cand.is_dir():
            env["PATH"] = str(cand) + os.pathsep + env.get("PATH", "")
            break
    return env

#: 标记为「慢」的命令：默认跳过，--full 才跑
SLOW = ("npm run check",)

#: 步号（从 1 起，按 verify 块出现顺序）→ 该步输出里必须出现的子串
EXPECT = {
    1: "Python 3.",
    2: "v22.",
    3: "git version 2.",
    4: "allin-governance 2.",
    5: "gate(s) clean",
    6: "健康分",
    7: "findings 0",
    8: "gate(s) clean",
}


def blocks(text: str) -> list[list[str]]:
    """取出所有 ```bash verify 块里的命令行。"""
    out, cur, inside = [], [], False
    for line in text.splitlines():
        if line.strip().startswith("```bash verify"):
            inside, cur = True, []
            continue
        if inside and line.strip().startswith("```"):
            inside = False
            if cur:
                out.append(cur)
            continue
        if inside and line.strip():
            cur.append(line.rstrip())
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="包含慢命令（npm run check）")
    ap.add_argument("--list", action="store_true", help="只列出命令")
    args = ap.parse_args(argv)

    print("已退役：改用 `python -m agent guide run --full`（在 agent 仓）。"
          "本脚本只留档，不再执行任何命令。", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
