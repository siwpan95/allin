#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""version_surface.py —— 版本声明面的机械同步：发版后不该再靠人记得改。

**两处声明面，都在 allin 仓里，都会因为「发了版没同步」而让门禁变红**：

1. **INDEX.md 登记**（`product_version.py --bump` 之后）
   新 BOM 不登记 ⇒ `g15-docs-contract` 的 **D1**（文件未在 INDEX 登记）+
   **D8**（头部自述份数与实际不符）必红。2026-12-01 实测连中四轮
   （1.0.4/1.0.5/1.0.6 → 1.0.7/1.0.8），每轮都要手工插一行 + 重算两个数字，
   而「插一行 + 改两个数字」正是机械步骤。

2. **消费方声明面**（公共核 / govrule 发版之后）
   `requirements-dev.txt` 的 pin、`README.md` 的「当前版本」、
   `architecture/system-architecture.svg` 的 PyPI 版本声明 —— 三处跟不上，
   装上真实新版本就会被 `check_deps_pin`（声明 ↔ 实装）、
   `check_readme_refs`（门面真值）、`check_arch_assets`（图 ↔ 实装）三条同时判红；
   而那三条红的成因**不在本仓代码**，是「发了版没升声明面」的欠账。

**份数口径不复写**：直接 import `docs_index` 的 `iter_docs_files` / `COUNT_LINE`，
与门禁同源一份 —— 口径改一处即两处同步，不会出现「脚本算一套、判据算另一套」。
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_index  # noqa: E402  （同目录的门禁脚本：口径必须同源）

# INDEX 里事实源段的标题（「## 三、事实源（`事实源/`，N 份）」）—— D11 要求与头部计数一致
SECTION_COUNT = re.compile(r"(##\s*[^\n]*事实源[^\n]*?，\s*)(\d+)(\s*份)")
# 事实源登记行：`| FACT-NN | [标题](链接) | 日期 | 说明 | 出处 |`
FACT_ROW = re.compile(r"^\|\s*FACT-(\d+)\s*\|", re.M)
SPEC_LINK = "[`SPEC-007`](规范/SPEC-007-四仓产品版本与BOM契约.md)"
PROVENANCE = "`tools/gate/product_version.py`"


def doc_counts(docs: Path) -> tuple[dict[str, int], int]:
    """四类实际份数（根 / 规范 / 事实源 / 记录）与合计 —— 与 docs_index 的 D8 同口径。

    口径抄自 `docs_index.check_d8`：根 = docs 下无子目录的文件，其余按第一段目录名归类；
    ASCII 别名目录与历史树由 `iter_docs_files` 自己排除。
    """
    files = sorted(docs_index.iter_docs_files(str(docs)))
    actual = {"root": 0, "规范": 0, "事实源": 0, "记录": 0}
    for f in files:
        head_seg = f.split("/")[0]
        if "/" not in f:
            actual["root"] += 1
        elif head_seg in actual:
            actual[head_seg] += 1
    return actual, sum(actual.values())


def _read_index(path: Path) -> tuple[str, bool]:
    """读 INDEX.md；返回（文本, 原文是否带 BOM）。

    带不带 BOM 必须**原样保留** —— 写回时多一个 BOM 会让 git diff 凭空多出
    首行变化，看起来像「整个文件被重写」。
    """
    with open(path, "rb") as fh:  # gov-python: allow (binary I/O; encoding N/A) P3 L-1
        raw = fh.read()
    return raw.decode("utf-8-sig"), raw.startswith(b"\xef\xbb\xbf")


def _write_index(path: Path, text: str, had_bom: bool) -> None:
    with open(path, "wb") as fh:  # gov-python: allow (binary I/O; encoding N/A) P3 L-1
        if had_bom:
            fh.write(b"\xef\xbb\xbf")
        fh.write(text.encode("utf-8"))


def _bom_ordinal(n: int) -> str:
    """第 n 份 BOM 的中文写法（第一个 / 第二个 / 第九个 / 第十个 / 第十一个 …）。

    n = **BOM 的份数**（不是版本号的末段）：1.0.9 是**第十**份，
    按版本末段说成"第九个"会把序号说错。
    """
    cn = "零一二三四五六七八九十"
    if n <= 10:
        return "第" + (cn[n] if n < 10 else "十") + "个"
    if n < 20:
        return "第十" + (cn[n - 10] if n > 10 else "") + "个"
    if n < 100:
        tens, ones = divmod(n, 10)
        return f"第{cn[tens]}十" + (cn[ones] if ones else "") + "个"
    return f"第{n}个"


def _describe(version: str, components: dict, prev: dict | None, ordinal: int,
              generated_at: str = "") -> str:
    """生成登记行中间的说明段。

    保留手写行里那几类**可机械判定**的留痕，不让自动登记把信息量削薄：
    - 组件版本（含各组件 tag）；
    - 「首次带上 tag 的组件」—— 与上一份 BOM 逐组件比对；多组件同时首次带 tag
      就写成「**N 组件首次同时带 tag**」（手写行里那句「三组件首次同时带 tag」）；
    - 三 pip 组件的 wheel / wheel_sha256 齐备（手写行里的那句）；
    - 现场生成时点 HH:MM（手写行里的「现场生成于 19:49」）。

    仍不够的**主观留痕**（如「与 §7.9 对齐」）不该机器猜 —— 见交接卷 §258.7。
    """
    parts, first_tags, wheels = [], [], []
    for name in ("allin", "agent", "govrule", "allin-governance"):
        c = components.get(name) or {}
        ver = c.get("version", "?")
        tag = c.get("tag")
        parts.append(f"{name} {ver}")
        if tag and tag != "null":
            if prev is not None and (prev.get(name) or {}).get("tag") in (None, "", "null"):
                first_tags.append(f"{name}（`{tag}`）")
        wheel, wsha = c.get("wheel"), c.get("wheel_sha256")
        if wheel not in (None, "", "null") and wsha not in (None, "", "null"):
            wheels.append(name)

    text = " / ".join(parts)
    if len(first_tags) >= 2:
        text += f"；**{len(first_tags)} 组件首次同时带 tag**"
    elif first_tags:
        text += "；**首次带上 tag 的组件**：" + "、".join(first_tags)
    if len(wheels) == 3:
        text += "；三 pip 组件 wheel 与 wheel_sha256 齐备"
    if generated_at:
        hhmm = generated_at[11:16] if len(generated_at) >= 16 else generated_at
        text += f"；现场生成于 {hhmm}"
    return (f"**四仓整体打包{_bom_ordinal(ordinal)} BOM**（产品版本 {version}）："
            f"组件版本 {text}；机器生成、只增不改")


def register_bom_in_index(version: str, components: dict, *, docs: Path, date: str,
                          prev: dict | None = None, generated_at: str = "") -> list[str]:
    """把新 BOM 登记进 INDEX.md，并同步两处自述份数（头部行 + 事实源段标题）。

    `prev` = 上一份 BOM 的 components（用于判「首次带上 tag」）；可为 None。
    `generated_at` = BOM 的现场生成时点（ISO 串，用于留痕「现场生成于 HH:MM」）。
    返回改动摘要（供调用方打印）。**幂等**：已登记过则不重复插行。
    """
    index = docs / "INDEX.md"
    text, had_bom = _read_index(index)
    changes: list[str] = []

    # --- 1. 登记行 ---
    link = f"[产品版本-{version}.yml](事实源/产品版本-{version}.yml)"
    if f"产品版本-{version}.yml)" in text:
        return [f"INDEX 已登记 {version}，未改动"]
    rows = list(FACT_ROW.finditer(text))
    if not rows:
        raise RuntimeError("INDEX.md 里没有 FACT- 登记行，无法插入")
    next_no = max(int(m.group(1)) for m in rows) + 1
    # BOM 序号 = 事实源目录里 BOM 的**份数**（含本份），不是版本号末段
    ordinal = len(list((docs / "事实源").glob("产品版本-*.yml")))
    row = (f"| FACT-{next_no} | {link} | {date} | "
           f"{_describe(version, components, prev, ordinal, generated_at)} | {SPEC_LINK} · {PROVENANCE} |")
    last = rows[-1]
    insert_at = last.end()
    # 找到该行所在行的末尾（注册行后面紧跟换行）
    nl = text.find("\n", insert_at)
    insert_at = len(text) if nl < 0 else nl + 1
    text = text[:insert_at] + row + "\n" + text[insert_at:]
    changes.append(f"登记 FACT-{next_no}（产品版本-{version}.yml）")

    # --- 2. 头部自述份数（D8）与事实源段标题（D11）---
    actual, total = doc_counts(docs)
    m = docs_index.COUNT_LINE.search("\n".join(text.splitlines()[:20]))
    if not m:
        raise RuntimeError("INDEX.md 头部缺自述份数行，无法同步")
    said = [int(x) for x in m.groups()]
    new = [actual["root"], actual["规范"], actual["事实源"], actual["记录"], total]
    if said != new:
        old_line = m.group(0)
        new_line = ("覆盖** 根 %d + 规范 %d + 事实源 %d + 记录 %d = **%d 份**"
                    % (new[0], new[1], new[2], new[3], new[4]))
        text = text.replace(old_line, new_line, 1)
        changes.append(f"头部自述份数 {said} → {new}")
    sm = SECTION_COUNT.search(text)
    if sm and int(sm.group(2)) != actual["事实源"]:
        text = text[:sm.start(2)] + str(actual["事实源"]) + text[sm.end(2):]
        changes.append(f"事实源段标题 {sm.group(2)} → {actual['事实源']} 份（D11）")

    _write_index(index, text, had_bom)
    return changes


def sync_declared_versions(*, root: Path, kernel_version: str, govrule_version: str) -> list[str]:
    """把消费方声明面对齐到已发布版本：pin / README / 架构图。

    返回改动摘要；无改动时为空列表。
    """
    changes: list[str] = []

    # 1) requirements-dev.txt 的两个 pin
    req = root / "requirements-dev.txt"
    if req.is_file():
        t = req.read_text(encoding="utf-8")
        new = t
        new = re.sub(r"(?m)^allin-governance==[0-9][^\s]*$", f"allin-governance=={kernel_version}", new)
        new = re.sub(r"(?m)^govrule==[0-9][^\s]*$", f"govrule=={govrule_version}", new)
        if new != t:
            req.write_text(new, encoding="utf-8")
            changes.append(f"requirements-dev.txt：pin → allin-governance=={kernel_version}"
                           f" / govrule=={govrule_version}")

    # 2) README 的「当前版本」
    rd = root / "README.md"
    if rd.is_file():
        t = rd.read_text(encoding="utf-8")
        new = re.sub(r"(当前版本 `)[0-9][^`]*(`)", rf"\g<1>{kernel_version}\g<2>", t, count=1)
        if new != t:
            rd.write_text(new, encoding="utf-8")
            changes.append(f"README.md：当前版本 → {kernel_version}")

    # 3) 架构图的 PyPI 版本声明
    svg = root / "architecture" / "system-architecture.svg"
    if svg.is_file():
        t = svg.read_text(encoding="utf-8")
        new = re.sub(r"(allin-governance（PyPI[，,]\s*)[0-9][^）)]*([）)])",
                     rf"\g<1>{kernel_version}\g<2>", t, count=1)
        if new != t:
            svg.write_text(new, encoding="utf-8")
            changes.append(f"system-architecture.svg：PyPI 版本声明 → {kernel_version}")

    return changes


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="version-surface",
                                 description="版本声明面同步（INDEX 登记 / 消费方 pin-README-图）")
    ap.add_argument("--register", metavar="VERSION",
                    help="把该产品版本的 BOM 登记进 INDEX.md 并同步自述份数")
    ap.add_argument("--docs", type=Path, default=Path(__file__).resolve().parents[2] / "docs",
                    help="docs 目录（默认仓内 docs/）")
    ap.add_argument("--kernel-version", default="", help="公共核已发布版本（对齐 pin/README/图用）")
    ap.add_argument("--govrule-version", default="", help="govrule 已发布版本（对齐 pin 用）")
    args = ap.parse_args(argv)

    if args.register:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import product_version
        boms = product_version.list_boms()
        target = product_version.bom_path(args.register)
        if not target.is_file():
            print(f"BOM 不存在：{target}", file=sys.stderr)
            return 2
        bom_text = target.read_text(encoding="utf-8")
        comps = product_version.parse(bom_text).get("components", {})
        m = re.search(r'(?m)^generated_at:\s*"([^"]+)"', bom_text)
        generated_at = m.group(1) if m else ""
        prev = None
        older = [p for p in boms if p != target]
        if older:
            prev = product_version.parse(older[-1].read_text(encoding="utf-8")).get("components", {})
        import datetime as _dt
        date = _dt.date.today().isoformat()
        for line in register_bom_in_index(args.register, comps, docs=args.docs,
                                          date=date, prev=prev, generated_at=generated_at):
            print("[OK]", line)
        return 0

    if args.kernel_version:
        root = Path(__file__).resolve().parents[2]
        gv = args.govrule_version
        if not gv:
            gv = re.search(r"(?m)^govrule==([0-9][^\s]*)$",
                           (root / "requirements-dev.txt").read_text(encoding="utf-8"))
            gv = gv.group(1) if gv else ""
        for line in sync_declared_versions(root=root, kernel_version=args.kernel_version,
                                          govrule_version=gv):
            print("[OK]", line)
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
