#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""brief.py —— 进仓第一屏：给「接手的人 / AI」的机器可读简报（默认只读，不跑门禁）。

## 为什么有这个脚本

仓里各面的事实都已经有了单一来源，但它们分散在四个地方，而且是四种方言：

| 事实 | 真身 | 方言 |
| --- | --- | --- |
| 仓的状态（分支 / HEAD / 领先落后 / 脏文件） | `git` | 命令行文本 |
| 上一次跑批红不红 | `tools/gate/audit/gate-runs.jsonl` | JSONL，每行一条命令 |
| 完成定义（DoD）六条读数 | `docs/规范/SPEC-005-文档枢纽契约.md` §3.15 | 一张表 + 六条命令 |
| 有待谁拍板的事 | `ops/pending.json` | JSON |

「现在红不红、上一步做了什么、下一步该干什么、有哪些事在等人拍板」这四个问题，
此前只能靠人（或上一轮对话的上下文）转述 —— 转述会漂，也会随会话结束一起消失。
本脚本把四个答案压进**一条命令**：每个字段都能追到上面那张表里的文件，不做估算。

## 口径（每个数的来源，不许换）

- `branch` / `head` / `ahead` / `behind` / `dirty` ⟵ `git rev-parse` / `git rev-list --count --left-right @{u}...HEAD`
  / `git status --porcelain`。**没有上游分支**时 `ahead` / `behind` 为 `null`（不是 0 —— 0 是「一样新」，
  `null` 是「没得比」，两者不能混）。
- `last_gate_runs` ⟵ `tools/gate/audit/gate-runs.jsonl` **尾部 200 行**（`GATE_TAIL`，与
  `kernel/services/status_service.py`、portal `/api/gate-history` 同一口径），按 `label` 取**最后一条**。
- `dod` ⟵ SPEC-005 §3.15 的**六条**，名字与命令在 `_dod_commands()` 里硬编码（**不另写第二份清单**，
  见该函数注释）。`--fast` 只读留痕（不跑门禁），`--full` 才真跑。
- `pending` ⟵ `ops/pending.json`（`ALLIN_PENDING` 可覆盖）。
- `next` ⟵ 由上面三项**按规则推**（`build_next()`），不是被写死的文案。
- 聚合的「上一次跑批 / 编排台账」两行直接调 `kernel/services/status_service.py::collect_status()`，
  **不重写读取逻辑**（G3 铁律：零网络；本脚本**默认**零网络 —— 唯一例外是 opt-in 的解释层
  `--explain`，见下面「解释层（软层）」一节）。

## 模式

| 开关 | 行为 | 退出码 |
| --- | --- | --- |
| 默认（`--fast`） | 只读：git + 留痕尾部 + pending，**不跑任何门禁** | 0 |
| `--full` | 真跑 SPEC-005 §3.15 的六条命令（子进程，单条超时 300s） | 0 |
| `--json` | 机读输出（可配上面任一模式） | 同上 |
| `--strict` | DoD 不成立（任一 `ok=false`）→ 1 | 0 / 1 |
| `--out PATH` | 另把**同一份** JSON 简报原子写入 PATH（临时文件 + `os.replace`） | 同上；写失败 → 2 |
| `--append-log PATH` | 另**追加一行**摘要 JSONL 到 PATH（8 个固定字段，见 `summary_line()`） | 同上；写失败 → 2 |
| `--explain` | 另让**本地模型**把同一份事实压成 3 条中文要点，原子写入 `--explain-out`（默认关；见下节） | **不变**（软层失败不改退出码） |
| `--selfcheck` | 夹具自证七件事：留痕解析 / pending 渲染 / next 生成 / `--strict` 退出码 / 两个落盘出口 / 解释层成功 / 解释层失败 | 0 / 1 |

**本脚本不是门禁**：默认恒退 0。「红不红」由门禁判，简报只负责如实转述 —— 与
`status_service` 的「状态不好永不影响退出码」同一纪律。`--strict` 的存在是给
消费方（smoke / CI 收尾）一个显式选择，不是默认行为。

## 两个落盘出口（给每日定时任务，2026-12-12）

`--out` 与 `--append-log` 是**同一份事实的两种时间语义**，缺一不可：

| 出口 | 写入方式 | 时间语义 | 谁来看 |
| --- | --- | --- | --- |
| `--out ops/brief-latest.json` | 原子替换（临时文件 + `os.replace`） | **最新一份完整简报**（旧的自然被覆盖） | 接手的 AI / 人：六条 DoD 读数 + `next` 全在这 |
| `--append-log ops/brief-runs.jsonl` | 追加一行（永不改旧行） | **一串时间点**（一次运行一行，8 个字段） | 趋势 / 「什么时候开始红的」 |

为什么不在日志行里放完整 six checks：日志是按天追加、长期保留的时间序列，它的用途是
趋势与定位「哪天开始红」；把六条塞进每行只会让一年后的日志大到读不动，而信息并没有
多出来 —— 复现某一天靠 `--out`（或 `python tools/brief.py --full --json`）。

两个出口都**不改判据、不改退出码**（`--strict` 仍然只由 `dod.ok` 决定）；写失败
（磁盘满 / 路径不可写）另立 `2`，因为消费方是定时任务，静默丢产物比报错更糟。
`ops/brief-latest.json` 与 `ops/brief-runs.jsonl` 是运行态产物（`.gitignore` 已排除），
`ops/pending.json` 是**源**，仍入库。

## 解释层（软层，2026-12-12）

`--explain` 让**本机 Ollama** 读这份简报的**事实**，输出 3 条中文要点，原子写到
`ops/brief-latest.explain.md`（`--explain-out` 可改）。表里每一格都是实测值，不是估计：

| 项 | 值 / 行为 |
| --- | --- |
| 模型 | `qwen2.5:7b-instruct`（缺省；`--explain-model` 可换） |
| 端点 | `$OLLAMA_HOST` + `/api/generate`；env 无 scheme 自动补 `http://`；**未设置**时退回 `127.0.0.1:11434` |
| 端口 | 本机 Ollama 曾因 11434 落在 Windows **保留端口区间**而 bind 失败，故实际固定在 `127.0.0.1:11500`（用户级 `setx OLLAMA_HOST`）。连不上时 error 会点名「端口可能落在保留区间」 |
| 冷 / 热 | 热态 ~16.8 tok/s。**冷启动首问要先把 4.7G 模型读进内存**：显存空载时实测 45s，显存被别的进程占着（见下）会退化到分钟级 —— 上报过的极端值是 118s。故 `--explain-timeout` 缺省 **60s**：宁可留一条「超时」error，也不让日常简报被模型加载拖住 |
| 中文 | PowerShell 管道喂中文会被转码 ⇒ 这里走 `urllib.request` + **UTF-8 字节体** + `Content-Type: charset=utf-8`，**不**走 `ollama run` 子进程 |
| 失败语义 | **分开**写进 `explain.error`：`服务未启动` / `超时` / `HTTP 非 2xx` / `protocol`（空正文、非 JSON）；失败**不写文件、不改退出码**。⚠ 模型**加载**失败也走 `HTTP 500`：实测过一次 `cudaMalloc failed: out of memory` —— 6G 显卡上残留的 `llama-server.exe` 占着 5.2G，源码不是解释层的错，读 error 的第一句就能认出来 |
| 关 | 不带 `--explain` ⇒ **不联网**，`explain` 恒为 `{'ok': false, ..., 'error': 'disabled'}` |

**为什么它不在判据路径上**：模型输出是**概率性转述** —— 同一份事实两次跑可能给两种话术。
把它接进 `dod.checks` / `ok` / 退出码，等于让「红不红」由一次采样决定：`--strict`、门禁留痕、
每日定时任务的红绿会一起失去可复现性，而「可复现」正是本仓其它一切判据的前提。
所以解释层只做两件事：写一个文件、填一个字段。它是**给人看的第二屏，不是证据** ——
把 `--explain` 三个字删掉，简报的字节与退出码都不变（`explain` 字段除外）。

## `--fast` 与 `--full` 必须能分辨

`--fast` 下每条 DoD 都标 `detail` 说明「这条是留痕还是实跑」。没有留痕、或留痕是 SKIP 的，
一律记 `ok=false` + 说清原因（**skip ≠ pass**，与 `gate_metrics.py::is_skipped` 同口径）。
因此 `--fast --strict` 会把「未知」也判成不满足 —— 想知道真红假红请用 `--full --strict`。
这条不给「默认就绿」留后门：`--fast` 的 `dod.ok=true` 只可能来自六条**都有**绿留痕。

## 环境变量（全部沿用 `status_service` 的 `ALLIN_*` 惯例，正常运行无需设置）

- `ALLIN_GATE_RUNS` / `ALLIN_G21_RUNS` —— 留痕文件位置（`status_service` 已支持）。
- `ALLIN_PENDING` —— 待决队列位置。
- `ALLIN_BRIEF_GIT` / `ALLIN_BRIEF_DOD` —— **仅 `--selfcheck` 用**：读一份 JSON 夹具替代真实
  git 探测 / 真实门禁执行。不设即不生效，生产路径不受影响。
- `OLLAMA_HOST` —— **仅解释层（`--explain`）用**：Ollama 端点（`host:port`，无 scheme 自动补
  `http://`；`0.0.0.0` 会被当成 `127.0.0.1`）。不设置时退回 `127.0.0.1:11434`。
  它不在判据路径上：不设、设错、服务没起，都只影响 `explain.error` 一行字。

## 为什么待决队列在 `ops/` 而不是 `docs/ops/`

`docs/` 下每个文件都必须登记在 `docs/INDEX.md`（D1），而 `docs_index.py` 只承认五个别名目录
（`facts/md/records/reports/spec` ↔ 中文真身）；一个**新目录** `docs/ops/` 里的文件既登记不进
（`load_index()` 只收别名目录与枢纽文件），就会当场 BLOCK。实测过：
`BLOCK [D1] 未在 INDEX.md 登记：docs/ops/pending.json` → `blocking=1`。
`ops/` 是**运行态**目录（不是文档），放在仓根就没有这条契约，且 `docs_index` / `repocheck`
都干净 —— 契约不该为了放一个队列文件而改判据（SPEC-005 §3.15 边界：「不得靠放宽判据换绿」）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# `python tools/brief.py` 时 sys.path[0] 是 tools/，`import kernel.*` 会解析不到 ⇒ 先补仓根。
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kernel.services.status_service import (  # noqa: E402  (须先补 sys.path，避免裸 import 失败)
    G21_RUNS as _STATUS_G21_RUNS,
    GATE_RUNS as _STATUS_GATE_RUNS,
    GATE_TAIL,
    collect_status,
)

BRIEF_SCHEMA = 'allin/brief/v0'
PENDING_SCHEMA = 'allin/pending/v0'
DOD_SPEC_REF = 'docs/规范/SPEC-005-文档枢纽契约.md §3.15'
DOD_TIMEOUT = 300           # SPEC-005 §3.15 六条命令的子进程单条超时（秒）

# ---- 事实源位置（env 覆盖沿 ALLIN_* 惯例；缺省全部由仓根推导，零盘符）----
GATE_RUNS = os.environ.get('ALLIN_GATE_RUNS') or _STATUS_GATE_RUNS
G21_RUNS = os.environ.get('ALLIN_G21_RUNS') or _STATUS_G21_RUNS
PENDING_PATH = os.environ.get('ALLIN_PENDING') or os.path.join(ROOT, 'ops', 'pending.json')
GIT_FIXTURE = os.environ.get('ALLIN_BRIEF_GIT') or ''
DOD_FIXTURE = os.environ.get('ALLIN_BRIEF_DOD') or ''

# SPEC-005 §3.15 第 1 / 2 条的「期望读数」原文（可直接字符串比对）。
BLOCKING_ZERO_LINE = 'blocking=0 baseline=0 new=0 reported=0 skipped=0'
SYNC_COUNTS_OK = 'sync_counts: OK 份数一致'
FACT_TOKENS_OK = 'fact_tokens: OK 字节承诺一致'
FAST_GATE_OK = 'FAST_GATE_SUMMARY status=clean'

# ---- 解释层（软层：opt-in、只写文件、不进任何判据）----
EXPLAIN_DEFAULT_MODEL = 'qwen2.5:7b-instruct'
EXPLAIN_DEFAULT_TIMEOUT = 60        # 秒；冷启动首问实测 45s–118s，故缺省**故意**卡在这个量级
EXPLAIN_DEFAULT_OUT = os.path.join(ROOT, 'ops', 'brief-latest.explain.md')
DEFAULT_OLLAMA_HOST = '127.0.0.1:11434'
KEEP_ALIVE = '10m'                  # 两次提问间隔内不卸载模型：热态 ~16.8 tok/s
NUM_PREDICT = 220                   # 只够 3 条短要点；上限压死 = 编造空间压小
TEMPERATURE = 0.2                   # 转述任务要低熵，不要文采
EXPLAIN_INSTRUCTION = (
    '只输出 3 条中文要点，每条一行，以 `- ` 开头；'
    '只能引用上面出现的事实；不确定就写`未知`；不要给命令以外的建议。'
)

# 判断「第一条失败行」的形态（各门禁的失败方言；都不中时退回输出末行 —— 见 first_failure_line）。
FAILURE_PATTERNS = (
    re.compile(r'^\s*(BLOCK|FAIL|FATAL|ERROR|Traceback)\b'),
    re.compile(r'\[FAIL\]'),
    re.compile(r'✗'),
    re.compile(r'^\s*(?:blocking|new|baseline)=[1-9]'),
    re.compile(r'status=(?:failed|incomplete)'),
)


# ============================================================ 通用小工具
def _read_text(path: str) -> str:
    """读文本（utf-8 + replace）；读不到返回空串 —— 简报不因缺文件而崩。"""
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return ''


def _lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def _last_line(text: str) -> str:
    ls = _lines(text)
    return ls[-1] if ls else ''


def _first_line(text: str) -> str:
    ls = _lines(text)
    return ls[0] if ls else ''


def first_failure_line(text: str) -> str:
    """取「第一条失败行」用于归因；全都不像失败则退回末行（终归要给出可读证据）。

    方向说明：判据红的时候人最需要的是**第一条**红（根因通常在最前），而 `log_run` 的
    `tail` 取的是末尾 40 行（因为 traceback 的关键信息在最后）—— 两者用途不同，互不替代。
    """
    body = _lines(text)
    for line in body:
        if any(pat.search(line) for pat in FAILURE_PATTERNS):
            return line[:300]
    return body[-1][:300] if body else '(无输出)'


def _shell(argv) -> str:
    """把 argv 拼成可直接粘进终端的命令行（含空格才加引号）。"""
    out = []
    for tok in argv:
        out.append('"%s"' % tok if (' ' in tok or '\t' in tok) else tok)
    return ' '.join(out)


def _short(text: str, limit: int) -> str:
    """人读模式的截断 + 去 Markdown 重音（`**粗**` / `` `代码` `` 在终端里只会显示星号与反引号）。

    机读 `--json` 一律给全文、不截断也不改写 —— 渲染层的整洁不能反过来污染事实层。
    """
    text = str(text).replace('**', '').replace('`', '')
    text = re.sub(r'\s+', ' ', text).strip()
    return text if len(text) <= limit else text[:limit] + '…（全文见 --json）'


# ============================================================ git 状态
def collect_git_state(root: str = ROOT) -> dict:
    """仓状态：分支 / HEAD / 领先落后 / 脏文件。git 不在或非仓时各项为 None/[]。

    为什么不解析 `git status -sb` 首行：那行只在**恰好有上游**时带 `[ahead N]`，
    没有上游时它长得和「一样新」完全一样 —— 会把「没得比」误报成「已同步」。
    所以 ahead/behind 单走 `rev-list --count --left-right`，取不到就 null。
    """
    if GIT_FIXTURE:
        data = {}
        try:
            with open(GIT_FIXTURE, 'r', encoding='utf-8') as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            data = {}
        return {
            'branch': data.get('branch'),
            'head': data.get('head'),
            'ahead': data.get('ahead'),
            'behind': data.get('behind'),
            'dirty': [str(x) for x in (data.get('dirty') or [])],
        }

    def git(*args) -> str | None:
        try:
            proc = subprocess.run(['git'] + list(args), cwd=root, capture_output=True,
                                  text=True, encoding='utf-8', errors='replace', timeout=60)
        except (OSError, subprocess.SubprocessError):
            return None
        if proc.returncode != 0:
            return None
        return proc.stdout

    branch_out = git('rev-parse', '--abbrev-ref', 'HEAD')
    head_out = git('rev-parse', '--short', 'HEAD')
    status_out = git('status', '--porcelain')
    dirty = [ln.rstrip() for ln in (status_out or '').splitlines() if ln.strip()]
    ahead = behind = None
    counts = git('rev-list', '--count', '--left-right', '@{u}...HEAD')
    if counts:
        parts = counts.split()
        if len(parts) == 2 and all(p.isdigit() for p in parts):
            behind, ahead = int(parts[0]), int(parts[1])
    return {
        'branch': (branch_out or '').strip() or None,
        'head': (head_out or '').strip() or None,
        'ahead': ahead,
        'behind': behind,
        'dirty': dirty,
    }


# ============================================================ 门禁留痕
def read_gate_runs(path: str = GATE_RUNS) -> list[dict]:
    """读 gate-runs.jsonl 尾部 GATE_TAIL 条（坏行/非 dict 跳过，不阻塞）。

    与 `status_service._gate_summary` 同一容错口径（坏行继续向前找、非 dict 视为坏行），
    差别只在输出形状：那边要聚合指标，这边要**逐 label 的最后一条**。
    """
    text = _read_text(path)
    runs: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            runs.append(rec)
    return runs[-GATE_TAIL:]


def last_runs_by_label(runs: list[dict]) -> dict:
    """{label: {exit, ts, ms}} —— 每个 label 只留最后一条（同 label 多次跑取最新）。"""
    last: dict[str, dict] = {}
    for rec in runs:
        label = rec.get('label')
        if not isinstance(label, str) or not label:
            continue
        last[label] = {
            'exit': rec.get('exit'),
            'ts': rec.get('ts'),
            'ms': rec.get('ms'),
        }
    return last


def _label_matches(label: str, script: str, args: tuple) -> bool:
    """label 是否就是「<解释器> <script> <args...>」这一次调用（参数必须逐字相等）。

    为什么要逐字比对而不是子串匹配：`docs_index.py` 与 `docs_index.py --selfcheck` 的
    退出码含义相反（前者判文档契约、后者判护栏自身），子串匹配会把自检的绿当成契约的绿
    —— 那正是「用另一件事的绿冒充这件事的绿」。
    """
    try:
        toks = shlex.split(label, posix=False)
    except ValueError:
        toks = label.split()
    toks = [t.strip('"\'') for t in toks]
    target = script.replace('\\', '/')
    for idx, tok in enumerate(toks):
        if tok.replace('\\', '/') == target:
            return tuple(toks[idx + 1:]) == tuple(args)
    return False


def _latest_run(runs: list[dict], script: str, args: tuple):
    for rec in reversed(runs):
        label = rec.get('label')
        if isinstance(label, str) and _label_matches(label, script, args):
            return rec
    return None


# ============================================================ DoD（SPEC-005 §3.15）
def _rule_blocking_zero(out: str):
    """第 1 / 2 条：末行必须**逐字**等于 `blocking=0 baseline=0 new=0 reported=0 skipped=0`。"""
    last = _last_line(out)
    return last == BLOCKING_ZERO_LINE, last or '(无输出)'


def _rule_sync_counts(out: str):
    """第 3 条：首行以 `sync_counts: OK 份数一致` 开头 **且** 五段之和 == 合计。"""
    first = _first_line(out)
    if not first.startswith(SYNC_COUNTS_OK):
        return False, first or '(无输出)'
    m = re.search(r'根 (\d+) \+ 规范 (\d+) \+ 事实源 (\d+) \+ 记录 (\d+) \+ 报告 (\d+) = (\d+) 份', first)
    if m:  # 解析得到才核对「五段之和 == 合计」；分类扩到六段时这里不拦（首行判定已成立）
        seg = [int(x) for x in m.groups()[:5]]
        total = int(m.group(6))
        if sum(seg) != total:
            return False, '五段之和 %d != 合计 %d：%s' % (sum(seg), total, first)
    return True, first


def _rule_fact_tokens(out: str):
    """第 4 条：首行以 `fact_tokens: OK 字节承诺一致` 开头。"""
    first = _first_line(out)
    return first.startswith(FACT_TOKENS_OK), first or '(无输出)'


def _rule_ab_facts(out: str):
    """第 5 条：`--json` 首字段 `"ok": true`，且 5 格覆盖矩阵无 `"matched": false`。"""
    data = None
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith('{'):
            continue
        try:
            data = json.loads(line)
        except ValueError:
            continue
        break
    if not isinstance(data, dict):
        return False, '输出里没有可解析的 JSON 对象：%s' % _first_line(out)
    if data.get('ok') is not True:
        return False, '"ok" 不是 true：%s' % json.dumps(
            {k: data.get(k) for k in ('ok', 'tally')}, ensure_ascii=False)[:300]
    bad = [c.get('key') for c in (data.get('cells') or [])
           if isinstance(c, dict) and c.get('matched') is False]
    if bad:
        return False, '覆盖矩阵有未匹配格：%s' % ', '.join(str(b) for b in bad)
    return True, '"ok": true · tally=%s' % json.dumps(data.get('tally') or {}, ensure_ascii=False)


def _rule_fast_gates(out: str):
    """第 6 条：末行 `FAST_GATE_SUMMARY status=clean`。"""
    last = _last_line(out)
    return last.startswith(FAST_GATE_OK), last or '(无输出)'


def _dod_commands(py: str) -> list[dict]:
    """SPEC-005 §3.15 六条的**唯一清单**（名字 + 命令 + 读数判据）。

    单一真相源是那张表本身（`docs/规范/SPEC-005-文档枢纽契约.md` §3.15）；本函数是它在
    代码里的**投影**，不是第二份口径 —— 所以这里只允许出现表里那六行，任何新增/改名都必须
    先改 §3.15 再改这里（否则 `brief` 与 DoD 定义就会各自说各自的话）。
    `script` / `args` 用于 `--fast` 从留痕里认领这一条（逐字比对，见 `_label_matches`）。
    """
    return [
        {'name': 'docs_index',
         'argv': [py, 'tools/gate/docs_index.py'],
         'script': 'tools/gate/docs_index.py', 'args': (),
         'rule': _rule_blocking_zero},
        {'name': 'g15_docs_contract',
         'argv': [py, '-m', 'allin_governance._gatesuite.gates.g15_docs_contract'],
         'script': 'allin_governance._gatesuite.gates.g15_docs_contract', 'args': (),
         'rule': _rule_blocking_zero},
        {'name': 'sync_counts',
         'argv': [py, 'tools/sync_counts.py', '--check'],
         'script': 'tools/sync_counts.py', 'args': ('--check',),
         'rule': _rule_sync_counts},
        {'name': 'fact_tokens',
         'argv': [py, 'tools/fact_tokens.py', '--check'],
         'script': 'tools/fact_tokens.py', 'args': ('--check',),
         'rule': _rule_fact_tokens},
        {'name': 'ab_facts',
         'argv': [py, 'tools/ab_facts.py', '--json'],
         'script': 'tools/ab_facts.py', 'args': ('--json',),
         'rule': _rule_ab_facts},
        {'name': 'run_fast_gates',
         'argv': ['bash', 'scripts/run_fast_gates.sh'],
         'script': 'scripts/run_fast_gates.sh', 'args': (),
         'rule': _rule_fast_gates},
    ]


def dod_fast(runs: list[dict], py: str | None = None) -> dict:
    """`--fast`：不跑门禁，逐条从留痕认领读数。无留痕 / 留痕是 SKIP ⇒ `ok=false` + 说清。"""
    py = py or sys.executable
    checks = []
    for spec in _dod_commands(py):
        rec = _latest_run(runs, spec['script'], spec['args'])
        if rec is None:
            checks.append({'name': spec['name'], 'ok': False,
                           'detail': '无留痕（gate-runs 尾部未见该命令）；`--full` 可实测'})
            continue
        ts, exit_code, ms = rec.get('ts'), rec.get('exit'), rec.get('ms')
        if rec.get('skipped') is True:
            checks.append({'name': spec['name'], 'ok': False,
                           'detail': f'留痕 ts={ts} 为 SKIP（skip ≠ pass）；`--full` 可实测'})
            continue
        ok = exit_code == 0
        checks.append({'name': spec['name'], 'ok': ok,
                       'detail': f'留痕 ts={ts} exit={exit_code} ms={ms}（--fast 未实跑，读数以 --full 为准）'})
    return {'mode': 'fast', 'checks': checks, 'ok': all(c['ok'] for c in checks)}


def dod_full(root: str = ROOT, py: str | None = None, timeout: int = DOD_TIMEOUT) -> dict:
    """`--full`：真跑 SPEC-005 §3.15 六条（子进程）。红的那条给**第一条失败行**。"""
    if DOD_FIXTURE:                      # 仅 --selfcheck 注入，生产路径不生效
        try:
            with open(DOD_FIXTURE, 'r', encoding='utf-8') as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            data = {}
        checks = []
        for item in (data.get('checks') or []):
            if isinstance(item, dict) and 'name' in item:
                checks.append({'name': item['name'], 'ok': bool(item.get('ok')),
                               'detail': str(item.get('detail') or '(夹具)')})
        return {'mode': 'full', 'checks': checks, 'ok': all(c['ok'] for c in checks)}

    py = py or sys.executable
    checks = []
    for spec in _dod_commands(py):
        started = time.monotonic()
        try:
            proc = subprocess.run(spec['argv'], cwd=root, capture_output=True, text=True,
                                  encoding='utf-8', errors='replace', timeout=timeout)
            stdout = proc.stdout or ''
            alltext = stdout + (proc.stderr or '')
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            checks.append({'name': spec['name'], 'ok': False,
                           'detail': f'超时 >{timeout}s：{_shell(spec["argv"])}'})
            continue
        except OSError as exc:
            checks.append({'name': spec['name'], 'ok': False,
                           'detail': f'起不来：{exc}（{_shell(spec["argv"])}）'})
            continue
        rule_ok, reading = spec['rule'](stdout)
        elapsed_ms = int((time.monotonic() - started) * 1000)
        if rc != 0:
            ok, detail = False, f'exit={rc} ms={elapsed_ms} · 第一条失败行：{first_failure_line(alltext)}'
        elif not rule_ok:
            ok, detail = False, f'exit=0 ms={elapsed_ms} 但读数不符：{reading}'
        else:
            ok, detail = True, f'exit=0 ms={elapsed_ms} · 读数：{reading}'
        checks.append({'name': spec['name'], 'ok': ok, 'detail': detail})
    return {'mode': 'full', 'checks': checks, 'ok': all(c['ok'] for c in checks)}


# ============================================================ 待决队列
def load_pending(path: str = PENDING_PATH) -> tuple[str, list[dict], int]:
    """读 `ops/pending.json`，返回 (state, items, invalid_count)。

    state ∈ `missing`（还没建）/ `ok` / `corrupt`（读不了或 `items` 不是数组）。
    单条不合格（缺 `id` / `question`）只跳该条并计数，不让整份队列失效 ——
    一条写坏的条目不该让「还有 3 件事在等人拍板」变成「什么都不知道」。
    """
    if not os.path.isfile(path):
        return 'missing', [], 0
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return 'corrupt', [], 0
    if not isinstance(data, dict) or not isinstance(data.get('items'), list):
        return 'corrupt', [], 0
    items, invalid = [], 0
    for raw in data['items']:
        if not isinstance(raw, dict):
            invalid += 1
            continue
        pid, question = raw.get('id'), raw.get('question')
        if not isinstance(pid, str) or not pid.strip() or not isinstance(question, str) or not question.strip():
            invalid += 1
            continue
        options = raw.get('options')
        items.append({
            'id': pid.strip(),
            'opened': str(raw.get('opened') or ''),
            'question': question.strip(),
            'options': [str(o) for o in options] if isinstance(options, list) else [],
            'blocking': raw.get('blocking') is True,
            'ask': str(raw.get('ask') or ''),
            'context': str(raw.get('context') or ''),
        })
    return 'ok', items, invalid


# ============================================================ 「下一步」的来源
PLAN_DIRS = ('docs/记录/交接', 'docs/记录/计划')
NEXT_HEADING = re.compile(r'^#{2,4}\s*[一二三四五六七八九十]+[、.．]\s*下一步')
DATED_NAME = re.compile(r'(\d{4}-\d{2}(?:-\d{2})?)')
NUMBERED_ITEM = re.compile(r'^\s*\d+[.、]\s*(.+)$')


def _first_next_step(text: str) -> str | None:
    """取**最后一个**「下一步」小节里的第一条编号项（越靠后越新：交接卷是追加写的）。"""
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if NEXT_HEADING.match(line.strip()):
            start = idx
    if start is None:
        return None
    for line in lines[start + 1:]:
        stripped = line.strip()
        if stripped.startswith('#'):
            break
        m = NUMBERED_ITEM.match(stripped)
        if not m:
            continue
        body = m.group(1).replace('**', '').replace('`', '').strip()
        body = re.sub(r'\s+', ' ', body)
        return body[:120]
    return None


def plan_next(root: str = ROOT) -> tuple[str | None, str | None]:
    """最近一条「计划 / 交接」文档里声明的下一步 → (文本, 出处相对路径)；没有则 (None, None)。"""
    cands: list[tuple[str, str]] = []
    for rel_dir in PLAN_DIRS:
        abs_dir = os.path.join(root, rel_dir.replace('/', os.sep))
        if not os.path.isdir(abs_dir):
            continue
        try:
            names = os.listdir(abs_dir)
        except OSError:
            continue
        for fn in names:
            if not fn.endswith('.md') or fn.upper() == 'README.MD':
                continue
            m = DATED_NAME.search(fn)
            if not m:
                continue
            cands.append((m.group(1), rel_dir + '/' + fn))
    cands.sort(key=lambda x: x[0], reverse=True)
    for _date, rel in cands[:5]:         # 只看最新 5 份：够用且不让简报变慢
        text = _read_text(os.path.join(root, rel.replace('/', os.sep)))
        step = _first_next_step(text)
        if step:
            return step, rel
    return None, None


# ============================================================ next 生成
def build_next(git: dict, dod: dict, pending: list[dict],
               plan_step: str | None = None, plan_source: str | None = None,
               py: str | None = None) -> list[str]:
    """按事实推「下一步」（可直接执行），顺序 = 优先级。

    规则（与 SPEC-005 §3.15 的边界一致：简报不替人做决定，只把代价最低的动作排前面）：
      1. 有脏文件 → `git status --short`（先看清自己改了什么，再谈跑绿）；
      2. DoD 不成立 → 给**缺什么就跑什么**：`--full` 逐条给 SPEC 原文命令，`--fast` 给 `--full`；
      3. 有 `blocking=true` 的待决项 → `等待拍板: <id>`（这不是命令，是人/主理人的动作）；
      4. 都没有 → `无阻塞；可执行下一步：<计划里的 next>`（没有计划就写「无」）。
    """
    py = py or sys.executable
    nxt: list[str] = []
    if git.get('dirty'):
        nxt.append('git status --short')
    if not dod.get('ok'):
        if dod.get('mode') == 'full':
            by_name = {spec['name']: spec for spec in _dod_commands(py)}
            for check in dod.get('checks') or []:
                if check.get('ok'):
                    continue
                spec = by_name.get(check.get('name'))
                nxt.append(_shell(spec['argv']) if spec
                           else 'python tools/brief.py --full   # 未知检查项：%s' % check.get('name'))
        else:
            nxt.append('python tools/brief.py --full   # --fast 未有六条完整留痕，读数未知')
    for item in pending:
        if item.get('blocking'):
            nxt.append('等待拍板: %s' % item['id'])
    if not nxt:
        if plan_step:
            nxt.append('无阻塞；可执行下一步：%s（出自 %s）' % (plan_step, plan_source or '计划文档'))
        else:
            nxt.append('无阻塞；可执行下一步：无')
    return nxt


# ============================================================ 汇总
def build_brief(root: str = ROOT, gate_runs: str = GATE_RUNS, pending_path: str = PENDING_PATH,
                full: bool = False, py: str | None = None,
                explain: dict | None = None) -> dict:
    """产出简报 dict（字段与顺序即机读契约，见模块 docstring 与 README）。

    `explain` 由调用方（`main`）在**建完之后**填进来：解释层要吃 `dod` / `dirty` / `pending` /
    `next`，所以它必须后置于事实层；反过来事实层**绝不**读 `explain`（单向依赖，
    保证「模型说了什么」永远影响不到「简报读到了什么」）。不传即 `disabled` 形状。
    """
    git = collect_git_state(root)
    runs = read_gate_runs(gate_runs)
    dod = dod_full(root, py=py) if full else dod_fast(runs, py=py)
    pending_state, pending, _invalid = load_pending(pending_path)
    plan_step, plan_source = plan_next(root)
    return {
        'root': os.path.abspath(root),
        'branch': git.get('branch'),
        'head': git.get('head'),
        'ahead': git.get('ahead'),
        'behind': git.get('behind'),
        'dirty': git.get('dirty') or [],
        'dod': dod,
        'last_gate_runs': last_runs_by_label(runs),
        'pending': pending,
        'next': build_next(git, dod, pending, plan_step, plan_source, py=py),
        # 下面的字段只在人读模式用（JSON 里保留：`pendingState` 让消费方能区分
        # 「队列是空的」与「队列文件坏了/还没建」——两者在 items=[] 上完全同形）。
        'pendingState': pending_state,
        # 解释层（软层）：永远存在、形状固定；不带 --explain 时就是 error='disabled'。
        'explain': explain if explain is not None else explain_disabled(),
    }


def render_human(brief: dict, status: dict | None = None, plan_source: str | None = None) -> str:
    """人读渲染（每段都能对回 JSON 字段，不做 JSON 里没有的断言）。"""
    out: list[str] = []
    out.append('allin 简报 · %s' % brief['root'])
    out.append('-' * 60)
    sync = []
    if brief.get('ahead') is None or brief.get('behind') is None:
        sync.append('无上游可比')
    else:
        sync.append('领先 %d / 落后 %d' % (brief['ahead'], brief['behind']))
    out.append('分支        %s @ %s（%s）' % (brief.get('branch') or '?', brief.get('head') or '?',
                                             ' · '.join(sync)))
    dirty = brief.get('dirty') or []
    if dirty:
        out.append('工作树      %d 项未提交（前 5 项）：' % len(dirty))
        for line in dirty[:5]:
            out.append('            %s' % line)
        if len(dirty) > 5:
            out.append('            …… 另 %d 项（见 --json 的 dirty）' % (len(dirty) - 5))
    else:
        out.append('工作树      干净')

    # 段序说明：先「事实」（我在哪 / 上一批红不红 / 有哪些待决），后「结论」（DoD 逐条 + 下一步）。
    # 结论放末尾是有意的：`python tools/brief.py --full | tail -12` 就能看到六条读数与下一步，
    # 不用往上翻——接手时最常做的两个动作刚好落在同一个窗口里。
    if status:
        g = status.get('gates') or {}
        if g.get('readable'):
            out.append('上一次跑批  近 %s 次逃逸率 %.1f%%（失败 %s 次 · SKIP %s 次）；最近运行 %s；上次全绿 %s'
                       % (g.get('inTail'), (g.get('escapeRate') or 0) * 100, g.get('failed'),
                          g.get('skipped'), g.get('lastRunAt'), g.get('lastOkAt')))
        else:
            out.append('上一次跑批  留痕尚未生成（跑 scripts/run_all_gates.sh 后可见）')
        o = status.get('orchestration') or {}
        if o.get('readable'):
            out.append('编排台账    %s 条路由 · 漂移 %s · 判据时间 %s'
                       % (o.get('routes'), o.get('drift'), o.get('lastCheckAt')))
        if status.get('corrupt'):
            out.append('数据源损坏  %s（status_service 报告：%s）'
                       % (', '.join(status['corrupt']), '缺失已降级，损坏仍要人看'))

    runs = brief.get('last_gate_runs') or {}
    reds = [(label, rec) for label, rec in runs.items()
            if rec.get('exit') not in (0, None)]
    out.append('门禁留痕    尾部 %d 条 label（按 label 各取最后一条，跨跑批），其中最后一条为红 %d 条'
               % (len(runs), len(reds)))
    for label, rec in reds[:5]:
        out.append('  - exit=%s ts=%s  %s' % (rec.get('exit'), rec.get('ts'), label[:110]))
    if len(reds) > 5:
        out.append('  …… 另 %d 条（见 --json 的 last_gate_runs）' % (len(reds) - 5))

    pending = brief.get('pending') or []
    state = brief.get('pendingState')
    if state == 'corrupt':
        out.append('待决队列    ops/pending.json 读不了（items 不是数组或 JSON 损坏）—— 先修文件')
    elif not pending:
        out.append('待决队列    0 条%s' % ('（文件未建）' if state == 'missing' else ''))
    else:
        blocking = [p for p in pending if p['blocking']]
        out.append('待决队列    %d 条（阻断拍板 %d 条）' % (len(pending), len(blocking)))
        for item in pending:
            out.append('  - %s%s  问：%s' % (item['id'], '  [阻断]' if item['blocking'] else '',
                                            _short(item['question'], 110)))
            for opt in item['options']:
                out.append('        %s' % _short(opt, 110))
            if item['context']:
                out.append('        上下文：%s' % _short(item['context'], 180))
            if item['ask']:
                out.append('        该谁拍板：%s' % item['ask'])

    dod = brief['dod']
    ok_n = sum(1 for c in dod['checks'] if c['ok'])
    verdict = '全部成立' if dod['ok'] else ('%d/%d 成立' % (ok_n, len(dod['checks'])))
    out.append('DoD(%-4s)  %s · 六条口径见 %s' % (dod['mode'], verdict, DOD_SPEC_REF))
    for check in dod['checks']:
        mark = 'ok' if check['ok'] else ('!!' if dod['mode'] == 'full' else '??')
        out.append('  [%s] %-18s %s' % (mark, check['name'], _short(check['detail'], 150)))

    out.append('下一步      %d 条（按优先级）：' % len(brief['next']))
    for idx, cmd in enumerate(brief['next'], 1):
        out.append('  %d. %s' % (idx, cmd))

    # 解释层单列一段，且**明说它不进判据**：读简报的人不该误以为那三行要点是证据。
    ex = brief.get('explain') or {}
    if ex.get('ok') is True:
        out.append('解释层      ok · model=%s · %sms · %s（软层：模型转述，不进判据）'
                   % (ex.get('model'), ex.get('ms'), ex.get('path')))
    elif ex.get('error') == 'disabled':
        out.append('解释层      未启用（--explain 打开；软层，不进判据）')
    else:
        out.append('解释层      失败（软层：不影响判据与退出码）：%s' % _short(ex.get('error'), 160))

    if plan_source:
        out.append('计划出处    %s（全绿且无阻断待决时，next 里那条「下一步」取自这里）' % plan_source)
    return '\n'.join(out)


# ============================================================ 落盘（定时任务的两个出口）
#: `--append-log` 每行的字段（**顺序即契约**：JSONL 人读时靠位置对齐，乱序会让 diff 难读）。
SUMMARY_FIELDS = ('ts', 'head', 'dirty', 'dod_ok', 'dod_mode', 'pending_blocking', 'next0', 'duration_ms')


def summary_line(brief: dict, duration_ms: int, ts: str | None = None) -> dict:
    """一行摘要（`--append-log` 的唯一行形状）：8 个固定字段，顺序固定。

    只留这 8 个字段、**不放** six checks 是有意的：日志是长期追加的时间序列，用途是
    「趋势 / 何时开始红」，复现某一天的六条读数由 `--out` 的 `brief-latest.json` 负责。
    把六条塞进每行会让日志一年后大到读不动，而信息并没有多出来。
    """
    dod = brief.get('dod') or {}
    nexts = brief.get('next') or []
    pending = brief.get('pending') or []
    return {
        'ts': ts or time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'head': brief.get('head'),
        'dirty': len(brief.get('dirty') or []),
        'dod_ok': dod.get('ok') is True,
        'dod_mode': dod.get('mode'),
        'pending_blocking': sum(1 for item in pending
                                if isinstance(item, dict) and item.get('blocking') is True),
        'next0': str(nexts[0]) if nexts else '',
        'duration_ms': int(duration_ms),
    }


def write_json_atomic(path: str, payload: dict) -> str:
    """把 payload 以 JSON **原子**写入 path（同目录临时文件 + `os.replace`），返回绝对路径。

    为什么必须原子：定时任务会被「关机补跑 + 人手动跑」同时/接续触发，也可能在写入途中
    被打断（注销任务 / 关机）。`open(path, 'w')` 先截断再写 —— 半成品让消费方读到
    「JSON 语法错误」而不是「上一次的完整简报」；后者至少是**旧但真**的事实，前者什么都不是。
    `os.replace` 同卷原子替换 ⇒ 任何时刻 path 要么是上一次的完整内容，要么是这一次的。

    父目录不存在则创建（新克隆里 `ops/` 可能只有 `pending.json`，也可能整目录没有）。
    失败时删掉临时文件并抛出 —— **不留半成品**（自检 `out-atomic-no-partial` 验这一条）。
    """
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path) or os.curdir
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix='.brief-', suffix='.tmp', dir=parent)
    try:
        # newline='\n' 固定行尾：Windows 上 text 模式默认把 \n 翻成 \r\n，
        # 会让同一份简报在 Linux/Windows 上字节不同（diff 噪音）。
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
            fh.write('\n')
            fh.flush()
            os.fsync(fh.fileno())        # 先落盘再替换：断电也不会留一个空文件顶替旧文件
        os.replace(tmp_path, abs_path)
    except BaseException:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise
    return abs_path


def append_summary_log(path: str, line: dict) -> str:
    """把一行摘要**追加**到 JSONL（只追加：不动旧行、不重写文件），返回绝对路径。

    为什么不用「读出来 + 追加 + 整体写回」：那样两次重叠运行会互相覆盖，
    日志恰好是**只能追加**的载体（同 `gate-runs.jsonl` / `monthly-audit-runs.jsonl` 口径）。
    """
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path) or os.curdir
    os.makedirs(parent, exist_ok=True)
    with open(abs_path, 'a', encoding='utf-8', newline='\n') as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + '\n')
    return abs_path


# ============================================================ 解释层（软层）
class ExplainError(Exception):
    """解释层的**已分类**失败：`kind` ∈ `offline` / `timeout` / `http` / `protocol` / `io`。

    单独定义一个异常只是为了让 `classify_explain_error()` 能区分「我自己造的、已经带分类的
    错误」与「网络/IO 抛上来的裸异常」—— 后者要靠类型和 `reason` 现场归类。
    """

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind


def ollama_base_url(host: str | None = None) -> str:
    """`OLLAMA_HOST` → 可直接拼 `/api/generate` 的 base URL（永远带 scheme、不带尾斜杠）。

    三个细节都是踩过的：
      1. `setx OLLAMA_HOST 127.0.0.1:11500` 存的是**裸 host:port**（没有 `http://`），
         直接喂 `urllib` 会报 `unknown url type: 127.0.0.1` ⇒ 这里补 scheme；
      2. 服务端常见的 `OLLAMA_HOST=0.0.0.0:11434` 对**客户端**无意义（0.0.0.0 不是可连地址）
         ⇒ 归一成 `127.0.0.1`；
      3. 未设置时退回 `127.0.0.1:11434` —— 但本机 11434 落在 Windows 保留端口区间，
         连不上时错误消息里会点名这一点（见 `classify_explain_error`）。
    """
    raw = (host if host is not None else os.environ.get('OLLAMA_HOST') or '').strip()
    if not raw:
        raw = DEFAULT_OLLAMA_HOST
    if '://' not in raw:
        raw = 'http://' + raw
    scheme, _, rest = raw.partition('://')
    rest = rest.rstrip('/')
    if rest.startswith('0.0.0.0'):
        rest = '127.0.0.1' + rest[len('0.0.0.0'):]
    return '%s://%s' % (scheme, rest)


def _explain_first_failure(detail) -> str:
    """`dod.checks[].detail` 的首个非空行（截 160 字）：喂给模型的是**证据**，不是整段日志。"""
    for line in str(detail or '').splitlines():
        line = line.strip()
        if line:
            return line[:160]
    return '(无输出)'


def build_explain_prompt(brief: dict) -> str:
    """把简报压成「只含事实」的紧凑中文块 + 3 条硬约束。

    设计原则：**模型只能转述，不能发挥**。所以这里只放 `brief` 里已有的字符串与数字，
    且每一类都压死上限（脏文件 5 条、失败项每条 1 行、待决 5 条 + 选项名、next 前 5 条）。
    模型看到的越少，编造的空间越小；输出固定 3 行，则产物短到人能一眼核对回原文。
    事实行的前缀用 `·` 而不是 `- `：给模型留出唯一的 `- ` 位置给输出格式，避免它把
    事实清单误抄成要点。
    """
    facts: list[str] = []
    facts.append('仓：%s @ %s' % (brief.get('branch') or '未知', brief.get('head') or '未知'))

    dirty = [str(x) for x in (brief.get('dirty') or [])]
    if dirty:
        facts.append('工作树：%d 项未提交，前 %d 项：' % (len(dirty), min(5, len(dirty))))
        for line in dirty[:5]:
            facts.append('· %s' % line[:120])
    else:
        facts.append('工作树：干净（0 项未提交）')

    dod = brief.get('dod') or {}
    checks = [c for c in (dod.get('checks') or []) if isinstance(c, dict)]
    ok_n = sum(1 for c in checks if c.get('ok'))
    facts.append('DoD（%s 模式）：%d/%d 条成立' % (dod.get('mode') or '未知', ok_n, len(checks)))
    bad = [c for c in checks if not c.get('ok')]
    if bad:
        facts.append('DoD 未成立项（只列这些）：')
        for check in bad:
            facts.append('· %s：%s' % (check.get('name') or '未知',
                                      _explain_first_failure(check.get('detail'))))
    else:
        facts.append('DoD 未成立项：无')

    pending = [p for p in (brief.get('pending') or []) if isinstance(p, dict)]
    facts.append('待决队列：%d 条（其中阻断 %d 条）'
                 % (len(pending), sum(1 for p in pending if p.get('blocking') is True)))
    for item in pending[:5]:
        opts = ' / '.join(str(o) for o in (item.get('options') or [])) or '无选项'
        facts.append('· %s 问：%s｜选项：%s'
                     % (item.get('id') or '未知', str(item.get('question') or '')[:120], opts[:120]))

    nexts = [str(x) for x in (brief.get('next') or [])]
    facts.append('下一步：%d 条' % len(nexts))
    for cmd in nexts[:5]:
        facts.append('· %s' % cmd[:160])

    return ('【事实】下面是 brief.py 当场读出的值，不得补充任何未在这里出现的名字或数字。\n'
            + '\n'.join(facts)
            + '\n【要求】' + EXPLAIN_INSTRUCTION + '\n')


def _http_post_json(url: str, payload: dict, timeout: float) -> dict:
    """POST 一个 JSON、回一个 JSON（解释层的**默认** transport；可被 `--selfcheck` 注入替换）。

    为什么必须字节级自己编码：PowerShell 管道往 `ollama run` 喂中文会被 OEM 码页转码，
    模型收到的是乱码问句。走 HTTP + 显式 `charset=utf-8` + `json.dumps(ensure_ascii=False)`
    再 `.encode('utf-8')`，才能保证「仓里的中文」与「模型看到的中文」逐字一致。
    """
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(url, data=body, method='POST', headers={
        'Content-Type': 'application/json; charset=utf-8',
        'Accept': 'application/json',
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:   # noqa: S310  (仅本机回环)
        raw = resp.read()
    return json.loads(raw.decode('utf-8', errors='replace'))


def _explain_timeout_message(url: str, timeout: float) -> str:
    return ('超时 >%gs：POST %s 未在时限内返回（冷启动首问要先把 4.7G 模型读进内存，'
            '本机实测 45s–118s，取决于显存是否被别的进程占着；'
            '用 --explain-timeout 调大后再试）' % (timeout, url))


def classify_explain_error(exc: Exception, url: str, timeout: float) -> tuple[str, str]:
    """任意异常 → `(kind, 人读消息)`。kind ∈ `offline` / `timeout` / `http` / `protocol` / `io`。

    **必须能分清「服务未启动」与「超时」**：两者的正确动作完全相反 ——
    前者去把 ollama 拉起来（或改正 `OLLAMA_HOST`），后者只需把 `--explain-timeout` 调大再等一次。
    把它们混成一句「解释层失败」，等于让排障的人从零开始猜。
    """
    if isinstance(exc, ExplainError):
        return exc.kind, str(exc)
    if isinstance(exc, urllib.error.HTTPError):     # 必须在 URLError 之前：HTTPError 是它的子类
        detail = ''
        try:
            detail = exc.read().decode('utf-8', errors='replace')[:200]
        except Exception:                            # 读响应体失败不该盖掉「HTTP 几」这条主信息
            detail = ''
        return 'http', ('HTTP %s：POST %s 被拒%s'
                        % (exc.code, url, ('：' + detail) if detail else ''))
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return 'timeout', _explain_timeout_message(url, timeout)
    if isinstance(exc, urllib.error.URLError):
        reason = exc.reason
        if isinstance(reason, (socket.timeout, TimeoutError)):
            return 'timeout', _explain_timeout_message(url, timeout)
        return 'offline', ('服务未启动：POST %s 连不上（%s）；Ollama 可能没在跑，'
                           '或 OLLAMA_HOST 的端口落在 Windows 保留区间（11434 常中招）'
                           % (url, reason))
    if isinstance(exc, OSError):                    # 连接被重置 / 不可达等
        return 'offline', ('服务未启动：POST %s 连不上（%s: %s）；Ollama 可能没在跑，'
                           '或 OLLAMA_HOST 的端口落在 Windows 保留区间（11434 常中招）'
                           % (url, type(exc).__name__, exc))
    if isinstance(exc, ValueError):                 # json.loads 失败
        return 'protocol', 'protocol：响应不是 JSON（%s）' % str(exc)[:200]
    return 'protocol', 'protocol：%s：%s' % (type(exc).__name__, str(exc)[:200])


def _write_text_atomic(path: str, text: str) -> str:
    """把文本**原子**写入 path（同目录临时文件 + `os.replace`），返回绝对路径。

    与 `write_json_atomic` 同一套理由（半成品比旧内容糟）+ 同一套实现纪律
    （`newline='\\n'` 固定行尾、先 `fsync` 再替换、失败删临时文件不留垃圾）。
    解释层单独一个函数是因为产物是 Markdown，不是 JSON。
    """
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path) or os.curdir
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix='.brief-explain-', suffix='.tmp', dir=parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, abs_path)
    except BaseException:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise
    return abs_path


def explain_disabled(model: str = EXPLAIN_DEFAULT_MODEL) -> dict:
    """不带 `--explain` 时的 `explain` 字段：形状与其他情况**完全一致**，只有 error 说明原因。

    形状固定（永远有 5 个键）是为了让消费方不必写「有没有这个键」的分支 ——
    `--json` 的契约里 `explain` 一定在。
    """
    return {'ok': False, 'model': model, 'ms': 0, 'path': None, 'error': 'disabled'}


def explain_brief(brief: dict, model: str = EXPLAIN_DEFAULT_MODEL,
                  timeout: int = EXPLAIN_DEFAULT_TIMEOUT,
                  out_path: str | None = EXPLAIN_DEFAULT_OUT,
                  transport=None, host: str | None = None) -> dict:
    """让本地模型把简报压成 3 条中文要点，原子写入 `out_path`，返回 `explain` 字段。

    返回形状（**5 个键永远在**）：`{'ok': bool, 'model': str, 'ms': int, 'path': str|None,
    'error': str|None}`。

    纪律（本函数是解释层的**唯一**出口，下面三条都在这里兑现）：
      1. **绝不外抛**：网络/协议/IO 异常一律归到 `error`，`ok=False` 返回；
      2. **失败不写文件**：`ok=False` 时磁盘上什么都不新增（写失败也照此，`path=None`）；
      3. **不碰判据**：返回值只被塞进简报的 `explain` 字段，调用方不据此改退出码。

    `transport` 与 `host` 是给 `--selfcheck` 的注入点（假响应 / 假异常 / 假端点），
    生产路径不传即走 `_http_post_json` + `OLLAMA_HOST`。
    """
    result = {'ok': False, 'model': model, 'ms': 0, 'path': None, 'error': None}
    url = ollama_base_url(host) + '/api/generate'
    payload = {
        'model': model,
        'prompt': build_explain_prompt(brief),
        'stream': False,
        'keep_alive': KEEP_ALIVE,
        'options': {'num_predict': NUM_PREDICT, 'temperature': TEMPERATURE},
    }
    post = transport or _http_post_json
    started = time.monotonic()
    try:
        resp = post(url, payload, timeout)
    except Exception as exc:            # noqa: BLE001  (刻意的宽口：软层失败一律降级成 error)
        result['ms'] = int((time.monotonic() - started) * 1000)
        result['error'] = classify_explain_error(exc, url, timeout)[1]
        return result
    result['ms'] = int((time.monotonic() - started) * 1000)

    if not isinstance(resp, dict):
        result['error'] = 'protocol：响应不是 JSON 对象（%s）' % type(resp).__name__
        return result
    if resp.get('error'):
        result['error'] = 'protocol：模型返回错误：%s' % str(resp['error'])[:300]
        return result
    body = str(resp.get('response') or '').strip()
    if not body:
        result['error'] = 'protocol：模型返回空正文（model=%s）' % model
        return result

    if out_path:
        header = ('<!-- model: %s -->\n<!-- ms: %d -->\n<!-- generated_at: %s -->\n'
                  % (model, result['ms'], time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
        try:
            result['path'] = _write_text_atomic(out_path, header + body + '\n')
        except OSError as exc:
            result['error'] = 'io：写 %s 失败：%s' % (out_path, exc)
            return result
    result['ok'] = True
    return result


# ============================================================ 自检
def _selfcheck() -> int:
    """夹具自证七件事（不跑门禁、**不联网**、不碰真仓）：

    A. **gate 尾部解析**：同 label 取最后一条；`--selfcheck` 的绿不得冒充本体的绿；
       坏行容错；SKIP 行不得当证据；快照字段齐全。
    B. **pending 渲染**：合格条目归一化、缺字段条目只跳自己不废整份、坏 JSON 标 corrupt。
    C. **next 生成**：脏树 → git status；DoD 红 → 那条命令；有阻断待决 → 等待拍板；全绿无待决 → 计划里的 next。
    D. **`--strict` 退出码**：DoD 红时 `--strict` 退 1、不带 `--strict` 退 0；干净时 `--strict` 退 0。
    E. **两个落盘出口**：`--out` 原子写（先临时后替换、覆盖而非追加、失败不留半成品）；
       `--append-log` 只追加（两行都在、字段齐且顺序固定）。
    F. **解释层成功**：注入假响应 ⇒ 文件原子写入（无临时残留、三行头齐）、`ok=true`、正文逐字等于假响应；
       并验「喂给模型的 prompt 只有失败项、没有绿项」。
    G. **解释层失败**：注入「连接被拒」⇒ `服务未启动` 分类、**磁盘上不产生任何文件**；
       注入「超时」⇒ `超时` 分类，且两类字符串可区分。
    """
    probes: list[tuple[str, bool, str]] = []

    def probe(name: str, expect_red: bool, cond: bool, detail: str = '') -> None:
        """登记一条探针：`expect_red=True` 是「验它会红」（caught），否则验「静得下来」（clean）。

        两半都要有：只验静无法证明会红（「不能失败的检查什么都没告诉你」），
        只验红无法证明不误报 —— 与各门禁 `--selfcheck` 的 caught/clean 计数同一口径。
        """
        probes.append((name, expect_red, cond, detail))
        if not cond:
            print('  FAIL %s：%s' % (name, detail))

    tmp = tempfile.mkdtemp(prefix='allin-brief-selfcheck-')
    py = sys.executable
    try:
        # ---------------- A. gate 尾部解析 ----------------
        gate_runs = os.path.join(tmp, 'gate-runs.jsonl')
        rows = [
            {'ts': '2026-12-01T00:00:00Z', 'label': 'X/python tools/gate/docs_index.py', 'exit': 1, 'ms': 10,
             'skipped': False},
            {'ts': '2026-12-02T00:00:00Z', 'label': 'X/python tools/gate/docs_index.py', 'exit': 0, 'ms': 11,
             'skipped': False},
            {'ts': '2026-12-03T00:00:00Z', 'label': 'X/python tools/sync_counts.py --check', 'exit': 0, 'ms': 12,
             'skipped': True},
            {'ts': '2026-12-04T00:00:00Z', 'label': 'X/python tools/gate/docs_index.py --selfcheck', 'exit': 1,
             'ms': 13, 'skipped': False},
        ]
        with open(gate_runs, 'w', encoding='utf-8') as fh:
            for rec in rows:
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
            fh.write('这一行不是 JSON（坏行必须被跳过，不能拖垮整份简报）\n')
            fh.write('[1,2,3]\n')
        runs = read_gate_runs(gate_runs)
        latest = last_runs_by_label(runs)
        docs_label = 'X/python tools/gate/docs_index.py'
        probe('tail-latest-wins', False,
              latest.get(docs_label, {}).get('exit') == 0
              and latest[docs_label].get('ts') == '2026-12-02T00:00:00Z',
              'latest=%s' % latest.get(docs_label))
        probe('tail-snapshot-fields', False,
              set(latest[docs_label]) == {'exit', 'ts', 'ms'},
              'fields=%s' % sorted(latest.get(docs_label, {})))
        fast = dod_fast(runs, py=py)
        docs_check = next(c for c in fast['checks'] if c['name'] == 'docs_index')
        probe('fast-ignores-selfcheck', False, docs_check['ok'] is True, docs_check['detail'])
        sync_check = next(c for c in fast['checks'] if c['name'] == 'sync_counts')
        probe('fast-skip-is-not-pass', True, sync_check['ok'] is False and 'SKIP' in sync_check['detail'],
              sync_check['detail'])
        g15_check = next(c for c in fast['checks'] if c['name'] == 'g15_docs_contract')
        probe('fast-no-trace-is-unknown', True, g15_check['ok'] is False and '无留痕' in g15_check['detail'],
              g15_check['detail'])

        # 失败行归因（第一条红，不是末行）
        fake_out = 'noise\nBLOCK [D1] 未在 INDEX.md 登记：docs/x.md\ntail line\n'
        probe('first-failure-line', False,
              first_failure_line(fake_out).startswith('BLOCK [D1]'),
              first_failure_line(fake_out))

        # ---------------- B. pending 渲染 ----------------
        good = os.path.join(tmp, 'pending.json')
        with open(good, 'w', encoding='utf-8') as fh:
            json.dump({'schema': PENDING_SCHEMA, 'items': [
                {'id': 'a', 'opened': '2026-12-12', 'question': '问 A？', 'options': ['A1', 'A2'],
                 'blocking': False, 'ask': '全哥', 'context': 'ctx'},
                {'id': 'b', 'opened': '2026-12-12', 'question': '问 B？', 'options': [],
                 'blocking': True},
                {'opened': '2026-12-12', 'question': '缺 id 的条目'},   # 必须只跳自己
                {'id': 'c'},                                            # 缺 question 同理
            ]}, fh, ensure_ascii=False)
        state, items, invalid = load_pending(good)
        probe('pending-normalize', False,
              state == 'ok' and len(items) == 2 and invalid == 2
              and items[0]['options'] == ['A1', 'A2'] and items[1]['blocking'] is True
              and set(items[0]) == {'id', 'opened', 'question', 'options', 'blocking', 'ask', 'context'},
              'state=%s n=%d invalid=%s' % (state, len(items), invalid))
        broken = os.path.join(tmp, 'broken.json')
        with open(broken, 'w', encoding='utf-8') as fh:
            fh.write('{ not json')
        probe('pending-corrupt', True, load_pending(broken)[0] == 'corrupt', '坏 JSON 未标 corrupt')
        probe('pending-missing', False, load_pending(os.path.join(tmp, 'nope.json'))[0] == 'missing',
              '缺失未标 missing')

        # ---------------- C. next 生成 ----------------
        dod_red = {'mode': 'full', 'ok': False, 'checks': [
            {'name': 'docs_index', 'ok': False, 'detail': 'exit=1'}]}
        dod_green = {'mode': 'full', 'ok': True, 'checks': [
            {'name': 'docs_index', 'ok': True, 'detail': 'exit=0'}]}
        dirty_git = {'branch': 'master', 'head': 'abc', 'ahead': 0, 'behind': 0, 'dirty': [' M a.py']}
        clean_git = {'branch': 'master', 'head': 'abc', 'ahead': 0, 'behind': 0, 'dirty': []}
        n1 = build_next(dirty_git, dod_green, [], '做下一件事', 'docs/记录/计划/x.md', py=py)
        probe('next-dirty-first', False, n1[0] == 'git status --short', str(n1))
        n2 = build_next(clean_git, dod_red, [], None, None, py=py)
        probe('next-dod-red-command', True,
              len(n2) == 1 and n2[0].endswith('tools/gate/docs_index.py'), str(n2))
        n3 = build_next(clean_git, dod_green, [{'id': 'x-1', 'blocking': True}], None, None, py=py)
        probe('next-pending-blocking', True, n3 == ['等待拍板: x-1'], str(n3))
        n4 = build_next(clean_git, dod_green, [], '做下一件事', 'docs/记录/计划/x.md', py=py)
        probe('next-clean-uses-plan', False,
              n4 == ['无阻塞；可执行下一步：做下一件事（出自 docs/记录/计划/x.md）'], str(n4))
        n5 = build_next(clean_git, dod_green, [], None, None, py=py)
        probe('next-clean-no-plan', False, n5 == ['无阻塞；可执行下一步：无'], str(n5))

        # ---------------- D. --strict 退出码（真 CLI 子进程）----------------
        git_fixture = os.path.join(tmp, 'git.json')
        with open(git_fixture, 'w', encoding='utf-8') as fh:
            json.dump(clean_git, fh, ensure_ascii=False)
        dod_red_fixture = os.path.join(tmp, 'dod-red.json')
        with open(dod_red_fixture, 'w', encoding='utf-8') as fh:
            json.dump(dod_red, fh, ensure_ascii=False)
        dod_green_fixture = os.path.join(tmp, 'dod-green.json')
        with open(dod_green_fixture, 'w', encoding='utf-8') as fh:
            json.dump(dod_green, fh, ensure_ascii=False)

        def run_cli(*extra: str, dod_fixture: str = dod_red_fixture) -> tuple[int, str]:
            env = dict(os.environ)
            env['ALLIN_GATE_RUNS'] = gate_runs
            env['ALLIN_PENDING'] = good
            env['ALLIN_BRIEF_GIT'] = git_fixture
            env['ALLIN_BRIEF_DOD'] = dod_fixture
            proc = subprocess.run([py, os.path.join(HERE, 'brief.py'), '--full', '--json'] + list(extra),
                                  cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                                  errors='replace', env=env, timeout=120)
            return proc.returncode, proc.stdout

        rc_strict, out_strict = run_cli('--strict')
        payload = {}
        try:
            payload = json.loads(out_strict)
        except ValueError:
            payload = {}
        probe('strict-red-exit1', True, rc_strict == 1, 'rc=%s out=%.200s' % (rc_strict, out_strict))
        probe('strict-hot-json-shape', False,
              payload.get('dod', {}).get('ok') is False
              and isinstance(payload.get('next'), list) and payload['next']
              and payload.get('pendingState') == 'ok'
              and set(payload) >= {'root', 'branch', 'head', 'ahead', 'behind', 'dirty',
                                   'dod', 'last_gate_runs', 'pending', 'next'},
              'keys=%s' % sorted(payload)[:12])
        rc_plain, _ = run_cli()
        probe('non-strict-red-exit0', False, rc_plain == 0, 'rc=%s' % rc_plain)
        rc_green, _ = run_cli('--strict', dod_fixture=dod_green_fixture)
        probe('strict-green-exit0', False, rc_green == 0, 'rc=%s' % rc_green)

        # ---------------- E. --out 原子写 / --append-log 只追加 ----------------
        # 说明：这两条探的是**落盘语义**（原子 / 只追加 / 失败不留半成品），不是判据；
        # 判据不变，故这里不碰任何 DoD 口径。
        ops_dir = os.path.join(tmp, 'ops')
        out_path = os.path.join(ops_dir, 'brief-latest.json')
        sample = {'schema': BRIEF_SCHEMA, 'head': 'abc1234', 'dirty': [],
                  'dod': {'mode': 'full', 'ok': False, 'checks': []},
                  'pending': [], 'next': ['git status --short']}
        write_json_atomic(out_path, sample)
        with open(out_path, 'r', encoding='utf-8') as fh:
            written = json.load(fh)
        leftovers = sorted(n for n in os.listdir(ops_dir) if n != 'brief-latest.json')
        probe('out-atomic-write', False,
              written == sample and not leftovers,
              'content_ok=%s 残留临时文件=%s' % (written == sample, leftovers))
        # 覆盖语义：第二次写必须**整体替换**（不是追加），且替换后的内容本身合法
        write_json_atomic(out_path, dict(sample, head='def5678'))
        with open(out_path, 'r', encoding='utf-8') as fh:
            replaced = json.load(fh)
        probe('out-atomic-replaces', False,
              replaced == dict(sample, head='def5678'),
              'head=%s keys=%s' % (replaced.get('head'), sorted(replaced)))
        # 失败不留半成品：父路径是个**文件**，建目录必失败 ⇒ 目标文件不得出现
        blocked = os.path.join(tmp, 'blocked-parent')
        with open(blocked, 'w', encoding='utf-8') as fh:
            fh.write('x')
        blocked_target = os.path.join(blocked, 'brief.json')
        raised = False
        try:
            write_json_atomic(blocked_target, sample)
        except OSError:
            raised = True
        probe('out-atomic-no-partial', True,
              raised and not os.path.exists(blocked_target),
              'raised=%s target_exists=%s' % (raised, os.path.exists(blocked_target)))

        log_path = os.path.join(ops_dir, 'brief-runs.jsonl')
        line = summary_line({'head': 'abc1234', 'dirty': [' M a.py', '?? b.py'],
                             'dod': {'ok': False, 'mode': 'full'},
                             'pending': [{'id': 'x', 'blocking': True}, {'id': 'y', 'blocking': False}],
                             'next': ['git status --short']}, 1234, ts='2026-12-12T08:30:00Z')
        append_summary_log(log_path, line)
        append_summary_log(log_path, dict(line, ts='2026-12-13T08:30:00Z', dod_ok=True))
        rows = []
        for raw in _lines(_read_text(log_path)):
            rows.append(json.loads(raw))
        probe('append-log-appends', False,
              len(rows) == 2 and rows[0]['ts'] == '2026-12-12T08:30:00Z'
              and rows[1]['ts'] == '2026-12-13T08:30:00Z' and rows[1]['dod_ok'] is True
              and rows[0]['dod_ok'] is False,
              'rows=%d ts=%s' % (len(rows), [r.get('ts') for r in rows]))
        probe('append-log-fields', False,
              bool(rows) and all(tuple(r) == SUMMARY_FIELDS for r in rows)
              and rows[0]['dirty'] == 2 and rows[0]['pending_blocking'] == 1
              and rows[0]['next0'] == 'git status --short' and rows[0]['duration_ms'] == 1234
              and rows[0]['dod_mode'] == 'full' and rows[0]['head'] == 'abc1234',
              'fields=%s' % (list(rows[0]) if rows else None))

        # ---------------- F. 解释层（软层：只写文件，不进判据）----------------
        # 两条（外加一条分类探针）都注入 transport，**不真连网**：自检必须能在没有 Ollama
        # 的机器上跑（门禁 `run_all_gates.sh` 会调 `brief.py --json`，CI 机器上未必有模型）。
        explain_dir = os.path.join(tmp, 'explain')
        explain_md = os.path.join(explain_dir, 'brief-latest.explain.md')
        fake_body = ('- 工作树有改动，先看清自己改了什么\n'
                     '- DoD 六条未全部成立，先跑第一条红\n'
                     '- 有 1 条阻断待决在等人拍板')
        seen: dict = {}

        def fake_post(url, payload, timeout):
            seen['url'] = url
            seen['payload'] = payload
            seen['timeout'] = timeout
            return {'response': fake_body + '\n'}

        sample_brief = {
            'branch': 'master', 'head': 'abc1234',
            'dirty': [' M a.py', '?? b.py'],
            'dod': {'mode': 'full', 'ok': False, 'checks': [
                {'name': 'docs_index', 'ok': False,
                 'detail': 'exit=1 ms=8 · 第一条失败行：BLOCK [D1] 未在 INDEX.md 登记：docs/x.md'},
                {'name': 'sync_counts', 'ok': True, 'detail': 'exit=0 ms=9 · 读数：sync_counts: OK'},
            ]},
            'pending': [{'id': 'x-1', 'question': '要不要开解释层？', 'options': ['开', '关'],
                         'blocking': True}],
            'next': ['git status --short', '等待拍板: x-1'],
        }
        res_ok = explain_brief(sample_brief, model='fake-model', timeout=5,
                               out_path=explain_md, transport=fake_post)
        written_text = _read_text(explain_md)
        written_lines = written_text.splitlines()
        header_ok = (len(written_lines) >= 4
                     and all(written_lines[i].startswith('<!--') and written_lines[i].endswith('-->')
                             for i in range(3))
                     and 'fake-model' in written_lines[0])
        written_body = '\n'.join(written_lines[3:]).strip()
        explain_leftovers = sorted(n for n in os.listdir(explain_dir)
                                   if n != 'brief-latest.explain.md')
        prompt_sent = str((seen.get('payload') or {}).get('prompt') or '')
        probe('explain-ok', False,
              res_ok['ok'] is True and res_ok['error'] is None
              and res_ok['model'] == 'fake-model' and isinstance(res_ok['ms'], int)
              and bool(res_ok['path']) and os.path.isfile(res_ok['path'])
              and written_body == fake_body and header_ok and not explain_leftovers
              and seen.get('url', '').endswith('/api/generate')
              and seen.get('timeout') == 5
              and (seen.get('payload') or {}).get('stream') is False
              and (seen.get('payload') or {}).get('keep_alive') == KEEP_ALIVE
              and (seen.get('payload') or {}).get('options') == {'num_predict': NUM_PREDICT,
                                                                 'temperature': TEMPERATURE},
              'ok=%s body_ok=%s header_ok=%s 残留=%s payload=%s'
              % (res_ok['ok'], written_body == fake_body, header_ok, explain_leftovers,
                 sorted((seen.get('payload') or {}))))
        # prompt 只喂事实：失败项要进去（名字 + 第一条失败行），**绿的那条不许进去**
        probe('explain-prompt-facts-only', False,
              'BLOCK [D1]' in prompt_sent and 'docs_index' in prompt_sent
              and 'sync_counts' not in prompt_sent and 'x-1' in prompt_sent
              and '开 / 关' in prompt_sent and 'git status --short' in prompt_sent
              and EXPLAIN_INSTRUCTION in prompt_sent,
              'prompt=%.240s' % prompt_sent)

        fail_md = os.path.join(tmp, 'explain-fail', 'brief-latest.explain.md')

        def offline_post(url, payload, timeout):
            raise urllib.error.URLError(
                ConnectionRefusedError(10061, '由于目标计算机积极拒绝，无法连接。'))

        res_fail = explain_brief(sample_brief, model='fake-model', timeout=5,
                                 out_path=fail_md, transport=offline_post)
        probe('explain-fail', True,
              res_fail['ok'] is False and res_fail['path'] is None
              and isinstance(res_fail['error'], str)
              and res_fail['error'].startswith('服务未启动')
              and not os.path.exists(fail_md)
              and not os.path.isdir(os.path.dirname(fail_md)),
              'ok=%s path=%s 磁盘上新建了文件=%s error=%.160s'
              % (res_fail['ok'], res_fail['path'], os.path.exists(fail_md), res_fail['error']))

        def timeout_post(url, payload, timeout):
            raise socket.timeout('timed out')

        res_to = explain_brief(sample_brief, model='fake-model', timeout=5,
                               out_path=os.path.join(tmp, 'explain-timeout.md'),
                               transport=timeout_post)
        probe('explain-timeout-classified', True,
              res_to['ok'] is False and res_to['path'] is None
              and isinstance(res_to['error'], str) and res_to['error'].startswith('超时')
              and '服务未启动' not in res_to['error'],
              'error=%.160s' % res_to['error'])
        # 注入点之外还要证明「不带 --explain 就真的不联网」：形状固定、error=disabled
        probe('explain-disabled-shape', False,
              explain_disabled() == {'ok': False, 'model': EXPLAIN_DEFAULT_MODEL, 'ms': 0,
                                    'path': None, 'error': 'disabled'},
              str(explain_disabled()))
        # OLLAMA_HOST 归一：裸 host:port 补 scheme；0.0.0.0 归一到 127.0.0.1；空值退回缺省
        probe('explain-host-normalize', False,
              ollama_base_url('127.0.0.1:11500') == 'http://127.0.0.1:11500'
              and ollama_base_url('http://127.0.0.1:11500/') == 'http://127.0.0.1:11500'
              and ollama_base_url('0.0.0.0:11434') == 'http://127.0.0.1:11434'
              and ollama_base_url('') == 'http://' + DEFAULT_OLLAMA_HOST,
              '%s | %s | %s | %s' % (ollama_base_url('127.0.0.1:11500'),
                                     ollama_base_url('http://127.0.0.1:11500/'),
                                     ollama_base_url('0.0.0.0:11434'),
                                     ollama_base_url('')))

        caught = sum(1 for _n, red, _c, _d in probes if red)
        clean = sum(1 for _n, red, _c, _d in probes if not red)
        failed = sum(1 for _n, _r, ok, _d in probes if not ok)
        print('SELFCHECK %s' % json.dumps({'probes': len(probes), 'caught': caught,
                                           'clean': clean, 'failed': failed}))
        return 0 if failed == 0 else 1
    finally:
        # 自检目录里有子目录（ops/ 与 explain/），逐文件 remove 会漏 —— 整棵删掉更干净，
        # 也顺带保证「explain-fail 不落盘」这条探针不会因为上一次的残留而变绿。
        shutil.rmtree(tmp, ignore_errors=True)


# ============================================================ CLI
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog='brief',
        description='进仓第一屏：现在红不红 / 上一步做了什么 / 下一步该干什么 / 有哪些事在等人拍板')
    parser.add_argument('--full', action='store_true',
                        help='真跑 SPEC-005 §3.15 的六条 DoD 命令（默认只读留痕，不跑门禁）')
    parser.add_argument('--fast', action='store_true',
                        help='只读（默认行为；显式写出来便于脚本自述）')
    parser.add_argument('--json', action='store_true', help='机读输出')
    parser.add_argument('--strict', action='store_true',
                        help='DoD 不成立时退 1（默认恒 0：简报不是门禁）')
    parser.add_argument('--selfcheck', action='store_true', help='夹具自证（不跑门禁、不联网）')
    parser.add_argument('--out', default=None,
                        help='另把同一份 JSON 简报原子写入该路径（临时文件 + os.replace；父目录自动创建）')
    parser.add_argument('--append-log', default=None,
                        help='另追加一行摘要 JSONL 到该路径'
                             '（字段 ts/head/dirty/dod_ok/dod_mode/pending_blocking/next0/duration_ms）')
    parser.add_argument('--gate-runs', default=GATE_RUNS, help='gate-runs.jsonl 位置（默认仓内留痕）')
    parser.add_argument('--pending', default=PENDING_PATH, help='待决队列位置（默认 ops/pending.json）')
    parser.add_argument('--root', default=ROOT, help='仓根（默认本脚本上一级）')
    # ---- 解释层（软层，opt-in；默认关 = 默认零网络）----
    parser.add_argument('--explain', action='store_true',
                        help='另让本地 Ollama 把这份简报的事实压成 3 条中文要点，写到 --explain-out'
                             '（默认关；软层：失败不写文件、不改退出码）')
    parser.add_argument('--explain-model', default=EXPLAIN_DEFAULT_MODEL,
                        help='解释层模型（默认 %s）' % EXPLAIN_DEFAULT_MODEL)
    parser.add_argument('--explain-timeout', type=int, default=EXPLAIN_DEFAULT_TIMEOUT,
                        help='解释层 HTTP 超时秒（默认 %d；冷启动首问实测约 118s，定时任务里要调大）'
                             % EXPLAIN_DEFAULT_TIMEOUT)
    parser.add_argument('--explain-out', default=EXPLAIN_DEFAULT_OUT,
                        help='解释层产物路径（默认 ops/brief-latest.explain.md，原子写）')
    args = parser.parse_args(argv)

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')   # Windows 默认 cp936/1252
        except (AttributeError, ValueError):
            pass

    if args.selfcheck:
        return _selfcheck()

    started = time.monotonic()
    brief = build_brief(args.root, args.gate_runs, args.pending, full=args.full)
    # 解释层后置于事实层（它要吃 dod / dirty / pending / next）；它只**读** brief，
    # 结果只进 `brief['explain']` —— 不回头改 dod.ok、不改 next、不改退出码。
    if args.explain:
        brief['explain'] = explain_brief(brief, model=args.explain_model,
                                         timeout=args.explain_timeout, out_path=args.explain_out)
    else:
        brief['explain'] = explain_disabled(args.explain_model)
    duration_ms = int((time.monotonic() - started) * 1000)
    if args.json:
        print(json.dumps(brief, ensure_ascii=False))
    else:
        status = None if GIT_FIXTURE or DOD_FIXTURE else collect_status(gate_runs=args.gate_runs,
                                                                      g21_runs=G21_RUNS)
        _step, source = plan_next(args.root)
        print(render_human(brief, status, source))

    # 落盘放在**渲染之后**：标准输出写失败（下游 `| head` 关管道）不该连带丢掉文件产物。
    # 反过来，文件写失败必须让退出码说话 —— 消费方是定时任务，静默丢产物比报错更糟。
    # 退出码分工：1 = `--strict` 且 DoD 不成立（唯一由判据决定的分支）；2 = 落盘失败。
    rc = 0
    if args.out:
        try:
            write_json_atomic(args.out, brief)
        except OSError as exc:
            print('brief: --out 写失败 %s：%s' % (args.out, exc), file=sys.stderr)
            rc = 2
    if args.append_log:
        try:
            append_summary_log(args.append_log, summary_line(brief, duration_ms))
        except OSError as exc:
            print('brief: --append-log 写失败 %s：%s' % (args.append_log, exc), file=sys.stderr)
            rc = 2
    if args.strict and not brief['dod']['ok']:
        return 1
    return rc


if __name__ == '__main__':
    sys.exit(main())
