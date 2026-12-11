#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""sync_counts.py —— 计数类派生事实的生成器（Stage 0）。

## 为什么有这个脚本

`docs/INDEX.md` 头部与各节标题的份数、`architecture/system-architecture.svg` 与
`docs/规范/SPEC-204*.md` 的仓数，**都是能算出来的**事实，却一直靠人手同步：
2026-12-11 把仓数 65→60 时，SVG 两处、SPEC-204 一处、INDEX 两处必须一起改，
漏一处就有另一道门禁报红。派生事实应交由生成器产出、由 `--check` 卡死 ——
往 checklist 里再加一行是没用的：checklist 的漏项没有退出码。

## 份数口径（必须与 D8 逐项相同）

**五类**份数 = 按 `docs/` 相对路径的**第一段**分类，`历史/` 与五个 ASCII 别名不参与。
2026-12-12 起「报告」是第五类（`报告/`，别名 `reports/`）—— 本脚本不自己决定分类，
只跟着 `docs_index.py::ALIASES` 与 `COUNT_LINE` 走：那边扩一类，这里自动跟上
（`counts` 字典仍然是本脚本自己的，扩类时必须同步，见 `_compute_counts`）。
这个口径的唯一真相是 `tools/gate/docs_index.py::check_d8` —— 所以本脚本在能导入
门禁时**直接复用它的 `iter_docs_files` 与 `COUNT_LINE`**，不另写一套 walk：
两套 walk 一旦分叉，「生成器写进去的数」与「判据算出来的数」会互相对不上，
届时谁对谁错只能靠人看（正是本脚本要消灭的那类问题）。
导入失败（裸 clone、公共核缺失）才退回内置等价副本，并在 `--json` 的
`collector` 字段里标出用的是哪一套 —— 口径来源必须可见，不能假装没有这回事。

## 模式

| 开关 | 行为 | 退出码 |
| --- | --- | --- |
| `--check`（默认） | 只读核对；任一目标与计算值不符即 FAIL | 0 一致 / 1 漂移 / 3 结构或口径问题 |
| `--apply` | 就地替换数字（保留其余文本），幂等 | 0 / 3 |
| `--json` | 机读输出（可配合上面任一模式） | 同上 |
| `--selfcheck` | 临时夹具自证：篡改必红、apply 必绿、定位不到也必须红 | 0 / 1 |

`--check` 不降级、不改报警告：**定位不到自述文本也算红**（模板变了同样是漂移）。
「空集合全过」是盲门最常见的死法，`--selfcheck` 里专门留了这条反例。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field

# Windows 控制台缺省 cp936，中文/符号输出会 UnicodeEncodeError；与仓内其他门禁同口径。
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

EXIT_OK, EXIT_DRIFT, EXIT_USAGE, EXIT_ENV = 0, 1, 2, 3

# ---------------------------------------------------------------- 目标落点
INDEX_REL = "docs/INDEX.md"
SVG_REL = "architecture/system-architecture.svg"
SPEC_DIR_REL = "docs/规范"
SPEC_PREFIX = "SPEC-204"          # 规范编号前缀：只认这一份，命中多份就报错（不猜）
PORTFOLIO_REL = "PORTFOLIO.md"
#: 仓数只从 PORTFOLIO.md 的头部自述行取（正文表格里的「公开」列不是计数声明）
PF_HEAD_LINES = 15

#: 与 `docs_index.iter_docs_files` **等价**的副本，仅在内置口径兜底时使用。
#: 别名目录既可能是 junction（落在 dirs 里）也可能是符号链接/断链（落在 files 里），
#: 一律按名字跳过，避免把同一份内容数两遍 —— 这条理由与门禁那份完全相同。
HIST_DIR = "历史"
ALIASES = {"spec": "规范", "facts": "事实源", "records": "记录", "reports": "报告", "md": "历史"}

#: 与 `docs_index.COUNT_LINE` 逐字相同的副本（兜底用）。2026-12-12 起五段：
#: `根 X + 规范 Y + 事实源 Z + 记录 W + 报告 V = **T 份**`（分组 1–6，合计是第 6 组）。
COUNT_LINE = re.compile(
    r"覆盖\*\*[^\n]*?根\s*(\d+)[^\d\n]+规范\s*(\d+)[^\d\n]+事实源\s*(\d+)[^\d\n]+记录\s*(\d+)"
    r"[^\d\n]+报告\s*(\d+)\s*=\s*\*\*(\d+)\s*份\*\*")

RE_HEAD_SPEC = re.compile(r"^(##[^\n]*规范（`规范/`，)(\d+)( 份)", re.MULTILINE)
RE_HEAD_FACT = re.compile(r"^(##[^\n]*事实源（`事实源/`，)(\d+)( 份)", re.MULTILINE)
RE_HEAD_REC = re.compile(r"^(##[^\n]*记录（`记录/`，)(\d+)( 份)", re.MULTILINE)
RE_HEAD_REP = re.compile(r"^(##[^\n]*报告（`报告/`，)(\d+)( 份)", re.MULTILINE)

#: SVG 里「N 仓 · 公开 N」是同一句话里的两个事实，两个数字必须一起换；
#: 用「仓 · 公开」这个相邻结构做锚点，避开图里其它 `公开` 字样（如 Gitee API 公开数）。
RE_SVG_PAIR = re.compile(r"(\d+)(\s*仓\s*·\s*公开\s*)(\d+)")
#: SPEC-204 的「N 个 Gitee 仓」，只换数字，紧跟的括号说明（口径与时点）原样保留。
RE_SPEC_REPOS = re.compile(r"(\d+)(\s*个 Gitee 仓)")

RE_PF_TOTAL = re.compile(r"共\s*(\d+)\s*个仓库")
RE_PF_TOTAL_ALT = re.compile(r"（\s*(\d+)\s*仓\s*/\s*公开\s*(\d+)\s*/\s*私有\s*(\d+)\s*）")
RE_PF_PUBLIC = re.compile(r"公开\s*(\d+)")


class EnvError(Exception):
    """结构/口径问题（不是「数字漂移」）—— 一律 exit 3，绝不降级成警告。"""


# ---------------------------------------------------------------- 数据模型
@dataclass(frozen=True)
class SyncPoint:
    """一处「可派生的事实 + 它在文件里的位置」。

    `group` 指向正则里的数字分组：只替换这个分组，其余文本（括号说明、标点、
    「= **T 份**」这类模板）一字不动 —— 本脚本不是整页生成器。
    `optional` 只用于 INDEX 的记录节标题：那一节可能被拆成多张表而不再有单份数标题，
    而同一事实在覆盖行（required）里已有一份核对点，故允许缺席并显式打印 SKIP。
    """

    rel: str                     # 仓内相对路径（POSIX 分隔符）
    field: str                   # 人读字段名，出现在 FAIL 文案里
    pattern: re.Pattern
    group: int
    value: int
    optional: bool = False


@dataclass(frozen=True)
class Drift:
    rel: str
    field: str
    said: int | None
    actual: int
    note: str | None = None

    def render(self) -> str:
        if self.note:
            return "FAIL %s: %s %s" % (self.rel, self.field, self.note)
        return "FAIL %s: %s 自述 %d / 实际 %d" % (self.rel, self.field, self.said, self.actual)


@dataclass
class Ctx:
    root: str
    counts: dict[str, int] = field(default_factory=dict)
    total: int = 0
    repos: int = 0
    points: list[SyncPoint] = field(default_factory=list)
    collector: str = "builtin"


# ---------------------------------------------------------------- 文件读写
def _path(root: str, rel: str) -> str:
    return os.path.join(root, rel.replace("/", os.sep))


def _read(path: str) -> str:
    """newline="" 原样保留换行符：本脚本只该改数字，不该顺带把 CRLF 归一成 LF。"""
    with io.open(path, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def _write(path: str, text: str) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


# ---------------------------------------------------------------- 收集口径
def _iter_docs_files_builtin(docs: str):
    """内置兜底收集器：与 `tools/gate/docs_index.py::iter_docs_files` 行为等价。"""
    for root, dirs, files in os.walk(docs, followlinks=False):
        dirs[:] = [d for d in dirs if d not in ALIASES]
        if os.path.basename(root) == HIST_DIR or os.sep + HIST_DIR + os.sep in root + os.sep:
            dirs[:] = []
            continue
        for fn in files:
            if fn in ALIASES:
                continue
            full = os.path.join(root, fn)
            if os.path.islink(full):
                continue
            rdocs = os.path.relpath(full, docs).replace("\\", "/")
            if rdocs.split("/")[0] == HIST_DIR:
                continue
            yield rdocs


def _load_docs_index():
    """尽量复用门禁的收集函数；导入不成（缺公共核/裸 clone）返回 None。"""
    here = os.path.dirname(os.path.abspath(__file__))
    gate_dir = os.path.join(here, "gate")
    if not os.path.isdir(gate_dir):
        return None
    if gate_dir not in sys.path:
        sys.path.insert(0, gate_dir)
    try:
        import docs_index  # noqa: PLC0415  运行期按路径决定，不能放模块顶部
    except (Exception, SystemExit):  # 门禁在缺公共核时用 SystemExit 报环境错
        return None
    if not callable(getattr(docs_index, "iter_docs_files", None)):
        return None
    if not isinstance(getattr(docs_index, "COUNT_LINE", None), re.Pattern):
        return None
    return docs_index


def _compute_counts(docs: str, collector) -> dict[str, int]:
    """五类份数 —— 分类口径与 `docs_index.check_d8` 同一行代码。

    ⚠ 字典的键必须与 `docs_index.check_d8` 的 `actual` 完全一致（含 `报告`）：
    少一类不会报错，只会让那一类「永远算成 0」而被静默跳过 —— 那正是本脚本要消灭的盲门。
    """
    counts = {"root": 0, "规范": 0, "事实源": 0, "记录": 0, "报告": 0}
    for rel in sorted(collector(docs)):
        head = rel.split("/")[0]
        if "/" not in rel:
            counts["root"] += 1
        elif head in counts:
            counts[head] += 1
    return counts


def _read_repo_count(root: str) -> int:
    """仓数只认 PORTFOLIO.md 的头部自述；解析不到就报错，绝不猜。"""
    path = os.path.join(root, PORTFOLIO_REL)
    if not os.path.isfile(path):
        raise EnvError("PORTFOLIO.md 不存在，仓数基准缺失：%s" % path)
    head = "\n".join(_read(path).splitlines()[:PF_HEAD_LINES])
    total: int | None = None
    public: int | None = None
    matched = RE_PF_TOTAL.search(head)
    if matched:
        total = int(matched.group(1))
    else:
        alt = RE_PF_TOTAL_ALT.search(head)
        if alt:
            total, public = int(alt.group(1)), int(alt.group(2))
    if total is None:
        raise EnvError("PORTFOLIO.md 头部未声明「共 N 个仓库」——"
                       "仓数基准缺失（build_portfolio.py 输出格式变了？），本工具不猜")
    if public is None:
        pub = RE_PF_PUBLIC.search(head)
        if pub:
            public = int(pub.group(1))
    if public is not None and public != total:
        # check_arch_assets 要求 SVG 里「公开 N」的 N 等于总仓数；两者一旦不等，
        # 该写哪个数是**口径冲突**，必须人来定，不能在这里二选一。
        raise EnvError("PORTFOLIO.md 声明 %d 仓 / 公开 %d：SVG「公开 N」与总仓数不同口径，"
                       "需人工定夺（本工具不猜）" % (total, public))
    return total


def _build_points(root: str, counts: dict[str, int], total: int, repos: int,
                  count_line: re.Pattern) -> list[SyncPoint]:
    spec_dir = os.path.join(root, SPEC_DIR_REL)
    if not os.path.isdir(spec_dir):
        raise EnvError("找不到 %s 目录" % SPEC_DIR_REL)
    cands = sorted(fn for fn in os.listdir(spec_dir)
                   if fn.startswith(SPEC_PREFIX) and fn.endswith(".md"))
    if len(cands) != 1:
        # 多副本时「改哪一份」没有唯一答案 —— 停下来报错，比挑一份改要诚实。
        raise EnvError("%s 下 %s*.md 命中 %d 份（%s）—— 目标不唯一，本工具不猜改哪一份"
                       % (SPEC_DIR_REL, SPEC_PREFIX, len(cands), "、".join(cands) or "无"))
    spec_rel = "%s/%s" % (SPEC_DIR_REL, cands[0])
    return [
        SyncPoint(INDEX_REL, "INDEX 覆盖行·根", count_line, 1, counts["root"]),
        SyncPoint(INDEX_REL, "INDEX 覆盖行·规范", count_line, 2, counts["规范"]),
        SyncPoint(INDEX_REL, "INDEX 覆盖行·事实源", count_line, 3, counts["事实源"]),
        SyncPoint(INDEX_REL, "INDEX 覆盖行·记录", count_line, 4, counts["记录"]),
        SyncPoint(INDEX_REL, "INDEX 覆盖行·报告", count_line, 5, counts["报告"]),
        SyncPoint(INDEX_REL, "INDEX 覆盖行·合计", count_line, 6, total),
        SyncPoint(INDEX_REL, "INDEX 节标题·规范", RE_HEAD_SPEC, 2, counts["规范"]),
        SyncPoint(INDEX_REL, "INDEX 节标题·事实源", RE_HEAD_FACT, 2, counts["事实源"]),
        SyncPoint(INDEX_REL, "INDEX 节标题·记录", RE_HEAD_REC, 2, counts["记录"], optional=True),
        SyncPoint(INDEX_REL, "INDEX 节标题·报告", RE_HEAD_REP, 2, counts["报告"]),
        SyncPoint(SVG_REL, "SVG 仓数", RE_SVG_PAIR, 1, repos),
        SyncPoint(SVG_REL, "SVG 公开仓数", RE_SVG_PAIR, 3, repos),
        SyncPoint(spec_rel, "SPEC-204 仓数", RE_SPEC_REPOS, 1, repos),
    ]


def build_ctx(root: str) -> Ctx:
    docs = os.path.join(root, "docs")
    if not os.path.isdir(docs):
        raise EnvError("找不到 docs/：%s" % docs)
    mod = _load_docs_index()
    if mod is not None:
        collector, count_line, name = mod.iter_docs_files, mod.COUNT_LINE, "docs_index"
    else:
        collector, count_line, name = _iter_docs_files_builtin, COUNT_LINE, "builtin"
    counts = _compute_counts(docs, collector)
    total = sum(counts.values())
    repos = _read_repo_count(root)
    points = _build_points(root, counts, total, repos, count_line)
    return Ctx(root=root, counts=counts, total=total, repos=repos, points=points, collector=name)


# ---------------------------------------------------------------- 核对 / 写回
def _group(points: list[SyncPoint]) -> dict[str, list[SyncPoint]]:
    grouped: dict[str, list[SyncPoint]] = {}
    for sp in points:
        grouped.setdefault(sp.rel, []).append(sp)
    return grouped


def evaluate(ctx: Ctx) -> tuple[list[Drift], list[str], list[str]]:
    """返回 (漂移, 结构问题, 跳过)。结构问题 ⇒ exit 3；漂移 ⇒ exit 1。"""
    drift: list[Drift] = []
    problems: list[str] = []
    skips: list[str] = []
    for rel, sps in _group(ctx.points).items():
        path = _path(ctx.root, rel)
        if not os.path.isfile(path):
            problems.append("%s 不存在（目标文件缺失，无从核对）" % rel)
            continue
        text = _read(path)
        for sp in sps:
            hits = list(sp.pattern.finditer(text))
            if not hits:
                if sp.optional:
                    # 显式记账：跳过不是通过，读日志的人要能看见这一项没被核过。
                    skips.append("%s: %s 未找到自述文本（跳过，非通过）" % (rel, sp.field))
                    continue
                # 定位不到 = 模板变了，与数字不符同等严重：不能因为「没找到」就当通过。
                drift.append(Drift(rel, sp.field, None, sp.value, "未找到自述文本（模板变了？）"))
                continue
            if len(hits) > 1:
                drift.append(Drift(rel, sp.field, None, sp.value,
                                   "自述文本命中 %d 处（不确定改哪一处）" % len(hits)))
                continue
            said = int(hits[0].group(sp.group))
            if said != sp.value:
                drift.append(Drift(rel, sp.field, said, sp.value))
    return drift, problems, skips


def apply_points(ctx: Ctx) -> dict[str, int]:
    """就地替换数字；返回 {文件: 改动处数}。定位失败一律抛 EnvError，不半途乱写。"""
    changed: dict[str, int] = {}
    for rel, sps in _group(ctx.points).items():
        path = _path(ctx.root, rel)
        if not os.path.isfile(path):
            raise EnvError("%s 不存在，无法写回" % rel)
        text = _read(path)
        original = text
        edits = 0
        for sp in sps:
            hits = list(sp.pattern.finditer(text))
            if not hits:
                if sp.optional:
                    continue
                raise EnvError("%s: %s 自述文本定位失败（先跑 --check 看细节）" % (rel, sp.field))
            if len(hits) > 1:
                raise EnvError("%s: %s 自述文本命中 %d 处，拒绝写回（先人工确认模板）"
                               % (rel, sp.field, len(hits)))
            start, end = hits[0].span(sp.group)
            if text[start:end] != str(sp.value):
                text = text[:start] + str(sp.value) + text[end:]
                edits += 1
        if text != original:
            _write(path, text)
            changed[rel] = edits
    return changed


# ---------------------------------------------------------------- 输出
def _summary_line(ctx: Ctx) -> str:
    c = ctx.counts
    return ("根 %d + 规范 %d + 事实源 %d + 记录 %d + 报告 %d = %d 份；仓数 %d"
            % (c["root"], c["规范"], c["事实源"], c["记录"], c["报告"], ctx.total, ctx.repos))


def _points_line(ctx: Ctx) -> str:
    per = _group(ctx.points)
    ordered = ["%s %d" % (rel, len(per[rel])) for rel in sorted(per)]
    return "核对 %d 处（%s）" % (len(ctx.points), " · ".join(ordered))


def _payload(ctx: Ctx, drift: list[Drift], skips: list[str],
             changed: dict[str, int] | None = None) -> dict:
    out: dict = {
        "counts": dict(ctx.counts),
        "total": ctx.total,
        "repos": ctx.repos,
        "collector": ctx.collector,
        "points": len(ctx.points),
        "ok": not drift,
        "drift": [{"file": d.rel, "field": d.field, "said": d.said,
                   "actual": d.actual, "note": d.note} for d in drift],
        "skipped": skips,
    }
    if changed is not None:
        out["changed"] = changed
        out["edits"] = sum(changed.values())
    return out


def _do_check(ctx: Ctx, as_json: bool) -> int:
    drift, problems, skips = evaluate(ctx)
    if problems:
        for p in problems:
            print("ENV ERROR: %s" % p)
        return EXIT_ENV
    if as_json:
        print(json.dumps(_payload(ctx, drift, skips), ensure_ascii=False))
    else:
        for s in skips:
            print("SKIP %s" % s)
        for d in drift:
            print(d.render())
        if drift:
            print("sync_counts: blocking=%d（修法：python tools/sync_counts.py --apply）" % len(drift))
        else:
            print("sync_counts: OK 份数一致 —— %s；%s" % (_summary_line(ctx), _points_line(ctx)))
        if ctx.collector != "docs_index":
            print("note: docs_index 不可导入，份数由内置等价收集口径算出（collector=builtin）")
    return EXIT_DRIFT if drift else EXIT_OK


def _do_apply(ctx: Ctx, as_json: bool) -> int:
    drift, problems, skips = evaluate(ctx)
    if problems:
        for p in problems:
            print("ENV ERROR: %s" % p)
        return EXIT_ENV
    changed = apply_points(ctx)
    edits = sum(changed.values())
    if as_json:
        print(json.dumps(_payload(ctx, drift, skips, changed), ensure_ascii=False))
    else:
        for rel in sorted(changed):
            print("APPLY %s（%d 处）" % (rel, changed[rel]))
        if changed:
            print("applied: %d 文件 / %d 处（修前不一致 %d 项）—— %s"
                  % (len(changed), edits, len(drift), _summary_line(ctx)))
        else:
            print("applied: 0 文件 / 0 处（无不一致项）—— %s" % _summary_line(ctx))
    return EXIT_OK


# ---------------------------------------------------------------- selfcheck
FIXTURE_ROOT = 2      # docs/README.md + docs/INDEX.md
FIXTURE_SPEC = 1
FIXTURE_FACT = 1
FIXTURE_REC = 1
FIXTURE_REP = 1       # 第五类：报告（2026-12-12 起）
FIXTURE_REPOS = 60


def build_fixture(base: str) -> None:
    """最小可核对夹具：INDEX（覆盖行 + 四节标题）+ SVG + SPEC-204 + PORTFOLIO。

    故意放一份 `历史/旧文.md`：它必须**不被计入**任何一类份数，否则口径就与 D8 分叉了。
    第五类（报告）也放一份真文件：`报告` 的自述若没有可比对的实物，这一项的核对
    永远是 0 == 0（写了但从不执行）。
    """
    docs = os.path.join(base, "docs")
    for sub in ("规范", "事实源", "记录", "报告", "历史"):
        os.makedirs(os.path.join(docs, sub), exist_ok=True)
    _write(os.path.join(base, PORTFOLIO_REL),
           "# 组合索引\n\n**共 %d 个仓库**（公开 %d · 私有 0）。\n" % (FIXTURE_REPOS, FIXTURE_REPOS))
    _write(os.path.join(base, "architecture", "system-architecture.svg"),
           '<svg xmlns="http://www.w3.org/2000/svg">\n'
           '  <text>%d 仓 · 公开 %d（PORTFOLIO.md 夹具口径）</text>\n'
           '</svg>\n' % (FIXTURE_REPOS, FIXTURE_REPOS))
    _write(os.path.join(docs, "README.md"), "# 门面\n")
    _write(os.path.join(docs, "规范", "SPEC-204-夹具.md"),
           "> **编号** SPEC-204\n\n夹具是 %d 个 Gitee 仓（夹具口径，2026-01-01）。\n" % FIXTURE_REPOS)
    _write(os.path.join(docs, "事实源", "夹具事实.md"), "# 夹具事实\n")
    _write(os.path.join(docs, "记录", "夹具_2026-01-01.md"), "# 夹具记录\n")
    _write(os.path.join(docs, "报告", "夹具报告_2026-01-01.md"), "# 夹具报告\n")
    _write(os.path.join(docs, "历史", "旧文.md"), "# 历史树里的不算\n")
    total = FIXTURE_ROOT + FIXTURE_SPEC + FIXTURE_FACT + FIXTURE_REC + FIXTURE_REP
    index = "\n".join([
        "# 文档总目录（INDEX）",
        "",
        "> **这是什么**：夹具",
        "> **覆盖** 根 %d + 规范 %d + 事实源 %d + 记录 %d + 报告 %d = **%d 份**"
        % (FIXTURE_ROOT, FIXTURE_SPEC, FIXTURE_FACT, FIXTURE_REC, FIXTURE_REP, total),
        "",
        "## 一、枢纽自身（导航件）",
        "",
        "## 二、规范（`规范/`，%d 份）" % FIXTURE_SPEC,
        "",
        "## 三、事实源（`事实源/`，%d 份）" % FIXTURE_FACT,
        "",
        "## 四、记录（`记录/`，%d 份，**只增不改，不作为约束**）" % FIXTURE_REC,
        "",
        "## 五、报告（`报告/`，%d 份）" % FIXTURE_REP,
        "",
    ])
    _write(os.path.join(docs, "INDEX.md"), index)


def _patch(base: str, rel: str, old: str, new: str) -> None:
    """篡改夹具（模拟人手改成旧值）—— 找不到原文说明夹具与判据已不同步，直接炸。"""
    path = _path(base, rel)
    text = _read(path)
    if old not in text:
        raise AssertionError("夹具里找不到待篡改文本：%r（%s）" % (old, rel))
    _write(path, text.replace(old, new, 1))


def _rc(root: str) -> tuple[int, list[Drift], list[str], list[str]]:
    """与 CLI 同一条路径的退出码计算。"""
    try:
        ctx = build_ctx(root)
    except EnvError as exc:
        return EXIT_ENV, [], [str(exc)], []
    drift, problems, skips = evaluate(ctx)
    if problems:
        return EXIT_ENV, drift, problems, skips
    return (EXIT_DRIFT if drift else EXIT_OK), drift, problems, skips


def selfcheck() -> int:
    cases: list[tuple[str, bool, str]] = []

    def run_case(name: str, fn) -> None:
        base = tempfile.mkdtemp(prefix="synccounts_")
        try:
            build_fixture(base)
            ok, detail = fn(base)
        except Exception as exc:  # noqa: BLE001  夹具自身出错必须响亮，不能算通过
            ok, detail = False, "夹具异常：%r" % (exc,)
        finally:
            shutil.rmtree(base, ignore_errors=True)
        cases.append((name, ok, detail))

    def case_clean(base: str):
        rc, drift, _problems, _skips = _rc(base)
        return rc == EXIT_OK and not drift, "rc=%d drift=%d" % (rc, len(drift))

    def case_index_count_drift(base: str):
        # 真实事故形态：人手把覆盖行里的「事实源」改成旧值
        _patch(base, INDEX_REL, "事实源 %d" % FIXTURE_FACT, "事实源 %d" % (FIXTURE_FACT + 1))
        rc, drift, _problems, _skips = _rc(base)
        named = any("事实源" in d.field for d in drift)
        return rc == EXIT_DRIFT and named, "rc=%d named=%s %s" % (
            rc, named, [d.render() for d in drift])

    def case_apply_then_green(base: str):
        _patch(base, INDEX_REL, "事实源 %d" % FIXTURE_FACT, "事实源 %d" % (FIXTURE_FACT + 1))
        changed = apply_points(build_ctx(base))
        rc, drift, _problems, _skips = _rc(base)
        return (rc == EXIT_OK and not drift and changed == {INDEX_REL: 1},
                "rc=%d changed=%s" % (rc, changed))

    def case_apply_idempotent(base: str):
        _patch(base, INDEX_REL, "事实源 %d" % FIXTURE_FACT, "事实源 %d" % (FIXTURE_FACT + 1))
        apply_points(build_ctx(base))
        again = apply_points(build_ctx(base))
        rc, _drift, _problems, _skips = _rc(base)
        return (again == {} and rc == EXIT_OK, "second_apply=%s rc=%d" % (again, rc))

    def case_svg_drift(base: str):
        _patch(base, SVG_REL, "%d 仓" % FIXTURE_REPOS, "%d 仓" % (FIXTURE_REPOS + 5))
        rc, drift, _problems, _skips = _rc(base)
        named = any(d.rel == SVG_REL and "SVG 仓数" == d.field for d in drift)
        return rc == EXIT_DRIFT and named, "rc=%d %s" % (rc, [d.render() for d in drift])

    def case_svg_public_drift(base: str):
        _patch(base, SVG_REL, "公开 %d" % FIXTURE_REPOS, "公开 %d" % (FIXTURE_REPOS - 3))
        rc, drift, _problems, _skips = _rc(base)
        named = any(d.field == "SVG 公开仓数" for d in drift)
        return rc == EXIT_DRIFT and named, "rc=%d %s" % (rc, [d.render() for d in drift])

    def case_spec_drift(base: str):
        _patch(base, "%s/SPEC-204-夹具.md" % SPEC_DIR_REL,
               "%d 个 Gitee 仓" % FIXTURE_REPOS, "%d 个 Gitee 仓" % (FIXTURE_REPOS - 1))
        rc, drift, _problems, _skips = _rc(base)
        named = any(d.rel.startswith(SPEC_DIR_REL) for d in drift)
        return rc == EXIT_DRIFT and named, "rc=%d %s" % (rc, [d.render() for d in drift])

    def case_heading_drift(base: str):
        _patch(base, INDEX_REL, "（`规范/`，%d 份）" % FIXTURE_SPEC,
               "（`规范/`，%d 份）" % (FIXTURE_SPEC + 4))
        rc, drift, _problems, _skips = _rc(base)
        named = any("节标题" in d.field for d in drift)
        return rc == EXIT_DRIFT and named, "rc=%d %s" % (rc, [d.render() for d in drift])

    def case_report_drift(base: str):
        # 第五类（报告）单独验一次：只漂 `报告` 这一项，其余四类与合计都不动 ——
        # 若这一例能过，说明 `报告` 不是「写进字典但从不核对」的装饰。
        _patch(base, INDEX_REL, "报告 %d" % FIXTURE_REP, "报告 %d" % (FIXTURE_REP + 2))
        rc, drift, _problems, _skips = _rc(base)
        named = any(d.field == "INDEX 覆盖行·报告" for d in drift)
        return rc == EXIT_DRIFT and named, "rc=%d %s" % (rc, [d.render() for d in drift])

    def case_report_heading_drift(base: str):
        # 节标题同理（两处计数各漂各的 —— 与 D11 同一条理由）
        _patch(base, INDEX_REL, "（`报告/`，%d 份）" % FIXTURE_REP,
               "（`报告/`，%d 份）" % (FIXTURE_REP + 1))
        rc, drift, _problems, _skips = _rc(base)
        named = any(d.field == "INDEX 节标题·报告" for d in drift)
        return rc == EXIT_DRIFT and named, "rc=%d %s" % (rc, [d.render() for d in drift])

    def case_missing_anchor(base: str):
        # 空集合不能全过：把自述行整行删掉，--check 必须红（模板变了 ≠ 一致）
        path = _path(base, INDEX_REL)
        text = _read(path)
        kept = [ln for ln in text.splitlines(True) if "**覆盖**" not in ln]
        if len(kept) == len(text.splitlines(True)):
            raise AssertionError("夹具里没有自述行可删")
        _write(path, "".join(kept))
        rc, drift, _problems, _skips = _rc(base)
        named = any("未找到自述文本" in (d.note or "") for d in drift)
        return rc == EXIT_DRIFT and named, "rc=%d %s" % (rc, [d.render() for d in drift])

    def case_portfolio_unparsable(base: str):
        # 仓数基准缺失 ⇒ exit 3（不猜），不能被当成「0 仓一致」
        _write(os.path.join(base, PORTFOLIO_REL), "# 组合索引\n\n（格式被改坏）。\n")
        rc, _drift, problems, _skips = _rc(base)
        named = any("共 N 个仓库" in p for p in problems)
        return rc == EXIT_ENV and named, "rc=%d problems=%s" % (rc, problems)

    def case_collector_parity(base: str):
        # 两种收集口径必须给出同一份份数 —— 否则「复用的口径」与「兜底口径」在悄悄分叉
        mod = _load_docs_index()
        if mod is None:
            return True, "docs_index 不可导入，口径一致性检查 SKIPPED (not a pass)"
        docs = os.path.join(base, "docs")
        reused = _compute_counts(docs, mod.iter_docs_files)
        builtin = _compute_counts(docs, _iter_docs_files_builtin)
        return reused == builtin, "docs_index=%s builtin=%s" % (reused, builtin)

    run_case("clean", case_clean)
    run_case("index-count-drift", case_index_count_drift)
    run_case("apply-then-green", case_apply_then_green)
    run_case("apply-idempotent", case_apply_idempotent)
    run_case("svg-repos-drift", case_svg_drift)
    run_case("svg-public-drift", case_svg_public_drift)
    run_case("spec204-drift", case_spec_drift)
    run_case("index-heading-drift", case_heading_drift)
    run_case("report-count-drift", case_report_drift)
    run_case("report-heading-drift", case_report_heading_drift)
    run_case("missing-anchor", case_missing_anchor)
    run_case("portfolio-unparsable", case_portfolio_unparsable)
    run_case("collector-parity", case_collector_parity)

    failed = [(n, d) for n, ok, d in cases if not ok]
    for name, ok, detail in cases:
        print("SELFCHECK %s %s%s" % ("ok  " if ok else "MISS", name,
                                     "" if ok else "  <- " + detail))
    print('SELFCHECK {"cases":%d,"failed":%d}' % (len(cases), len(failed)))
    return EXIT_OK if not failed else EXIT_DRIFT


# ---------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="sync-counts",
        description="计数类派生事实生成器（INDEX 份数 / SVG 与 SPEC-204 仓数）")
    ap.add_argument("--root", default=os.path.abspath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")),
        help="仓根（默认由脚本位置反推）")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="只读核对（默认模式）")
    mode.add_argument("--apply", action="store_true", help="就地写回算出来的数")
    mode.add_argument("--selfcheck", action="store_true", help="夹具自证：篡改必红 / apply 必绿")
    ap.add_argument("--json", action="store_true", help="机读输出")
    args = ap.parse_args(argv)

    if args.selfcheck:
        return selfcheck()

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print("ENV ERROR: root 不存在：%s" % root)
        return EXIT_ENV
    try:
        ctx = build_ctx(root)
    except EnvError as exc:
        print("ENV ERROR: %s" % exc)
        return EXIT_ENV
    if args.apply:
        try:
            return _do_apply(ctx, args.json)
        except EnvError as exc:
            print("ENV ERROR: %s" % exc)
            return EXIT_ENV
    return _do_check(ctx, args.json)


if __name__ == "__main__":
    sys.exit(main())
