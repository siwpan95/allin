#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""fact_tokens.py —— 事实层「字节承诺」生成器（Stage 1 spike + 重生成留痕）。

## 为什么要有这一层

`tools/sync_counts.py`（Stage 0）管的是**语义派生事实**：份数、仓数 —— 能算出来的值
由生成器算、由 `--check` 卡死。它一条也管不了另一类故障：**文件被改了，但语义没变**。
2026-12-11 现场就有这种形态 —— 一份台账正文里的一个数字被顺手改掉、YAML 里一个字符
被编辑器改掉，所有 D1–D19 判据全绿（它们判「结构、引用、计数」，从不判「字节」），
直到下游消费者读到坏值才发现。

所以本脚本产出**字节承诺**：每个事实文件的 `path#sha256` 与大小。判据只有一条 ——
「这个路径的这份字节，和当初承诺的是不是同一份」。这条判据与语义判据**互补**，不能
互相替代（`tools/ab_facts.py` 的覆盖矩阵逐格证明这一点，不写「等价」）。

## 为什么还要有「留痕」（2026-12-12）

上一版有一个洞：**改完正文再跑一次 `--write`，字节层就绿了**。新字节被接受成新承诺，
而且**没有任何记录说明谁、为什么重生成** —— 事后无法区分「正常更新」与「洗白」。
`tools/ab_facts.py` 的第 5 格（`semantic-only`）正是这个形态。

补法不是「禁止重生成」（那会逼人绕过判据），而是**让重生成留下代价**：

| 场景 | 旧行为 | 新行为 |
| --- | --- | --- |
| 无变化跑 `--write` | 静默重写 | 幂等，不记账（不产生噪音） |
| 有变化跑 `--write` | 静默接受 | **必须** 给 `--by` 与 `--reason`，否则 exit 2 且**一个文件都不写** |
| 有变化跑 `--write`（给了） | 无记录 | 追加一条日志：谁 / 为什么 / 新增∪变更∪删除 哪些路径 / 新清单的 sha256 |
| 手改日志 | 无日志 | `--check` 红：**逐条 `entry_sha256` 自校验** + `prev` 链 + 末条 `manifest_sha256` 与当前清单对齐 |

四条 `--check` 判据（任一不满足即红并点名）：

- a) **条目自校验**：每条的 `entry_sha256` == 对该条 `at/by/reason/added/changed/removed/
  manifest_sha256`（即除 `entry_sha256` 与 `prev` 之外的全部字段）按固定键序规范化后的
  sha256。改 `by`、改 `reason`、往 `added` 里塞一条、改 `at` 的时间 —— **任何**字段变动
  都会让这条对不上（日志格式 v2 补的就是这个洞：v1 只验末条 manifest 与 prev 链，
  改条目内容不破坏任何判据）；
- b) `prev` 链完整（每一行的 `prev` == **上一条的 `entry_sha256`**，首行为空串）；
- c) 末条日志的 `manifest_sha256` == 当前 `facts/fact-tokens.jsonl` 的 sha256；
- d) 清单非空时日志不得为空（空日志等于「历史从今天开始」，那正是洗白要的状态）。

**这层的边界（不假装覆盖）**：日志证明「有一次重生成被记了账，且这份清单正是那次
记的账」，**不**证明「这次变更合理」。合理性由语义判据（D1–D19）与人的评审负责。
洗白路径没有被消灭，只是从「零成本」变成「必须留下可复核的 who/why，并与语义判据
并跑」——这一步恰好把「顺手重跑生成器」从静默动作变成了可追溯动作。

## 范围口径（2026-12-12 起：三棵树）

`COVERED_ROOTS = ("docs/事实源", "docs/规范", "docs/记录")` 下的 `.md/.json/.yaml/.yml`，
**排除 `机器/`**：

- 原先只覆盖 `docs/事实源`：那一棵是「值」，规范与记录是「规则」与「流水」，三者的
  字节同样会被顺手改掉，只护一棵等于承诺只兑现三分之一；
- `机器/` 是各机自持的个人记忆，由 WorkBuddy 直接落盘、会被同步覆盖（`D1-machine-fact`
  已同样豁免）。把会自我改写的目录纳入字节承诺，等于让这条判据天天红 —— 判据一旦
  长期红就被 --no-verify 绕过，那比没有判据更坏。

`--check` 的通过行按根分别报文件数（`docs/事实源 51 · docs/规范 22 · docs/记录 96`），
这样「某一棵树被整体扫漏」不会伪装成「一致」。

## 自动记账：who/why 由宿主给，不由人手打（2026-12-12）

手打 `--by/--reason` 的结局是「记一次，然后开始复制上一条」—— 留痕变成仪式就没有
鉴别力了。所以两项参数都支持**环境回退**（显式参数永远优先）：

| 字段 | 取值顺序 |
| --- | --- |
| `by` | `--by` → 环境 `TNT_ACTOR` → `git config user.name` → `unknown` |
| `reason` | `--reason` → 环境 `TNT_REASON` → `auto: regenerate by tools/fact_tokens.py` |

**回退不是放宽**：清单有变化而最终 `by` 仍是 `unknown` ⇒ 照旧 exit 2 且一个文件都不写。
身份不可为空 —— 宁可失败，也不接受一条「谁都没认账」的新清单。宿主侧（编辑器
`PostToolUse` 钩子）只需注入 `TNT_ACTOR=session:<会话>` 与 `TNT_REASON=auto: <工具> <路径>`，
人不用记住任何参数。

## 生成物（首行必须是 GENERATED 横幅）

| 文件 | 形态 |
| --- | --- |
| `facts/fact-tokens.jsonl` | 每行 `{"path","sha256","size"}`，按 path 排序，LF，无注释行 |
| `verify/fact-tokens.tnt` | 首行横幅，然后每个事实一行 `let fN = tnt"<path>#sha256:<hex>"; check fN as "fact-token";` |
| `facts/fact-tokens.log.jsonl` | **只增**留痕日志（本脚本唯一追加者），JSONL，LF，无注释行、无空行 |

两份生成物都由本脚本唯一生成：`--check` 会**同时**核对 jsonl 与 tnt 是否等于当前磁盘的
渲染结果（只核 jsonl 会漏掉「jsonl 是新的、tnt 是旧的」这种半新半旧状态）。

日志一条（键顺序固定，供人读与逐条复核；`entry_sha256` 覆盖其余字段）：

```json
{"at": "2026-12-12T02:15:33+00:00", "by": "tnt-allin",
 "reason": "引入重生成留痕：此后每次清单变化必须记录 who/why",
 "added": [], "changed": [], "removed": [],
 "manifest_sha256": "sha256:<清单文件字节的 sha256>",
 "entry_sha256": "sha256:<本条自校验摘要>",
 "prev": "sha256:<上一条的 entry_sha256>"}
```

`at` 一律 UTC（`+00:00`），不用本地时间 —— 日志要能跨机对账。
`by`/`reason` 里出现盘符或临时目录（`C:\\`、`/tmp/`、`AppData`…）直接 exit 2：
那种记录换台机器就复核不了，等于没记。

### 第三方复核口径（v2，逐条可验，不依赖本脚本的中间状态）

1. **条目自校验**：取该条除 `entry_sha256`、`prev` 之外的字段，按固定键序
   `at/by/reason/added/changed/removed/manifest_sha256` 组成对象，用
   `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` 序列化、
   取 UTF-8 字节的 sha256，写成 `sha256:<hex>`，与记录值逐字符比。**序列化口径是规范化的**
   （排序键 + 无空格分隔符），因此它与行内空白、缩进、`\\u` 转义无关 ——
   复核只看字段值，不看排版。
2. **链**：首条 `prev` 必须是空串，其后每条 `prev` 必须等于**上一条的 `entry_sha256`**。
3. **落地**：末条 `manifest_sha256` 必须等于当前 `facts/fact-tokens.jsonl` 的字节 sha256。

三条合起来说明「这份清单是被这一串记录里的人、为了这些理由接受的，且中间没有一条被改过」。
仍是 append-only：**任何修正都以新增一条记录表达**，不改历史行。

## 模式

| 开关 | 行为 | 退出码 |
| --- | --- | --- |
| `--check`（默认） | 重算并与清单逐条比；再核 jsonl/tnt 新鲜度与留痕日志（**逐条自校验** + 链 + 末条 manifest） | 0 一致 / 1 漂移 / 3 结构或口径问题 |
| `--write` | 重写两份生成物；**有变化时必须给 `--by`/`--reason`** 才记账落盘；无变化幂等 | 0 / 2 缺留痕 / 3 |
| `--selfcheck` | 临时夹具自证 22 例（含三棵树的覆盖与边界、环境回退） | 0 / 1 |
| `--json` | 机读输出（可配合上面任一模式） | 同上 |

## locator 可表达性

locator 要进 `tnt"..."` 字符串字面量。**空格与中文可用**（实测 `带 空格/文件 名.md`
在 `tntlang run --strict` 下 `ok=true why=digest and size match`），因此原样写入；
但含 `"`、`\\` 或控制字符的路径无法原样表达 —— 这类**不静默跳过**，exit 3 点名，
因为静默跳过等于凭空少了一条承诺，而清单看起来仍然完整。
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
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

# ---------------------------------------------------------------- 范围与落点
#: 三棵被字节承诺覆盖的树（2026-12-12 由「事实源一棵」扩到三棵，理由见模块 docstring）。
COVERED_ROOTS = ("docs/事实源", "docs/规范", "docs/记录")
#: 会被同步覆盖、属个人记忆，不纳入字节承诺（理由见模块 docstring）。
EXCLUDE_DIR_NAMES = frozenset({"机器"})
SUFFIXES = frozenset({".md", ".json", ".yaml", ".yml"})

#: 自动记账的环境入口（宿主钩子注入这两项，人不用记参数）。
ENV_ACTOR = "TNT_ACTOR"
ENV_REASON = "TNT_REASON"
#: 身份回退的终点：仍是它 ⇒ 有变化时 exit 2（宁可失败，也不记一条谁都没认账的清单）。
UNKNOWN_ACTOR = "unknown"
#: 原因回退的终点：指向本脚本，读日志的人一眼看出「这是生成器自己填的」。
DEFAULT_REASON = "auto: regenerate by tools/fact_tokens.py"
#: `git config user.name` 的探针超时：钩子链路上不允许卡住编辑器。
GIT_TIMEOUT_SEC = 5

JSONL_REL = "facts/fact-tokens.jsonl"
TNT_REL = "verify/fact-tokens.tnt"
#: 只增留痕日志：`--write` 唯一追加点，`--check` 逐行复核。
LOG_REL = "facts/fact-tokens.log.jsonl"
TNT_BANNER = "// GENERATED by tools/fact_tokens.py — DO NOT EDIT"
TNT_CLAIM = "fact-token"
VAR_PREFIX = "f"

#: tnt 字面量里无法原样表达的字符：引号会截断字符串，反斜杠会被当转义。
LOCATOR_FORBIDDEN = frozenset({'"', "\\"})

HEX64 = re.compile(r"^[0-9a-f]{64}$")

#: 日志的键与顺序：固定下来才能让每行可读、可逐条复核（`entry_sha256` 覆盖其余字段）。
LOG_FIELDS = ("at", "by", "reason", "added", "changed", "removed",
              "manifest_sha256", "entry_sha256", "prev")
#: `entry_sha256` 覆盖的字段（除 `entry_sha256` 与 `prev` 之外的全部），顺序即规范化键序。
ENTRY_DIGEST_FIELDS = ("at", "by", "reason", "added", "changed", "removed",
                       "manifest_sha256")
#: UTC ISO8601 到秒 + 显式 `+00:00`（本地时间/无时区一律不认）。
AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00$")
#: `sha256:<64 hex>` —— 清单摘要与 `prev` 链引用同一形状。
SHA_REF_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
SHA_PREFIX = "sha256:"
#: by/reason 里不许出现的机器相关路径形态（换机就复核不了 ⇒ 等于没记）。
MACHINE_PATH_RE = re.compile(r"[A-Za-z]:[\\/]|\\\\|/tmp/|/var/folders/|AppData[\\/]", re.IGNORECASE)
#: 留痕日志「被改动过」这一类的 Issue.kind：它们**不能**靠 `--write` 接受（追加前会拒绝），
#: 只有「日志过期」（正常的新变更没记账）与「日志缺失」（补基线）才走 `--write`。
LOG_INTEGRITY_KINDS = ("条目不完整", "日志断链", "日志非法")

#: by/reason 的长度上限：留痕要能读，不是倒日志。
TEXT_MAX = 500

#: `<path>#sha256:<hex>` —— 与 `tntlang.token.TokenRef.parse` 同一形状。
TNT_LINE = re.compile(r'^let (?P<var>[A-Za-z_][A-Za-z0-9_]*) = tnt"(?P<loc>.+)#sha256:(?P<hex>[0-9a-f]{64})";'
                      r' check (?P=var) as "(?P<claim>[^"]*)";$')


class EnvError(Exception):
    """结构/口径问题（不是「字节漂移」）—— exit 3，绝不降级成警告。"""


class UsageError(Exception):
    """`--write` 缺留痕参数（或参数不合格）—— exit 2，且**不写任何文件**。"""


# ---------------------------------------------------------------- 数据模型
@dataclass(frozen=True)
class Fact:
    """一条字节承诺：仓内相对路径（POSIX 分隔）+ 摘要 + 大小。"""

    path: str
    sha256: str
    size: int

    def to_json(self) -> dict:
        """jsonl 行的唯一形态（键顺序固定，供逐字节比对）。"""
        return {"path": self.path, "sha256": self.sha256, "size": self.size}


@dataclass(frozen=True)
class Issue:
    """一处漂移。`kind` 是点名口径之一，报告与自检都按它判。"""

    kind: str          # 缺文件 / 多文件 / 字节变 / 大小变 / 生成物过期 / 日志断链 / 日志过期 / ...
    path: str
    note: str = ""

    def render(self) -> str:
        tail = "（%s）" % self.note if self.note else ""
        return "FAIL %s: %s%s" % (self.path, self.kind, tail)


@dataclass
class Scan:
    """一次扫描的结果：事实表 + 逐根计数 + 被排除项的显式记账。

    `roots` 是每个覆盖根的文件数（键序即 `COVERED_ROOTS`）—— 只报总数会让「某一棵树
    整体扫漏」看起来和「一致」别无二致，所以逐根报。
    """

    facts: list[Fact] = field(default_factory=list)
    excluded: list[tuple[str, str]] = field(default_factory=list)   # (path, 理由)
    roots: dict[str, int] = field(default_factory=dict)             # 覆盖根 → 文件数


@dataclass(frozen=True)
class ChangeSet:
    """一次重生成相对**上一份清单**的差异（新增 / 变更 / 删除，均按 path 排序）。"""

    added: tuple[str, ...] = ()
    changed: tuple[str, ...] = ()
    removed: tuple[str, ...] = ()

    @property
    def empty(self) -> bool:
        return not (self.added or self.changed or self.removed)

    def render(self) -> str:
        return "+%d ~%d -%d" % (len(self.added), len(self.changed), len(self.removed))

    def to_json(self) -> dict:
        return {"added": list(self.added), "changed": list(self.changed),
                "removed": list(self.removed)}


@dataclass(frozen=True)
class LogEntry:
    """留痕日志的一行（格式 v2：条目自校验）。

    `entry_sha256` 覆盖 `at/by/reason/added/changed/removed/manifest_sha256`；
    `prev` 引用**上一条的 `entry_sha256`**（格式 v1 引用上一行整行字节，改内容不留痕，
    这正是 v2 要堵的洞 —— v1 条目在迁移时用新格式重写过一次）。
    """

    at: str
    by: str
    reason: str
    added: tuple[str, ...]
    changed: tuple[str, ...]
    removed: tuple[str, ...]
    manifest_sha256: str
    entry_sha256: str
    prev: str

    @classmethod
    def build(cls, by: str, reason: str, change: ChangeSet, manifest_sha256: str,
              prev: str, at: str | None = None) -> "LogEntry":
        """造一条新条目（`at` 一律 UTC，可用参数注入以便夹具可复现）。

        `entry_sha256` 由本条自己的字段算出 —— 调用方**不能**传进来，否则「自校验」
        就成了「按调用方说法填一个值」。
        """
        payload = {
            "at": at or _now_utc(),
            "by": by,
            "reason": reason,
            "added": list(change.added),
            "changed": list(change.changed),
            "removed": list(change.removed),
            "manifest_sha256": manifest_sha256,
        }
        return cls(at=payload["at"], by=by, reason=reason,
                   added=tuple(change.added), changed=tuple(change.changed),
                   removed=tuple(change.removed), manifest_sha256=manifest_sha256,
                   entry_sha256=_entry_digest(payload), prev=prev)

    def payload(self) -> dict:
        """`entry_sha256` 覆盖的那份字段（形状与 `build` 里算摘要时**逐字段一致**）。"""
        return {"at": self.at, "by": self.by, "reason": self.reason,
                "added": list(self.added), "changed": list(self.changed),
                "removed": list(self.removed),
                "manifest_sha256": self.manifest_sha256}

    def recomputed_sha256(self) -> str:
        """按本条现有字段重算的 `entry_sha256`（`--check` 拿它与记录值比）。"""
        return _entry_digest(self.payload())

    @property
    def intact(self) -> bool:
        """条目自校验是否通过（字段一个都没被改过）。"""
        return self.recomputed_sha256() == self.entry_sha256

    def to_line(self) -> str:
        """唯一形态：键顺序固定、UTF-8、无行尾 LF（行尾由 `_write_text`/追加时补）。"""
        obj = {"at": self.at, "by": self.by, "reason": self.reason,
               "added": list(self.added), "changed": list(self.changed),
               "removed": list(self.removed),
               "manifest_sha256": self.manifest_sha256,
               "entry_sha256": self.entry_sha256, "prev": self.prev}
        return json.dumps(obj, ensure_ascii=False)

    @classmethod
    def parse(cls, line: str, where: str) -> "LogEntry":
        """解析并校验一行日志；任何不合形即 EnvError（日志被手改 = 留痕失效，不能猜）。

        注意分工：**形态**问题（缺字段、类型不对、`at` 不是 UTC…）是 EnvError（exit 3）；
        **内容**被改是 `entry_sha256` 不符，属漂移（exit 1），在 `_log_defects` 里点名 ——
        两者不能混，否则「改了一个字段」会被报成「日志读不懂」。
        """
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise EnvError("%s 不是合法 JSON：%s" % (where, exc))
        if not isinstance(obj, dict) or tuple(obj) != LOG_FIELDS:
            raise EnvError("%s 键必须且只能依次是 %s" % (where, "/".join(LOG_FIELDS)))
        at, by, reason = obj["at"], obj["by"], obj["reason"]
        if not isinstance(at, str) or not AT_RE.match(at):
            raise EnvError("%s at 必须是 UTC ISO8601 秒（YYYY-MM-DDTHH:MM:SS+00:00），实为 %r"
                           % (where, at))
        for name, value in (("by", by), ("reason", reason)):
            if not isinstance(value, str) or not value.strip():
                raise EnvError("%s %s 不能为空（留痕必须回答「谁 / 为什么」）" % (where, name))
        lists: dict[str, tuple[str, ...]] = {}
        for name in ("added", "changed", "removed"):
            value = obj[name]
            if not isinstance(value, list) or not all(isinstance(x, str) and x for x in value):
                raise EnvError("%s %s 必须是路径字符串数组" % (where, name))
            lists[name] = tuple(value)
        manifest_sha = obj["manifest_sha256"]
        if not isinstance(manifest_sha, str) or not SHA_REF_RE.match(manifest_sha):
            raise EnvError("%s manifest_sha256 必须是 sha256:<64 hex>，实为 %r"
                           % (where, manifest_sha))
        entry_sha = obj["entry_sha256"]
        if not isinstance(entry_sha, str) or not SHA_REF_RE.match(entry_sha):
            raise EnvError("%s entry_sha256 必须是 sha256:<64 hex>（条目自校验摘要），实为 %r"
                           % (where, entry_sha))
        prev = obj["prev"]
        if not isinstance(prev, str) or (prev and not SHA_REF_RE.match(prev)):
            raise EnvError("%s prev 必须是空串或 sha256:<64 hex>，实为 %r" % (where, prev))
        return cls(at=at, by=by, reason=reason, added=lists["added"],
                   changed=lists["changed"], removed=lists["removed"],
                   manifest_sha256=manifest_sha, entry_sha256=entry_sha, prev=prev)


@dataclass
class Evaluation:
    """`--check` 的一次完整结果。

    `stale` 同时装「生成物新鲜度」与「留痕日志」两类问题：两者都是**承诺侧**的问题
    （磁盘没变、账对不上），不是磁盘漂移。kind 不同，报告里照样点名。
    """

    scan: Scan
    drift: list[Issue] = field(default_factory=list)
    stale: list[Issue] = field(default_factory=list)
    log_lines: int = 0
    log_last_manifest: str = ""

    @property
    def failed(self) -> list[Issue]:
        return self.drift + self.stale


@dataclass(frozen=True)
class WriteOutcome:
    """`--write` 的结果：写了几份、差异是什么、有没有记账、记在谁名下。"""

    facts: int
    written: int
    change: ChangeSet
    logged: bool
    manifest_sha256: str
    log_lines: int
    by: str = ""
    reason: str = ""


# ---------------------------------------------------------------- 读写
def _path(root: str, rel: str) -> str:
    return os.path.join(root, rel.replace("/", os.sep))


def _read_bytes(path: str) -> bytes:
    with io.open(path, "rb") as fh:
        return fh.read()


def _read_text(path: str) -> str:
    """newline="" 原样保留换行符：核对字节承诺时不该顺手把 CRLF 归一成 LF。"""
    with io.open(path, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def _write_text(path: str, text: str) -> None:
    """一律 UTF-8 + LF + 单结尾换行：生成物必须逐字节可复现。"""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def _write_if_changed(path: str, data: bytes) -> bool:
    """只在**字节真的不同**时才落盘；返回「有没有写」。

    幂等的可观测判据是「产物没变」：连跑两遍后 `git status --porcelain` 为空、mtime 不动。
    用「先读旧字节再比」而不是「无条件重写」，把「内容相同」与「文件被碰过」解耦 ——
    后者会让 mtime 抖动，于是「这次运行到底改了什么」失去答案，增量同步 / 编辑器
    watcher / `make` 也会被无意义的 mtime 唤起。

    比较口径是**原始字节**：BOM、CRLF、结尾空行、缺末尾换行，任一处差异都算不同
    （生成物必须逐字节可复现；走文本比较会被解码/换行处理悄悄抹平这类差异）。
    读不动（不存在 / 无权限）⇒ 直接写：写失败该响亮，不该被吞成「没变化」。
    """
    try:
        if _read_bytes(path) == data:
            return False
    except OSError:
        pass
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with io.open(path, "wb") as fh:
        fh.write(data)
    return True


def _append_line(path: str, line: str) -> None:
    """只增追加一行（LF 结尾）。日志是 append-only，绝不重写。"""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with io.open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(line + "\n")


def _now_utc() -> str:
    """UTC ISO8601 到秒，显式 `+00:00`（本地时间会随机器变，日志就不可对账了）。"""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def _sha_ref(data: bytes) -> str:
    """`sha256:<hex>` 形式的摘要引用。"""
    return SHA_PREFIX + hashlib.sha256(data).hexdigest()


def _canonical_entry(payload: dict) -> bytes:
    """条目自校验的规范化字节（**复核口径的唯一实现**）。

    固定键序 `ENTRY_DIGEST_FIELDS` + `sort_keys=True` + `separators=(",", ":")` +
    `ensure_ascii=False`：只要字段**值**相同，摘要就相同 —— 与行内空白、缩进、
    `\\uXXXX` 转义、编辑器的换行设置全部无关。少了这层规范化，「排版变了」会被误报成
    「内容变了」，那种误报多了判据就会被绕过。
    """
    canon = {name: payload[name] for name in ENTRY_DIGEST_FIELDS}
    text = json.dumps(canon, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return text.encode("utf-8")


def _entry_digest(payload: dict) -> str:
    """一条日志的 `entry_sha256`：覆盖 `ENTRY_DIGEST_FIELDS` 全部字段。"""
    return _sha_ref(_canonical_entry(payload))


# ---------------------------------------------------------------- 收集口径
def _locator_problem(rel: str) -> str | None:
    """路径能否原样进 tnt 字面量；不能则返回理由（调用方据此 exit 3）。"""
    bad = sorted({ch for ch in rel if ch in LOCATOR_FORBIDDEN or ord(ch) < 32})
    if not bad:
        return None
    return ("含 %s —— tnt 字符串字面量无法原样表达（引号截断 / 反斜杠转义 / 控制字符），"
            "拒绝写入半截 locator" % "/".join("U+%04X" % ord(ch) for ch in bad))


def scan(root: str) -> Scan:
    """枚举三棵覆盖根下的事实文件并算字节摘要；排序决定生成物字节，必须稳定。

    某一棵树整体缺失**不**报环境错：那会表现为清单里该树的路径全部「缺文件」，红得
    明明白白（真正的错是「悄悄少承诺一半而清单看起来完整」）。但一棵都不在就是口径错了，
    直接 EnvError —— 盲门最经典的死法就是「范围扫成空 → 全部一致」。
    """
    present = [_path(root, rel) for rel in COVERED_ROOTS]
    if not any(os.path.isdir(p) for p in present):
        raise EnvError("找不到任何覆盖根（%s）—— 口径可疑，拒绝给出「一致」"
                       % " / ".join(COVERED_ROOTS))
    out = Scan()
    for rel_root in COVERED_ROOTS:
        scope = _path(root, rel_root)
        if not os.path.isdir(scope):
            out.roots[rel_root] = 0
            out.excluded.append((rel_root + "/", "覆盖根不存在（该树若应有内容，会表现为「缺文件」）"))
            continue
        before = len(out.facts)
        for cur, dirs, files in os.walk(scope, followlinks=False):
            # 排除目录按名字剪枝（junction/符号链接目录也会落进 dirs，一律不跟进）。
            keep_dirs = []
            for d in sorted(dirs):
                full = os.path.join(cur, d)
                rel_dir = os.path.relpath(full, root).replace("\\", "/")
                if d in EXCLUDE_DIR_NAMES:
                    out.excluded.append((rel_dir + "/", "排除目录（会被同步覆盖）"))
                    continue
                if os.path.islink(full):
                    out.excluded.append((rel_dir + "/", "符号链接/junction，不跟进"))
                    continue
                keep_dirs.append(d)
            dirs[:] = keep_dirs
            for fn in sorted(files):
                full = os.path.join(cur, fn)
                rel = os.path.relpath(full, root).replace("\\", "/")
                if os.path.splitext(fn)[1].lower() not in SUFFIXES:
                    out.excluded.append((rel, "扩展名不在范围"))
                    continue
                if os.path.islink(full):
                    out.excluded.append((rel, "符号链接，不跟进"))
                    continue
                if not os.path.isfile(full):
                    out.excluded.append((rel, "不是普通文件"))
                    continue
                problem = _locator_problem(rel)
                if problem:
                    raise EnvError("%s %s" % (rel, problem))
                data = _read_bytes(full)
                out.facts.append(Fact(rel, hashlib.sha256(data).hexdigest(), len(data)))
        out.roots[rel_root] = len(out.facts) - before
    out.facts.sort(key=lambda f: f.path)
    out.excluded.sort()
    if not out.facts:
        # 空集合全过是盲门最常见的死法：范围里一个文件都没扫到，多半是路径口径错了。
        raise EnvError("覆盖根 %s 下扫到 0 个事实文件 —— 口径可疑，拒绝给出「一致」"
                       % " / ".join(COVERED_ROOTS))
    return out


# ---------------------------------------------------------------- 渲染
def render_jsonl(facts: list[Fact]) -> str:
    """一行一个事实，按 path 排序，LF，无注释行，结尾单换行。"""
    return "".join(json.dumps(f.to_json(), ensure_ascii=False) + "\n" for f in facts)


def render_tnt(facts: list[Fact]) -> str:
    """首行 GENERATED 横幅，然后每个事实一行（let + check）。"""
    lines = [TNT_BANNER]
    for idx, fact in enumerate(facts, 1):
        var = "%s%d" % (VAR_PREFIX, idx)
        lines.append('let %s = tnt"%s#sha256:%s"; check %s as "%s";'
                     % (var, fact.path, fact.sha256, var, TNT_CLAIM))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- 解析清单
def parse_jsonl(text: str) -> list[Fact]:
    """解析清单；任何一条不合形即 EnvError（清单被手改就等于承诺失效，不能猜）。"""
    facts: list[Fact] = []
    seen: dict[str, int] = {}
    for ln, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise EnvError("%s:%d 不是合法 JSON：%s" % (JSONL_REL, ln, exc))
        if not isinstance(obj, dict) or set(obj) != {"path", "sha256", "size"}:
            raise EnvError("%s:%d 字段必须且只能是 path/sha256/size" % (JSONL_REL, ln))
        path, digest, size = obj["path"], obj["sha256"], obj["size"]
        if not isinstance(path, str) or not path or not isinstance(digest, str) \
                or not HEX64.match(digest) or not isinstance(size, int) or isinstance(size, bool) \
                or size < 0:
            raise EnvError("%s:%d path/sha256/size 形态非法" % (JSONL_REL, ln))
        if path in seen:
            raise EnvError("%s:%d 重复登记同一路径（首见第 %d 行）：%s"
                           % (JSONL_REL, ln, seen[path], path))
        seen[path] = ln
        facts.append(Fact(path, digest, size))
    if not facts:
        raise EnvError("%s 里 0 条记录 —— 空清单不得当作「全部一致」" % JSONL_REL)
    return facts


def parse_tnt(text: str) -> list[Fact]:
    """解析 tnt 生成物（供交叉核对；只认本脚本渲染的那一种形状）。"""
    lines = text.split("\n")
    if not lines or lines[0] != TNT_BANNER:
        raise EnvError("%s 首行缺 GENERATED 横幅 —— 生成物被手改过？" % TNT_REL)
    facts: list[Fact] = []
    for ln, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        m = TNT_LINE.match(line)
        if not m or m.group("claim") != TNT_CLAIM:
            raise EnvError("%s:%d 形态非法（期望 let fN = tnt\"path#sha256:hex\"; check fN as \"%s\";）"
                           % (TNT_REL, ln, TNT_CLAIM))
        facts.append(Fact(m.group("loc"), m.group("hex"), -1))
    return facts


def load_log(root: str) -> tuple[list[LogEntry], list[str]]:
    """读留痕日志：返回 (条目, 逐行原文)。文件不存在 ⇒ ([], [])。

    形态问题（CR、缺末行 LF、空行、字段不合形）一律 EnvError —— 读不懂的日志不能当
    「没有日志」，那等于给洗白留后门。
    """
    path = _path(root, LOG_REL)
    if not os.path.isfile(path):
        return [], []
    text = _read_text(path)
    if "\r" in text:
        raise EnvError("%s 含 CR —— 日志一律 LF 行尾（否则 prev 链随编辑器的换行设置而变）"
                       % LOG_REL)
    if text and not text.endswith("\n"):
        raise EnvError("%s 末行缺 LF —— JSONL 一行一条，行尾不完整就不是可解析的日志" % LOG_REL)
    lines = text.split("\n")[:-1] if text else []
    entries: list[LogEntry] = []
    for idx, line in enumerate(lines, 1):
        if not line.strip():
            raise EnvError("%s:%d 是空行 —— JSONL 里不得有空行" % (LOG_REL, idx))
        entries.append(LogEntry.parse(line, "%s:%d" % (LOG_REL, idx)))
    return entries, lines


def _log_defects(entries: list[LogEntry]) -> list[Issue]:
    """留痕日志的结构性缺陷：逐条 `entry_sha256` 自校验 + `prev` 链。

    两类缺陷都报全，不早退：

    - `条目不完整`：该条字段（`at/by/reason/added/changed/removed/manifest_sha256` 任一）
      被改过，重算摘要与记录值不符；
    - `日志断链`：该条 `prev` 不等于上一条的 `entry_sha256`（首条必须为空串），
      典型形态是删掉/插入了中间某行。

    为什么两者都要报：删行会让链断，改字段只让摘要对不上 —— 只看链会把「改字段」
    放过去（格式 v1 就是这么漏的），只看摘要会把「删行」放过一半。
    """
    issues: list[Issue] = []
    expected = ""
    for idx, entry in enumerate(entries, 1):
        where = "%s:%d" % (LOG_REL, idx)
        actual = entry.recomputed_sha256()
        if actual != entry.entry_sha256:
            issues.append(Issue("条目不完整", where, "entry_sha256 不符"))
        if entry.prev != expected:
            issues.append(Issue(
                "日志断链", where,
                "prev=%s，但上一条（第 %d 条）的 entry_sha256 是 %s（中间行被删或被改）"
                % (entry.prev or "（空）", idx - 1, expected or "（空，应为首行）")))
        expected = entry.entry_sha256
    return issues


def check_log(root: str, manifest_bytes: bytes) -> list[Issue]:
    """四条留痕判据（a 逐条自校验 / b prev 链 / c 末条 manifest / d 非空），命中即点名。"""
    path = _path(root, LOG_REL)
    try:
        entries, _lines = load_log(root)
    except EnvError as exc:
        return [Issue("日志非法", LOG_REL, str(exc))]
    if not entries:
        why = "文件不存在" if not os.path.isfile(path) else "文件存在但 0 条记录"
        return [Issue("日志缺失", LOG_REL,
                      "%s —— 清单已有承诺，但谁/为什么重生成无从复核（补基线："
                      "python tools/fact_tokens.py --write --by <你> --reason <为什么>）" % why)]
    defects = _log_defects(entries)
    if defects:
        return defects
    expected = _sha_ref(manifest_bytes)
    last = entries[-1]
    if last.manifest_sha256 != expected:
        return [Issue("日志过期", LOG_REL,
                      "末条记的清单是 %s，当前清单是 %s —— 清单被重生成却没人记账"
                      "（或记账行被删了）" % (last.manifest_sha256, expected))]
    return []


# ---------------------------------------------------------------- 核对
def compare(manifest: list[Fact], facts: list[Fact]) -> list[Issue]:
    """逐条比。四类点名口径互斥且都可达：

    - `缺文件`：清单里有、磁盘上没有；
    - `多文件`：磁盘上有、清单里没有（新增但没重跑 `--write`）；
    - `大小变`：路径在、大小不同（必然也字节不同，只报最具体的一条）；
    - `字节变`：路径在、大小相同、摘要不同（改一个字符的典型形态）。
    """
    issues: list[Issue] = []
    by_path = {f.path: f for f in manifest}
    disk = {f.path: f for f in facts}
    for path in sorted(set(by_path) | set(disk)):
        said, actual = by_path.get(path), disk.get(path)
        if said is None:
            issues.append(Issue("多文件", path, "磁盘新增，清单未登记"))
        elif actual is None:
            issues.append(Issue("缺文件", path, "清单已承诺，磁盘不存在"))
        elif actual.size != said.size:
            issues.append(Issue("大小变", path, "%d → %d 字节" % (said.size, actual.size)))
        elif actual.sha256 != said.sha256:
            issues.append(Issue("字节变", path, "%s → %s" % (said.sha256[:12], actual.sha256[:12])))
    return issues


def evaluate(root: str) -> Evaluation:
    """清单漂移 + 生成物新鲜度 + 留痕日志。清单缺失/非法 ⇒ EnvError（调用方转 exit 3）。"""
    scan_result = scan(root)
    jsonl_path = _path(root, JSONL_REL)
    if not os.path.isfile(jsonl_path):
        raise EnvError("%s 不存在（先生成：python tools/fact_tokens.py --write --by <你> "
                       "--reason <为什么>）" % JSONL_REL)
    manifest_text = _read_text(jsonl_path)
    manifest = parse_jsonl(manifest_text)
    drift = compare(manifest, scan_result.facts)

    # 生成物自身新鲜度：jsonl 与 tnt 必须都等于「按当前磁盘渲染出来的那份」。
    # 只核 jsonl 会漏掉「jsonl 新了、tnt 停在上一版」这种半新半旧。
    stale: list[Issue] = []
    expect_jsonl = render_jsonl(scan_result.facts)
    if manifest_text != expect_jsonl:
        stale.append(Issue("生成物过期", JSONL_REL,
                           "与「按当前磁盘重算的结果」不同（顺序/大小/格式，或确有漂移）"))
    tnt_path = _path(root, TNT_REL)
    if not os.path.isfile(tnt_path):
        stale.append(Issue("生成物缺失", TNT_REL, "tnt 侧承诺未生成"))
    else:
        tnt_text = _read_text(tnt_path)
        if tnt_text != render_tnt(scan_result.facts):
            stale.append(Issue("生成物过期", TNT_REL, "与 jsonl/磁盘不同步"))
        else:
            tnt_facts = parse_tnt(tnt_text)
            if [(f.path, f.sha256) for f in tnt_facts] != \
                    [(f.path, f.sha256) for f in scan_result.facts]:
                stale.append(Issue("生成物过期", TNT_REL, "locator 集合与磁盘不一致"))

    # 留痕：清单**文件字节**（不是磁盘重算结果）与日志末条对齐 —— 这才是「这份清单是被
    # 谁、为什么接受的」的证据。清单被重写却没记账 ⇒ 日志过期 ⇒ 红。
    stale.extend(check_log(root, manifest_text.encode("utf-8")))

    lines, last_manifest = _log_stats(root)
    return Evaluation(scan=scan_result, drift=drift, stale=stale,
                      log_lines=lines, log_last_manifest=last_manifest)


def _log_stats(root: str) -> tuple[int, str]:
    """(日志条数, 末条 manifest_sha256)；读不动时给 (0, "")，由 check_log 负责点名。"""
    try:
        entries, _lines = load_log(root)
    except EnvError:
        return 0, ""
    return len(entries), (entries[-1].manifest_sha256 if entries else "")


def _manifest_facts(root: str) -> list[Fact]:
    """当前清单里的承诺（不存在 ⇒ 空表 = 全量新增）。非法 ⇒ EnvError。"""
    path = _path(root, JSONL_REL)
    if not os.path.isfile(path):
        return []
    return parse_jsonl(_read_text(path))


def diff_facts(old: list[Fact], new: list[Fact]) -> ChangeSet:
    """按 path 比两版清单：新增 / 摘要变 / 删除。排序稳定，日志可逐字节复核。"""
    before = {f.path: f.sha256 for f in old}
    after = {f.path: f.sha256 for f in new}
    return ChangeSet(
        added=tuple(sorted(p for p in after if p not in before)),
        changed=tuple(sorted(p for p in after if p in before and before[p] != after[p])),
        removed=tuple(sorted(p for p in before if p not in after)),
    )


def _validate_meta(by: str, reason: str) -> None:
    """`--by` / `--reason` 的可用性：必须能读、能跨机复核。不合格 ⇒ UsageError（exit 2）。"""
    for name, value in (("--by", by), ("--reason", reason)):
        text = value.strip()
        if not text:
            raise UsageError("%s 不能为空（留痕必须回答「谁 / 为什么」）" % name)
        if len(text) > TEXT_MAX:
            raise UsageError("%s 超过 %d 字 —— 留痕要能读，不是倒日志" % (name, TEXT_MAX))
        if MACHINE_PATH_RE.search(text):
            raise UsageError("%s 含盘符/临时目录形态（%s）—— 那种记录换机就复核不了，等于没记"
                             % (name, MACHINE_PATH_RE.search(text).group(0)))


def _git_user_name(cwd: str = "") -> str:
    """`git config user.name`；未配置/无 git/超时一律返回空串（永不抛）。

    这是自动记账的**最后一道**回退：钩子注入 `TNT_ACTOR` 时根本走不到这里。返回空串
    不是「猜一个名字」，而是把「身份未知」如实交给上层 —— 由 `write_all` 决定 exit 2。
    """
    cmd = ["git", "config", "user.name"]
    try:
        proc = subprocess.run(cmd, cwd=cwd or None, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=GIT_TIMEOUT_SEC)
    except (OSError, subprocess.SubprocessError):
        return ""
    if proc.returncode != 0:
        return ""
    return (proc.stdout or "").strip()


def resolve_identity(cli_by: str = "", cli_reason: str = "", cwd: str = "") -> tuple[str, str]:
    """把显式参数 / 环境 / git 合成一对 (by, reason)；显式参数永远优先。

    顺序即契约（见模块 docstring 的表）：回退只解决「谁去填」，不解决「可以空着」——
    `by` 落到 `UNKNOWN_ACTOR` 时，`write_all` 在有变化的情况下照样 exit 2。
    """
    env = os.environ
    actor = ((cli_by or "").strip()
             or (env.get(ENV_ACTOR) or "").strip()
             or _git_user_name(cwd).strip()
             or UNKNOWN_ACTOR)
    reason = ((cli_reason or "").strip()
              or (env.get(ENV_REASON) or "").strip()
              or DEFAULT_REASON)
    return actor, reason


def _append_log(root: str, entry: LogEntry) -> int:
    """追加一条日志；追加前先确认既有记录逐条自洽（往被改过的日志上再接一段，等于把改动静音）。"""
    entries, _lines = load_log(root)
    defects = _log_defects(entries)
    if defects:
        raise EnvError("%s —— 先修日志再记账（`git checkout -- %s`），不许往有缺陷的日志上追加"
                       % ("；".join(i.render() for i in defects), LOG_REL))
    _append_line(_path(root, LOG_REL), entry.to_line())
    return len(entries) + 1


def write_all(root: str, by: str = "", reason: str = "") -> WriteOutcome:
    """重写两份生成物；清单有变化时**先要留痕、后落盘**（顺序本身就是判据）。

    1. 扫描 → 渲染 → 与旧清单算差异；
    2. 合成身份：`--by` → `TNT_ACTOR` → `git config user.name` → `unknown`；
       `--reason` → `TNT_REASON` → `DEFAULT_REASON`（显式参数优先，见模块 docstring）；
    3. 有变化而身份仍是 `unknown` ⇒ UsageError（exit 2），**一个文件都不写**
       （「先写后报错」会留下一个没人记账的新清单，正是要堵的路）；
    4. 只在**字节真的不同**时才写盘（write-if-changed）：无变化的一次运行连 mtime
       都不碰 —— 幂等的判据是「跑两遍之后 `git status` 空且 mtime 不变」，不是
       「看起来内容一样」（见 `_write_if_changed`）；
    5. 有变化 ⇒ 追加一条日志；无变化但身份已知且当前清单还没有对应条目
       ⇒ 追加一条**基线**条目（全空差异），首次建立留痕用，不产生噪音。
    """
    scan_result = scan(root)
    jsonl_text = render_jsonl(scan_result.facts)
    tnt_text = render_tnt(scan_result.facts)
    manifest_bytes = jsonl_text.encode("utf-8")
    manifest_sha = _sha_ref(manifest_bytes)

    change = diff_facts(_manifest_facts(root), scan_result.facts)

    # 自动记账：who/why 由参数/环境/git 合成。显式参数一旦给出就不再回退，
    # 所以「宿主注入 TNT_ACTOR 而人又手打了 --by」时以人为准。
    actor, why = resolve_identity(by, reason, cwd=root)
    known_actor = actor != UNKNOWN_ACTOR
    if not change.empty and not known_actor:
        raise UsageError(
            "清单有变化（%s），但没有可用的责任人：--by 未给、环境 %s 未设、"
            "`git config user.name` 也读不到。本次未写任何文件。"
            "（自动记账由宿主钩子注入 %s/%s；手工重生成请用 --by <谁> --reason <为什么>）"
            % (change.render(), ENV_ACTOR, ENV_ACTOR, ENV_REASON))
    need_log = (not change.empty) or known_actor
    if need_log:
        _validate_meta(actor, why)

    # 记账前的可读性检查放在落盘之前：日志读不懂就不该产生「无人记账的新清单」。
    log_path = _path(root, LOG_REL)
    if need_log:
        entries, _lines = load_log(root)
        defects = _log_defects(entries)
        if defects:
            raise EnvError("%s —— 先修日志再记账（`git checkout -- %s`）"
                           % ("；".join(i.render() for i in defects), LOG_REL))
        logged_already = any(e.manifest_sha256 == manifest_sha for e in entries)
    else:
        entries = []
        logged_already = False

    written = 0
    jsonl_path = _path(root, JSONL_REL)
    if _write_if_changed(jsonl_path, manifest_bytes):
        written += 1
    tnt_path = _path(root, TNT_REL)
    if _write_if_changed(tnt_path, tnt_text.encode("utf-8")):
        written += 1

    logged = False
    if not change.empty:
        prev = entries[-1].entry_sha256 if entries else ""
        entry = LogEntry.build(by=actor, reason=why, change=change,
                               manifest_sha256=manifest_sha, prev=prev)
        _append_log(root, entry)
        logged = True
    elif known_actor and not logged_already and os.path.isfile(jsonl_path):
        # 基线条目：内容没变，但这条清单此前没有任何记账 —— 补一条 why，不产生噪音。
        prev = entries[-1].entry_sha256 if entries else ""
        entry = LogEntry.build(by=actor, reason=why, change=ChangeSet(),
                               manifest_sha256=manifest_sha, prev=prev)
        _append_log(root, entry)
        logged = True

    # 条数按**落盘后**的日志实读：无变化时不加载日志，用缓存值会报成 0 条。
    return WriteOutcome(facts=len(scan_result.facts), written=written, change=change,
                        logged=logged, manifest_sha256=manifest_sha,
                        log_lines=len(load_log(root)[0]), by=actor, reason=why)


# ---------------------------------------------------------------- 输出
def _summary(scan_result: Scan) -> str:
    """通过行的人读摘要：总数 + 逐根文件数（某一棵树扫漏了不能伪装成「一致」）。"""
    total = sum(f.size for f in scan_result.facts)
    per_root = " · ".join("%s %d" % (rel, scan_result.roots.get(rel, 0)) for rel in COVERED_ROOTS)
    return "%d 个事实文件 / %d 字节（%s）" % (len(scan_result.facts), total, per_root)


def _payload(ev: Evaluation) -> dict:
    return {
        "ok": not ev.failed,
        "facts": len(ev.scan.facts),
        "bytes": sum(f.size for f in ev.scan.facts),
        "covered": {rel: ev.scan.roots.get(rel, 0) for rel in COVERED_ROOTS},
        "drift": [{"kind": i.kind, "path": i.path, "note": i.note} for i in ev.drift],
        "stale": [{"kind": i.kind, "path": i.path, "note": i.note} for i in ev.stale],
        "log": {"lines": ev.log_lines, "last_manifest_sha256": ev.log_last_manifest},
        "excluded": [{"path": p, "why": w} for p, w in ev.scan.excluded],
    }


def _do_check(root: str, as_json: bool) -> int:
    try:
        ev = evaluate(root)
    except EnvError as exc:
        print("ENV ERROR: %s" % exc)
        if as_json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return EXIT_ENV
    failed = ev.failed
    if as_json:
        print(json.dumps(_payload(ev), ensure_ascii=False))
    else:
        for item in failed:
            print(item.render())
        if failed:
            # 两类失败的修法完全不同：日志侧被改**没有**合法的「接受」路径（`--write` 会
            # 拒绝往有缺陷的日志上追加），指向它等于把人送进死循环；所以分开说。
            log_broken = any(i.kind in LOG_INTEGRITY_KINDS for i in failed)
            if log_broken:
                print("fact_tokens: blocking=%d（日志被改动过：这不是「接受一次新清单」能修的，"
                      "用 `git checkout -- %s` 恢复到已记账的那一版；确是新变更就恢复后重跑 "
                      "python tools/fact_tokens.py --write --by <你> --reason <为什么>）"
                      % (len(failed), LOG_REL))
            else:
                print("fact_tokens: blocking=%d（修法：先确认漂移是不是你要的；确要接受就 "
                      "python tools/fact_tokens.py --write --by <你> --reason <为什么>，"
                      "日志会记下这次接受）" % len(failed))
        else:
            print("fact_tokens: OK 字节承诺一致 —— %s；%s 与 %s 同步；留痕日志 %d 条"
                  "（逐条 entry_sha256 自校验通过、prev 链完整、末条 manifest 与当前清单对齐）"
                  % (_summary(ev.scan), JSONL_REL, TNT_REL, ev.log_lines))
            for path, why in ev.scan.excluded:
                print("SKIP %s（%s）" % (path, why))
    return EXIT_DRIFT if failed else EXIT_OK


def _do_write(root: str, as_json: bool, by: str, reason: str) -> int:
    try:
        out = write_all(root, by=by, reason=reason)
    except UsageError as exc:
        print("USAGE ERROR: %s" % exc, file=sys.stderr)
        if as_json:
            print(json.dumps({"ok": False, "usage_error": str(exc)}, ensure_ascii=False))
        return EXIT_USAGE
    except EnvError as exc:
        print("ENV ERROR: %s" % exc)
        if as_json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return EXIT_ENV
    if as_json:
        payload = {"ok": True, "facts": out.facts, "written": out.written,
                   "manifest_sha256": out.manifest_sha256, "log_appended": out.logged,
                   "log_lines": out.log_lines, "by": out.by, "reason": out.reason}
        payload.update(out.change.to_json())
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print("change: %s" % out.change.render())
        for label, paths in (("added  ", out.change.added), ("changed", out.change.changed),
                             ("removed", out.change.removed)):
            for p in paths:
                print("  %s %s" % (label, p))
        print("wrote %d file(s)（%s / %s，%d facts）"
              % (out.written, JSONL_REL, TNT_REL, out.facts))
        if out.logged:
            print("log: +1 -> %s（%d 条，manifest %s，by=%s reason=%s）"
                  % (LOG_REL, out.log_lines, out.manifest_sha256[:19] + "…",
                     out.by, out.reason[:60]))
        else:
            print("log: 未追加（无变化，幂等）—— %s 仍是 %d 条" % (LOG_REL, out.log_lines))
    return EXIT_OK


# ---------------------------------------------------------------- selfcheck
#: 夹具文件（**仓内相对路径**）：故意含空格与中文（locator 原样写入能否被 tnt 接受，
#: 是这层的边界之一）。三棵覆盖根各放至少一份 —— 扩面后的判据必须在夹具里就有判定对象；
#: `docs/报告/` 与 `docs/根.md` 是刻意放的**范围外**对照，用来钉住「边界没有跟着一起放大」。
SELFCHECK_FILES = {
    "docs/事实源/a.md": "# 甲\n\nASCII 内容。\n",
    "docs/事实源/b.json": '{"k": 1}\n',
    "docs/事实源/子目录/中文 名.yaml": "键: 值\n",
    "docs/规范/规则.md": "# 规则\n\n一、正文。\n",
    "docs/记录/流水.md": "# 流水\n\n> 2026-12-12 一条。\n",
    "docs/报告/结论.md": "# 结论\n\n> 夹具：报告不在覆盖范围。\n",
    "docs/根说明.md": "# 根说明\n\n> 夹具：docs 根不在覆盖范围。\n",
}

#: 被排除的子树（会自我改写，纳入就等于让判据天天红）：夹具里要有一份来证明它真被跳过。
SELFCHECK_MACHINE_FILE = "docs/事实源/机器/fixture.md"

#: 自检用的留痕身份：`at` 由 `_now_utc()` 生成（夹具里不判时间，只判结构与链）。
SELFCHECK_BY = "selfcheck"
SELFCHECK_REASON = "夹具初始承诺（自检专用，不入仓）"


def build_fixture(base: str) -> str:
    """在 base 下造最小夹具（三棵树 + 范围外对照 + 排除目录）；返回 base。"""
    for rel, text in SELFCHECK_FILES.items():
        full = _path(base, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        _write_text(full, text)
    machine = _path(base, SELFCHECK_MACHINE_FILE)
    os.makedirs(os.path.dirname(machine), exist_ok=True)
    _write_text(machine, "# 机器记忆（夹具）\n")
    return base


@contextlib.contextmanager
def _no_ambient_identity():
    """把「环境/git 能提供身份」这条通道临时堵死，用于测「身份未知必须 exit 2」。

    自动记账落地后，身份有三个来源：参数、环境、git。要证明「三者都没有时必须失败」，
    就必须把后两条也按住 —— 否则这条自检在配了 `git config user.name` 的机器上会
    直接变成「通过」，而它测的东西一条都没测到。
    """
    saved_env = {name: os.environ.pop(name, None) for name in (ENV_ACTOR, ENV_REASON)}
    saved_fn = globals()["_git_user_name"]
    globals()["_git_user_name"] = lambda *_a, **_k: ""
    try:
        yield
    finally:
        globals()["_git_user_name"] = saved_fn
        for name, value in saved_env.items():
            if value is not None:
                os.environ[name] = value


@contextlib.contextmanager
def _ambient_identity(actor: str, reason: str | None = None):
    """注入宿主那条通道（`TNT_ACTOR` / `TNT_REASON`），退出时还原 —— 自检不许污染进程。"""
    saved = {name: os.environ.get(name) for name in (ENV_ACTOR, ENV_REASON)}
    os.environ[ENV_ACTOR] = actor
    if reason is None:
        os.environ.pop(ENV_REASON, None)
    else:
        os.environ[ENV_REASON] = reason
    try:
        yield
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def _rc(root: str) -> tuple[int, list[Issue]]:
    """与 CLI 同一条路径的退出码计算。"""
    try:
        ev = evaluate(root)
    except EnvError as exc:
        return EXIT_ENV, [Issue("环境错误", "-", str(exc))]
    return (EXIT_DRIFT if ev.failed else EXIT_OK), ev.failed


def _cli(root: str, *argv: str) -> tuple[int, str]:
    """在进程内跑一次 CLI（拿真实退出码），把 stdout/stderr 收进字符串，不污染自检输出。"""
    buf = io.StringIO()
    saved_out, saved_err = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = buf
    try:
        rc = main(["--root", root, *argv])
    finally:
        sys.stdout, sys.stderr = saved_out, saved_err
    return rc, buf.getvalue()


def _patch_byte(root: str, rel: str, index: int, new_byte: bytes) -> None:
    """原地改一个字节（保持大小）—— 最典型的「改了一处没重跑生成器」形态。"""
    path = _path(root, rel)
    data = bytearray(_read_bytes(path))
    if not data:
        raise AssertionError("夹具文件为空：%s" % rel)
    data[index % len(data):index % len(data) + 1] = new_byte
    with io.open(path, "wb") as fh:
        fh.write(bytes(data))


def _log_line_count(root: str) -> int:
    return len(load_log(root)[0])


def _snapshot(root: str, rels: list[str]) -> dict[str, tuple[int, bytes]]:
    """产物快照 `{rel: (mtime_ns, 字节)}`。

    幂等判据必须能看见「文件被碰过、内容没变」这一档：只比字节的话，无条件重写同一份
    内容也会「通过」，而那正是要让 mtime 抖动、把增量动作全唤起来的那个 bug。
    """
    shot: dict[str, tuple[int, bytes]] = {}
    for rel in rels:
        path = _path(root, rel)
        shot[rel] = (os.stat(path).st_mtime_ns, _read_bytes(path))
    return shot


def _log_lines_text(root: str) -> list[str]:
    return load_log(root)[1]


def _change_once(base: str, nth: int) -> None:
    """改一个字节并用合法留痕重生成 —— 造出「第 nth 次被接受的变更」。"""
    _patch_byte(base, "docs/事实源/a.md", 2, bytes([0x41 + (nth % 26)]))
    outcome = write_all(base, by=SELFCHECK_BY, reason="夹具第 %d 次变更" % nth)
    if not outcome.logged:
        raise AssertionError("夹具第 %d 次变更没有记账（change=%s）"
                             % (nth, outcome.change.render()))


def selfcheck() -> int:
    cases: list[tuple[str, bool, str]] = []

    def run_case(name: str, fn) -> None:
        base = tempfile.mkdtemp(prefix="facttokens_")
        try:
            build_fixture(base)
            # 初始承诺必须自己也留痕：否则 clean 例会因为「日志缺失」而红 —— 那是夹具缺件。
            write_all(base, by=SELFCHECK_BY, reason=SELFCHECK_REASON)
            ok, detail = fn(base)
        except Exception as exc:  # noqa: BLE001  夹具自身出错必须响亮，不能算通过
            ok, detail = False, "夹具异常：%r" % (exc,)
        finally:
            shutil.rmtree(base, ignore_errors=True)
        cases.append((name, ok, detail))

    def kinds(issues: list[Issue]) -> list[str]:
        return [i.kind for i in issues]

    def case_clean(base: str):
        rc, issues = _rc(base)
        return rc == EXIT_OK and not issues, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_byte_changed(base: str):
        # 改 a.md 里的一个 ASCII 字符（大小不变）
        _patch_byte(base, "docs/事实源/a.md", 2, b"A")
        rc, issues = _rc(base)
        named = any(i.kind == "字节变" and i.path.endswith("a.md") for i in issues)
        return rc == EXIT_DRIFT and named, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_size_changed(base: str):
        path = _path(base, "docs/事实源/b.json")
        with io.open(path, "ab") as fh:
            fh.write(b"\n")
        rc, issues = _rc(base)
        named = any(i.kind == "大小变" and i.path.endswith("b.json") for i in issues)
        return rc == EXIT_DRIFT and named, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_new_file(base: str):
        _write_text(_path(base, "docs/事实源/新增.md"), "# 新增\n")
        rc, issues = _rc(base)
        named = any(i.kind == "多文件" and i.path.endswith("新增.md") for i in issues)
        return rc == EXIT_DRIFT and named, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_deleted_file(base: str):
        os.remove(_path(base, "docs/事实源/子目录/中文 名.yaml"))
        rc, issues = _rc(base)
        named = any(i.kind == "缺文件" and "中文 名.yaml" in i.path for i in issues)
        return rc == EXIT_DRIFT and named, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_jsonl_short_a_line(base: str):
        # 清单少一行（磁盘没变）—— 必须报「多文件」，不能因为「清单里没有」就当没这回事
        path = _path(base, JSONL_REL)
        lines = _read_text(path).splitlines(True)
        if len(lines) < 3:
            raise AssertionError("清单行数不足：%d" % len(lines))
        _write_text(path, "".join(lines[:-1]))
        rc, issues = _rc(base)
        named = any(i.kind == "多文件" for i in issues)
        stale = any(i.kind == "生成物过期" and i.path == JSONL_REL for i in issues)
        return rc == EXIT_DRIFT and named and stale, \
            "rc=%d issues=%s" % (rc, kinds(issues))

    def case_tnt_stale(base: str):
        # 只改 tnt（jsonl 仍是新的）：半新半旧必须红 —— 只核 jsonl 会漏掉这一档
        path = _path(base, TNT_REL)
        _write_text(path, _read_text(path).replace(TNT_CLAIM, TNT_CLAIM + "x", 1))
        rc, issues = _rc(base)
        named = any(i.path == TNT_REL for i in issues)
        return rc == EXIT_DRIFT and named, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_missing_manifest(base: str):
        os.remove(_path(base, JSONL_REL))
        rc, issues = _rc(base)
        return rc == EXIT_ENV, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_locator_unrepresentable(base: str):
        # 含引号的路径无法进 tnt 字面量 ⇒ exit 3 点名（不许静默跳过）。
        # Windows 的文件系统本身不允许文件名带 `"`，此时这条只能在函数级探针上判 ——
        # 如实标注粒度，不把「函数级验过」冒充成「文件级验过」。
        bad_rel = 'docs/事实源/带"引号.md'
        try:
            _write_text(_path(base, bad_rel), "# x\n")
        except OSError:
            why = _locator_problem(bad_rel)
            return (why is not None and "U+0022" in why), "function-level: %s" % (why,)
        rc, issues = _rc(base)
        named = any('带"引号.md' in i.note for i in issues)
        return rc == EXIT_ENV and named, "rc=%d issues=%s" % (rc, kinds(issues))

    # ---- 留痕（2026-12-12）：七例，覆盖「洗白路径」的六个关键点 -------------------
    def case_write_without_meta(base: str):
        """有变化、且**三条身份通道全空**（参数/环境/git）⇒ exit 2，且一个字节都没写。

        自动记账落地后身份有回退链；本例如不按住环境与 git，在配了 `git config
        user.name` 的机器上会「通过」得莫名其妙 —— 它测的是「三者皆无时必须失败」。
        """
        _patch_byte(base, "docs/事实源/a.md", 2, b"A")
        before = {
            "jsonl": _read_bytes(_path(base, JSONL_REL)),
            "tnt": _read_bytes(_path(base, TNT_REL)),
            "log": _read_bytes(_path(base, LOG_REL)),
        }
        with _no_ambient_identity():
            rc, out = _cli(base, "--write")
        after = {
            "jsonl": _read_bytes(_path(base, JSONL_REL)),
            "tnt": _read_bytes(_path(base, TNT_REL)),
            "log": _read_bytes(_path(base, LOG_REL)),
        }
        ok = rc == EXIT_USAGE and before == after and "--reason" in out
        return ok, "rc=%d 文件未变=%s 提示=%r" % (rc, before == after,
                                                 out.strip().splitlines()[0] if out.strip() else "")

    def case_write_with_meta(base: str):
        """有变化、给了 --by/--reason ⇒ 写盘 + 日志 +1，随后 --check 绿。"""
        before = _log_line_count(base)
        _patch_byte(base, "docs/事实源/a.md", 2, b"A")
        rc, out = _cli(base, "--write", "--by", SELFCHECK_BY, "--reason", "自检：合法留痕")
        after = _log_line_count(base)
        check_rc, check_out = _cli(base, "--check")
        ok = rc == EXIT_OK and after == before + 1 and check_rc == EXIT_OK
        return ok, "write_rc=%d log %d→%d check_rc=%d" % (rc, before, after, check_rc)

    def case_log_reformatted(base: str):
        """只改一行的**排版**（紧凑分隔符）⇒ 仍绿。

        这条钉住 v2 摘要的规范化口径：`entry_sha256` 只看字段值，不看空白 ——
        否则「编辑器重排过一行」会被误报成「条目被改」，误报多了判据就会被绕过。
        """
        _change_once(base, 1)
        lines = _log_lines_text(base)
        obj = json.loads(lines[0])
        lines[0] = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        _write_text(_path(base, LOG_REL), "\n".join(lines) + "\n")
        rc, issues = _rc(base)
        return rc == EXIT_OK and not issues, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_log_chain_broken(base: str):
        """删掉日志中间那一行 ⇒ 链断 ⇒ 红（点名 日志断链）。"""
        _change_once(base, 1)
        _change_once(base, 2)
        lines = _log_lines_text(base)
        if len(lines) < 3:
            raise AssertionError("日志行数不足：%d" % len(lines))
        del lines[1]                           # 删中间行：第 3 行的 prev 立刻对不上第 1 行
        _write_text(_path(base, LOG_REL), "\n".join(lines) + "\n")
        rc, issues = _rc(base)
        named = any(i.kind == "日志断链" for i in issues)
        return rc == EXIT_DRIFT and named, "rc=%d issues=%s" % (rc, kinds(issues))

    # ---- 格式 v2：条目自校验（这两例钉住 v1 的洞）--------------------------------
    def case_log_entry_by_tampered(base: str):
        """改某条的 `by` 字段（格式合法、大小没变）⇒ 红：点名 `entry_sha256 不符`。

        这正是 v1 的洞：v1 只验 `prev` 链 + 末条 manifest，改 `by`/`reason`/`added`…
        不破坏任何判据，`--check` 照样 rc=0。同时断言**链仍成立** ——
        证明拦住它的是条目摘要，而不是碰巧断链。
        """
        _change_once(base, 1)
        lines = _log_lines_text(base)
        obj = json.loads(lines[0])
        obj["by"] = obj["by"] + "-x"           # 'selfcheck' -> 'selfcheck-x'
        lines[0] = json.dumps(obj, ensure_ascii=False)
        _write_text(_path(base, LOG_REL), "\n".join(lines) + "\n")
        rc, issues = _rc(base)
        named = any(i.kind == "条目不完整" and "entry_sha256" in i.note for i in issues)
        chain_intact = not any(i.kind == "日志断链" for i in issues)
        return rc == EXIT_DRIFT and named and chain_intact, \
            "rc=%d issues=%s" % (rc, kinds(issues))

    def case_log_entry_sha_tampered(base: str):
        """改 `entry_sha256` 一个字符（仍形如合法摘要）⇒ 红：条目不完整 + 后继断链。

        两处都要红：改摘要本身让该条对不上重算值，也让下一条的 `prev` 对不上它 ——
        只报一处就会让「改摘要顺手改链」看起来像单个问题。
        """
        _change_once(base, 1)
        lines = _log_lines_text(base)
        obj = json.loads(lines[0])
        digest = obj["entry_sha256"]
        flip = "0" if digest[-1] != "0" else "1"
        obj["entry_sha256"] = digest[:-1] + flip
        lines[0] = json.dumps(obj, ensure_ascii=False)
        _write_text(_path(base, LOG_REL), "\n".join(lines) + "\n")
        rc, issues = _rc(base)
        named = any(i.kind == "条目不完整" and "entry_sha256" in i.note for i in issues)
        chained = any(i.kind == "日志断链" for i in issues)
        return rc == EXIT_DRIFT and named and chained, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_write_no_change_no_args(base: str):
        """无变化跑 --write（无参数）⇒ exit 0 且日志行数不变（幂等，不产生噪音）。"""
        before = _log_line_count(base)
        before_jsonl = _read_bytes(_path(base, JSONL_REL))
        rc, out = _cli(base, "--write")
        after = _log_line_count(base)
        same = _read_bytes(_path(base, JSONL_REL)) == before_jsonl
        ok = rc == EXIT_OK and after == before and same
        return ok, "rc=%d log %d→%d jsonl未变=%s" % (rc, before, after, same)

    # ---- 默认 --write 里两次运行必须**不落盘**（write-if-changed）----------------
    def case_write_if_changed_idempotent(base: str):
        """连跑两次无变化的 `--write`：两份产物的 (mtime_ns, 字节) **完全不变**，日志不增行。

        这是「幂等」的可观测判据本身（`git status --porcelain` 空 + mtime 不动）。
        只判「日志没多一行」不够：无条件重写同样的字节照样会让 mtime 抖动，
        增量同步 / 编辑器 watcher / `make` 会被无意义地唤起。
        同时断言两次都自报 `wrote 0 file(s)` —— 让「没写」是**自己说的**，不是从 mtime 反推的。
        """
        targets = [JSONL_REL, TNT_REL]
        before = _snapshot(base, targets)
        log_before = _log_line_count(base)
        rc1, out1 = _cli(base, "--write")
        mid = _snapshot(base, targets)
        rc2, out2 = _cli(base, "--write")
        after = _snapshot(base, targets)
        log_after = _log_line_count(base)
        stable = before == mid == after
        zero = "wrote 0 file(s)" in out1 and "wrote 0 file(s)" in out2
        ok = rc1 == EXIT_OK and rc2 == EXIT_OK and stable and zero and log_after == log_before
        return ok, "rc=%d/%d mtime+字节不变=%s 自报wrote0=%s log %d→%d" \
            % (rc1, rc2, stable, zero, log_before, log_after)

    # ---- 覆盖面 + 自动记账（2026-12-12）：六例 -----------------------------------
    def _byte_changed_at(base: str, rel: str):
        """把 rel 的第 0 个字节换成 `Z`（大小不变的「改了一处」形态），再判是否点名。"""
        _patch_byte(base, rel, 0, b"Z")
        rc, issues = _rc(base)
        named = any(i.kind == "字节变" and i.path == rel for i in issues)
        return rc == EXIT_DRIFT and named, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_rule_tree_covered(base: str):
        """`docs/规范/` 已进覆盖：改它的一个字节必须点名 `字节变`（扩面的正面例）。"""
        return _byte_changed_at(base, "docs/规范/规则.md")

    def case_record_tree_covered(base: str):
        """`docs/记录/` 已进覆盖：同上（第二棵新树单独验，避免只验了第一棵）。"""
        return _byte_changed_at(base, "docs/记录/流水.md")

    def case_out_of_scope_untouched(base: str):
        """`docs/报告/` 与 `docs/` 根**不在**范围：改它们的字节仍应绿（边界没跟着放大）。"""
        _patch_byte(base, "docs/报告/结论.md", 0, b"Z")
        _patch_byte(base, "docs/根说明.md", 0, b"Z")
        rc, issues = _rc(base)
        return rc == EXIT_OK and not issues, "rc=%d issues=%s" % (rc, kinds(issues))

    def case_machine_dir_excluded(base: str):
        """`机器/` 必须仍被排除：往那里新增文件不改判决，且 `SKIP` 里有它。"""
        _write_text(_path(base, "docs/事实源/机器/新记忆.md"), "# 新记忆（夹具）\n")
        rc, issues = _rc(base)
        skipped = any(path.endswith("机器/") for path, _why in scan(base).excluded)
        return rc == EXIT_OK and not issues and skipped, \
            "rc=%d issues=%s 机器/在SKIP=%s" % (rc, kinds(issues), skipped)

    def case_env_fallback(base: str):
        """宿主只注入 `TNT_ACTOR`（不给 `TNT_REASON`）⇒ 照样记账：by=宿主身份、reason=默认值。"""
        _patch_byte(base, "docs/事实源/a.md", 0, b"Z")
        before = _log_line_count(base)
        with _ambient_identity("session:s-selfcheck", None):
            rc, out = _cli(base, "--write")
        after = _log_line_count(base)
        entries = load_log(base)[0]
        last = entries[-1] if entries else None
        ok = (rc == EXIT_OK and after == before + 1 and last is not None
              and last.by == "session:s-selfcheck" and last.reason == DEFAULT_REASON)
        check_rc, _check_out = _cli(base, "--check")
        return ok and check_rc == EXIT_OK, \
            "write_rc=%d log %d→%d by=%r reason=%r check_rc=%d" \
            % (rc, before, after, last.by if last else None, last.reason if last else None, check_rc)

    def case_cli_beats_env(base: str):
        """显式 `--by/--reason` 优先于环境：宿主注入不能盖掉人的明确署名。"""
        _patch_byte(base, "docs/事实源/a.md", 0, b"Z")
        with _ambient_identity("session:must-not-win", "env:must-not-win"):
            rc, _out = _cli(base, "--write", "--by", "cli-wins", "--reason", "cli 显式优先")
        entries = load_log(base)[0]
        last = entries[-1] if entries else None
        ok = rc == EXIT_OK and last is not None and last.by == "cli-wins" \
            and last.reason == "cli 显式优先"
        return ok, "write_rc=%d by=%r reason=%r" % (
            rc, last.by if last else None, last.reason if last else None)

    run_case("clean", case_clean)
    run_case("byte-changed", case_byte_changed)
    run_case("size-changed", case_size_changed)
    run_case("new-file", case_new_file)
    run_case("deleted-file", case_deleted_file)
    run_case("jsonl-short-a-line", case_jsonl_short_a_line)
    run_case("tnt-stale", case_tnt_stale)
    run_case("missing-manifest", case_missing_manifest)
    run_case("locator-unrepresentable", case_locator_unrepresentable)
    run_case("write-without-meta", case_write_without_meta)
    run_case("write-with-meta", case_write_with_meta)
    run_case("log-reformatted", case_log_reformatted)
    run_case("log-chain-broken", case_log_chain_broken)
    run_case("log-entry-by-tampered", case_log_entry_by_tampered)
    run_case("log-entry-sha-tampered", case_log_entry_sha_tampered)
    run_case("write-no-change-no-args", case_write_no_change_no_args)
    run_case("write-if-changed-idempotent", case_write_if_changed_idempotent)
    run_case("rule-tree-covered", case_rule_tree_covered)
    run_case("record-tree-covered", case_record_tree_covered)
    run_case("out-of-scope-untouched", case_out_of_scope_untouched)
    run_case("machine-dir-excluded", case_machine_dir_excluded)
    run_case("env-fallback", case_env_fallback)
    run_case("cli-beats-env", case_cli_beats_env)

    failed = [(n, d) for n, ok, d in cases if not ok]
    for name, ok, detail in cases:
        print("SELFCHECK %s %s%s" % ("ok  " if ok else "MISS", name,
                                     "" if ok else "  <- " + detail))
    print('SELFCHECK {"cases":%d,"failed":%d}' % (len(cases), len(failed)))
    return EXIT_OK if not failed else EXIT_DRIFT


# ---------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="fact-tokens",
        description="事实层字节承诺生成器（%s 的 path#sha256，排除 机器/）"
                    % " + ".join(COVERED_ROOTS))
    ap.add_argument("--root", default=os.path.abspath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")),
        help="仓根（默认由脚本位置反推）")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="只读核对（默认模式）")
    mode.add_argument("--write", action="store_true",
                      help="重写 jsonl 与 tnt；清单有变化时必须能确定责任人（--by 或 %s）"
                           % ENV_ACTOR)
    mode.add_argument("--selfcheck", action="store_true", help="夹具自证：篡改必红 / 干净必绿")
    ap.add_argument("--by", default=None,
                    help="重生成的责任人；缺省依次回退 %s / git config user.name" % ENV_ACTOR)
    ap.add_argument("--reason", default=None,
                    help="重生成的原因；缺省依次回退 %s / 「%s」" % (ENV_REASON, DEFAULT_REASON))
    ap.add_argument("--json", action="store_true", help="机读输出")
    args = ap.parse_args(argv)

    if args.selfcheck:
        return selfcheck()

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print("ENV ERROR: root 不存在：%s" % root)
        return EXIT_ENV
    if args.write:
        return _do_write(root, args.json, args.by or "", args.reason or "")
    if (args.by or "").strip() or (args.reason or "").strip():
        # `--check` 不产生记录；带了这两个参数说明用户以为在 --write —— 明说，不静默吞掉。
        print("USAGE ERROR: --by/--reason 只用于 --write（--check 只读，不记账）",
              file=sys.stderr)
        return EXIT_USAGE
    return _do_check(root, args.json)


if __name__ == "__main__":
    sys.exit(main())
