#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""facts_read.py —— 三处事实源的**联邦读**（不搬运、只汇总 + 交叉校验）。

## 为什么需要它（R1，2026-12-01）

allin 的「当前的值」分散在三个互不相同的载体里，各有各的门禁、各有各的读法：

| 载体 | 形态 | 谁在管 |
| --- | --- | --- |
| `facts/facts.json` | 结构化（machines / volumes / ports / projects / tiering） | `_facts` 系列门禁 |
| `docs/事实源/*.md` | 人读台账（含**时点**与失效条件） | `docs_index` D3/D4/D17、`g07` |
| `docs/事实源/产品版本-*.yml` | BOM（四仓 commit + 组件版本 + tag） | `product_version.py` |

**不合并的理由**（调研结论）：这三者用途不同——一个给机器消费，一个给人写判据，
一个是发布定位锚。物理集中会制造一个新的、需要同步的副本，而调研里 data federation
的定义恰是「逻辑集成而非物理集中」，反模式警告也写明「不要为了统一而物理集中」。

**要解决的问题**：想知道「现在到底是什么状态」得记三条命令、三个输出格式。
本脚本给一条命令 + 一个格式，并且做**交叉校验** —— 同一事实在三处出现时，
值不一致就**报出来**（联邦查询里的 entity resolution），而不是静默取一个。

## 用法

    python tools/gate/facts_read.py            # 人读
    python tools/gate/facts_read.py --json     # 机读
    python tools/gate/facts_read.py --strict   # 交叉校验有不一致即 exit 1

退出码：0 = 读完（--strict 下无不一致）；1 = --strict 下有不一致；3 = 环境错误（缺文件）。
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]          # tools/gate/x.py -> 仓根
FACTS = ROOT / "facts" / "facts.json"
FACT_SRC = ROOT / "docs" / "事实源"
BOM_DIR = FACT_SRC


def _load_facts() -> dict:
    return json.loads(FACTS.read_text(encoding="utf-8"))


def _norm_repo(v: str) -> str:
    """仓名归一：registry 写 siwpan/xxx，PORTFOLIO 写 xxx / xxx.git。"""
    v = (v or "").strip().lower().split("/")[-1]
    return v[:-4] if v.endswith(".git") else v


def _retired_repo_keys() -> set[str]:
    """从 registry 的墓碑状态取已撤退仓名（id + publish.repo 两种写法都要认）。

    2026-12-01 §252 收敛删除 9 仓后，registry 仍留着条目（历史要留），但
    PORTFOLIO 已按远端 70 仓重生成。联邦读若把墓碑也算「已公开」，就会稳定
    报 registry 79 vs PORTFOLIO 70 —— 那是口径差，不是事实分歧。
    只排除 retired：archived / deprecated 在 g17 里虽同属「已撤退」，但本仓
    dev-toolkit / media-prototypes 等合集是 archived 且仍在 PORTFOLIO 公开清单里，
    一起排掉会制造反向假分歧。
    """
    keys: set[str] = set()
    base = ROOT / "platform" / "registry" / "projects"
    for p in base.glob("*.yaml"):
        text = p.read_text(encoding="utf-8-sig", errors="replace")
        if not re.search(r"^status:\s*retired\s*$", text, re.MULTILINE):
            continue
        keys.add(_norm_repo(p.stem))
        m = re.search(r"^\s+repo:\s*(\S+)\s*$", text, re.MULTILINE)
        if m:
            keys.add(_norm_repo(m.group(1)))
    return keys


def _read_machines() -> dict:
    """机器：从 machine_index（唯一真相是 机器分区索引.md）读，不在本脚本另作推断。"""
    sys.path.insert(0, str(ROOT / "tools" / "gate"))
    try:
        import machine_index  # noqa: PLC0415
        real = sorted(machine_index.real_machines())
        archive = sorted(machine_index.archive_ids())
        return {"real": real, "archive": archive, "source": "machine_index"}
    except Exception as exc:  # noqa: BLE001  读不到要响亮说明，不静默给空集
        return {"error": str(exc), "source": "machine_index"}


def _read_fact_sources() -> dict:
    """事实源 md：只列清单与时点，不解析内容（解析是 g07/docs_index 的职责）。"""
    out = []
    for p in sorted(FACT_SRC.rglob("*.md")):
        rel = p.relative_to(ROOT).as_posix()
        m = re.search(r"时点\**\s*[：:]?\s*([0-9]{4}-[0-9]{2}-[0-9]{2})", p.read_text(encoding="utf-8", errors="replace")[:2000])
        out.append({"path": rel, "time_point": m.group(1) if m else None})
    dated = [x for x in out if x["time_point"]]
    return {"count": len(out), "dated": len(dated),
            "latest": max((x["time_point"] for x in dated), default=None),
            "files": out}


def _read_bom() -> dict:
    """BOM：取产品版本最大的那份（与 product_version.py 同口径：只对最新一份验现场）。"""
    boms = sorted(BOM_DIR.glob("产品版本-*.yml"))
    if not boms:
        return {"error": "没有任何 BOM 文件", "count": 0}
    def key(p: pathlib.Path):
        v = p.name[len("产品版本-"):-len(".yml")]
        try:
            return tuple(int(x) for x in v.split("."))
        except ValueError:
            return (0, 0, 0)
    latest = max(boms, key=key)
    text = latest.read_text(encoding="utf-8")
    ver = latest.name[len("产品版本-"):-len(".yml")]
    comps = dict(re.findall(r"^  ([a-z-]+):\s*$", text, re.M) and [] or [])
    # 逐组件抽 commit / version（BOM 是受控格式，正则足够；解析失败就如实报空）
    blocks = re.findall(r"^  ([a-z-]+):\n((?:    .*\n)+)", text, re.M)
    parsed = {}
    for name, body in blocks:
        c = re.search(r'commit:\s*"([0-9a-f]{40})"', body)
        v = re.search(r'version:\s*"([^"]+)"', body)
        parsed[name] = {"commit": c.group(1)[:8] if c else None,
                        "version": v.group(1) if v else None}
    return {"count": len(boms), "latest": ver, "components": parsed}


def _cross_check(facts: dict, machines: dict, src: dict, bom: dict) -> list[dict]:
    """交叉校验：同一事实在多处出现时，值不一致就报（不静默取一个）。"""
    issues = []

    # ① 机器数：facts.json 的 machines 域 vs machine_index 的集合
    if "error" not in machines:
        # 只比**真机**：facts.json.machines 是真机集合，归档位不在其中。
        # 2026-12-01 实测：把归档位算进来会稳定报「4 vs 3」—— 那是口径差不是分歧，
        # 联邦读不许制造假分歧。
        n_real = len(machines["real"])
        n_facts = len(facts.get("machines") or [])
        if n_real != n_facts:
            issues.append({"fact": "真机总数", "machine_index": n_real, "facts_json": n_facts,
                           "hint": "machine_index 的 real_machines 与 facts.json.machines 不一致，须人工确认"})

    # ② 仓数：只比**已公开**的（publish_repo 非空）vs PORTFOLIO 的声明。
    # 2026-12-01 实测踩过：拿 registry 全量条目（84，含本地专有/环境仓）去比
    # PORTFOLIO 的「公开仓」（78），会稳定报 6 条差异 —— 那是**口径差不是分歧**。
    # 联邦读的价值在于报真分歧，不在于制造假分歧。
    projs = facts.get("projects") or []

    # 归一化与墓碑过滤统一走模块级 helper（见 _norm_repo / _retired_repo_keys）。
    _norm = _norm_repo
    retired = _retired_repo_keys()

    # 用 project_id 而不是 publish_repo：2026-12-01 实测，registry 里有一批条目
    # 根本没写 publish_repo（dsh-release-archiver / tavern-rogue / d20-table-link），
    # 按 publish_repo 筛会把「已登记」误报成「未登记」。
    # publish_repo 有值则优先用它（那是远端仓名，最准），否则退回 project_id。
    pubs = set()
    for x in projs:
        if not isinstance(x, dict):
            continue
        key = _norm(x.get("publish_repo") or x.get("project_id") or "")
        if key and key not in retired:
            pubs.add(key)
    n_proj = len(pubs)
    pf = ROOT / "PORTFOLIO.md"
    if pf.is_file():
        txt = pf.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"(\d+)\s*(?:个|项目仓|repos)", txt[:4000])
        # 只从**表格第一列的链接**抽仓名：2026-12-01 实测踩到，
        # 全文搜 `siwpan/xxx` 会把描述文字里的引用也当成仓条目
        # （PORTFOLIO 某行描述写着「连接 siwpan/d20 与 cordis-table-app」，
        #  于是凭空多出一个名为 d20 的"仓"，制造假分歧）。
        listed = {x for x in (_norm(v) for v in
                              re.findall(r"\[siwpan/([A-Za-z0-9_.-]+)\]\(https://gitee\.com/", txt))
                  if x}
        if m and int(m.group(1)) != n_proj:
            issues.append({"fact": "已公开仓数", "registry": n_proj, "PORTFOLIO声明": int(m.group(1)),
                           "hint": "registry 去重后的 publish_repo 数与 PORTFOLIO 声明不一致"})
        if listed:
            only_reg, only_pf = sorted(pubs - listed), sorted(listed - pubs)
            if only_reg or only_pf:
                issues.append({"fact": "仓名单差集",
                               "仅在registry": only_reg[:6], "仅在PORTFOLIO": only_pf[:6],
                               "hint": "格式已归一化后仍差 => 一方真的过期"})

    # ③ BOM 与 facts.json 的生成时点先后（BOM 早于 facts 快照 → 可能已过期）
    gen = (facts.get("generated_at") or "")[:10]
    if bom.get("latest") and gen and bom.get("generated_at_hint"):
        pass  # BOM 无统一 generated_at 抽取口径，暂不判 —— 写明而不假判

    if not src.get("dated"):
        issues.append({"fact": "事实源时点", "problem": "没有任何带时点的事实源 md",
                       "hint": "g07 会判红；要么补时点，要么确认这批文件不该有"})
    return issues


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="facts-read", description="三处事实源的联邦读（不搬运）")
    ap.add_argument("--json", action="store_true", help="机读输出")
    ap.add_argument("--strict", action="store_true", help="交叉校验有不一致即 exit 1")
    args = ap.parse_args(argv)

    if not FACTS.is_file() or not FACT_SRC.is_dir():
        print(f"[env] 缺 facts.json 或 docs/事实源/：{FACTS} / {FACT_SRC}", file=sys.stderr)
        return 3

    facts = _load_facts()
    machines = _read_machines()
    src = _read_fact_sources()
    bom = _read_bom()
    issues = _cross_check(facts, machines, src, bom)

    payload = {
        "facts_json": {"generated_at": facts.get("generated_at"),
                       "machines": len(facts.get("machines") or []),
                       "volumes": len(facts.get("volumes") or []),
                       "ports": len(facts.get("ports") or []),
                       "projects": len(facts.get("projects") or []),
                       "tools": len(facts.get("tools") or [])},
        "machines": machines,
        "fact_sources": {k: v for k, v in src.items() if k != "files"},
        "bom": bom,
        "cross_check": issues,
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        fj = payload["facts_json"]
        print("== facts.json（机器消费）==")
        print(f"  时点 {fj['generated_at']} ｜ 机器 {fj['machines']} ｜ 卷 {fj['volumes']} ｜ "
              f"端口 {fj['ports']} ｜ 项目 {fj['projects']} ｜ 工具 {fj['tools']}")
        print("== 机器（machine_index 单点真相）==")
        if "error" in machines:
            print(f"  [FAIL] {machines['error']}")
        else:
            print(f"  真机 {len(machines['real'])}: {', '.join(machines['real'])}")
            print(f"  归档 {len(machines['archive'])}: {', '.join(machines['archive']) or '（无）'}")
        print("== 事实源 md（人读判据）==")
        print(f"  {src['count']} 份，其中带时点 {src['dated']} 份，最新时点 {src['latest'] or '—'}")
        print("== BOM（发布定位锚）==")
        if bom.get("error"):
            print(f"  [FAIL] {bom['error']}")
        else:
            print(f"  共 {bom['count']} 份，最新 {bom['latest']}")
            for name, c in (bom.get("components") or {}).items():
                print(f"    {name:18} {c['commit'] or '?'}  v{c['version'] or '?'}")
        print("== 交叉校验（同一事实多处出现时的分歧）==")
        if not issues:
            print("  ✅ 未发现分歧")
        else:
            for it in issues:
                print(f"  ⚠️  {it['fact']}: {json.dumps({k: v for k, v in it.items() if k != 'fact'}, ensure_ascii=False)}")

    if args.strict and issues:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
