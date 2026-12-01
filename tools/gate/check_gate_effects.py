#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""判据副作用面的**双向校验**：扫描是证据，声明是例外（② 能力级 effect 标签）。

## 为什么要有它（2026-12-01）

`registry.json` 为每条判据声明了 `requires` / `context` / `platforms`，但**没有一处**
能回答「这条判据能不能放进 pre-commit？会不会联网？会不会改工作树？」——
目前靠人记，人记的东西会漂：一条只读判据被改成顺手写个缓存文件，没有任何检查会红，
而 pre-commit 的时间与副作用预算就这么悄悄破了。

## 两条判据

| # | 查什么 | 失败意味着 |
| --- | --- | --- |
| C5 | 扫描出 net/write 的判据**必须在 `gate-effects.yml` 登记** | 有人加了副作用却没记账（下一个改它的人不知道） |
| C6 | 登记了 `net` 的判据**不得出现在 pre-commit 层** | 提交要在网上跑——离线下不来，且把秒级预算拖垮 |

## 为什么是「扫描 ⊆ 声明」，不是两边相等

证据方向是单向的：扫描看得见的（`import urllib.request` / `write_text`）声明必须承认；
声明看得见的（`subprocess` 里跑 `git fetch`）扫描看不见。要求相等只能靠**抹掉声明**
来换绿灯，那是假账。

## 为什么读源码而不是装好的包

装好的包是**上一个发版**。改完源码还没发版时，扫描会看不到改动 → 假绿。
所以走 `carriers.yml` 的 `gate-suite` 载体定位源码树；找不到就 exit 3（环境错），
绝不「读不到 → 通过」。

退出码：0 通过 / 1 有阻断 / 2 用法错 / 3 环境错。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # tools/gate/x.py -> 仓根
GATE = ROOT / "tools" / "gate"
DECL = GATE / "gate-effects.yml"
LAYERS = GATE / "gate-layers.yml"
CARRIERS = GATE / "carriers.yml"


def _carrier_path(carrier_id: str) -> Path:
    """从 carriers.yml 读载体位置（位置唯一真相，不在这里再拼一遍路径）。"""
    if not CARRIERS.is_file():
        raise FileNotFoundError(f"缺载体声明：{CARRIERS}")
    cur = None
    for raw in CARRIERS.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].rstrip() if not raw.lstrip().startswith("#") else ""
        s = line.strip()
        if s.startswith("- "):
            cur = {}
            s = s[2:]
        if cur is not None and ":" in s:
            k, v = s.split(":", 1)
            cur[k.strip()] = v.strip().strip("'\"")
            if cur.get("id") == carrier_id and cur.get("path"):
                return ROOT.parent / cur["path"]
    raise KeyError(f"carriers.yml 里没有 id={carrier_id}")


def _load_effects() -> dict[str, set[str]]:
    """解析 `gate-effects.yml`（形态固定：`effects:` 下 `id: "csv"`）。

    不引 PyYAML：这份检查要能在 pre-commit 层的裸解释器上跑（与 check_hook_layers 同源纪律）。
    """
    out: dict[str, set[str]] = {}
    in_block = False
    for raw in DECL.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].rstrip() if not raw.lstrip().startswith("#") else ""
        if not line.strip():
            continue
        if re.match(r"^effects:\s*$", line):
            in_block = True
            continue
        if in_block:
            m = re.match(r'^\s+([\w-]+):\s*"([^"]*)"\s*$', line)
            if m:
                out[m.group(1)] = {x.strip() for x in m.group(2).split(",") if x.strip()}
    return out


def _load_precommit() -> set[str]:
    """pre-commit 层里出现过的标识（字面量，供 C6 反查）。"""
    ids: set[str] = set()
    cur = ""
    for raw in LAYERS.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^  ([a-z-]+):\s*$", line)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r'^\s+-\s+"([^"]+)"', line)
        if m and cur == "pre-commit":
            ids.add(m.group(1))
    return ids


def _scan(suite: Path) -> dict[str, dict]:
    """AST 扫判据源码（扫描器在被扫的包里，随套件一起发版）。"""
    sys.path.insert(0, str(suite.parents[1]))       # .../src
    from allin_governance._gatesuite.effects import scan_dir  # noqa: PLC0415

    return scan_dir(suite / "gates")


def _check() -> tuple[list[str], list[str]]:
    blocks: list[str] = []
    notes: list[str] = []
    suite = _carrier_path("gate-suite")
    if not suite.is_dir():
        raise FileNotFoundError(f"判据套件源码不在声明位置：{suite}")

    scanned = _scan(suite)
    declared = _load_effects()
    precommit = _load_precommit()

    # C5：扫描出的副作用必须有声明
    for module, result in scanned.items():
        if not result["parse"]:
            blocks.append(f"C5 {module}: 源码扫不动（语法错/版本差异），副作用面未知")
            continue
        rid = module.replace("_", "-")               # g04_push_evidence -> g04-push-evidence
        want = {flag for flag in ("net", "write") if result[flag]}
        if want - declared.get(rid, set()):
            blocks.append(f"C5 {rid}: 扫描出 {sorted(want)} 但未在 gate-effects.yml 登记"
                          f"（命中：{'；'.join(result['hits'][:3])}）")

    # C6：联网判据不得进 pre-commit
    for rid, effects in declared.items():
        if "net" in effects and any(rid in token or rid.replace("-", "_") in token
                                    for token in precommit):
            blocks.append(f"C6 {rid}: 声明了 net，却出现在 pre-commit 层（该层必须离线）")

    only_read = sum(1 for r in scanned.values() if not r["net"] and not r["write"])
    only_self = sum(1 for r in scanned.values() if r["write_in_selfcheck"])
    notes.append(f"扫描 {len(scanned)} 条判据：读路径只读 {only_read} 条，"
                 f"仅自检写盘 {only_self} 条，声明例外 {len(declared)} 条")
    if not declared:
        notes.append("没有任何例外（全部判据只读离线）")
    return blocks, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="check-gate-effects",
                                 description="判据副作用面：扫描 ↔ 声明双向校验")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        blocks, notes = _check()
    except Exception as exc:                          # noqa: BLE001  环境错要响亮
        print(f"[env] {exc}", file=sys.stderr)
        return 3
    if args.json:
        print(json.dumps({"gate": "gate-effects", "ok": not blocks,
                          "blocking": blocks, "notes": notes}, ensure_ascii=False))
    else:
        for n in notes:
            print(f"  note: {n}")
        for b in blocks:
            print(f"  BLOCK {b}")
        print(f"== gate-effects: {'PASS' if not blocks else 'FAIL'}（{len(blocks)} 处）")
    return 0 if not blocks else 1


if __name__ == "__main__":
    raise SystemExit(main())
