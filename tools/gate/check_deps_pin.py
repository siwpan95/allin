#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「声明 = 实装」：`requirements-dev.txt` 钉的内核版本必须与 venv 里装的一致。

## 为什么需要它（2026-12-01 实测的静默漂移）

发 2.5.28 时才发现：`requirements-dev.txt` 钉的是 **2.5.24**，而 `.venv` 里装的是
**2.5.27**——声明落后实装三个版本，**没有任何检查会红**。

这类漂移的杀伤是「两头都不知道」：
- 读仓的人以为跑的是 2.5.24（照声明推断行为，判断会错）；
- 跑仓的人以为 2.5.27 是被批准的（其实它从未被声明过）。
而 `requirements-dev.txt` 是**新鲜机器的唯一装法**（`pip install -r`），
声明错了，新机器装出来的就是旧版，判据行为跟本机不同。

## 口径

| 情形 | 判定 |
| --- | --- |
| 声明 `==X` 且实装 `X` | ok |
| 声明 `==X` 但实装 `Y` | **fail**（附两边版本 + 修法两条：升 pin 或降实装） |
| 声明里没有该包 | skip（本仓不靠它，就不该假装管它） |
| venv 里没装 | **skip 而不是 pass**——「没装」推不出「一致」 |

不做的事：不检查间接依赖（那是 `pip check` 的活），不自动改声明（改声明是人的决定）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECL = ROOT / "requirements-dev.txt"
PACKAGE = "allin-governance"
PIN = re.compile(rf"^\s*{re.escape(PACKAGE)}\s*==\s*([\w.]+)\s*$", re.MULTILINE)


def declared_version(text: str) -> str:
    """从 requirements-dev.txt 取钉住的版本；取不到返回空串（= 未声明）。"""
    m = PIN.search(text)
    return m.group(1) if m else ""


def installed_version() -> str:
    """venv 里实际装的版本；没装返回空串。"""
    try:
        return metadata.version(PACKAGE)
    except metadata.PackageNotFoundError:
        return ""


def check() -> tuple[list[str], list[str], list[str]]:
    """返回 (blocks, notes, skips)。"""
    blocks: list[str] = []
    notes: list[str] = []
    skips: list[str] = []

    if not DECL.is_file():
        skips.append(f"{DECL.name} 不存在——本仓不靠它管内核版本")
        return blocks, notes, skips

    declared = declared_version(DECL.read_text(encoding="utf-8"))
    installed = installed_version()

    if not declared:
        skips.append(f"{DECL.name} 未钉 {PACKAGE}（未声明 ≠ 一致）")
    elif not installed:
        skips.append(f"{PACKAGE} 未装在本解释器（未装 ≠ 一致）")
    elif declared != installed:
        blocks.append(
            f"声明与实装不一致：{DECL.name} 钉 {PACKAGE}=={declared}，"
            f"本解释器里装的是 {installed}。两条路选一条："
            f"① 声明落后实装 → 升 pin（顺手核对实装那版值得被批准）；"
            f"② 实装超前声明 → `pip install -r {DECL.name}` 让它回到声明值")
    else:
        notes.append(f"{PACKAGE}=={declared} 声明与实装一致")
    return blocks, notes, skips


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="check-deps-pin",
                                 description="声明=实装：requirements-dev.txt ↔ venv 实装版本")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    blocks, notes, skips = check()
    if args.json:
        print(json.dumps({"gate": "deps-pin", "ok": not blocks, "blocking": blocks,
                          "notes": notes, "skipped": skips}, ensure_ascii=False))
    else:
        for s in skips:
            print(f"  SKIP {s}")
        for n in notes:
            print(f"  note: {n}")
        for b in blocks:
            print(f"  BLOCK {b}")
        print(f"== deps-pin: {'PASS' if not blocks else 'FAIL'}（{len(blocks)} 处）")
    return 0 if not blocks else 1


if __name__ == "__main__":
    raise SystemExit(main())
