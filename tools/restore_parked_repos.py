"""把 2026-11-29 停放的 74 个项目仓移回发布区，并逐仓核对。

停放记录见停放区里的 `README.md`（目录名 `repos-parked-<日期>`，与本脚本同级）：四仓要能被单独验证，另 74 个项目会
干扰体检与计数，故按用户指令先移出，待四仓稳定后依次移回。

这个脚本做三件事，缺一不可：

1. **移动**：同盘 `shutil.move`（= rename，不搬 210 GB 数据）；被进程占用时重试；
2. **核对**：`HEAD` 必须与 `MANIFEST.json` 记的一致，`dirty` 数量也要一致——
   搬一趟回来就少个提交，等于把资产弄丢了；
3. **可回滚**：任何一仓校验失败就**停下**，不继续搬后面的。

默认 dry-run。`--yes` 才真动。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

#: 发布区 = 本仓的上一级（脚本在 `<发布区>/allin/tools/`）。不写盘符：换了盘符只是换个挂载点，
#: 写死的路径会让这个脚本只在写它的那台机器上成立（铁律 5）。
REPOS = Path(__file__).resolve().parents[2]


def default_parked(repos: Path) -> Path:
    """停放区默认取同级里最新的 `repos-parked-*`——目录名带日期，猜不出来也不该猜。"""
    siblings = sorted(repos.parent.glob("repos-parked-*"), key=lambda p: p.name)
    return siblings[-1] if siblings else repos.parent / "repos-parked"


def _git(repo: Path, *args: str) -> tuple[int, str]:
    proc = subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, (proc.stdout or proc.stderr).strip()


def _move(src: Path, dst: Path, attempts: int = 5) -> None:
    """同盘 move；Windows 上目录可能被杀软/资源管理器占用，重试而不是放弃。"""
    last: Exception | None = None
    for i in range(attempts):
        try:
            shutil.move(str(src), str(dst))
            return
        except OSError as exc:                       # WinError 32 等
            last = exc
            time.sleep(1.5 * (i + 1))
    raise OSError(f"{src} → {dst} 移动失败（{attempts} 次）：{last}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="把停放的 74 仓移回发布区并逐仓核对")
    ap.add_argument("--parked", type=Path, default=None)
    ap.add_argument("--repos", type=Path, default=REPOS)
    ap.add_argument("--limit", type=int, default=0, help="只搬前 N 个（分批验证用；0 = 全部）")
    ap.add_argument("--yes", action="store_true", help="真搬；不给就只打印计划")
    args = ap.parse_args(argv)

    args.parked = args.parked or default_parked(args.repos)
    manifest = json.loads((args.parked / "MANIFEST.json").read_text(encoding="utf-8"))
    rows = manifest["repos"][: args.limit or None]
    print(f"停放 {manifest['count']} 个 → 本次处理 {len(rows)} 个；"
          f"{args.parked} → {args.repos}")

    moved: list[str] = []
    for row in rows:
        name = row["name"]
        src, dst = args.parked / name, args.repos / name
        if not src.is_dir():
            if dst.is_dir():
                print(f"  skip {name}：已在发布区")
                continue
            print(f"  [FAIL] {name}：停放区没有这个目录", file=sys.stderr)
            return 1
        if dst.exists():
            print(f"  [BLOCK] {name}：发布区已存在同名目录，不覆盖", file=sys.stderr)
            return 1
        if not args.yes:
            print(f"  dry {name:<26} {row['branch']:<8} {row['head'][:8]}")
            continue

        _move(src, dst)
        code, head = _git(dst, "rev-parse", "HEAD")
        if code != 0 or head != row["head"]:
            print(f"  [FAIL] {name}：HEAD {head[:12] if code == 0 else '(读不到)'} "
                  f"≠ 清单 {row['head'][:12]}；已停下，后续不再搬", file=sys.stderr)
            return 1
        _code, status = _git(dst, "status", "--porcelain")
        dirty = len([line for line in status.splitlines() if line.strip()])
        if dirty != row["dirty"]:
            print(f"  [FAIL] {name}：改动数 {dirty} ≠ 清单 {row['dirty']}；已停下", file=sys.stderr)
            return 1
        moved.append(name)
        print(f"  ok  {name:<26} {head[:8]}  dirty={dirty}")

    if not args.yes:
        print("\n（dry-run）不动任何东西。加 --yes 执行。")
        return 0
    print(f"\n移回 {len(moved)} 个。下一步：跑 publish_area_gate 与 repo_hygiene --all 复核口径。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
