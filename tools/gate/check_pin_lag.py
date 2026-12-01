#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""消费滞后：宿主钉的版本 vs 上游仓当前版本，按**声明的容忍度**判。

## 为什么需要它（2026-12-01）

`requirements-dev.txt` 钉 `govrule==1.31.11`，而上游 govrule 仓已是 `1.31.15`。
四个 patch 的差距**没有任何判据在看**——这类漂移不响，因为两头都「自洽」：
宿主装的就是它声明的那版，上游也正常发版。真正的问题是**没人知道两者的差额**。

## 口径（SemVer 2.0.0 §6–§8，写在 `pins.yml`）

| 差额形态 | 判定 |
| --- | --- |
| 同 major+minor，patch 差 ≤ `allow_patch` | ok（仅向后兼容的缺陷修复） |
| 同 major+minor，patch 差 > `allow_patch` | **fail**（超出声明容忍度） |
| 上游 minor 更高 | **fail**（minor 含新增功能/废弃标记，要人看） |
| upstream major 更高 | **fail**（不兼容变更） |
| 宿主比上游还新 | **fail**（钉了上游不存在的版本） |
| 上游仓不在 / 读不到版本 | **skip**（不是 pass：「看不见」推不出「一致」） |

`allow_major` 故意不提供：major 差距永远该红。

退出码：0 通过 / 1 有阻断 / 3 环境错。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECL = ROOT / "tools" / "gate" / "pins.yml"
REPOS = ROOT.parent

_VERSION = re.compile(r'^__version__\s*=\s*"([^"]+)"', re.MULTILINE)
_PIN = re.compile(r"(?m)^\s*([\w.-]+)\s*==\s*([\w.]+)\s*$")
_SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)")


def _parse(text: str) -> tuple[int, int, int] | None:
    m = _SEMVER.match(text.strip())
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def _read_block() -> dict[str, dict]:
    """解析 `pins.yml`（形态固定：`lag:` 下每个包一组缩进键值）。

    不引 PyYAML：这条判据要能在 pre-commit 的裸解释器上跑（与其它 gate 同源纪律）。
    """
    if not DECL.is_file():
        return {}
    out: dict[str, dict] = {}
    cur: dict | None = None
    name: str = ""
    in_lag = False
    for raw in DECL.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].rstrip() if not raw.lstrip().startswith("#") else ""
        if not line.strip():
            continue
        if re.match(r"^lag:\s*$", line):
            in_lag = True
            continue
        if not in_lag:
            continue
        m = re.match(r"^  ([\w.-]+):\s*$", line)
        if m:
            name = m.group(1)
            out[name] = {}
            cur = out[name]
            continue
        m = re.match(r"^    ([\w_]+):\s*(.*)$", line)
        if m and cur is not None:
            key, val = m.group(1), m.group(2).strip().strip("\"'")
            cur[key] = val
    return out


def _pin_value(pin_in: str, package: str) -> str:
    path = ROOT / pin_in
    if not path.is_file():
        return ""
    for name, ver in _PIN.findall(path.read_text(encoding="utf-8", errors="replace")):
        if name == package:
            return ver
    return ""


def _upstream_value(spec: dict) -> tuple[str, str]:
    """返回 (版本串, 说明)。读不到就返回空串——由调用方判 skip。"""
    upstream = spec.get("upstream", "")
    if not upstream:
        return "", "声明里没有 upstream"
    home = REPOS / upstream
    if not home.is_dir():
        return "", f"上游仓不在发布区：{home}"
    rel = spec.get("upstream_version_file", "")
    if rel:
        f = home / rel
        if f.is_file():
            m = _VERSION.search(f.read_text(encoding="utf-8", errors="replace"))
            if m:
                return m.group(1), ""
        else:
            return "", f"上游版本文件不在：{f}"
    return "", f"在 {home} 里读不到版本"


def check() -> tuple[list[str], list[str], list[str]]:
    blocks: list[str] = []
    notes: list[str] = []
    skips: list[str] = []
    spec_all = _read_block()
    if not spec_all:
        skips.append("pins.yml 没有 lag 段——本仓不跟踪上游滞后")
        return blocks, notes, skips

    for package, spec in spec_all.items():
        pin_in = spec.get("pin_in", "requirements-dev.txt")
        pinned = _pin_value(pin_in, package)
        upstream, why = _upstream_value(spec)
        if not pinned:
            skips.append(f"{package}: {pin_in} 里没有 `{package}==x.y.z`（未声明 ≠ 一致）")
            continue
        if not upstream:
            skips.append(f"{package}: {why}（看不见上游 ≠ 跟上上游）")
            continue

        p, u = _parse(pinned), _parse(upstream)
        if not p or not u:
            blocks.append(f"{package}: 版本号不可解析（钉 {pinned} / 上游 {upstream}）")
            continue

        allow_patch = int(spec.get("allow_patch", "0") or 0)
        allow_minor = int(spec.get("allow_minor", "0") or 0)
        base = f"{package}: 钉 {pinned} / 上游 {upstream}"

        if p > u:
            blocks.append(f"{base} —— 钉的版本比上游还新（上游没有这版）")
        elif p[0] != u[0]:
            blocks.append(f"{base} —— major 差 {u[0] - p[0]}（不兼容变更，必须人工升级）")
        elif u[1] != p[1]:
            lag = u[1] - p[1]
            if lag > allow_minor:
                blocks.append(f"{base} —— minor 落后 {lag}（新功能/废弃标记，需人工评审后升 pin）")
            else:
                notes.append(f"{base} —— minor 落后 {lag}，在声明容忍内")
        elif u[2] > p[2]:
            lag = u[2] - p[2]
            if lag > allow_patch:
                blocks.append(f"{base} —— patch 落后 {lag} 超过声明容忍 {allow_patch}"
                              f"（要么升 pin，要么在 pins.yml 说明为什么放宽）")
            else:
                notes.append(f"{base} —— patch 落后 {lag}，在声明容忍 {allow_patch} 内")
        else:
            notes.append(f"{base} —— 一致")

    return blocks, notes, skips


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="check-pin-lag",
                                 description="消费滞后：宿主钉的版本 vs 上游仓当前版本")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        blocks, notes, skips = check()
    except Exception as exc:                              # noqa: BLE001
        print(f"[env] {exc}", file=sys.stderr)
        return 3
    if args.json:
        print(json.dumps({"gate": "pin-lag", "ok": not blocks, "blocking": blocks,
                          "notes": notes, "skipped": skips}, ensure_ascii=False))
    else:
        for s in skips:
            print(f"  SKIP {s}")
        for n in notes:
            print(f"  note: {n}")
        for b in blocks:
            print(f"  BLOCK {b}")
        print(f"== pin-lag: {'PASS' if not blocks else 'FAIL'}（{len(blocks)} 处）")
    return 0 if not blocks else 1


if __name__ == "__main__":
    raise SystemExit(main())
