#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ab_facts.py —— 事实层「A/B 覆盖矩阵」（Stage 1 spike 的证明件）。

## 它回答的问题

新增的字节承诺层（`tools/fact_tokens.py`）到底**多抓了哪一类故障**？

回答方式**不是**「判决一致率」，也不是「两层 100% 等价」—— 那两句话都不含信息：

- 一致率高，可能是一个层什么都没判（盲门：跑完、退 0、什么都没量）；
- 一致率低，说不出差在「谁漏了哪一类」。

所以这里产出一张**覆盖矩阵**：固定 5 个故障场景，每格记两层的**各自判决**，
再按四类归档：

| class | old（语义层） | new（字节 + 计数） | 含义 |
| --- | --- | --- | --- |
| `both-red` | 红 | 红 | 两层都覆盖这一格 |
| `semantic-only` | 红 | 绿 | 只有语义判据能抓（字节层此时已被「重生成」蒙过去） |
| `bytes-only` | 绿 | 红 | **只有字节层能抓** —— 新增层的净贡献就在这里 |
| `both-green` | 绿 | 绿 | 盲区（除 clean 外一律 exit 1） |

## 两层是什么

- **old（被替代/参照实现）**：`tools/gate/docs_index.py` —— D1 登记 / D8 自述份数 /
  D9 章节锚点 …… D1–D18（D19 已退役）全是**语义**判据：结构、引用、计数，从不判「字节」。
- **new**：`tools/fact_tokens.py --check`（字节，`path#sha256`）+ `tools/sync_counts.py
  --check`（计数）。两者**任一红即 new 红** —— 因为 Stage 1 的交付面就是「字节 + 计数」
  这一层，把它拆开算会让矩阵出现一个不存在的「中间层」。

## 夹具

临时目录里复制真仓的 `docs/事实源/**`（**排除 `机器/`**，它会被同步覆盖），**连同**已提交的
字节清单留痕日志 `facts/fact-tokens.log.jsonl` 一起复制，再手工造最小
`INDEX.md` / `SPEC-204` / `SVG` / `PORTFOLIO.md` / `记录/交接` 夹具。四处刻意的设计：

> 2026-12-12 起字节承诺的覆盖从「事实源一棵树」扩到 `事实源` + `规范` + `记录` 三棵
> （`tools/fact_tokens.py` 的 `COVERED_ROOTS`）。夹具仍然只从真仓**复制** `事实源`，
> `规范` / `记录` 由夹具自己造最小件 —— 判决的输入必须是夹具能解释的字节，
> 复制真仓的 96 份记录进来只会让夹具的 INDEX/D7 判定变复杂，而矩阵要判的五类故障一件
> 都不在记录里。

1. **仓数写 7**（真仓是 60）：任何一格只要偷偷读了真仓的数，会立刻红成夹具故障 —— 而不是
   悄悄给出一个看着合理的判决。
2. **old 层子进程显式 `--root <夹具根>`**：`docs_index.py` 的 `--root` 缺省值是**由脚本位置
   反推的真仓根**，不传就变成「判真仓、夹具白造」—— 这正是矩阵类实验最容易出的假绿。
3. **`tools/gate/ledger/docs_index_baseline.txt` 不放**：夹具没有基线台账，于是 old 层的每条
   阻断都算「新增」，不会被真仓的存量基线洗绿。
4. **留痕日志必须一并复制**（2026-12-12 起）：`fact_tokens --check` 现在要求「末条日志的
   `manifest_sha256` == 当前清单」。夹具缺这份日志，clean 格就会因为「日志缺失」误红 ——
   那是夹具缺件，不是判据覆盖了什么。**不许**把这条检查降级成「日志不存在就跳过」：
   跳过等于把洗白后门留在原地。所以这里复制，日志不存在就 exit 3（`_copy_manifest_log`）。
   夹具自己的每次 `--write` 也必须带上 `--by/--reason`（`regenerate_manifest`），
   与本仓真人重生成走同一条路径。

## 判据与退出码

- clean 必须 `both-green`，否则夹具就有问题（矩阵无意义）⇒ **exit 1**；
- clean 之外任何一格 `both-green` ⇒ 盲区 ⇒ **exit 1**；
- 每格的实际 class 必须与**声明**的期望 class 一致（矩阵是一句断言，不是一张快照）
  ⇒ 不一致 **exit 1**；
- 其余（`both-red` / `semantic-only` / `bytes-only`）各自计数，允许存在。
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from typing import Callable

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

EXIT_OK, EXIT_FAIL, EXIT_USAGE, EXIT_ENV = 0, 1, 2, 3

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, ".."))

FACT_TOKENS = os.path.join(HERE, "fact_tokens.py")
SYNC_COUNTS = os.path.join(HERE, "sync_counts.py")
DOCS_INDEX = os.path.join(HERE, "gate", "docs_index.py")

#: 夹具里的仓数故意与真仓不同（真仓 60）：读错对象会当场红，而不是给出合理判决。
FIXTURE_REPOS = 7

#: 干净夹具允许冻结的 known blocks 上限（超出 ⇒ 基线在当免检章用，拒绝继续）。
MAX_FIXTURE_BASELINE = 8

SRC_SCOPE_REL = "docs/事实源"
EXCLUDE_DIR_NAMES = frozenset({"机器"})
#: 动态载入生成器时用的模块名（进 `sys.modules`：`fact_tokens` 用了 `@dataclass`）。
_SCOPE_MODULE = "_ab_facts_scope"
_COVERED_CACHE: tuple[str, ...] | None = None


def covered_roots() -> tuple[str, ...]:
    """从 `tools/fact_tokens.py` 读覆盖根 —— **只用于统计与文案**，判决仍走子进程。

    不在这里抄一份常量：抄一份就是两处漂移的开始，而这份报告的价值恰恰在「口径同源」。
    读不到就退化成只剩 `SRC_SCOPE_REL`（即旧口径），并在报告里如实写退化后的数 ——
    但 `fact_tokens --check` 仍是判决的唯一来源，退化不会让任何一格变绿。
    """
    global _COVERED_CACHE
    if _COVERED_CACHE is not None:
        return _COVERED_CACHE
    try:
        spec = importlib.util.spec_from_file_location(_SCOPE_MODULE, FACT_TOKENS)
        if spec is None or spec.loader is None:
            raise ImportError("无法从 %s 载入 spec" % FACT_TOKENS)
        module = importlib.util.module_from_spec(spec)
        sys.modules[_SCOPE_MODULE] = module
        spec.loader.exec_module(module)
        _COVERED_CACHE = tuple(module.COVERED_ROOTS)
    except Exception:  # noqa: BLE001  退化而不是中断：统计口径不该让矩阵跑不起来
        _COVERED_CACHE = (SRC_SCOPE_REL,)
    return _COVERED_CACHE

#: 已提交的字节清单留痕日志：夹具必须带上（见模块 docstring 第 4 点）。
MANIFEST_LOG_REL = "facts/fact-tokens.log.jsonl"
#: 夹具里重生成清单时的留痕身份：夹具的每次 `--write` 也走真人那条路径，不享特权。
FIXTURE_BY = "ab-facts-fixture"

#: 四类归档
BOTH_RED = "both-red"
SEMANTIC_ONLY = "semantic-only"
BYTES_ONLY = "bytes-only"
BOTH_GREEN = "both-green"
CLASSES = (BOTH_RED, SEMANTIC_ONLY, BYTES_ONLY, BOTH_GREEN)

APOLOGY = """\
# AB 覆盖矩阵 · 事实层字节承诺（Stage 1 spike）

> 本文件由 `python tools/ab_facts.py --report <本路径>` 生成，**无时间戳**：
> 矩阵是判据的一部分（同一份输入必须产出同一份字节），不是某次跑批的快照。
>
> 落点：`docs/报告/`。0.24.x 起报告成为文档枢纽的**第五类**目录（与「记录」并列：
> 记录是流水证据，报告是结论陈述），此前本文件落在 `记录/审计/` 是因为当时的契约只认四类。
>
> 本文**不写**「两层 100% 等价」。等价性只在下面的矩阵里**逐格**声明：
> 每一格是一个场景，class 是该场景下两层的实际判决组合。
"""


# ---------------------------------------------------------------- 数据模型
@dataclass
class Fixture:
    """夹具元信息（报告里要写清楚「判的是什么」，不写就等于没有夹具）。"""

    root: str
    facts: int = 0                 # 受字节承诺的文件数（三棵树，不含 机器/）
    copied: int = 0                # 其中从真仓复制过来的 `事实源` 份数
    file_total: int = 0            # docs/ 下全部文件数
    counts: dict[str, int] = field(default_factory=dict)
    excluded: list[str] = field(default_factory=list)
    baseline: list[str] = field(default_factory=list)   # 干净态冻结的 known blocks


@dataclass
class Verdict:
    """一层的判决：退出码 + 能点名到判据编号的证据。"""

    rc: int
    codes: list[str] = field(default_factory=list)
    blocking: int = 0
    note: str = ""
    baseline_n: int = 0                                 # 仅 old 层：夹具已知存量条数

    @property
    def red(self) -> bool:
        return self.rc != 0


@dataclass
class Cell:
    """矩阵里的一格。"""

    key: str
    title: str
    change: str
    old: Verdict
    bytes_: Verdict
    counts: Verdict
    klass: str
    expected: str
    manifest_policy: str
    why: str

    @property
    def ok(self) -> bool:
        return self.klass == self.expected


# ---------------------------------------------------------------- 夹具
def _write(path: str, text: str) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _ignore_excluded(_dir: str, names: list[str]) -> set[str]:
    return {n for n in names if n in EXCLUDE_DIR_NAMES}


def _walk_docs(docs: str) -> list[str]:
    """docs 相对路径（POSIX，排序）：夹具的 INDEX 必须逐份登记，否则 D1 红。"""
    out: list[str] = []
    for cur, dirs, files in os.walk(docs, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIR_NAMES)
        for fn in sorted(files):
            out.append(os.path.relpath(os.path.join(cur, fn), docs).replace("\\", "/"))
    return sorted(out)


def _category(rel: str) -> str:
    return rel.split("/")[0] if "/" in rel else "根"


def _copy_manifest_log(source_root: str, dest: str) -> str:
    """把已提交的留痕日志复制进夹具；源头缺失 ⇒ exit 3（不跳过、不降级）。

    **为什么必须复制**：`fact_tokens --check` 要求「末条日志的 manifest_sha256 == 当前清单」。
    夹具不带这份日志，clean 格会因为「日志缺失」误红 —— 那是夹具缺件。反过来，如果为了
    让夹具变绿就把这条检查改成「日志不存在就跳过」，等于把洗白后门原样留回去，所以这里
    选择**缺件即报错**：夹具必须带着真仓的真实历史进入矩阵。
    """
    src = os.path.join(source_root, MANIFEST_LOG_REL.replace("/", os.sep))
    if not os.path.isfile(src):
        raise SystemExit(
            "ENV ERROR: 缺 %s —— 夹具必须带上留痕日志（先跑 "
            "python tools/fact_tokens.py --write --by <你> --reason <为什么> 建立基线）。"
            "不许把「日志不存在」降级成跳过。" % MANIFEST_LOG_REL)
    dst = os.path.join(dest, MANIFEST_LOG_REL.replace("/", os.sep))
    parent = os.path.dirname(dst)
    if parent:
        os.makedirs(parent, exist_ok=True)
    shutil.copyfile(src, dst)
    return dst


def build_fixture(dest: str, source_root: str) -> Fixture:
    """造夹具：复制真实事实源 + 留痕日志 + 手工最小 INDEX/SPEC-204/SVG/PORTFOLIO/记录。"""
    src_scope = os.path.join(source_root, SRC_SCOPE_REL.replace("/", os.sep))
    if not os.path.isdir(src_scope):
        raise SystemExit("ENV ERROR: 找不到 %s（夹具源头缺失）" % src_scope)
    docs = os.path.join(dest, "docs")
    os.makedirs(docs, exist_ok=True)
    shutil.copytree(src_scope, os.path.join(docs, "事实源"), ignore=_ignore_excluded)
    _copy_manifest_log(source_root, dest)

    _write(os.path.join(dest, "PORTFOLIO.md"),
           "# 组合索引（夹具）\n\n"
           "**共 %d 个仓库**（公开 %d · 私有 0）。夹具口径，与真仓无关。\n"
           % (FIXTURE_REPOS, FIXTURE_REPOS))
    _write(os.path.join(dest, "architecture", "system-architecture.svg"),
           '<svg xmlns="http://www.w3.org/2000/svg">\n'
           '  <text>%d 仓 · 公开 %d（夹具口径）</text>\n'
           '</svg>\n' % (FIXTURE_REPOS, FIXTURE_REPOS))
    _write(os.path.join(docs, "README.md"), "# 文档枢纽（夹具）\n\n> 夹具最小门面。\n")
    _write(os.path.join(docs, "规范", "SPEC-204-系统架构.md"),
           "# SPEC-204 · 系统架构（夹具）\n\n"
           + "\n".join("> **%s** 夹具值" % f
                       for f in ("编号", "效力", "状态", "生效", "最后修订",
                                 "适用面", "承载体", "引用格式"))
           + "\n\n夹具口径：%d 个 Gitee 仓（与真仓无关）。\n" % FIXTURE_REPOS)
    # D7 要求卷号从首个卷起连续；单卷即连续。首行必须同时含「卷」与区间。
    _write(os.path.join(docs, "记录", "交接", "2026-11.md"),
           "# 会话交接 · 2026-11 卷（2026-11-01 ~ 2026-11-30）\n\n"
           "> 夹具卷：只用于让 D7/D10 有判定对象，正文刻意不含日期。\n")

    files = _walk_docs(docs)          # 含刚写进去的三份；INDEX.md 尚未落盘
    # 根文件里 INDEX.md 自己也要登记（D1 对根文件一视同仁），故手工补进来。
    registered = sorted(set(files) | {"INDEX.md"})
    # ⚠ 五类份数（2026-12-12 起「报告」是第五类）：这里的键必须与
    # `docs_index.check_d8` 的 `actual` 一致，否则夹具的覆盖行会缺一段，
    # 新口径的 `COUNT_LINE` 定位不到 ⇒ clean 格被计数层误判成红。
    counts = {"根": 0, "规范": 0, "事实源": 0, "记录": 0, "报告": 0}
    for rel in registered:
        cat = _category(rel)
        if cat in counts:
            counts[cat] += 1
    total = sum(counts.values())
    rows = ["| 文件 | 类别 |", "| --- | --- |"]
    for rel in registered:
        rows.append("| [%s](%s) | %s |" % (rel, rel, _category(rel)))
    index = "\n".join([
        "# 文档总目录（夹具 INDEX）",
        "",
        "> **覆盖** 根 %d + 规范 %d + 事实源 %d + 记录 %d + 报告 %d = **%d 份**"
        % (counts["根"], counts["规范"], counts["事实源"], counts["记录"], counts["报告"], total),
        "",
        "## 二、规范（`规范/`，%d 份）" % counts["规范"],
        "",
        "## 三、事实源（`事实源/`，%d 份）" % counts["事实源"],
        "",
        "## 五、报告（`报告/`，%d 份）" % counts["报告"],
        "",
        *rows,
        "",
    ])
    _write(os.path.join(docs, "INDEX.md"), index)

    baseline = _freeze_baseline(dest)
    return Fixture(root=dest, facts=_count_covered(dest),
                   copied=_count_scope(os.path.join(docs, "事实源")),
                   file_total=len(registered), counts=counts,
                   excluded=sorted(EXCLUDE_DIR_NAMES), baseline=baseline)


def _freeze_baseline(root: str) -> list[str]:
    """把干净夹具的 known blocks 冻进夹具自己的基线台账。

    **为什么必须有这一步**：夹具按交付口径**排除 `机器/`**，于是 `机器分区索引.md` /
    `tiering.yaml` 里那几处指向 `机器/<机>/<机>.md` 的裸 `§N` 失去了目标文件 ——
    D14 会把它们理解成「指本文件」，而本文件没有那一节 ⇒ 干净夹具上必然有几条阻断
    （当前实测 4 条，报告里逐条列出）。这是**夹具口径的已知后果**，不是判据缺陷
    （真仓里目标文件在，这几条不出现）。

    处理方式是这门禁自带的正规机制：`--write-baseline` 把存量一次性固化，此后只判
    **新增**阻断。所以矩阵判的是「相对干净夹具的增量」，而不是「夹具有没有存量」。

    防止基线变成免检章：条数超上限直接 exit 3 —— 基线一旦能装下任意多条阻断，
    「干净」就成了自己写的。「存量清单」也全部写进报告，不藏在文件里。
    """
    rc, out = _run([sys.executable, DOCS_INDEX, "--root", root, "--no-aliases",
                    "--write-baseline"], root)
    path = os.path.join(root, "tools", "gate", "ledger", "docs_index_baseline.txt")
    if not os.path.isfile(path):
        raise SystemExit("ENV ERROR: 夹具基线未生成：rc=%d\n%s" % (rc, out[-2000:]))
    with io.open(path, "r", encoding="utf-8") as fh:
        entries = [ln.strip() for ln in fh.read().splitlines()
                   if ln.strip() and not ln.startswith("#")]
    if len(entries) > MAX_FIXTURE_BASELINE:
        raise SystemExit(
            "ENV ERROR: 干净夹具的 known blocks 有 %d 条（上限 %d）—— 基线正在变成免检章，"
            "拒绝继续。头几条：%s" % (len(entries), MAX_FIXTURE_BASELINE, entries[:3]))
    return entries


def _count_scope(scope: str) -> int:
    """范围内（排除 `机器/`）的普通文件数。"""
    total = 0
    for cur, dirs, files in os.walk(scope, followlinks=False):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIR_NAMES]
        total += len(files)
    return total


def _count_covered(root: str) -> int:
    """夹具里**受字节承诺**的文件数：按生成器的覆盖根逐个走（口径同源，见 `covered_roots`）。

    `root` 是**夹具仓根**（不是 `docs/`）—— 覆盖根本身就带 `docs/` 前缀，
    多拼一层就会静默数出 0 份，那正是「报告写着 A、被判的是 B」的典型口径错误。
    """
    total = 0
    for rel in covered_roots():
        scope = os.path.join(root, rel.replace("/", os.sep))
        if os.path.isdir(scope):
            total += _count_scope(scope)
    return total


# ---------------------------------------------------------------- 跑两层
def _run(cmd: list[str], cwd: str) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def run_old(root: str) -> Verdict:
    """语义层：docs_index.py（子进程，cwd=夹具根，且显式 --root —— 见模块 docstring）。

    只把 **BLOCK**（相对基线的新增阻断）算成判决依据；BASELINE 行是夹具口径的已知存量
    （见 `_freeze_baseline`），单独计数以便在报告里如实列出 —— 混进判决就等于让基线当免检章。
    """
    rc, out = _run([sys.executable, DOCS_INDEX, "--root", root, "--no-aliases"], root)
    codes: list[str] = []
    first = ""
    for line in out.splitlines():
        m = re.search(r"\[(D\d+)\]", line)
        if not m:
            continue
        if line.lstrip().startswith("BLOCK"):
            codes.append(m.group(1))
            first = first or line.strip()
    total = baseline_n = 0
    m = re.search(r"blocking=(\d+) baseline=(\d+)", out)
    if m:
        total, baseline_n = int(m.group(1)), int(m.group(2))
    # 判决只看「相对夹具干净态的增量」——存量由 `_freeze_baseline` 显式记账。
    new_blocking = max(total - baseline_n, 0)
    if rc != 0 and not codes:
        # 红但点不出判据编号 ⇒ 两层对不上账（可能是环境错），必须留痕而不是当成「语义红」。
        first = first or next((ln.strip() for ln in out.splitlines() if ln.strip()), "")
    return Verdict(rc=rc, codes=sorted(set(codes)), blocking=new_blocking,
                   baseline_n=baseline_n, note=first)


def run_bytes(root: str) -> Verdict:
    rc, out = _run([sys.executable, FACT_TOKENS, "--check", "--root", root], root)
    kinds = sorted({m.group(1) for m in re.finditer(
        r"FAIL \S+: (缺文件|多文件|字节变|大小变|生成物过期|生成物缺失|"
        r"日志缺失|日志断链|日志非法|日志过期)", out)})
    return Verdict(rc=rc, codes=kinds, blocking=out.count("FAIL "),
                   note=next((ln.strip() for ln in out.splitlines() if ln.startswith("FAIL")), ""))


def run_counts(root: str) -> Verdict:
    """计数层：sync_counts.py --check。点名用 FAIL 行里的**字段名**（如「INDEX 覆盖行·事实源」）。"""
    rc, out = _run([sys.executable, SYNC_COUNTS, "--check", "--root", root], root)
    fields: list[str] = []
    for line in out.splitlines():
        m = re.match(r"^FAIL \S+: (.+?)(?: 自述 | 未找到 |$)", line)
        if m:
            fields.append(m.group(1).strip())
    blocking = 0
    m = re.search(r"blocking=(\d+)", out)
    if m:
        blocking = int(m.group(1))
    return Verdict(rc=rc, codes=sorted(set(fields))[:4], blocking=blocking,
                   note=next((ln.strip() for ln in out.splitlines() if ln.startswith("FAIL")), ""))


def regenerate_manifest(root: str, why: str = "夹具：按当前磁盘重生成清单") -> Verdict:
    """把字节清单按当前磁盘重生成（模拟「顺手跑了生成器」）。

    自 2026-12-12 起 `--write` 在**清单有变化**时必须带 `--by/--reason`：夹具里的每次重生成
    也照此办（`FIXTURE_BY` + 逐次原因）。夹具不享特权 —— 若在夹具里用「无留痕的 --write」，
    `bytes-only` 这些格的判决就不再等于真仓里那次动作的判决。
    """
    rc, out = _run([sys.executable, FACT_TOKENS, "--write", "--root", root,
                    "--by", FIXTURE_BY, "--reason", why], root)
    return Verdict(rc=rc, note=out.strip().splitlines()[-1] if out.strip() else "")


# ---------------------------------------------------------------- 篡改手法
def _flip_letter(path: str, anchor: bytes) -> str:
    """在 anchor 所在**行内**把第一个 ASCII 字母改大小写。

    三条约束，缺一条这一格就不干净：

    1. **同大小**：`c ^ 0x20` 只翻大小写位，长度一个字节都不变（否则会变成「大小变」而不是
       「字节变」，那是另一类故障）；
    2. **同行**：只在 anchor 之后、行尾之前找字母。跨行去找会改到别的键上去，那就不再是
       「改 `note` 的一个字母」，而会顺带改掉 repo 名之类的真值 —— 场景就不纯粹了；
    3. **落在自由文本里**：锚点用 `note: `，改的是说明文字，不碰任何机器消费的字段。

    返回带上下文的 before/after 片段（报告里可复核，不用去翻夹具）。
    """
    with io.open(path, "rb") as fh:
        data = bytearray(fh.read())
    start = 0
    while True:
        pos = data.find(anchor, start)
        if pos < 0:
            raise AssertionError("夹具里找不到锚点 %r：%s" % (anchor, path))
        line_end = data.find(b"\n", pos)
        if line_end < 0:
            line_end = len(data)
        for idx in range(pos + len(anchor), line_end):
            ch = data[idx]
            if 0x61 <= ch <= 0x7A or 0x41 <= ch <= 0x5A:
                data[idx] = ch ^ 0x20
                with io.open(path, "wb") as fh:
                    fh.write(bytes(data))
                lo, hi = max(pos, idx - 8), min(line_end, idx + 9)
                before = bytes(data[lo:idx] + bytes([ch]) + data[idx + 1:hi]).decode("utf-8", "replace")
                after = bytes(data[lo:hi]).decode("utf-8", "replace")
                return "「%s」→「%s」" % (before, after)
        start = line_end + 1


@dataclass
class Scenario:
    key: str
    title: str
    change: str
    klass: str
    manifest_policy: str
    why: str
    mutate: Callable[[Fixture], str]


def _m_clean(_fx: Fixture) -> str:
    return "不改（生成物按当前磁盘 --write 一次，作为干净基线）"


def _m_new_doc(fx: Fixture) -> str:
    _write(os.path.join(fx.root, "docs", "事实源", "未登记台账.md"),
           "# 未登记台账（夹具）\n\n值：42\n")
    return "新增 docs/事实源/未登记台账.md，**不**重跑生成器"


def _m_byte(fx: Fixture) -> str:
    path = os.path.join(fx.root, "docs", "事实源", "tiering.yaml")
    detail = _flip_letter(path, b"note: ")
    return "docs/事实源/tiering.yaml 里 note 值翻一个字母大小写（%s，大小不变），不重跑生成器" % detail


def _m_index_count(fx: Fixture) -> str:
    path = os.path.join(fx.root, "docs", "INDEX.md")
    with io.open(path, "r", encoding="utf-8", newline="") as fh:
        text = fh.read()
    old = "事实源 %d" % fx.counts["事实源"]
    if old not in text:
        raise AssertionError("INDEX 夹具里找不到待篡改的份数：%r" % old)
    new = "事实源 %d" % (fx.counts["事实源"] + 3)
    _write(path, text.replace(old, new, 1))
    return "INDEX 覆盖行把「%s」改成「%s」（人手忘改一类；其余判据不受影响）" % (old, new)


def _m_crossref(fx: Fixture) -> str:
    path = os.path.join(fx.root, "docs", "事实源", "README.md")
    with io.open(path, "r", encoding="utf-8", newline="") as fh:
        text = fh.read()
    # 紧邻型 `[x](y) §N`：D9 的四种目标形态之一；§9 在目标文件里不存在（目标只有 §1~§3）。
    text += "\n> 许可口径见 [来源与许可表.md](来源与许可表.md) §9。\n"
    _write(path, text)
    return "事实源/README.md 追加一行 `[来源与许可表.md](来源与许可表.md) §9`（该文件只有 §1~§3）"


SCENARIOS: tuple[Scenario, ...] = (
    Scenario("clean", "干净夹具", "无改动", BOTH_GREEN,
             "按当前磁盘 --write（生成物新鲜，留痕日志随夹具复制进来）",
             "基线：两层都不该响。这一格不绿说明夹具坏了，矩阵没有意义。",
             _m_clean),
    Scenario("new-doc", "新增一份未登记文档", "多一个事实文件", BOTH_RED,
             "不重生成（人加了文件、没跑生成器）",
             "语义层 D1（未登记）+ D8（份数不符）红；字节层「多文件」红、计数层份数红。",
             _m_new_doc),
    Scenario("one-byte", "改一份已登记文档的一个字节", "同大小改一字节", BYTES_ONLY,
             "不重生成（典型形态：手改正文，没跑生成器）",
             "语义层全绿 —— D1–D18（D19 已退役）判结构/引用/计数，没有一条判字节；字节层「字节变」红。"
             "**这一格就是新增层的净贡献。**",
             _m_byte),
    Scenario("index-count", "改 INDEX 一个计数", "自述份数 +3", BOTH_RED,
             "不重生成（INDEX 不在字节层范围内）",
             "语义层 D8/D11 红；计数层 sync_counts 红。字节层对 INDEX 无承诺（不在范围内）——"
             "这一格的红**不是**字节层的功劳，报告里分开记。",
             _m_index_count),
    Scenario("broken-crossref", "破坏一处交叉引用", "§9 指向不存在的章节", SEMANTIC_ONLY,
             "**重生成**（先 --write --by/--reason，再判）—— 模拟「改完正文顺手跑了生成器」",
             "字节层被重生成蒙过去（绿）；语义层 D9 仍红。"
             "把清单重生成是这类事故的真实前因：新字节被接受为承诺，语义仍然坏着。"
             "2026-12-12 起这条路径不再免费：`--write` 有变化时必须留下 `--by/--reason`，"
             "日志里会记下「谁、为什么、改了哪几条路径」。字节层仍然会绿（它本来就判不了语义），"
             "但**洗白从静默动作变成了可追溯动作** —— 这一格的 class 不变，代价变了。",
             _m_crossref),
)


def classify(old_red: bool, new_red: bool) -> str:
    if old_red and new_red:
        return BOTH_RED
    if old_red and not new_red:
        return SEMANTIC_ONLY
    if not old_red and new_red:
        return BYTES_ONLY
    return BOTH_GREEN


def run_scenario(sc: Scenario, source_root: str, keep: str | None) -> tuple[Cell, Fixture]:
    """跑一格：新造夹具 → 篡改 → 跑两层 → 归档。每格独立夹具，互不污染。

    一并返回该格的 `Fixture` 元信息：报告要写清「判的是什么」（复制了多少份、份数怎么分布、
    冻了几条存量）。**不另建一份探针夹具**去取这些数 —— 那会多复制一次真实事实源，
    而且探针夹具与真正被判的夹具可能不同步（报告写着 A、被判的是 B）。
    """
    if keep:
        dest = os.path.join(keep, sc.key)
        if os.path.isdir(dest):
            shutil.rmtree(dest)
    else:
        dest = tempfile.mkdtemp(prefix="abfacts_%s_" % sc.key)
    try:
        fx = build_fixture(dest, source_root)
        # 生成物先按**干净态**写一次：这就是「已提交的承诺」，后面的篡改才谈得上「漂移」。
        # 缺这一步，所有场景都会因为「清单不存在」而红 —— 那是环境红，不是字节红。
        # 夹具的重生成与真人同路：有变化必须带 --by/--reason，日志会跟着多一条。
        regenerate_manifest(fx.root, "夹具干净态：按当前磁盘建立本轮基线清单")
        change = sc.mutate(fx)
        if sc.manifest_policy.startswith("**重生成**"):
            regenerate_manifest(fx.root, "夹具：模拟「改完正文顺手重跑生成器」（重生成即接受新字节）")
        old = run_old(fx.root)
        bytes_ = run_bytes(fx.root)
        counts = run_counts(fx.root)
        klass = classify(old.red, bytes_.red or counts.red)
        cell = Cell(key=sc.key, title=sc.title, change=change, old=old, bytes_=bytes_,
                    counts=counts, klass=klass, expected=sc.klass,
                    manifest_policy=sc.manifest_policy, why=sc.why)
        return cell, fx
    finally:
        if not keep:
            shutil.rmtree(dest, ignore_errors=True)


# ---------------------------------------------------------------- 报告
def _cell_layer(verdict: Verdict) -> str:
    if verdict.red:
        codes = "、".join(verdict.codes) if verdict.codes else "（无编号）"
        return "**红** %s" % codes
    return "绿"


def render_report(cells: list[Cell], fx_meta: Fixture, source_root: str) -> str:
    tally = {k: sum(1 for c in cells if c.klass == k) for k in CLASSES}
    misplaced = [c for c in cells if not c.ok]
    blind = [c for c in cells if c.key != "clean" and c.klass == BOTH_GREEN]

    out: list[str] = [APOLOGY]
    out.append("## 0. 一句话\n")
    out.append("语义层（`docs_index.py`，D1–D18）判「结构 / 引用 / 计数」；"
               "字节层（`fact_tokens.py`）判「这份字节还是不是当初承诺的那份」。")
    out.append("矩阵 5 格：`both-red` %d · `semantic-only` %d · `bytes-only` %d · `both-green` %d。"
               % (tally[BOTH_RED], tally[SEMANTIC_ONLY], tally[BYTES_ONLY], tally[BOTH_GREEN]))
    out.append("")
    out.append("## 1. 夹具与口径\n")
    out.append("- 复制 `%s/**`（排除 %s）：**%d** 份；夹具里受字节承诺的三棵树共 **%d** 份"
               "（`事实源` 那份 + 夹具自造的 `规范`/`记录` 最小件）；`docs/` 下共 %d 份文件。"
               "覆盖根由 `tools/fact_tokens.py` 的 `COVERED_ROOTS` 读入（%s），不在此处另抄一份。"
               % (SRC_SCOPE_REL,
                  "、".join("`%s/`" % d for d in fx_meta.excluded) or "（无）",
                  fx_meta.copied, fx_meta.facts, fx_meta.file_total,
                  " + ".join("`%s`" % r for r in covered_roots())))
    out.append("- 手工造：`INDEX.md`（逐份登记，覆盖行 根 %d + 规范 %d + 事实源 %d + 记录 %d + 报告 %d）· "
               "`规范/SPEC-204-系统架构.md` · `architecture/system-architecture.svg` · "
               "`PORTFOLIO.md` · `记录/交接/2026-11.md`。"
               % (fx_meta.counts.get("根", 0), fx_meta.counts.get("规范", 0),
                  fx_meta.counts.get("事实源", 0), fx_meta.counts.get("记录", 0),
                  fx_meta.counts.get("报告", 0)))
    out.append("- 夹具仓数写 **%d**（真仓不是这个数）：任何一格若读了真仓的数据，会立刻红成"
               "夹具故障，而不是悄悄给出一个「看着合理」的判决。" % FIXTURE_REPOS)
    out.append("- old 层跑的是**子进程**：`docs_index.py --root <夹具根> --no-aliases`，"
               "cwd 也是夹具根。`--root` 不能省 —— 该脚本的缺省 root 由**脚本位置**反推（= 真仓根），"
               "省了就是「判真仓、夹具白造」，而退出码看起来一切正常。")
    out.append("- 夹具不放真仓的 `tools/gate/ledger/docs_index_baseline.txt`：旧层没有继承任何存量基线，"
               "也就不会被真仓的基线洗绿；夹具**自己**的 4 条 known blocks 由下面第 3 点处理。")
    out.append("- 排除 `机器/` 的**已知后果**：`机器分区索引.md` / `tiering.yaml` 里指向 `机器/<机>/<机>.md` 的"
               "裸 `§N` 失去目标文件，D14 会把它们理解成「指本文件」⇒ 干净夹具上必然有 %d 条阻断。"
               "这是夹具口径的后果，不是判据缺陷（真仓里目标文件在，这 %d 条不出现）。"
               % (len(fx_meta.baseline), len(fx_meta.baseline)))
    out.append("  处理方式用这门禁自带的正规机制：`--write-baseline` 把干净态一次性固化，此后只判"
               "**新增**阻断 —— 所以矩阵判的是「相对干净夹具的增量」，不是「夹具有没有存量」。"
               "条数有上限（%d 条，超限直接 exit 3）：基线一旦能装下任意多条阻断，「干净」就成了自己写的。"
               % MAX_FIXTURE_BASELINE)
    out.append("  冻结的存量清单（全部列出，不藏在文件里）：")
    out.append("")
    for entry in fx_meta.baseline:
        out.append("  - `%s`" % entry)
    out.append("")
    out.append("- `--no-aliases`：夹具不伪造四个 ASCII 别名 junction（Windows 无符号链接权限），"
               "D6 记为 SKIP —— SKIP 不是通过，但它与本次要判的五类故障无关。")
    out.append("- 留痕日志 `%s` 随夹具一起复制（缺件即 exit 3，不跳过）：`fact_tokens --check` 会核"
               "「末条日志的 manifest_sha256 == 当前清单」，夹具不带它，clean 格会因为「日志缺失」误红。"
               "夹具自己的每次 `--write` 也带 `--by`/`--reason` —— 夹具不享特权，否则这一格的判决"
               "就不等于真仓里那次动作的判决。" % MANIFEST_LOG_REL)
    out.append("")

    out.append("## 2. 矩阵\n")
    out.append("| # | 场景 | 变更 | old（语义） | new·字节 | new·计数 | class | 期望 |")
    out.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for idx, c in enumerate(cells, 1):
        out.append("| %d | %s | %s | %s | %s | %s | `%s` | %s |"
                   % (idx, c.title, c.change,
                      _cell_layer(c.old), _cell_layer(c.bytes_), _cell_layer(c.counts),
                      c.klass, ("`%s` ✓" % c.expected) if c.ok else "`%s` ✗" % c.expected))
    out.append("")

    out.append("## 3. 逐格说明\n")
    for idx, c in enumerate(cells, 1):
        out.append("### 3.%d %s —— `%s`\n" % (idx, c.title, c.klass))
        out.append("- **变更**：%s" % c.change)
        out.append("- **字节清单口径**：%s" % c.manifest_policy)
        out.append("- **old（`docs_index.py`）**：rc=%d，new-blocking=%d，判据 %s（另有夹具已知存量 %d 条，"
                   "在夹具基线里，不计入判决）"
                   % (c.old.rc, c.old.blocking, "、".join(c.old.codes) or "无", c.old.baseline_n))
        out.append("- **new·字节（`fact_tokens --check`）**：rc=%d，点名 %s"
                   % (c.bytes_.rc, "、".join(c.bytes_.codes) or "无"))
        out.append("- **new·计数（`sync_counts --check`）**：rc=%d，blocking=%d"
                   % (c.counts.rc, c.counts.blocking))
        out.append("- **为什么是这个 class**：%s" % c.why)
        for label, verdict in (("old", c.old), ("new·字节", c.bytes_), ("new·计数", c.counts)):
            if verdict.red and verdict.note:
                out.append("- **%s 点名原文**：`%s`" % (label, verdict.note))
        if not c.ok:
            out.append("- ⚠ **与声明不符**：期望 `%s`，实得 `%s` —— 矩阵的断言被打破，"
                       "先查夹具再改声明（不许为了让数字好看去改期望）。" % (c.expected, c.klass))
        out.append("")

    out.append("## 4. 覆盖了什么 / 没覆盖什么\n")
    out.append("### 4.1 新增层（字节）独有的覆盖\n")
    out.append("只有 `%s` 这一格：**文件字节变了、但结构/引用/计数全都没变**。"
               "这类改动对 D1–D18（D19 已退役）是空气 —— 判据看的是「有没有登记、链接指哪、数字对不对」，"
               "不看「这一行的内容是不是当初那一行」。" % BYTES_ONLY)
    out.append("")
    out.append("真实形态举例（本格用的就是第一种）：YAML 值里翻错一个字母、正文里一个数字被"
               "顺手改掉、编辑器把某个字符换成了看起来一样的另一个字符。下游按值消费时才会炸，"
               "而那时离改动已经很远。")
    out.append("")
    out.append("### 4.2 字节层**没有**覆盖、也不该假装覆盖的\n")
    out.append("- **语义正确性**：字节一致只说明「没变」，不说明「对」。反过来说，"
               "一份内容本身就是错的文件，字节层永远绿。")
    out.append("- **`机器/` 子树**：它会自我改写（各机自持），纳入就会被天天覆盖 ⇒ 显式排除并在"
               "`--check` 输出里 `SKIP` 留痕，不静默跳过。")
    out.append("- **范围外文件**：`docs/` 根那几份（`INDEX.md` / `README.md` / `MEMORY.md` / "
               "`新人开发上手指南.md`）与 `docs/报告/**` 不在字节承诺里 —— 2026-12-12 起 "
               "`docs/规范/**` 与 `docs/记录/**` **已纳入**（`COVERED_ROOTS` 三棵树）。"
               "所以第 4 格（改 INDEX 计数）的红**全部**来自计数层，字节层没有贡献 —— 这一格的"
               "红不能算作新增层的功劳。")
    out.append("- **「重生成后的坏字节」**：先改正文再跑 `--write`，字节层就绿了（第 5 格即此形态）。"
               "这是任何「生成物自证」类判据的共同边界：生成器不知道哪个字节是「对的」，"
               "只知道「现在是这个」。所以字节层必须与语义层并跑，取代不了它。")
    out.append("  2026-12-12 起这条边界**变贵但没消失**：`--write` 在清单有变化时必须带 "
               "`--by`/`--reason`，否则 exit 2 且一个文件都不写；接受后就追加一条日志"
               "（谁 / 为什么 / 变了哪些路径 / 新清单 sha256 / 与上一条的 `prev` 链）。"
               "`--check` 反过来核「末条日志的 manifest_sha256 == 当前清单」且 `prev` 链完整 —— "
               "手改或删掉日志行都会红。所以洗白的代价从「零成本静默」变成「留下可复核的 who/why」，"
               "并仍需通过语义判据（第 5 格的 D9 照样红）。**这层不证明变更合理**，"
               "证明的是「这次变更有人认账、且认的是这份字节」。")
    out.append("")
    out.append("### 4.3 反向：语义层独有\n")
    out.append("`%s` 那一格：字节层被重生成蒙过去、语义层仍红。"
               "如果只有字节层，这类事故会全绿通过 —— 这就是「两层互补」在矩阵上的位置。"
               % SEMANTIC_ONLY)
    out.append("")

    out.append("## 5. 判据与退出码\n")
    out.append("- clean 必须 `both-green`，否则夹具坏了 ⇒ exit 1（矩阵无意义，不是结论）；")
    out.append("- clean 之外任何一格 `both-green` ⇒ 盲区 ⇒ exit 1；")
    out.append("- 每格实际 class 必须等于声明 class（矩阵是一句断言）⇒ 不符 exit 1；")
    out.append("- 其余差异各自计数，允许存在：`both-red` %d · `semantic-only` %d · `bytes-only` %d。"
               % (tally[BOTH_RED], tally[SEMANTIC_ONLY], tally[BYTES_ONLY]))
    out.append("")
    out.append("本次跑批：`misplaced=%d` · `blind_spots=%d`。" % (len(misplaced), len(blind)))
    out.append("")
    out.append("## 6. 复跑\n")
    out.append("```")
    out.append("python tools/ab_facts.py --report docs/报告/AB-事实层-spike_2026-12-11.md")
    out.append("python tools/ab_facts.py --keep .tmp/ab-facts      # 留夹具，逐格自查")
    out.append("python tools/ab_facts.py --json                    # 机读")
    out.append("```")
    out.append("")
    return "\n".join(out)


# ---------------------------------------------------------------- CLI
def _payload(cells: list[Cell]) -> dict:
    tally = {k: sum(1 for c in cells if c.klass == k) for k in CLASSES}
    return {
        "ok": (not [c for c in cells if not c.ok]
               and not [c for c in cells if c.key != "clean" and c.klass == BOTH_GREEN]
               and next(c for c in cells if c.key == "clean").klass == BOTH_GREEN),
        "tally": tally,
        "cells": [{
            "key": c.key, "class": c.klass, "expected": c.expected, "matched": c.ok,
            "old": {"rc": c.old.rc, "codes": c.old.codes, "blocking": c.old.blocking},
            "new_bytes": {"rc": c.bytes_.rc, "codes": c.bytes_.codes},
            "new_counts": {"rc": c.counts.rc, "blocking": c.counts.blocking},
        } for c in cells],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="ab-facts",
        description="事实层 A/B 覆盖矩阵：语义判据(docs_index) × 字节承诺(fact_tokens)+计数(sync_counts)")
    ap.add_argument("--root", default=REPO_ROOT, help="仓根（默认由脚本位置反推）")
    ap.add_argument("--report", default="", help="把 markdown 矩阵写到该路径（无时间戳）")
    ap.add_argument("--keep", default="", help="把每格夹具留在该目录下（调试用）")
    ap.add_argument("--json", action="store_true", help="机读输出")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.root)
    for tool in (FACT_TOKENS, SYNC_COUNTS, DOCS_INDEX):
        if not os.path.isfile(tool):
            print("ENV ERROR: 缺工具：%s" % tool)
            return EXIT_ENV
    if not os.path.isdir(os.path.join(root, SRC_SCOPE_REL.replace("/", os.sep))):
        print("ENV ERROR: 找不到 %s：%s" % (SRC_SCOPE_REL, root))
        return EXIT_ENV

    keep = os.path.abspath(args.keep) if args.keep else None
    if keep:
        os.makedirs(keep, exist_ok=True)

    # 每格独立夹具；clean 那一格的元信息即报告里「夹具是什么」的口径来源。
    results = [run_scenario(sc, root, keep) for sc in SCENARIOS]
    cells = [cell for cell, _fx in results]
    meta = next(fx for cell, fx in results if cell.key == "clean")

    if args.json:
        print(json.dumps(_payload(cells), ensure_ascii=False))
    else:
        print("AB 覆盖矩阵 —— 夹具事实文件 %d 份，docs/ 共 %d 份" % (meta.facts, meta.file_total))
        for idx, c in enumerate(cells, 1):
            print("%d. %-16s old=%s new=bytes:%s,counts:%s -> %-14s %s"
                  % (idx, c.key,
                     "red(%s)" % (",".join(c.old.codes) or "?") if c.old.red else "green",
                     "red" if c.bytes_.red else "green",
                     "red" if c.counts.red else "green",
                     c.klass, "ok" if c.ok else "MISMATCH(期望 %s)" % c.expected))

    if args.report:
        report_path = os.path.abspath(args.report)
        _write(report_path, render_report(cells, meta, root))
        print("report -> %s" % report_path)

    # 判据（见模块 docstring）
    clean = next(c for c in cells if c.key == "clean")
    if clean.klass != BOTH_GREEN:
        print("FAIL clean 不是 both-green（class=%s）—— 夹具坏了，矩阵无意义："
              "old_rc=%d bytes_rc=%d counts_rc=%d"
              % (clean.klass, clean.old.rc, clean.bytes_.rc, clean.counts.rc))
        return EXIT_FAIL
    blind = [c.key for c in cells if c.key != "clean" and c.klass == BOTH_GREEN]
    if blind:
        print("FAIL 盲区：这些场景两层都是绿 —— %s" % "、".join(blind))
        return EXIT_FAIL
    misplaced = [c for c in cells if not c.ok]
    if misplaced:
        for c in misplaced:
            print("FAIL 声明与实得不符：%s 期望 %s 实得 %s" % (c.key, c.expected, c.klass))
        return EXIT_FAIL
    tally = {k: sum(1 for c in cells if c.klass == k) for k in CLASSES}
    print('AB_FACTS {"cells":%d,"both-red":%d,"semantic-only":%d,"bytes-only":%d,"both-green":%d}'
          % (len(cells), tally[BOTH_RED], tally[SEMANTIC_ONLY], tally[BYTES_ONLY],
             tally[BOTH_GREEN]))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
