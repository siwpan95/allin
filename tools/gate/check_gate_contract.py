#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""判据的**程序化入口**声明校验（W1）：`scan` 有就有、没有就明说。

## 为什么要这条（2026-12-01）

20 条判据里 13 条提供 `scan()`（可被程序化调用），7 条只提供 `main()`。
但「哪 13 条」此前只存在于**读代码的人的脑子里**：

- 想统一收集各判据的读数 → 得先试一遍才知道谁会报 `AttributeError`；
- 有人删了某条的 `scan()`（或反过来加了一条）→ **没有任何检查会红**。

## 口径（承本仓既有纪律）

`registry.json` 的 `scope_comment` 早就写下了这条口径：

> 缺省（不写这两个键）= **未声明 = 不可判定**，不是「全部」也不是「无」

`scan` 沿用同一条：**缺这个字段不是「没有」，是「没声明」**，一律判红。
这与 MCP 规范的能力协商同源：「只使用协商过的能力」——没协商的能力不许假设存在。

## 判据

| # | 查什么 | 失败意味着 |
| --- | --- | --- |
| C7 | 每条判据都显式声明 `scan: true/false` | 有人新增判据没声明（消费方只能猜） |
| C8 | 声明与源码一致（模块级 `def scan(` 是否存在） | 声明与实现漂移——两个方向都算：声明 true 却没有、声明 false 却有 |

退出码：0 通过 / 1 有阻断 / 2 用法错 / 3 环境错。
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARRIERS = ROOT / "tools" / "gate" / "carriers.yml"


def _carrier_path(carrier_id: str) -> Path:
    """载体位置读声明（`carriers.yml`），不在这里再拼一遍路径。"""
    if not CARRIERS.is_file():
        raise FileNotFoundError(f"缺载体声明：{CARRIERS}")
    cur: dict[str, str] | None = None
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


def _has_module_scan(text: str) -> bool:
    """模块级 `def scan(` 是否存在。

    用 AST 而不是 `"def scan(" in text`：后者会被注释、字符串、内嵌类的同名方法骗到
    （本套件里 `selfcheck_fixtures` 就有类的 `scan` 方法，字符串匹配会误判）。
    """
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    return any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "scan"
               for node in tree.body)


def _check() -> tuple[list[str], list[str]]:
    blocks: list[str] = []
    notes: list[str] = []
    suite = _carrier_path("gate-suite")
    registry_path = suite / "registry.json"
    if not registry_path.is_file():
        raise FileNotFoundError(f"判据套件里没有 registry.json：{registry_path}")
    gates = json.loads(registry_path.read_text(encoding="utf-8")).get("gates") or []

    declared_true = 0
    for gate in gates:
        gid = gate.get("id") or "<无 id>"
        module = suite / "gates" / Path(str(gate.get("script") or "")).name
        if not module.is_file():
            blocks.append(f"C8 {gid}: script 指向的模块不存在（{gate.get('script')}）")
            continue
        has = _has_module_scan(module.read_text(encoding="utf-8", errors="replace"))

        if "scan" not in gate:
            blocks.append(f"C7 {gid}: 未声明 scan（缺省不是「没有」而是「没声明」，见 registry 的 scope 口径）")
            continue
        want = bool(gate["scan"])
        declared_true += want
        if want != has:
            blocks.append(f"C8 {gid}: 声明 scan={want}，源码里{'有' if has else '没有'}模块级 def scan")
        elif not want:
            notes.append(f"{gid}: 只提供 main()（无程序化入口，已声明）")

    notes.insert(0, f"判据 {len(gates)} 条：声明 scan=true {declared_true} 条 / "
                    f"false {len(gates) - declared_true} 条")
    return blocks, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="check-gate-contract",
                                 description="判据程序化入口（scan）的声明校验")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet-notes", action="store_true", help="只打汇总，不逐条列 scan=false")
    args = ap.parse_args(argv)
    try:
        blocks, notes = _check()
    except Exception as exc:                          # noqa: BLE001  环境错要响亮
        print(f"[env] {exc}", file=sys.stderr)
        return 3
    if args.json:
        print(json.dumps({"gate": "gate-contract", "ok": not blocks,
                          "blocking": blocks, "notes": notes}, ensure_ascii=False))
        return 0 if not blocks else 1
    shown = notes[:1] + ([] if args.quiet_notes else notes[1:])
    for n in shown:
        print(f"  note: {n}")
    for b in blocks:
        print(f"  BLOCK {b}")
    print(f"== gate-contract: {'PASS' if not blocks else 'FAIL'}（{len(blocks)} 处）")
    return 0 if not blocks else 1


if __name__ == "__main__":
    raise SystemExit(main())
