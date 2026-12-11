#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""facts_autolog.py —— 事实面「自动记账」宿主钩子（**opt-in，默认不启用**）。

## 它解决的是哪一半

`tools/fact_tokens.py --write` 有变化时必须留下 who/why，否则 exit 2 且一个文件都不写。
判据是对的，但**手工重生成的人不会每次记得填**：第一次认真填，第二次复制上一条，
第三次就 `--no-verify` 了。留痕一旦变成仪式，就没有鉴别力。

所以 who/why 不该由人手打，该由**宿主**（编辑器的 `PostToolUse` 钩子）提供：
- who = `session:<会话 id>`（不是人名 —— 人名靠环境回退 `git config user.name` 补）；
- why = `auto: <工具> <仓内相对路径>`（读日志的人一眼知道「是编辑器改的哪一份」）。

本脚本**只做一件事**：把宿主给的那两个字段搬进 `TNT_ACTOR` / `TNT_REASON`，然后调
`tools/fact_tokens.py --write`。判据一行都没改，`--check` 仍然独立复核整份日志。

## 三条硬约束

1. **永不阻塞编辑**：PostToolUse 发生在写入**之后**，回滚不了任何东西。所以本脚本
   **任何**失败（JSON 坏、路径怪、生成器 exit 2、超时、拿不到锁）都只把原因写 stderr
   并 exit 0。「钩子报错把人的编辑卡住」比「这次没记账」坏得多。
2. **失败不静默消失**：不记账的后果是 `fact_tokens --check` 下一次红（清单与磁盘不一致、
   或日志末条 manifest 对不上）。红是兜底 —— 真正的损失只是「晚一步记账」，不是「漏账」。
3. **范围与判据同源**：覆盖根从 `tools/fact_tokens.py` 里 **import**，绝不在这里抄一份
   （抄一份就是两处漂移的开始；`机器/` 的排除也随之自动一致）。

## 并发与递归（2026-12-12 加固）

钩子是**每个编辑动作各起一个进程**，所以「同时来两次」不是极端情况而是常态：

- **单飞（mutex）**：两个进程同时跑 `--write` 会各自读旧日志、各自追加 = 日志里出现两条
  prev 指向同一个前驱的分叉（`--check` 立刻报「日志断链」），或者两个都读到「无变化」
  而各自写一遍清单。锁就是为了让这类交错**不可能发生**，而不是「发生了再说」。
  - 原子获取：`O_CREAT|O_EXCL`（`open(2)` 的「存在即失败」是内核级原子，不是先查后建）；
  - 陈旧判定：锁里写 `at`，超过 `LOCK_TTL_SEC` 视为上一个持有者已死（钩子自身的
    子进程超时是 25s，TTL 远大于它，正常持锁不可能被误判陈旧）；
  - 接管：`os.replace` 原子替换（先写临时文件再改名，读者要么见旧锁要么见新锁）；
  - 释放：**只有 token 与文件内一致才 unlink** —— 旧持有者醒来时删掉的可能是别人刚建的锁；
  - 身份是 `token`（uuid4），**不是 PID**：PID 会被复用，「pid 相同」既不能证明还是它，
    也不能证明没人接管。PID 只出现在给人看的报错里。
- **递归守卫**：钩子调生成器；生成器若（现在或将来）再触发一次钩子，就是无界递归。
  子进程带 `FACTS_AUTOLOG_IN_PROGRESS=1`，入口看到它立刻退出 —— 环的最便宜解法是
  让第二圈开始就不再发生。守卫**不打印**：那不是错误，打印会让 stderr 变成噪音。

拿不到锁的行为必须**显式**：「有时跑有时不跑还看不出来」是最坏的形态。所以等（有界）
→ 仍拿不到就 **跳过并留痕**：stderr 写明 `skipped: lock held by pid=<pid> since <age>s`，
`--selfcheck` 里有一条断言它真的这么说了。

## 启用方式（opt-in）

项目级 `.codebuddy/settings.json` 里声明 `PostToolUse` 的 `Write|Edit` 才生效；
不想要就删掉那段 JSON —— 删掉之后一切照旧（人自己跑 `--write` 并填 `--by/--reason`）。
`--selfcheck` 用假 payload 断言各条路径的行为，不依赖任何编辑器、不写仓。
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

EXIT_OK = 0

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FACT_TOKENS = os.path.join(REPO_ROOT, "tools", "fact_tokens.py")

#: 生成器的钩子侧超时：必须小于 settings.json 里声明的 30s，否则钩子会被宿主先杀掉。
TIMEOUT_SEC = 25
#: 身份/原因的环境变量名（与 `tools/fact_tokens.py` 同口径，下面两个常量由 import 校正）。
ENV_ACTOR = "TNT_ACTOR"
ENV_REASON = "TNT_REASON"
#: 原因长度上限的兜底值；实际值以 `tools/fact_tokens.py` 的 `TEXT_MAX` 为准。
REASON_MAX = 500

#: 递归守卫的旗标：钩子调生成器时置 1，生成器（或其子进程）再触发钩子时入口即退出。
ENV_IN_PROGRESS = "FACTS_AUTOLOG_IN_PROGRESS"

#: 锁文件（仓内相对路径）。锁是**运行态**，不是承诺 —— 必须入 .gitignore。
LOCK_REL = "facts/.autolog.lock"
#: 持锁上限（秒）：超过即判定持有者已死。远大于生成器超时（25s），正常持锁不会被误判。
LOCK_TTL_SEC = 120
#: 拿不到锁时的等待预算：**有界**。PostToolUse 里多花的每一毫秒都在拖人的编辑。
WAIT_MS = 2000
#: 等待期间的轮询步长。
WAIT_STEP_MS = 100

#: 覆盖口径（延迟加载一次）：`(COVERED_ROOTS, EXCLUDE_DIR_NAMES, TEXT_MAX)`。
_SPEC_CACHE: tuple[tuple[str, ...], frozenset[str], int] | None = None
#: 动态载入生成器时用的模块名（进 `sys.modules`，dataclass 需要）。
_MODULE_NAME = "_facts_autolog_scope"


def spec() -> tuple[tuple[str, ...], frozenset[str], int]:
    """从生成器 import 覆盖口径；读不到就退化成「什么都不覆盖」（= 钩子静默不做事）。

    退化而不是抛错：钩子链路上不允许因为「生成器被改名」而卡住编辑器。退化后行为是
    「不记账」，后果与「钩子没装」相同 —— `--check` 仍是唯一权威。
    """
    global _SPEC_CACHE
    if _SPEC_CACHE is not None:
        return _SPEC_CACHE
    try:
        module_spec = importlib.util.spec_from_file_location(_MODULE_NAME, FACT_TOKENS)
        if module_spec is None or module_spec.loader is None:
            raise ImportError("无法从 %s 载入 spec" % FACT_TOKENS)
        module = importlib.util.module_from_spec(module_spec)
        # 必须先进 sys.modules 再 exec：`fact_tokens` 用了 `@dataclass`，而 dataclasses 会
        # 反查 `sys.modules[cls.__module__]` —— 不在册就 AttributeError（None.__dict__）。
        sys.modules[_MODULE_NAME] = module
        module_spec.loader.exec_module(module)
        roots = tuple(module.COVERED_ROOTS)
        excluded = frozenset(module.EXCLUDE_DIR_NAMES)
        reason_max = int(getattr(module, "TEXT_MAX", REASON_MAX))
    except Exception as exc:  # noqa: BLE001  钩子不许因口径读不到而失败
        warn("读不到覆盖口径（%r）—— 本次不记账" % (exc,))
        _SPEC_CACHE = ((), frozenset(), REASON_MAX)
        return _SPEC_CACHE
    _SPEC_CACHE = (roots, excluded, reason_max)
    return _SPEC_CACHE


def warn(message: str) -> None:
    """写 stderr（宿主会把 stderr 回显给用户）。钩子只允许用这条路说话，绝不改 stdout。"""
    print("[facts_autolog] %s" % message, file=sys.stderr)


def _normcase(path: str) -> str:
    """平台相关的路径比较口径（Windows 大小写不敏感，Linux 敏感）。"""
    return os.path.normcase(path)


def _read_bytes(path: str) -> bytes:
    with io.open(path, "rb") as fh:
        return fh.read()


def covered_relpath(file_path: object, root: str = REPO_ROOT,
                    covered: tuple[str, ...] | None = None,
                    excluded: frozenset[str] | None = None) -> str | None:
    """把宿主给的 `file_path` 归一成仓内相对 POSIX 路径；不在覆盖范围 ⇒ None。

    三类都返回 None（= 静默跳过，钩子不该为无关编辑刷屏）：路径缺失/不是字符串、
    解析到仓外、落在覆盖根之外或落在 `机器/` 这类排除目录里。
    """
    roots, excluded_names, _reason_max = spec() if covered is None else (covered, excluded, REASON_MAX)
    if isinstance(file_path, str):
        raw = file_path.strip()
    else:
        raw = ""
    if not raw:
        return None
    root_abs = os.path.abspath(root)
    full = os.path.abspath(raw if os.path.isabs(raw) else os.path.join(root_abs, raw))
    try:
        rel = os.path.relpath(full, root_abs)
    except ValueError:          # 不同盘符（Windows）
        return None
    if rel == os.pardir or rel.startswith(os.pardir + os.sep) or os.path.isabs(rel):
        return None             # 仓外：与事实面无关
    rel_posix = rel.replace("\\", "/")
    rel_nc = _normcase(rel_posix)
    matched = None
    for covered_root in roots or ():
        prefix = _normcase(covered_root.rstrip("/") + "/")
        if rel_nc.startswith(prefix):
            matched = covered_root
            break
    if matched is None:
        return None
    if excluded_names and any(seg in excluded_names for seg in rel_posix.split("/")):
        return None             # 机器/ 不纳入覆盖（理由见 fact_tokens 的模块 docstring）
    return rel_posix


def regenerate(root: str = REPO_ROOT, actor: str = "", reason: str = "",
               timeout: float = TIMEOUT_SEC) -> tuple[int, str]:
    """调 `tools/fact_tokens.py --write`，身份只走环境变量（不传 `--by/--reason`）。

    刻意不传参数：**这正是要验证的那条路** —— 自动记账靠环境回退，钩子不该比人更特殊。
    子进程带 `FACTS_AUTOLOG_IN_PROGRESS=1`：生成器（及其任何下游）若再触发一次钩子，
    那边入口就会直接返回，环在第二圈断掉。
    任何异常都折成 `(负数 rc, 说明)`，不向外抛（钩子不许崩）。
    """
    env = dict(os.environ)
    env[ENV_ACTOR] = actor
    env[ENV_REASON] = reason
    env[ENV_IN_PROGRESS] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [sys.executable, FACT_TOKENS, "--write", "--root", root]
    try:
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        return -9, "生成器超时（>%ss）" % timeout
    except (OSError, subprocess.SubprocessError) as exc:
        return -1, "生成器无法启动：%r" % (exc,)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


# ---------------------------------------------------------------- 互斥锁
def in_progress() -> bool:
    """递归守卫：本进程（或它的祖先）已经在自动记账链路里了吗？"""
    return os.environ.get(ENV_IN_PROGRESS) == "1"


def lock_path(root: str = REPO_ROOT) -> str:
    """锁文件绝对路径（仓内固定相对位置，跟着 root 走 —— 自检要能在夹具里跑）。"""
    return os.path.join(os.path.abspath(root), LOCK_REL.replace("/", os.sep))


@dataclass(frozen=True)
class Holder:
    """锁文件的内容：谁、什么时候。

    `token` 是**唯一身份**，`pid` 只用于报错时给人看 —— PID 会被复用，「pid 相同」
    既不能证明还是同一个持有者，也不能证明没人接管过。谁写进去的 token 在文件里，
    谁才算持有者。
    """

    token: str
    pid: int
    at: float

    @classmethod
    def fresh(cls) -> "Holder":
        return cls(token=uuid.uuid4().hex, pid=os.getpid(), at=time.time())

    def to_json(self) -> dict:
        return {"token": self.token, "pid": self.pid, "at": self.at}

    def age(self, now: float | None = None) -> float:
        return max(0.0, (now if now is not None else time.time()) - self.at)


def _holder_bytes(holder: Holder) -> bytes:
    return (json.dumps(holder.to_json(), ensure_ascii=False) + "\n").encode("utf-8")


class Lock:
    """`facts/.autolog.lock` 的单飞锁：原子获取 + TTL 接管 + 仅持有者可释放。

    三条设计取舍值得写明：

    1. **原子获取**用 `O_CREAT|O_EXCL`，不是「先 `exists()` 再写」：后者两步之间任何
       进程都能插进来，等于没锁（check-then-act 不是锁）。
    2. **接管用 `os.replace`**（临时文件 → 改名）：读者只会看到「旧锁」或「新锁」，
       不会看到半截 JSON。抢输的一方读回文件发现 token 不是自己的 ⇒ 不算拿到。
    3. **释放校验 token**：旧持有者从长任务醒来时，锁可能已经是别人的了；
       此时 unlink 掉的就是新持有者的锁 —— 于是两个进程同时进临界区，锁形同虚设。
    """

    def __init__(self, path: str, ttl: float = LOCK_TTL_SEC, wait_ms: int = WAIT_MS,
                 step_ms: int = WAIT_STEP_MS) -> None:
        self.path = os.path.abspath(path)
        self.ttl = float(ttl)
        self.wait_ms = int(wait_ms)
        self.step_ms = int(step_ms)
        self.holder: Holder | None = None
        self.blocked_by: Holder | None = None
        self.blocked_age: float = 0.0
        #: 锁文件所在目录都建不出来时记在这里（换成一句可读的跳过原因）。
        self.error: str = ""

    # -- 读 ---------------------------------------------------------------
    def read(self) -> tuple[Holder | None, float]:
        """读锁：`(持有者, 已持有时长秒)`。读不懂 ⇒ `(None, 从 mtime 起算的时长)`。

        读不懂**不能**当成「没人持锁」直接抢：文件存在本身就是「有人正在持锁」的证据
        （`O_EXCL` 建好到 JSON 写完之间有极短窗口）。也不能当成永久锁：用 mtime 算年龄，
        同样走 TTL 判陈旧 —— 否则一行坏 JSON 就能把自动记账永久毒死。
        """
        try:
            stat = os.stat(self.path)
            raw = _read_bytes(self.path)
        except OSError:
            return None, 0.0
        now = time.time()
        try:
            obj = json.loads(raw.decode("utf-8"))
            holder = Holder(token=str(obj["token"]), pid=int(obj["pid"]), at=float(obj["at"]))
        except (ValueError, KeyError, TypeError, UnicodeDecodeError, AttributeError):
            return None, max(0.0, now - stat.st_mtime)
        return holder, holder.age(now)

    # -- 获取 -------------------------------------------------------------
    def _create(self, holder: Holder) -> bool:
        """`O_CREAT|O_EXCL` 建锁：已存在返回 False（不覆盖），建成功即写入自己的 token。

        写完失败（磁盘满 / 半截写）必须把刚建的空壳删掉：留一个读不懂的锁文件会让
        后来的每一个进程都白等一个 TTL —— 一次写失败不该变成两分钟的集体停摆。
        """
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            return False
        except OSError as exc:
            self.error = "锁建不出来（%r）" % (exc,)
            return False
        failed = False
        try:
            os.write(fd, _holder_bytes(holder))
        except OSError as exc:
            self.error = "锁写入失败（%r）" % (exc,)
            failed = True
            try:
                os.unlink(self.path)      # 不留读不懂的空壳
            except OSError:
                pass
        finally:
            os.close(fd)
        return not failed

    def _takeover(self, holder: Holder) -> bool:
        """接管陈旧锁：写临时文件 → `os.replace` 原子改名 → 读回确认 token 是自己的。"""
        if self.error:
            return False
        tmp = "%s.%s.tmp" % (self.path, holder.token)
        try:
            with io.open(tmp, "wb") as fh:
                fh.write(_holder_bytes(holder))
            os.replace(tmp, self.path)
        except OSError as exc:
            self.error = "锁无法接管（%r）" % (exc,)
            try:
                os.unlink(tmp)
            except OSError:
                pass
            return False
        current, _age = self.read()
        return current is not None and current.token == holder.token

    def acquire(self) -> bool:
        """取锁：成功 True；`WAIT_MS` 内拿不到 False（并把占锁者记在 `blocked_by`）。"""
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
        except OSError as exc:
            self.error = "锁目录建不出来（%r）" % (exc,)
            return False
        deadline = time.monotonic() + max(0, self.wait_ms) / 1000.0
        while True:
            holder = Holder.fresh()
            created = self._create(holder)
            if created:
                self.holder = holder
                return True
            if self.error:
                # 建不出来 / 写不进去：明确失败（跳过要留痕），不空转到超时才说话。
                return False
            current, age = self.read()
            if age > self.ttl:
                # 陈旧：上一个持有者已经死了（或锁是坏 JSON 且够久）。接管而不是干等。
                if self._takeover(holder):
                    self.holder = holder
                    return True
                if self.error:
                    return False          # 接管路径本身坏了：同样明确跳过
                current, age = self.read()      # 抢输了：按别人的锁重新计时
            self.blocked_by, self.blocked_age = current, age
            if time.monotonic() >= deadline:
                return False
            time.sleep(max(0.0, self.step_ms) / 1000.0)

    # -- 释放 -------------------------------------------------------------
    def release(self) -> bool:
        """只有 token 与文件内一致才删；返回「有没有真的删掉」。

        不一致 ⇒ 锁已经被别人接管（我可能是个超时醒来的旧持有者）：**绝不删**。
        """
        if self.holder is None:
            return False
        current, _age = self.read()
        if current is None or current.token != self.holder.token:
            self.holder = None
            return False
        try:
            os.unlink(self.path)
        except OSError:
            return False
        self.holder = None
        return True

    def describe_blocker(self) -> str:
        """`skipped:` 之后的那句话 —— 必须能回答「谁占着、占了多久」。"""
        holder, age = self.read()
        if holder is not None:
            return "lock held by pid=%d since %ds" % (holder.pid, int(age))
        if age > 0:
            return "lock held by pid=-1 since %ds（锁文件读不懂）" % int(age)
        return "lock held by pid=-1 since %ds（占用者未写成可读内容）" % int(self.blocked_age)


def _last_line(text: str) -> str:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def handle(raw: str, root: str = REPO_ROOT, covered: tuple[str, ...] | None = None,
           excluded: frozenset[str] | None = None, regen=None,
           lock_path_override: str | None = None, lock_ttl: float = LOCK_TTL_SEC,
           lock_wait_ms: int = WAIT_MS) -> int:
    """处理一次 `PostToolUse`（JSON 文本）；**永远**返回 0（见模块 docstring 约束 1）。"""
    # 递归守卫放在最前面：第二圈连 payload 都不该解析（也就不会有任何输出）。
    if in_progress():
        return EXIT_OK
    runner = regen or regenerate
    if not (raw or "").strip():
        # 宿主没给 payload（空 stdin）：等同于「没有 file_path」，静默退出 —— 这不是错误。
        return EXIT_OK
    try:
        payload = json.loads(raw)
    except (TypeError, ValueError) as exc:
        warn("stdin 不是合法 JSON（%r）—— 本次不记账" % (exc,))
        return EXIT_OK
    if not isinstance(payload, dict):
        warn("stdin 是 JSON 但不是对象（%s）—— 本次不记账" % type(payload).__name__)
        return EXIT_OK

    tool_input = payload.get("tool_input")
    file_path = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    rel = covered_relpath(file_path, root=root, covered=covered, excluded=excluded)
    if rel is None:
        return EXIT_OK            # 与事实面无关的编辑：静默（钩子不是日志收集器）

    roots, _excluded, reason_max = spec() if covered is None else (covered, excluded, REASON_MAX)
    tool_name = str(payload.get("tool_name") or "?")
    session = str(payload.get("session_id") or "?")
    actor = "session:%s" % session
    reason = ("auto: %s %s" % (tool_name, rel))[:reason_max]

    # 临界区：并发两次 --write 会各自读旧日志再各自追加，日志里就出现两条 prev 指向同一
    # 前驱的分叉（--check 立刻红）。拿不到锁就**显式跳过**并留痕，不排队等到把编辑拖死。
    lock = Lock(lock_path_override or lock_path(root), ttl=lock_ttl, wait_ms=lock_wait_ms)
    if not lock.acquire():
        if lock.error:
            warn("skipped: %s —— 本次不记账" % lock.error)
        else:
            warn("skipped: %s（等待 %dms 仍占着）—— 本次不记账，下一次 --check 会对账"
                 % (lock.describe_blocker(), lock_wait_ms))
        return EXIT_OK
    try:
        rc, out = runner(root, actor, reason)
    finally:
        # finally 保证异常路径也释放；`release()` 内部校验 token，旧持有者删不掉新锁。
        lock.release()

    if rc != 0:
        warn("自动记账未成功（rc=%s）：%s\n"
             "  —— 不阻塞本次编辑（PostToolUse 无法回滚）。兜底是下一次 "
             "`python tools/fact_tokens.py --check` 会红；届时手工重生成并留痕：\n"
             "  python tools/fact_tokens.py --write --by <你> --reason <为什么>"
             % (rc, _last_line(out) or "（无输出）"))
    return EXIT_OK


# ---------------------------------------------------------------- 自检
def _capture_stderr(fn):
    """跑 fn()，把 stderr 收进字符串（自检要断言「跳过留痕」到底说了什么）。"""
    buf = io.StringIO()
    saved = sys.stderr
    sys.stderr = buf
    try:
        return fn(), buf.getvalue()
    finally:
        sys.stderr = saved


def selfcheck() -> int:
    """用**假 payload** 断言各条行为；不依赖编辑器、不写仓、不调真生成器。

    原有七例：三种 payload 是硬要求（无关路径 / 覆盖路径 / 坏 JSON）；另有四条边界：
    `机器/` 排除、仓外路径、三棵树各通一次、生成器失败时仍 exit 0。
    2026-12-12 加固新增四例：`lock-held-skip` / `stale-lock-takeover` /
    `recursion-guard` / `owner-only-release` —— 前两条覆盖「拿不到锁时的显式行为」，
    后两条覆盖「不会重入」与「旧持有者删不掉新锁」。

    锁相关的用例都跑在 `tempfile` 夹具目录里（`root=`/`lock_path_override=`），
    **一次都不碰仓里的 `facts/`**：自检不许改变被自检对象的状态。
    """
    cases: list[tuple[str, bool, str]] = []
    roots, excluded, _reason_max = spec()

    # 前七例沿用默认 root（= 仓根，断言里要它），但锁文件指到夹具目录，绝不写仓。
    lock_dir = tempfile.mkdtemp(prefix="facts_autolog_lock_")
    fixture_lock = os.path.join(lock_dir, ".autolog.lock")

    def run_handle(raw: str, **kwargs) -> int:
        kwargs.setdefault("lock_path_override", fixture_lock)
        return handle(raw, **kwargs)

    def recorder() -> tuple[list[tuple[str, str, str]], object]:
        calls: list[tuple[str, str, str]] = []

        def fake(root: str, actor: str, reason: str) -> tuple[int, str]:
            calls.append((root, actor, reason))
            return 0, "wrote 1 file(s)"

        return calls, fake

    def fail_recorder() -> tuple[list[tuple[str, str, str]], object]:
        calls: list[tuple[str, str, str]] = []

        def fake(root: str, actor: str, reason: str) -> tuple[int, str]:
            calls.append((root, actor, reason))
            return 2, "USAGE ERROR: 清单有变化，但没有可用的责任人"

        return calls, fake

    def run_case(name: str, fn) -> None:
        try:
            ok, detail = fn()
        except Exception as exc:  # noqa: BLE001  自检自身出错必须响亮
            ok, detail = False, "自检异常：%r" % (exc,)
        cases.append((name, ok, detail))

    def case_irrelevant_path():
        """① 无关路径（仓根 README）：exit 0 且**不**触碰生成器。"""
        calls, fake = recorder()
        rc = run_handle(json.dumps({"session_id": "s1", "tool_name": "Write",
                                    "tool_input": {"file_path": "README.md"}}), regen=fake)
        return rc == 0 and not calls, "rc=%d calls=%d" % (rc, len(calls))

    def case_covered_path():
        """② 覆盖路径：exit 0 且调用一次，身份/原因就是宿主注入的那两项。"""
        calls, fake = recorder()
        payload = {"session_id": "s-test", "tool_name": "Write",
                   "tool_input": {"file_path": "docs/规范/自检.md"}}
        rc = run_handle(json.dumps(payload), regen=fake)
        want = (REPO_ROOT, "session:s-test", "auto: Write docs/规范/自检.md")
        return rc == 0 and calls == [want], "rc=%d calls=%s" % (rc, calls)

    def case_bad_json():
        """③ 坏 JSON：exit 0（永不阻塞），且不触碰生成器。"""
        calls, fake = recorder()
        rc, err = _capture_stderr(lambda: run_handle("{ this is not json", regen=fake))
        return rc == 0 and not calls and "JSON" in err, \
            "rc=%d calls=%d stderr=%r" % (rc, len(calls), err.strip()[:60])

    def case_machine_excluded():
        """`机器/` 在覆盖根里但被排除：不记账（与 `--check` 的 SKIP 同口径）。"""
        calls, fake = recorder()
        rc = run_handle(json.dumps({"session_id": "s2", "tool_name": "Write",
                                    "tool_input": {"file_path": "docs/事实源/机器/x.md"}}),
                        regen=fake)
        return rc == 0 and not calls, "rc=%d calls=%d" % (rc, len(calls))

    def case_outside_root():
        """仓外绝对路径：不记账（不能对别人的仓下判断）。"""
        calls, fake = recorder()
        outside = os.path.abspath(os.path.join(REPO_ROOT, "..", "外部.md"))
        rc = run_handle(json.dumps({"session_id": "s3", "tool_name": "Write",
                                    "tool_input": {"file_path": outside}}), regen=fake)
        return rc == 0 and not calls, "rc=%d calls=%d path=%s" % (rc, len(calls), outside)

    def case_all_roots():
        """三棵覆盖根各给一份 payload：三次都要记账（扩面不是只扩了常量）。"""
        calls, fake = recorder()
        rc = 0
        for covered_root in roots:
            rel = "%s/自检.md" % covered_root
            rc = run_handle(json.dumps({"session_id": "s4", "tool_name": "Edit",
                                        "tool_input": {"file_path": rel}}), regen=fake)
        got = [c[2] for c in calls]
        want = ["auto: Edit %s/自检.md" % r for r in roots]
        return rc == 0 and got == want, "rc=%d got=%s" % (rc, got)

    def case_regen_failure():
        """生成器失败（rc=2）时钩子仍 exit 0，且 stderr 明说兜底是下一次 --check 会红。"""
        calls, fake = fail_recorder()
        rc, err = _capture_stderr(lambda: run_handle(
            json.dumps({"session_id": "s5", "tool_name": "Write",
                        "tool_input": {"file_path": "docs/记录/自检.md"}}), regen=fake))
        ok = rc == 0 and len(calls) == 1 and "--check" in err and "rc=2" in err
        return ok, "rc=%d calls=%d stderr_has_check=%s" % (rc, len(calls), "--check" in err)

    # ---- 并发 + 递归（2026-12-12 加固）：四例 -----------------------------------
    def _lock_fixture() -> tuple[str, str]:
        """独立夹具：`(base, lock)`。锁用例各用各的目录，互不干扰。"""
        base = tempfile.mkdtemp(prefix="facts_autolog_case_")
        return base, lock_path(base)

    def _write_lock(path: str, holder: dict) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with io.open(path, "wb") as fh:
            fh.write((json.dumps(holder, ensure_ascii=False) + "\n").encode("utf-8"))

    def case_lock_held_skip():
        """预置一把**未过期**的别人的锁 ⇒ 跳过、留痕、不调生成器、不动别人的锁。

        「跳过」必须能被看见：stderr 要点名 pid 和年龄。静默跳过等于「有时跑有时不跑
        还看不出来」—— 那比不跑更坏。
        """
        base, lock_file = _lock_fixture()
        try:
            _write_lock(lock_file, {"token": "other-owner", "pid": 4242, "at": time.time()})
            before = _read_bytes(lock_file)
            calls, fake = recorder()
            rc, err = _capture_stderr(lambda: handle(
                json.dumps({"session_id": "s6", "tool_name": "Write",
                            "tool_input": {"file_path": "docs/规范/自检.md"}}),
                root=base, regen=fake, lock_path_override=lock_file, lock_wait_ms=300))
            untouched = _read_bytes(lock_file) == before
            no_manifest = not os.path.exists(os.path.join(base, "facts", "fact-tokens.jsonl"))
            ok = (rc == 0 and not calls and untouched and no_manifest
                  and "skipped: lock held by pid=4242" in err)
            return ok, "rc=%d calls=%d 锁未动=%s 清单未建=%s stderr=%r" \
                % (rc, len(calls), untouched, no_manifest, err.strip()[:80])
        finally:
            shutil.rmtree(base, ignore_errors=True)

    def case_stale_lock_takeover():
        """预置一把**TTL 过期**的锁 ⇒ 原子接管、成功记账、锁在释放后消失。

        没有这条，上一秒崩掉的进程留下的锁会让自动记账**永久**停摆（每次跳过都被当成
        「有人在跑」），而 stderr 里那行 skipped 看起来还很正常。
        """
        base, lock_file = _lock_fixture()
        try:
            _write_lock(lock_file, {"token": "dead-owner", "pid": 9999,
                                    "at": time.time() - (LOCK_TTL_SEC + 5)})
            calls, fake = recorder()
            rc, err = _capture_stderr(lambda: handle(
                json.dumps({"session_id": "s7", "tool_name": "Write",
                            "tool_input": {"file_path": "docs/记录/自检.md"}}),
                root=base, regen=fake, lock_path_override=lock_file, lock_wait_ms=300))
            took_over = len(calls) == 1
            released = not os.path.exists(lock_file)
            ok = rc == 0 and took_over and released and "skipped" not in err
            return ok, "rc=%d calls=%d 释放后锁已删=%s stderr=%r" \
                % (rc, len(calls), released, err.strip()[:60])
        finally:
            shutil.rmtree(base, ignore_errors=True)

    def case_recursion_guard():
        """`FACTS_AUTOLOG_IN_PROGRESS=1` ⇒ 直接 0、不调生成器、**一个字都不打印**；
        同时断言 `regenerate()` 真的把这个旗标传给了子进程（守卫的两端是一件事）。"""
        calls, fake = recorder()
        saved = os.environ.get(ENV_IN_PROGRESS)
        os.environ[ENV_IN_PROGRESS] = "1"
        try:
            rc, err = _capture_stderr(lambda: run_handle(
                json.dumps({"session_id": "s8", "tool_name": "Write",
                            "tool_input": {"file_path": "docs/规范/自检.md"}}), regen=fake))
        finally:
            if saved is None:
                os.environ.pop(ENV_IN_PROGRESS, None)
            else:
                os.environ[ENV_IN_PROGRESS] = saved
        # 子进程侧：regenerate() 必须把旗标写进 env（否则生成器再触发钩子就成环）。
        seen: dict[str, dict] = {}
        saved_run = subprocess.run

        class _Done:
            returncode = 0
            stdout = "ok"
            stderr = ""

        def fake_run(cmd, **kwargs):  # noqa: ANN001  仅自检用
            seen["env"] = dict(kwargs.get("env") or {})
            return _Done()

        subprocess.run = fake_run
        try:
            sub_rc, _sub_out = regenerate(REPO_ROOT, "session:x", "auto: Write 自检")
        finally:
            subprocess.run = saved_run
        child_flag = seen.get("env", {}).get(ENV_IN_PROGRESS) == "1"
        ok = rc == 0 and not calls and err == "" and sub_rc == 0 and child_flag
        return ok, "rc=%d calls=%d stderr=%r 子进程带旗标=%s" \
            % (rc, len(calls), err.strip()[:40], child_flag)

    def case_owner_only_release():
        """token 不符（锁已被别人接管）⇒ 旧持有者**不删**锁。

        这条堵的是最隐蔽的一种失效：超时醒来的旧持有者把新持有者的锁删掉，于是
        「互斥」变成「有时互斥」—— 而行数、退出码、stderr 全都看起来正常。
        """
        base, lock_file = _lock_fixture()
        try:
            lock = Lock(lock_file)
            acquired = lock.acquire()
            intruder = {"token": "someone-else", "pid": os.getpid(), "at": time.time()}
            _write_lock(lock_file, intruder)
            released = lock.release()
            still_exists = os.path.isfile(lock_file)
            kept = still_exists and json.loads(_read_bytes(lock_file).decode("utf-8"))["token"] \
                == "someone-else"
            ok = acquired and released is False and kept
            return ok, "acquired=%s release返回=%s 别人的锁还在=%s" % (acquired, released, kept)
        finally:
            shutil.rmtree(base, ignore_errors=True)

    try:
        run_case("irrelevant-path", case_irrelevant_path)
        run_case("covered-path", case_covered_path)
        run_case("bad-json", case_bad_json)
        run_case("machine-excluded", case_machine_excluded)
        run_case("outside-root", case_outside_root)
        run_case("all-covered-roots", case_all_roots)
        run_case("regen-failure-nonblocking", case_regen_failure)
        run_case("lock-held-skip", case_lock_held_skip)
        run_case("stale-lock-takeover", case_stale_lock_takeover)
        run_case("recursion-guard", case_recursion_guard)
        run_case("owner-only-release", case_owner_only_release)
    finally:
        shutil.rmtree(lock_dir, ignore_errors=True)

    failed = [(n, d) for n, ok, d in cases if not ok]
    for name, ok, detail in cases:
        print("HOOK SELFCHECK %s %s%s" % ("ok  " if ok else "MISS", name,
                                          "" if ok else "  <- " + detail))
    print('HOOK SELFCHECK {"cases":%d,"failed":%d,"covered_roots":%d,"excluded":%s}'
          % (len(cases), len(failed), len(roots), sorted(excluded)))
    return EXIT_OK if not failed else 1


def main(argv: list[str] | None = None) -> int:
    """stdin 收宿主 payload；`--selfcheck` 只跑自检。返回值永远是 0（除非自检不过）。"""
    args = sys.argv[1:] if argv is None else list(argv)
    if "--selfcheck" in args:
        return selfcheck()
    if in_progress():
        # 递归守卫：本进程是被自动记账链路拉起来的，不再记账（也不打印，这不是错误）。
        return EXIT_OK
    if sys.stdin is None or (hasattr(sys.stdin, "isatty") and sys.stdin.isatty()):
        # 手工运行时 stdin 是终端：读它会挂住终端。静默退出（这不是错误）。
        return EXIT_OK
    try:
        raw = sys.stdin.read()
    except (OSError, UnicodeDecodeError) as exc:
        warn("读 stdin 失败（%r）—— 本次不记账" % (exc,))
        return EXIT_OK
    try:
        return handle(raw)
    except Exception as exc:  # noqa: BLE001  兜底：钩子永远不许把编辑卡住（约束 1 的执行保证）
        warn("钩子内部异常（%r）—— 本次不记账，编辑不受影响；兜底是下一次 --check 会红" % (exc,))
        return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
