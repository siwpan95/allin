#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""sync_declared_versions.py —— 把**消费方声明面**对齐到已发布版本。

**为什么需要它**：公共核（allin-governance）/ govrule 每次发版后，allin 仓的
三处版本声明就落后了：

- `requirements-dev.txt` 的 `allin-governance==` / `govrule==` 两个 pin；
- `README.md` 的「当前版本 `X`」；
- `architecture/system-architecture.svg` 的「allin-governance（PyPI，X）」。

装上真实的新版本后，这三处对不上就会被
`check_deps_pin`（声明 ↔ 实装）、`check_readme_refs`（门面真值）、
`check_arch_assets`（图 ↔ 实装）三条**同时**判红 —— 而那三条红的成因
**不在本仓代码**，是「发了版没升声明面」的欠账。2026-12-01 本机实测踩过：
公共核发 2.5.29 后，这三条立刻全红。

**用法**：
    python tools/gate/sync_declared_versions.py                 # 自动取已发布版本并改
    python tools/gate/sync_declared_versions.py --check         # 只报不改（CI 用）
    python tools/gate/sync_declared_versions.py --kernel-version 2.5.29 --govrule-version 1.31.16

**零依赖**（只用标准库）：与本仓「Python 零依赖是硬约束」一致（见 g09 判据注释）。
**不自动推送**：改完由调用方（人或 CI 的 PR 流程）审阅后入库 —— 声明面是本仓的对外口径，
不该被一个脚本悄悄改掉。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import version_surface  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PYPI_JSON = "https://pypi.org/pypi/{pkg}/json"


def pypi_latest_version(pkg: str, timeout: int = 20) -> str:
    """取 PyPI 上该包的最新版本；不可达时返回空串（由调用方决定回退）。"""
    try:
        with urllib.request.urlopen(PYPI_JSON.format(pkg=pkg), timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return str(data.get("info", {}).get("version", "") or "")
    except Exception:                                    # 网络不可达 / 包名不存在
        return ""


def local_govrule_version(repos: Path) -> str:
    """从发布区里的 govrule 仓读版本。

    govrule 的 pyproject **没有静态 version**（动态版本），所以按优先级取：
    ① 最新 git tag（发版线的事实）② 包内 `__version__`。
    """
    import subprocess
    repo = repos / "govrule"
    if not repo.is_dir():
        return ""
    try:
        out = subprocess.run(["git", "-C", str(repo), "describe", "--tags", "--abbrev=0"],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        if out:
            return out[1:] if out.startswith("v") else out
    except Exception:
        pass
    try:
        init = repo / "src" / "govrule" / "__init__.py"
        if init.is_file():
            m = re.search(r'(?m)^__version__\s*=\s*"([^"]+)"', init.read_text(encoding="utf-8"))
            if m:
                return m.group(1)
    except OSError:
        pass
    return ""


def local_kernel_version(repos: Path) -> str:
    """从发布区里的公共核仓读 VERSION（源码版本，可能领先于已发布版）。"""
    vf = repos / "allin-governance" / "VERSION"
    if vf.is_file():
        return vf.read_text(encoding="utf-8").strip()
    return ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sync-declared-versions",
                                 description="把 pin / README / 架构图对齐到已发布版本")
    ap.add_argument("--kernel-version", default="", help="公共核已发布版本（默认取 PyPI 最新）")
    ap.add_argument("--govrule-version", default="", help="govrule 版本（默认取发布区里的仓）")
    ap.add_argument("--repos", type=Path, default=ROOT.parent, help="发布区根（默认仓的父目录）")
    ap.add_argument("--check", action="store_true", help="只报不改（CI 用；有差异 exit 1）")
    args = ap.parse_args(argv)

    kernel = args.kernel_version or pypi_latest_version("allin-governance")
    if not kernel:
        kernel = local_kernel_version(args.repos)
    govrule = args.govrule_version or pypi_latest_version("govrule") or local_govrule_version(args.repos)

    if not kernel or not govrule:
        print(f"版本取不到：公共核={kernel or '空'} / govrule={govrule or '空'}", file=sys.stderr)
        return 2

    if args.check:
        # 只看不改：把当前声明读出来与目标比对
        req = (ROOT / "requirements-dev.txt").read_text(encoding="utf-8")
        pin_k = re.search(r"(?m)^allin-governance==([^\s]+)$", req)
        pin_g = re.search(r"(?m)^govrule==([^\s]+)$", req)
        rd = (ROOT / "README.md").read_text(encoding="utf-8")
        rm = re.search(r"当前版本 `([^`]+)`", rd)
        svg = (ROOT / "architecture" / "system-architecture.svg").read_text(encoding="utf-8")
        sm = re.search(r"allin-governance（PyPI[，,]\s*([^）)]+)[）)]", svg)
        want = {"pin_kernel": kernel, "pin_govrule": govrule,
                "readme": kernel, "svg": kernel}
        have = {"pin_kernel": pin_k.group(1) if pin_k else "",
                "pin_govrule": pin_g.group(1) if pin_g else "",
                "readme": rm.group(1) if rm else "",
                "svg": sm.group(1).strip() if sm else ""}
        diffs = [f"{k}: 现 {have[k]} / 应 {want[k]}" for k in want if have[k] != want[k]]
        if diffs:
            print("声明面落后：")
            for d in diffs:
                print("  -", d)
            return 1
        print(f"声明面已对齐（公共核 {kernel} / govrule {govrule}）")
        return 0

    changes = version_surface.sync_declared_versions(
        root=ROOT, kernel_version=kernel, govrule_version=govrule)
    if not changes:
        print(f"声明面已对齐（公共核 {kernel} / govrule {govrule}），未改动")
        return 0
    for line in changes:
        print("[OK]", line)
    print("（未推送：声明面是本仓对外口径，请审阅后入库）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
