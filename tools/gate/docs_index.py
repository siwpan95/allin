#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""docs_index.py —— 文档枢纽「索引契约」门禁（SPEC-005 的机械保障）。

判据（D1–D18；D19 已于 2026-12-07 随记忆卷解散退役、包内 `check_d19` 一并移除）：
  D1 登记完整 —— docs/ 下每份非历史文档都能在 INDEX.md 里找到
  D2 索引有效 —— INDEX.md 里每条指向 docs/ 的链接都指向真实存在的文件
  D3 规范头部 —— 每份 规范/SPEC-*.md 八项字段齐备（编号/效力/状态/生效/最后修订/适用面/承载体/引用格式）
  D4 命名规则 —— 规范文件名不含日期；记录文件名含日期或是按月卷 <YYYY-MM>.md
  D5 分类一致 —— 文件所在目录与 INDEX 声明的类别一致
  D6 ASCII 别名 —— 五个别名目录存在且指向正确（Windows 用 junction；非 Windows 可 ln -s）
  D7 卷号连续 —— 记录/交接/<YYYY-MM>.md 无空洞，且每卷首行声明覆盖区间
  D8 自述一致 —— INDEX.md 头部那行「**覆盖** 根 N + 规范 N + 事实源 N + 记录 N + 报告 N = **M 份**」逐项与实际相符
                  （2026-09-28 曾出现「头部写 51 ／ 实际 49」这类只有人眼能发现的漂移）
  D9 章节锚点 —— 指向性 `§N` 引用必须落在真实章节上（g19 只解析文件路径、不查章节锚点）
                  目标形态四种：紧邻型 `[x.md](p) §N` / 规范编号型 `SPEC-005 §N` /
                  中文别名型 `索引 §N` / 自引用型 `本文件 §N`；裸 `§N` 不判（已知边界，见 SPEC-005 §3.5）
  D10 区间随文 —— 交接卷卷首声明的覆盖区间，必须覆盖正文里出现的最新日期
  D11 两处计数 —— INDEX 头部覆盖行与各节标题里的「N 份」必须一致（同一文档两处计数各漂各的）
  D12 登记自述 —— INDEX 交接表「覆盖区间」列的自述必须与该卷自身相符（节区间末节 ≥ 实际末节、
                  日期区间 == 卷首声明、列内 `§X` 均存在）—— 须按卷判：节号跨卷会重复
  D13 列语义契约 —— INDEX 登记表行里未加限定词的 `§N` 归本行链接的文档；限定词分「文档限定词」与
                  「INDEX 行号」两类，后者归该行号登记的文档（详见 SPEC-005 §3.6）
  D14 书写规范 —— 裸 `§N` 默认指本文件（SPEC-005 §3.7）；指别处必须写全目标
  D15 字节完整 —— 文档不得含非法控制字符 / 行内代码跨度内 TAB（SPEC-005 §3.8）
  D16 计划闭环 —— 组合分级执行顺序表状态机闭集 + 完成/搁置/偏差行必须带记录区证据（SPEC-005 §3.9）
  D17 事实源留痕 —— 事实源 md 最新时点块必须含指向 记录/ 的指针（SPEC-005 §3.10）
  D18 按机标注 —— 交接卷（记录/交接/YYYY-MM.md）**最新一节**标题须带归属机标注
                  `@SIWPAN` / `@DESKTOP-KQABATS` / `@DESKTOP-8RSV60V` / `@跨机`（SPEC-005 §3.13）
                  三重限定：只判月卷（专题/方案不判）、只判生效月 2026-11 起的卷、每卷只判最新一节
                  （存量历史节不判；带标注的记 `D18-tagged` 豁免）
  （D9–D18 的判据在 `governance/runtime/docs_contract.py` —— 与分发版 g15-docs-contract 同源一份）

契约（与本仓其它门禁一致）：
  退出码 0 干净 / 1 基线之外的新阻断 / 2 用法错误 / 3 环境错误
  --selfcheck 必须抓到 ≥1 个真实破坏用例，且 ≥1 个干净用例不误报
  豁免与跳过一律计数打印，不静默丢弃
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

# 共享判据（D9–D15）—— 与分发版 `g15-docs-contract` **同源一份**：
# 新判据只写 `governance/runtime/docs_contract.py` 这一个地方，两个入口都 import 它。
# 理由（`SPEC-004` 调试铁律 64 的同一教训）：「两份必须一致」只写在文档里必然漂移，
# 而两份都能跑、都"看着对"，差异只有人工 diff 才看得见 ⇒ 结构上杜绝，不靠记得同步。
# 2.0.0 起判据随包分发（公共核已提仓 allin-governance）：
# 装包 → 用包内那份；未装包（裸 clone / 开发期）→ 回退仓内真身。
try:
    from allin_governance._gatesuite.runtime import docs_contract  # noqa: E402
except ImportError:
    # 回退顺序：仓内旧副本 → 同工作区的公共核源码（repos/allin-governance）。
    # 2026-11-29 实测：裸 clone 时前者不存在，门禁直接 ModuleNotFoundError；
    # 判据其实一直住在公共核里，这里补上第二个落点。
    _here = os.path.dirname(os.path.abspath(__file__))
    _cands = [
        os.path.join(_here, "governance", "runtime"),
        os.path.join(_here, "..", "..", "..", "allin-governance",
                     "src", "allin_governance", "_gatesuite", "runtime"),
    ]
    for _c in _cands:
        if os.path.isdir(_c) and os.path.isfile(os.path.join(_c, "docs_contract.py")):
            sys.path.insert(0, _c)
            break
    else:
        raise SystemExit("docs_contract 不可用：装 allin-governance 或补齐公共核源码路径")
    import docs_contract  # noqa: E402

EXIT_OK, EXIT_FAIL, EXIT_USAGE, EXIT_ENV = 0, 1, 2, 3

HIST_DIR = "历史"                   # 历史树，冻结，不参与 D1/D4
#: 五类目录的真身 ↔ ASCII 别名。2026-12-12 起「报告」成为**第五类**（`报告/`，别名 `reports/`）。
#: 为什么要与「记录」分开：记录的语义是「某一次发生的事」的流水证据（只增不改），
#: 报告的语义是「对某次分析 / 实验的**结论陈述**」（可被反复引用、可带图表），
#: 两者可变性相同而**检索意图不同** —— 混在一棵树下，找结论的人要翻流水，找流水的人要跳过结论。
#: ⚠ 报告**不进** D9 的源范围（`docs_contract.D9_SRC_PREFIXES` 保持 `规范/` `事实源/` 两项）：
#: 报告里的 `§N` 多半指着它所分析的对象章节，把 `报告/` 加进前缀会把大批既有引用变成新红点，
#: 而那批引用本来就**不该**按「本仓活文档锚点」的强度去校验（报告是结论件，不是约束件）。
ALIASES = {"spec": "规范", "facts": "事实源", "records": "记录", "reports": "报告", "md": "历史"}
HUB_FILES = {"README.md", "INDEX.md", "MEMORY.md"}

SPEC_HDR_FIELDS = ["编号", "效力", "状态", "生效", "最后修订", "适用面", "承载体", "引用格式"]
DATE_IN_NAME = re.compile(r"(19|20)\d{2}[-_]?\d{2}[-_]?\d{2}")
VOLUME_NAME = re.compile(r"^(\d{4})-(\d{2})\.md$")
LINK_TO_DOCS = re.compile(r"\]\(([^)\s]+?)\)")


# ---------------------------------------------------------------- 基础设施
class Report:
    def __init__(self) -> None:
        self.blocking: list[tuple[str, str]] = []
        self.reported: list[tuple[str, str]] = []   # 只报告不阻断
        self.exempted: dict[str, int] = {}
        self.skipped: list[str] = []

    def block(self, code: str, msg: str) -> None:
        self.blocking.append((code, msg))

    def note(self, code: str, msg: str) -> None:
        self.reported.append((code, msg))

    def exempt(self, kind: str, n: int = 1) -> None:
        self.exempted[kind] = self.exempted.get(kind, 0) + n

    def skip(self, what: str) -> None:
        self.skipped.append(what)


# ---------------------------------------------------------------- D14 本仓放宽层
# 冲突（Docu 2026-11-26 实测，两道判据各认一半 ⇒ 最自然的写法无解）：
#   · `交接卷 **2026-09** §五十九`  ⇒ D14 红（`**2026-09** ` 占满「§ 前 12 字符」，
#     把「交接卷」挤出窗口，于是被判成裸 `§N`）；
#   · `交接卷 §五十九（2026-09 卷）` ⇒ 月账 A 条红（卷名在 `§` 之后，只认前置写法）。
#   绕开二者的唯一办法是「不写 `§`、改用节标题」，那会让 D9/D12 失去定位锚点，
#   **可核性反而下降** —— 判据把人逼向更不可核的写法，是判据自己的失效。
#
# 本层只做**放宽**（红 → 绿），不放宽到全文：
#   `§` 之前 **12 个内容字符**里出现「交接卷」即算限定词已给。
#   「内容字符」= 先剥掉 markdown 强调/代码标记（`*` `_` 反引号）再数 —— 排版不该吃名额。
#   为什么不干脆把窗口从 12 放大到 16：窗口是「就近」语义的载体，一放大就会把上一句的
#   卷名算进来（`…见 2026-09 卷。按 §59 …` 这类换句情形），把「指别处」变成「就近」。
#
# 为什么以「叠加层」实现而不改判据本体：D14 的真身在公共核
# `allin_governance/_gatesuite/runtime/docs_contract.py`（内核仓，本仓不改）。
# 放宽规则留在本仓、由计数 `D14-qualified-volume` 逐条记账（不静默丢），
# 判据本体仍是唯一真相源。**上游（allin-governance）需同步这条口径**，
# 否则分发版 `g15-docs-contract` 与本仓对同一写法给出不同结论。
D14_VOLUME_WORD = "交接卷"
D14_WINDOW = 12
_MD_MARKS = str.maketrans("", "", "*_`")
#: 从 D14 的阻断文案里取回「哪个文件、第几行、哪个 §」—— 取不到就**保留阻断**（fail-closed）。
_D14_BLOCK_RE = re.compile(r"^(?P<f>.+?):(?P<ln>\d+) 的裸 §(?P<tok>.+?) 按书写规范")


def d14_window(line: str, at: int) -> str:
    """`§`（位置 at）之前 12 个**内容字符**（剥掉 markdown 标记）。"""
    return line[:at].translate(_MD_MARKS)[-D14_WINDOW:]


class D14RelaxedReport(Report):
    """在 D14 上加一层「卷名被加粗/带卷号」的放宽，其余判据一字不动。

    放宽只作用于 D14 的**阻断项**，且方向单一（红→绿）：判据本体判绿的一律不碰。
    解析不出「文件:行:§」的阻断原样保留 —— 放宽层自己失败时，宁可多拦一条，
    也不能因为解析失败而静默放行（盲门的另一种形态）。
    """

    def __init__(self, docs: str) -> None:
        super().__init__()
        self._docs = docs
        self._lines: dict[str, list[str]] = {}

    def _line(self, rel: str, ln: int) -> str | None:
        if rel not in self._lines:
            path = os.path.join(self._docs, rel.replace("/", os.sep))
            try:
                self._lines[rel] = docs_contract.read_text(path).splitlines()
            except OSError:
                self._lines[rel] = []
        lines = self._lines[rel]
        return lines[ln - 1] if 1 <= ln <= len(lines) else None

    def block(self, code: str, msg: str) -> None:
        if code == "D14" and self._qualified_volume(msg):
            # 豁免理由单独计数：放宽了多少条必须看得见，不能混进「本来就绿」里。
            self.exempt("D14-qualified-volume")
            return
        super().block(code, msg)

    def _qualified_volume(self, msg: str) -> bool:
        matched = _D14_BLOCK_RE.match(msg)
        if matched is None:
            return False
        line = self._line(matched.group("f"), int(matched.group("ln")))
        if line is None:
            return False
        token = matched.group("tok")
        hits = [m for m in docs_contract.SECTION_REF.finditer(line) if m.group(1) == token]
        if not hits:
            return False
        # 该行**每一个**同号 `§` 都得在内容窗口里点名「交接卷」才降级：
        # 一行里既有 `交接卷 §59` 又有裸 `§59` 时，裸的那条仍要拦。
        return all(D14_VOLUME_WORD in d14_window(line, m.start()) for m in hits)


def iter_docs_files(docs: str):
    """产出 docs 相对路径；显式跳过 ASCII 别名目录与历史树。

    别名既可能是 junction（Windows，落在 dirs 里），也可能是符号链接或断链
    （落在 files 里）—— 一律按名字跳过，避免把同一份内容数两遍。
    """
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


# ---------------------------------------------------------------- 判据
def load_index(docs: str, rep: Report) -> dict[str, str]:
    """返回 {docs 相对路径: INDEX 声明的类别}"""
    idx = os.path.join(docs, "INDEX.md")
    if not os.path.isfile(idx):
        rep.block("D2", "INDEX.md 不存在（总目录缺失）")
        return {}
    text = docs_contract.read_text(idx)
    reg: dict[str, str] = {}
    for m in LINK_TO_DOCS.finditer(text):
        t = m.group(1)
        if t.startswith(("http://", "https://", "#", "mailto:")):
            continue
        if t.startswith("../"):
            continue
        t = t.split("#")[0]
        if not t or t.startswith(".."):
            continue
        if t.endswith("/"):
            rep.exempt("D2-dir-link")      # 目录链接（分类导航）不是文档登记项
            continue
        head = t.split("/")[0]
        last = t.split("/")[-1]
        if "." not in last and t not in HUB_FILES:
            rep.exempt("D2-dir-link")
            continue
        if head in ALIASES.values() or head == HIST_DIR or t in HUB_FILES:
            reg[t] = head if head in ALIASES.values() else "枢纽"
        elif "/" not in t and t.endswith(".md"):
            reg[t] = "枢纽"
    return reg


#: 机器事实由 WorkBuddy 直接落盘（docs/事实源/机器/<HOST>/…），同步方不经过 INDEX 登记。
#: 2026-12-11 实测：这批文件让 D1 产生 19 个 BLOCK，allin 从某次同步起不可推送。
#: 处理方式是**显式豁免**（计入 exempted 的 D1-machine-fact，可见），不是静默跳过；
#: 非机器目录的文件仍逐份要求登记。
MACHINE_FACT_PREFIX = "事实源/机器/"


def check_d1(files: list[str], reg: dict[str, str], rep: Report) -> None:
    for f in files:
        if f.startswith(MACHINE_FACT_PREFIX):
            rep.exempt("D1-machine-fact")
            continue
        if f not in reg:
            rep.block("D1", "未在 INDEX.md 登记：docs/%s" % f)
        else:
            rep.exempt("D1-registered")


def check_d2(docs: str, reg: dict[str, str], rep: Report) -> None:
    for rel in sorted(reg):
        if not os.path.isfile(os.path.join(docs, rel.replace("/", os.sep))):
            rep.block("D2", "INDEX.md 登记了不存在的文件：docs/%s" % rel)
        else:
            rep.exempt("D2-resolved")


def check_d3(spec_dir: str, rep: Report) -> None:
    if not os.path.isdir(spec_dir):
        rep.block("D3", "规范/ 目录不存在")
        return
    for fn in sorted(os.listdir(spec_dir)):
        if not (fn.startswith("SPEC-") and fn.endswith(".md")):
            continue
        text = docs_contract.read_text(os.path.join(spec_dir, fn))
        for field in SPEC_HDR_FIELDS:
            if ("**%s**" % field) not in text:
                rep.block("D3", "%s 头部缺字段：%s" % (fn, field))
            else:
                rep.exempt("D3-field")


def check_d4(files: list[str], rep: Report) -> None:
    for f in files:
        parts = f.split("/")
        if parts[0] != "规范" and not (len(parts) > 1 and parts[0] == "事实源"):
            continue
        if DATE_IN_NAME.search(parts[-1]):
            rep.block("D4", "%s 类文件名不得含日期：%s" % (parts[0], f))
        else:
            rep.exempt("D4-nodate")
    for f in files:
        parts = f.split("/")
        if parts[0] != "记录":
            continue
        fn = parts[-1]
        if fn == "README.md":
            rep.exempt("D4-record-readme")
            continue
        base = os.path.splitext(fn)[0]
        if DATE_IN_NAME.search(fn) or VOLUME_NAME.match(fn):
            rep.exempt("D4-dated")
        else:
            rep.block("D4", "记录类文件名必须带日期或是按月卷：%s" % f)


def check_d5(files: list[str], reg: dict[str, str], rep: Report) -> None:
    for f in files:
        if f not in reg:
            continue
        declared = reg[f]
        actual = f.split("/")[0] if "/" in f else "枢纽"
        if declared == "枢纽":
            if "/" in f:
                rep.block("D5", "INDEX 把 %s 记为枢纽件，但它在分类目录下" % f)
            continue
        if declared != actual:
            rep.block("D5", "分类不一致：%s 在 %s/ 下，INDEX 记为 %s" % (f, actual, declared))
        else:
            rep.exempt("D5-match")


def check_d6(docs: str, rep: Report, enabled: bool) -> None:
    if not enabled:
        rep.skip("D6 ASCII 别名（--no-aliases）")
        return
    for alias, real in ALIASES.items():
        ap = os.path.join(docs, alias)
        rp = os.path.join(docs, real)
        if not os.path.exists(rp):
            rep.block("D6", "真身目录缺失：docs/%s" % real)
            continue
        if not os.path.exists(ap):
            rep.block("D6", "别名缺失：docs/%s -> docs/%s（跑 make_doc_aliases.ps1 重建）" % (alias, real))
            continue
        try:
            same = os.path.samefile(ap, rp)
        except OSError:
            same = False
        if not same and os.path.isfile(ap) and not os.path.islink(ap):
            # symlinks=false 材料化形态（Windows 本机等）：别名被还原为内容=目标名的
            # 普通文本文件，samefile 穿不透——按内容判同指。
            # 同族已知问题：g13 把符号链接当普通文件判扩展名（allin-PKM 全量待办 2026-12-06）。
            try:
                with io.open(ap, "r", encoding="utf-8") as fh:
                    same = fh.read().strip() == real
            except OSError:
                same = False
        if not same:
            rep.block("D6", "别名指向错误：docs/%s 未指向 docs/%s" % (alias, real))
        else:
            rep.exempt("D6-ok")


COUNT_LINE = re.compile(
    r"覆盖\*\*[^\n]*?根\s*(\d+)[^\d\n]+规范\s*(\d+)[^\d\n]+事实源\s*(\d+)[^\d\n]+记录\s*(\d+)"
    r"[^\d\n]+报告\s*(\d+)\s*=\s*\*\*(\d+)\s*份\*\*")


def check_d8(docs: str, files: list[str], rep: Report) -> None:
    """INDEX 头部自述份数必须与实际一致 —— 这类漂移只有人眼能发现，值得机械化。"""
    idx = os.path.join(docs, "INDEX.md")
    if not os.path.isfile(idx):
        rep.block("D8", "INDEX.md 不存在，无法核对自述份数")
        return
    head = "\n".join(docs_contract.read_text(idx).splitlines()[:20])
    m = COUNT_LINE.search(head)
    if not m:
        rep.block("D8", "INDEX.md 头部缺自述份数行（形如：**覆盖** 根 N + 规范 N + 事实源 N + 记录 N + 报告 N = **M 份**）")
        return
    said_root, said_spec, said_fact, said_rec, said_rep, said_total = (int(x) for x in m.groups())
    actual = {"root": 0, "规范": 0, "事实源": 0, "记录": 0, "报告": 0}
    for f in files:
        head_seg = f.split("/")[0]
        if "/" not in f:
            actual["root"] += 1
        elif head_seg in actual:
            actual[head_seg] += 1
    pairs = [("根", said_root, actual["root"]),
             ("规范", said_spec, actual["规范"]),
             ("事实源", said_fact, actual["事实源"]),
             ("记录", said_rec, actual["记录"]),
             ("报告", said_rep, actual["报告"])]
    bad = ["%s 自述 %d / 实际 %d" % (n, s, a) for n, s, a in pairs if s != a]
    if sum(a for _, _, a in pairs) != said_total:
        bad.append("合计自述 %d / 实际 %d" % (said_total, sum(a for _, _, a in pairs)))
    if bad:
        rep.block("D8", "INDEX.md 自述份数与实际不符：" + "；".join(bad))
    else:
        rep.exempt("D8-counts-agree")


def check_d7(docs: str, rep: Report) -> None:
    d = os.path.join(docs, "记录", "交接")
    if not os.path.isdir(d):
        rep.block("D7", "记录/交接/ 不存在")
        return
    vols = sorted(fn for fn in os.listdir(d) if VOLUME_NAME.match(fn))
    if not vols:
        rep.block("D7", "记录/交接/ 下没有按月卷（<YYYY-MM>.md）")
        return
    keys = [tuple(int(x) for x in VOLUME_NAME.match(v).groups()) for v in vols]
    y, m = keys[0]
    for (yy, mm) in keys:
        if (yy, mm) != (y, m):
            rep.block("D7", "交接卷号不连续：期望 %04d-%02d，实到 %04d-%02d" % (y, m, yy, mm))
            return
        m += 1
        if m == 13:
            y, m = y + 1, 1
    for v in vols:
        head = "\n".join(docs_contract.read_text(os.path.join(d, v)).splitlines()[:6])
        if "卷" not in head or "~" not in head:
            rep.block("D7", "交接卷 %s 首行未声明覆盖区间（形如 `<YYYY-MM> 卷（<起> ~ <止>）`）" % v)
        else:
            rep.exempt("D7-range")


# ---------------------------------------------------------------- 主流程
def run(root: str, args) -> Report:
    docs = os.path.join(root, "docs")
    if not os.path.isdir(docs):
        raise SystemExit("ENV ERROR: 找不到 docs/：%s" % docs)
    # D14RelaxedReport 只在 D14 上加「卷名加粗/带卷号」的放宽（见该类的说明），
    # 其余判据与 Report 行为完全一致 —— 换的是容器，不是判据。
    rep = D14RelaxedReport(docs)
    files = sorted(iter_docs_files(docs))
    reg = load_index(docs, rep)
    check_d1(files, reg, rep)
    check_d2(docs, reg, rep)
    check_d3(os.path.join(docs, "规范"), rep)
    check_d4(files, rep)
    check_d5(files, reg, rep)
    check_d6(docs, rep, enabled=not args.no_aliases)
    check_d7(docs, rep)
    check_d8(docs, files, rep)
    docs_contract.check_d9(docs, root, files, rep)
    docs_contract.check_d10(docs, rep)
    docs_contract.check_d11(docs, rep)
    docs_contract.check_d12(docs, rep)
    docs_contract.check_d13(docs, root, rep)
    docs_contract.check_d14(docs, root, files, rep)
    docs_contract.check_d15(docs, files, rep)
    docs_contract.check_d16(docs, rep)
    docs_contract.check_d17(docs, files, rep)
    docs_contract.check_d18(docs, files, rep)
    return rep


def baseline_path(root: str) -> str:
    # B 类台账：2026-11-24 从 tools/gate/audit/ 迁出；2026-11-25 公共核提仓后
    # 落在 tools/gate/ledger/（判据随包走，**台账留本仓** —— B 层实例数据不进公共核）。
    return os.path.join(root, "tools", "gate", "ledger", "docs_index_baseline.txt")


def load_baseline(root: str) -> set[str]:
    p = baseline_path(root)
    if not os.path.isfile(p):
        return set()
    return {ln.strip() for ln in docs_contract.read_text(p).splitlines() if ln.strip() and not ln.startswith("#")}


def emit(rep: Report, args, baseline: set[str]) -> int:
    new_block = [(c, m) for (c, m) in rep.blocking if ("%s|%s" % (c, m)) not in baseline]
    known = len(rep.blocking) - len(new_block)

    if not args.quiet:
        for c, m in rep.blocking:
            tag = "BASELINE" if ("%s|%s" % (c, m)) in baseline else "BLOCK   "
            print("%s [%s] %s" % (tag, c, m))
        for c, m in rep.reported:
            print("REPORT   [%s] %s" % (c, m))
        for s in rep.skipped:
            print("SKIPPED (not a pass): %s" % s)
        if rep.exempted:
            print("exempted: " + " ".join("%s=%d" % kv for kv in sorted(rep.exempted.items())))
        print("blocking=%d baseline=%d new=%d reported=%d skipped=%d"
              % (len(rep.blocking), known, len(new_block), len(rep.reported), len(rep.skipped)))

    if args.list_all and not args.quiet:
        print("--list-all: 已打印全部 %d 条阻断" % len(rep.blocking))

    if args.write_baseline:
        p = baseline_path(args.root)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write("# docs_index 基线（存量一次性固化；清完后应重写为空）\n")
            for c, m in sorted(set(rep.blocking)):
                f.write("%s|%s\n" % (c, m))
        print("已写入基线：%s（%d 条）" % (p, len(set(rep.blocking))))
        return EXIT_OK

    return EXIT_FAIL if new_block else EXIT_OK


# ---------------------------------------------------------------- selfcheck
SELFCHECK_CASES = [
    ("clean", "全部合规的迷你枢纽", True),
    ("missing-registration", "文件存在但未登记 INDEX", False),
    ("dangling-index", "INDEX 登记了不存在的文件", False),
    ("spec-no-header", "规范缺头部字段", False),
    ("spec-dated-name", "规范文件名带日期", False),
    ("record-undated", "记录文件名无日期", False),
    ("category-mismatch", "分类与所在目录不一致", False),
    ("volume-gap", "交接卷号有空洞", False),
    ("volume-no-range", "交接卷缺覆盖区间", False),
    ("count-drift", "INDEX 头部自述份数与实际不符", False),
    # 第五类（报告）自 2026-12-12 起入 D8：它的桶必须能被单独判红，
    # 否则「加了报告桶」这件事在自检里看不出来（只多了一个恒等的 0 == 0）。
    ("report-count-drift", "报告 份数自述与实际不符（第五类桶单独判）", False),
    # D14 放宽层的两个方向（2026-11-26）—— 只放宽、不放水：
    ("d14-bold-volume", "交接卷 **2026-09** §五十九（卷名加粗、卷号在中间）不判裸 §", True),
    ("d14-bare-orphan", "裸 §五十九 前后都无卷名、本文件也没这一节 ⇒ 仍红", False),
]


def build_fixture(kind: str, base: str) -> str:
    docs = os.path.join(base, "docs")
    for sub in ("规范", "事实源", "记录/交接", "记录/审计", "报告"):
        os.makedirs(os.path.join(docs, sub), exist_ok=True)

    spec = "# SPEC-001 · 测试\n\n" + "\n".join(
        "> **%s** 值" % f for f in SPEC_HDR_FIELDS) + "\n\n正文\n"
    spec_name = "SPEC-001-铁律.md"
    if kind == "spec-no-header":
        spec = "# SPEC-001 · 测试\n\n> **编号** SPEC-001\n\n正文\n"
    if kind == "spec-dated-name":
        spec_name = "SPEC-001-铁律_2026-09-28.md"
    with io.open(os.path.join(docs, "规范", spec_name), "w", encoding="utf-8") as f:
        f.write(spec)

    # D14 放宽层的夹具（2026-11-26）：**同一份文件、同一行位置**，只差卷名写在哪 ——
    # 两个方向必须给出相反的结论，否则这条放宽要么没生效、要么把判据变成了免检章。
    d14_line = ""
    if kind == "d14-bold-volume":
        # 自然写法：`**2026-09** ` 占满「§ 前 12 字符」，把「交接卷」挤出 D14 的原始窗口
        d14_line = "\n> 按交接卷 **2026-09** §五十九 推进（该节在 2026-09 卷）。\n"
    elif kind == "d14-bare-orphan":
        # 负对照：前后都没有卷名 ⇒ 裸 § 指本文件，而本文件没有这一节 ⇒ 必须仍红
        d14_line = "\n> 按 §五十九 推进。\n"
    with io.open(os.path.join(docs, "事实源", "机器分区索引.md"), "w", encoding="utf-8") as f:
        f.write("# 机器分区索引\n\n> **时点** 2026-09-28\n"
                "> **留痕** [交接卷 2026-08](../记录/交接/2026-08.md)\n" + d14_line)
    # D16 计划台账夹具（默认合法：状态在闭集内 + 证据指向记录区；D8/D1 计数同步 +1）
    with io.open(os.path.join(docs, "事实源", "组合分级决策索引.md"), "w", encoding="utf-8") as f:
        f.write("# 组合分级决策索引\n\n"
                "> **时点** 2026-09-28\n"
                "> **留痕** [交接卷 2026-08](../记录/交接/2026-08.md)\n\n"
                "## 执行顺序\n\n"
                "| # | 计划项 | 状态 | 证据 / 偏差 |\n"
                "| --- | --- | --- | --- |\n"
                "| 1 | ① 平台层硬化 | ✅ 完成 | [交接卷 2026-08](../记录/交接/2026-08.md) |\n")

    vol1 = "2026-08.md"
    vol2 = "2026-09.md"
    rec = "盘点_2026-09-23.md"
    if kind == "record-undated":
        rec = "盘点.md"
    if kind == "volume-gap":
        vol1, vol2 = "2026-08.md", "2026-10.md"
    for v in (vol1, vol2):
        head = "# 会话交接 · %s 卷（起 ~ 止）\n" % v[:-3]
        if kind == "volume-no-range" and v == vol2:
            head = "# 会话交接 · %s\n" % v[:-3]
        with io.open(os.path.join(docs, "记录", "交接", v), "w", encoding="utf-8") as f:
            f.write(head)
    with io.open(os.path.join(docs, "记录", "审计", rec), "w", encoding="utf-8") as f:
        f.write("# 盘点\n\n> **本文是 2026-09-23 的一次性记录，不作为约束。**\n")

    # 第五类（报告）的夹具：D8 的 `报告` 桶必须有真文件可数，否则这个新增的桶
    # 永远是 0 / 0 相等 ⇒ 判据「写了但从不执行」（本仓最忌讳的盲门形态）。
    rep_file = "AB-夹具_2026-09-28.md"
    with io.open(os.path.join(docs, "报告", rep_file), "w", encoding="utf-8") as f:
        f.write("# 夹具报告\n\n> **本文是 2026-09-28 的一次性结论陈述，不作为约束。**\n")

    for hub in ("README.md", "INDEX.md"):
        with io.open(os.path.join(docs, hub), "w", encoding="utf-8") as f:
            f.write("# 门面\n")
    os.makedirs(os.path.join(docs, "历史"), exist_ok=True)   # 历史树真身（D6 需要）

    # 自述份数行（D8）：夹具实际为 根 2 + 规范 1 + 事实源 2 + 记录 3 + 报告 1 = 9
    c_root, c_spec, c_fact, c_rec, c_rep = 2, 1, 2, 3, 1
    if kind == "count-drift":
        c_root += 1          # 故意写错一项
    if kind == "report-count-drift":
        c_rep += 1           # 第五类的桶单独验一次：证明「报告」真的被逐项核对
    c_total = c_root + c_spec + c_fact + c_rec + c_rep
    count_line = ("> **覆盖** 根 %d + 规范 %d + 事实源 %d + 记录 %d + 报告 %d = **%d 份**"
                  % (c_root, c_spec, c_fact, c_rec, c_rep, c_total))

    lines = ["# INDEX", "", count_line, "", "| 编号 | 文件 |", "| --- | --- |",
             "| HUB-01 | [README.md](README.md) |",
             "| HUB-02 | [INDEX.md](INDEX.md) |",
             "| SPEC-001 | [铁律](规范/%s) |" % spec_name,
             "| FACT-01 | [机器分区索引](事实源/机器分区索引.md) |",
             "| FACT-02 | [组合分级决策索引](事实源/组合分级决策索引.md) |",
             "| REC-AU-01 | [盘点](记录/审计/%s) |" % rec,
             "| REC-HO-01 | [2026-08](记录/交接/%s) |" % vol1,
             "| REC-HO-02 | [%s](记录/交接/%s) |" % (vol2[:-3], vol2),
             "| REP-01 | [%s](报告/%s) |" % (rep_file[:-3], rep_file)]
    if kind == "missing-registration":
        lines = [ln for ln in lines if "机器分区索引" not in ln]
    if kind == "dangling-index":
        lines.append("| REC-XX-99 | [不存在](记录/审计/根本不存在_2026-01-01.md) |")
    if kind == "category-mismatch":
        lines = [ln.replace("(事实源/机器分区索引.md)", "(规范/机器分区索引.md)") for ln in lines]
    with io.open(os.path.join(docs, "INDEX.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    for alias, real in ALIASES.items():
        ap, rp = os.path.join(docs, alias), os.path.join(docs, real)
        if os.path.exists(ap):
            continue
        try:
            os.symlink(rp, ap, target_is_directory=True)
        except OSError:
            pass
    return docs


def selfcheck() -> int:
    caught = clean = misreports = 0
    # Windows 非管理员 / 未开开发者模式时 os.symlink 抛 OSError ⇒ build_fixture 建不出
    # 五个 ASCII 别名 ⇒ 干净用例被 D6「别名缺失」误报，自检恒 exit 1（本机实测）。
    # 真实树的 D6 照常判（本机五个 junction 均在，D6-ok=5）；自检夹具里显式跳过 D6
    # 并计入 SKIPPED，不把环境限制伪装成绿灯，也不静默放水。
    skip_aliases = False
    if os.name == "nt":
        probe = tempfile.mkdtemp(prefix="docsidx_symlink_")
        try:
            os.makedirs(os.path.join(probe, "real"), exist_ok=True)
            try:
                os.symlink(os.path.join(probe, "real"), os.path.join(probe, "link"),
                           target_is_directory=True)
            except OSError:
                skip_aliases = True
        finally:
            shutil.rmtree(probe, ignore_errors=True)
    if skip_aliases:
        # 用 ASCII 箭头而非 ⇒：GBK 控制台（Windows 默认代码页 936）下 print 非 GBK
        # 字符会抛 UnicodeEncodeError，自检直接崩成 exit 1（本机实测）。
        print("SELFCHECK note: Windows 无符号链接权限 -> 夹具 D6 别名判据 SKIPPED (not a pass)")
    for kind, desc, expect_clean in SELFCHECK_CASES:
        tmp = tempfile.mkdtemp(prefix="docsidx_")
        try:
            build_fixture(kind, tmp)
            args = argparse.Namespace(root=tmp, quiet=True, no_aliases=skip_aliases,
                                      list_all=False, write_baseline=False)
            rep = run(tmp, args)
            ok = not rep.blocking
            if expect_clean:
                if ok:
                    clean += 1
                else:
                    misreports += 1
                    print("MISREPORT clean-case failed: %s -- %s" % (kind, [m for _, m in rep.blocking][:3]))
            else:
                if not ok:
                    caught += 1
                else:
                    print("MISSED case not caught: %s" % kind)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    # 新增判据（D9/D10/D11/D12）的自检用例在**共享模块**里 —— 两个落点共用同一套，
    # 不会各写一套而漂移（与判据同源一条纪律）。
    extra = docs_contract.selfcheck_extra()
    caught += extra["caught"]
    clean += extra["clean"]
    misreports += extra["misreports"]
    print('SELFCHECK {"caught":%d,"clean":%d,"misreports":%d}' % (caught, clean, misreports))
    return EXIT_OK if (caught >= 1 and clean >= 1 and misreports == 0) else EXIT_FAIL


# ---------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="文档枢纽索引契约门禁（SPEC-005）")
    ap.add_argument("--root", default=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")),
                    help="仓根（默认由脚本位置反推）")
    ap.add_argument("--selfcheck", action="store_true", help="跑真实破坏/干净用例自证")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--baseline", action="store_true", help="启用基线棘轮（默认启用）")
    ap.add_argument("--no-baseline", action="store_true", help="忽略基线，看全部存量")
    ap.add_argument("--write-baseline", action="store_true", help="把当前全部阻断写入基线")
    ap.add_argument("--list-all", action="store_true")
    ap.add_argument("--no-aliases", action="store_true", help="跳过 D6 别名校验（非 Windows CI 用）")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.root):
        print("ENV ERROR: root 不存在：%s" % args.root)
        return EXIT_ENV
    args.root = os.path.abspath(args.root)

    if args.selfcheck:
        return selfcheck()

    try:
        rep = run(args.root, args)
    except SystemExit as e:
        print(e)
        return EXIT_ENV
    except Exception as e:  # noqa: BLE001
        print("ENV ERROR: %s" % e)
        return EXIT_ENV

    baseline = set() if args.no_baseline else load_baseline(args.root)
    return emit(rep, args, baseline)


if __name__ == "__main__":
    sys.exit(main())
