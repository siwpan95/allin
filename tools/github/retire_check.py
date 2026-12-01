#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A 步（删 GitHub 仓）的就绪检查 + 待执行命令打印机（2026-12-01）。

背景：全哥指令「先 B 再 A」。B（推 `ARCHIVED.md` 墓碑）已在本机完成，9/9。
A（`DELETE /repos/{owner}/{repo}`）本机做不了：`api.github.com` 不可达 + `GITHUB_TOKEN` 无
`delete_repo` 权限。所以把 A 做成**可随时执行**的一步：先跑本脚本核前置，再照它打印的命令删。

## 删前两条前置（缺一不许删）

1. **墓碑在**：GitHub 各仓根有 `ARCHIVED.md`（否则访客点进来只看到旧门面，以为仓还在用）；
2. **历史落地**：对应合集的 `archive/<原仓名>` 分支在，且 HEAD 与文档记录的 SHA 相符
   （否则删了才发现历史没进去 = 真丢）。

两条都由本脚本现场核（GitHub 侧用 `git ls-remote`，走 SSH，不需要 API；合集侧查 Gitee）。

用法：
    python tools/github/retire_check.py            # 只核前置并打印命令
    python tools/github/retire_check.py --json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TIERING = ROOT / "docs" / "事实源" / "tiering.yaml"
OWNER = "siwpan95"
# 备份区根：默认从仓根相对推导（allin 在 <发布区>/allin，备份区与发布区同级：
# <发布区>/../_repos_frozen_backup_2026-12-01）；布局不同的机器用
# ALLIN_REPOS_FROZEN_BACKUP 覆盖。不在源码里写死盘符（g01 铁律）。
# ⚠ 不能写 `Path(env或"") or 默认`——Path("") 恒为真值，兜底永不触发。
_env_backup = os.environ.get("ALLIN_REPOS_FROZEN_BACKUP")
BACKUP = Path(_env_backup) if _env_backup else ROOT.parents[1] / "_repos_frozen_backup_2026-12-01"
GITEE_OWNER = "siwpan"


def sh(*args: str) -> str:
    p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.stdout if p.returncode == 0 else ""


def retired_rows() -> list[dict]:
    """从 tiering.yaml 取「本轮退休」的 9 条（含合集与归档 SHA）。派生，不另存一份名单。"""
    text = TIERING.read_text(encoding="utf-8")
    rows = []
    for block in re.split(r"(?m)^(?=- repo:)", text):
        if "retired_at: 2026-12-01" not in block:
            continue
        repo = re.search(r"- repo:\s*(\S+)", block)
        target = re.search(r"archive_target:\s*(\S+)", block)
        sha = re.search(r"SHA 复核相符（(\w+)）", block)
        if repo and target and sha:
            rows.append({"repo": repo.group(1), "target": target.group(1), "sha": sha.group(1)})
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="retire-check", description="GitHub 删仓前置检查")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    rows = retired_rows()
    if not rows:
        print("[env] tiering.yaml 里没有 retired_at: 2026-12-01 的记录", file=sys.stderr)
        return 3

    by_target: dict[str, list[dict]] = {}
    for r in rows:
        by_target.setdefault(r["target"], []).append(r)

    archive_ok: dict[str, bool] = {}
    for target, items in by_target.items():
        heads = sh("git", "ls-remote", "--heads", f"https://gitee.com/{GITEE_OWNER}/{target}.git")
        for it in items:
            archive_ok[it["repo"]] = bool(
                re.search(rf"{it['sha']}\w*\s+refs/heads/archive/{re.escape(it['repo'])}$",
                          heads, re.MULTILINE))

    tomb_ok: dict[str, bool] = {}
    for it in rows:
        url = f"git@github.com:{OWNER}/{it['repo']}.git"
        # `ls-remote` 只能看到 ref，看不到树。用**两件事**合成一个可信判断：
        #   ① 本地备份目录里有 ARCHIVED.md（墓碑确实被提交过）；
        #   ② 本地 HEAD == 远端 HEAD（那个提交确实推上去了）。
        # 只看 ① 会被「提交了没推」骗；只看 ② 会被「推了别的提交」骗。
        remote_head = sh("git", "ls-remote", url, "HEAD").split("\t")[0].strip()
        home = BACKUP / it["repo"]
        local_head = ""
        has_tomb = False
        if home.is_dir():
            local_head = sh("git", "-C", str(home), "rev-parse", "HEAD").strip()
            has_tomb = (home / "ARCHIVED.md").is_file()
        tomb_ok[it["repo"]] = bool(remote_head and local_head and remote_head == local_head and has_tomb)

    ready = [it["repo"] for it in rows if archive_ok.get(it["repo"]) and tomb_ok.get(it["repo"])]
    blocked = [it["repo"] for it in rows if it["repo"] not in ready]

    if args.json:
        print(json.dumps({"ready": ready, "blocked": blocked, "rows": rows}, ensure_ascii=False))
    else:
        print(f"A 步就绪检查：{len(ready)}/{len(rows)} 可删")
        for it in rows:
            marks = ("归档✅" if archive_ok.get(it["repo"]) else "归档❌",
                     "墓碑✅" if tomb_ok.get(it["repo"]) else "墓碑�❌")
            print(f"  {it['repo']:24} {it['target']:18} {' '.join(marks)}")
        if blocked:
            print(f"\n前置未满足、暂不可删：{blocked}")
        print("\n# 条件具备时（网络可达 + 令牌含 delete_repo）逐条执行：")
        for r in ready:
            print(f"gh repo delete {OWNER}/{r} --yes")
    return 0 if not blocked else 1


if __name__ == "__main__":
    raise SystemExit(main())
