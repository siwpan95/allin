#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_hook_layers.py —— 门禁层归属的防漂移判据（SPEC-207 §3.2）。

## 判什么

| # | 校验 | 失败意味着 |
| --- | --- | --- |
| C1 | 三个 hook 脚本存在且可执行 | 钩子被删/权限丢失，那层的判据静默消失 |
| C2 | core.hooksPath 指向 tools/gate/hooks | 钩子不进 .git/hooks 就等于没装（新克隆会缺） |
| C3 | 声明里某层的标识，实际在该层脚本中出现 | 声明与实现漂移（改了声明没改脚本） |
| C4 | 该层脚本里出现的判据标识，在声明里登记过 | 偷偷加判据不记账（别人不知道它跑在哪层） |

C3/C4 **双向**：单向只能防一半——漏登与多登是两种不同的错。
（这条与 O1 的 `not-applicable.yml` 同构：判据的元信息也要可校验。）

## 为什么在 pre-commit 层

它**离线**、**秒级**（读几个小文件、grep 几次），符合 SPEC-207 §2.1 的归属判据。
而且它判的正是「哪层放什么」，放在最内层最能早发现。

用法：`python tools/gate/check_hook_layers.py [--json]`
退出码：0 全绿 / 1 有阻断 / 2 用法错 / 3 环境错（缺声明文件）
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

# Windows runner 默认 cp1252，中文输出会 UnicodeEncodeError；统一 UTF-8。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parents[2]
HOOKS = ROOT / "tools" / "gate" / "hooks"
DECL = ROOT / "tools" / "gate" / "gate-layers.yml"

#: 每层对应哪个 hook 脚本（commit-msg 只校验 message 格式，不承载判据，故不列）
LAYER_SCRIPT = {
    "pre-commit": "pre-commit",
    "pre-push": "pre-push",
}

#: 除 hook 之外，**该层真正干活的脚本**（2026-12-01 补）。
#:
#: 为什么：pre-commit 钩子只是薄壳，它 `npm run check:precommit` → `scripts/run_fast_gates.sh`，
#: 十个检查器都写在那份脚本里。只扫 hook 等于只查了「门牌」，没查「屋里谁在干活」——
#: 往 run_fast_gates.sh 里加一条检查器，C4 完全看不见（这是本仓 W 类漂移的最后一个洞）。
LAYER_SOURCES = {
    "pre-commit": ("scripts/run_fast_gates.sh",),
}

#: C4 白名单：这些词在 hook 脚本里出现属正常（解释器、通用工具），不是"判据标识"
IGNORE_TOKENS = {
    "python", "python.exe", "sh", "bash", "npm", "node", "git", "ls", "cd", "echo",
    "rev-parse", "show-toplevel", "-x", "check:precommit",
}


def _load_decl() -> dict:
    """读声明。只支持本仓实际使用的极简 YAML 形状（layers: / 缩进两项 / - "x"），
    避免为了一个声明文件引入 PyYAML 依赖（pre-commit 层要能在无 PyYAML 的解释器上跑）。
    """
    if not DECL.is_file():
        raise FileNotFoundError(str(DECL))
    layers: dict[str, list[str]] = {}
    cur: str | None = None
    for raw in DECL.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^  ([a-z-]+):\s*$", line)
        if m:
            cur = m.group(1)
            layers[cur] = []
            continue
        m = re.match(r'^\s+-\s+"([^"]+)"', line)
        if m and cur:
            layers[cur].append(m.group(1))
    return layers


def _check() -> tuple[list[str], list[str]]:
    blocks: list[str] = []
    notes: list[str] = []

    try:
        decl = _load_decl()
    except FileNotFoundError:
        return [f"C0 缺声明文件 {DECL}（SPEC-207 §3.1 的唯一真相）"], notes

    # C1 存在且可执行
    for layer, name in LAYER_SCRIPT.items():
        p = HOOKS / name
        if not p.is_file():
            blocks.append(f"C1 {layer}: 缺 {p.relative_to(ROOT)}")
        elif not sys.platform.startswith("win") and not (p.stat().st_mode & 0o111):
            # Windows 上 git 不按 mode 判可执行，而是看 shebang / 文件头，
            # 所以执行位检查只在 posix 有意义（2026-12-01：本机实测 pre-commit 一直是 644 却能跑）。
            blocks.append(f"C1 {layer}: {p.relative_to(ROOT)} 不可执行（钩子不生效）")

    # C2 core.hooksPath
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "config", "--get", "core.hooksPath"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        out = ""
    if out.replace("\\", "/").rstrip("/") != "tools/gate/hooks":
        blocks.append(f"C2 core.hooksPath = {out or '(未设置)'}，应为 tools/gate/hooks")

    # C3/C4 双向（扫 hook + 该层真正干活的脚本）
    for layer, name in LAYER_SCRIPT.items():
        p = HOOKS / name
        if not p.is_file():
            continue
        texts = [p.read_text(encoding="utf-8", errors="replace")]
        for rel in LAYER_SOURCES.get(layer, ()):
            extra = ROOT / rel
            if extra.is_file():
                texts.append(extra.read_text(encoding="utf-8", errors="replace"))
            else:
                # 声明存在但文件没了：那是新的漂移，别静默
                blocks.append(f"C3 {layer}: 层脚本 {rel} 不存在（LAYER_SOURCES 声明了它）")
        joined = "\n".join(texts)
        declared = decl.get(layer, [])

        for token in declared:
            if token not in joined:
                blocks.append(f"C3 {layer}: 声明了 {token!r} 但脚本里没有（声明与实现漂移）")

        # C4：脚本里出现的「像判据」的字面量，必须登记。
        # 只在**非注释行**里找 —— 注释里的 "重跑：python tools/build_portfolio.py --apply"
        # 是给失败者的提示，不是判据调用（2026-12-01 实测：不过滤注释会一次报 8 条假红）。
        # 排除注释行与 echo 行：两者都是「给人看的提示」，不是判据调用。
        # 2026-12-01 实测：pre-commit 的 echo 里写着「全量核查：npm run check」，
        # 不过滤会把 run_all_gates.sh 误判成 pre-commit 层的判据。
        code_lines = [ln for ln in joined.splitlines()
                      if not ln.lstrip().startswith("#") and not ln.lstrip().startswith("echo")]
        code = "\n".join(code_lines)
        for token in sorted(set(re.findall(r"[A-Za-z0-9_:./-]+\.(?:py|sh|ps1|mjs)|[a-z]+:[a-z-]+", code))):
            if token in IGNORE_TOKENS or token in declared:
                continue
            # 只认「当前目录下的判据脚本」形态：tools/gate/xxx.py 或裸 xxx.py；
            # 绝对路径 / .venv 内的包路径是**运行位置**，不是判据标识，不要求登记。
            if token.startswith(("/", ".venv", "site-packages")) or "site-packages" in token:
                continue
            if not (token.endswith(".py") or token.endswith(".sh") or token.endswith(".ps1")):
                continue
            blocks.append(f"C4 {layer}: 脚本里出现 {token!r} 但未在 gate-layers.yml 登记（不记账）")

    if not blocks:
        notes.append(f"三层声明齐备：{', '.join(f'{k}={len(v)}' for k, v in decl.items())}")
    return blocks, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="check-hook-layers", description="门禁层归属防漂移（SPEC-207）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        blocks, notes = _check()
    except Exception as exc:  # noqa: BLE001  环境错要响亮，不静默通过
        print(f"[env] {exc}", file=sys.stderr)
        return 3

    if args.json:
        print(json.dumps({"gate": "hook-layers", "ok": not blocks,
                          "blocking": blocks, "notes": notes}, ensure_ascii=False))
    else:
        for n in notes:
            print(f"  note: {n}")
        for b in blocks:
            print(f"  BLOCK {b}")
        print(f"== hook-layers: {'PASS' if not blocks else 'FAIL'}（{len(blocks)} 处）")
    return 0 if not blocks else 1


if __name__ == "__main__":
    raise SystemExit(main())
