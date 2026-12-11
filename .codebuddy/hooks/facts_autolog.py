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
   **任何**失败（JSON 坏、路径怪、生成器 exit 2、超时）都只把原因写 stderr 并 exit 0。
   「钩子报错把人的编辑卡住」比「这次没记账」坏得多。
2. **失败不静默消失**：不记账的后果是 `fact_tokens --check` 下一次红（清单与磁盘不一致、
   或日志末条 manifest 对不上）。红是兜底 —— 真正的损失只是「晚一步记账」，不是「漏账」。
3. **范围与判据同源**：覆盖根从 `tools/fact_tokens.py` 里 **import**，绝不在这里抄一份
   （抄一份就是两处漂移的开始；`机器/` 的排除也随之自动一致）。

## 启用方式（opt-in）

项目级 `.codebuddy/settings.json` 里声明 `PostToolUse` 的 `Write|Edit` 才生效；
不想要就删掉那段 JSON —— 删掉之后一切照旧（人自己跑 `--write` 并填 `--by/--reason`）。
`--selfcheck` 用假 payload 断言三条路径的行为，不依赖任何编辑器、不写仓。
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import sys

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
    任何异常都折成 `(负数 rc, 说明)`，不向外抛（钩子不许崩）。
    """
    env = dict(os.environ)
    env[ENV_ACTOR] = actor
    env[ENV_REASON] = reason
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


def _last_line(text: str) -> str:
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def handle(raw: str, root: str = REPO_ROOT, covered: tuple[str, ...] | None = None,
           excluded: frozenset[str] | None = None,
           regen=None) -> int:
    """处理一次 `PostToolUse`（JSON 文本）；**永远**返回 0（见模块 docstring 约束 1）。"""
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

    rc, out = runner(root, actor, reason)
    if rc != 0:
        warn("自动记账未成功（rc=%s）：%s\n"
             "  —— 不阻塞本次编辑（PostToolUse 无法回滚）。兜底是下一次 "
             "`python tools/fact_tokens.py --check` 会红；届时手工重生成并留痕：\n"
             "  python tools/fact_tokens.py --write --by <你> --reason <为什么>"
             % (rc, _last_line(out) or "（无输出）"))
    return EXIT_OK


# ---------------------------------------------------------------- 自检
def selfcheck() -> int:
    """用**假 payload** 断言四类行为；不依赖编辑器、不写仓、不调真生成器。

    三种 payload 是硬要求（无关路径 / 覆盖路径 / 坏 JSON）；另有四条边界：
    `机器/` 排除、仓外路径、三棵树各通一次、生成器失败时仍 exit 0。
    """
    cases: list[tuple[str, bool, str]] = []
    roots, excluded, _reason_max = spec()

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
        rc = handle(json.dumps({"session_id": "s1", "tool_name": "Write",
                                "tool_input": {"file_path": "README.md"}}), regen=fake)
        return rc == 0 and not calls, "rc=%d calls=%d" % (rc, len(calls))

    def case_covered_path():
        """② 覆盖路径：exit 0 且调用一次，身份/原因就是宿主注入的那两项。"""
        calls, fake = recorder()
        payload = {"session_id": "s-test", "tool_name": "Write",
                   "tool_input": {"file_path": "docs/规范/自检.md"}}
        rc = handle(json.dumps(payload), regen=fake)
        want = (REPO_ROOT, "session:s-test", "auto: Write docs/规范/自检.md")
        return rc == 0 and calls == [want], "rc=%d calls=%s" % (rc, calls)

    def case_bad_json():
        """③ 坏 JSON：exit 0（永不阻塞），且不触碰生成器。"""
        calls, fake = recorder()
        buf = io.StringIO()
        saved = sys.stderr
        sys.stderr = buf
        try:
            rc = handle("{ this is not json", regen=fake)
        finally:
            sys.stderr = saved
        return rc == 0 and not calls and "JSON" in buf.getvalue(), \
            "rc=%d calls=%d stderr=%r" % (rc, len(calls), buf.getvalue().strip()[:60])

    def case_machine_excluded():
        """`机器/` 在覆盖根里但被排除：不记账（与 `--check` 的 SKIP 同口径）。"""
        calls, fake = recorder()
        rc = handle(json.dumps({"session_id": "s2", "tool_name": "Write",
                                "tool_input": {"file_path": "docs/事实源/机器/x.md"}}),
                    regen=fake)
        return rc == 0 and not calls, "rc=%d calls=%d" % (rc, len(calls))

    def case_outside_root():
        """仓外绝对路径：不记账（不能对别人的仓下判断）。"""
        calls, fake = recorder()
        outside = os.path.abspath(os.path.join(REPO_ROOT, "..", "外部.md"))
        rc = handle(json.dumps({"session_id": "s3", "tool_name": "Write",
                                "tool_input": {"file_path": outside}}), regen=fake)
        return rc == 0 and not calls, "rc=%d calls=%d path=%s" % (rc, len(calls), outside)

    def case_all_roots():
        """三棵覆盖根各给一份 payload：三次都要记账（扩面不是只扩了常量）。"""
        calls, fake = recorder()
        rc = 0
        for covered_root in roots:
            rel = "%s/自检.md" % covered_root
            rc = handle(json.dumps({"session_id": "s4", "tool_name": "Edit",
                                    "tool_input": {"file_path": rel}}), regen=fake)
        got = [c[2] for c in calls]
        want = ["auto: Edit %s/自检.md" % r for r in roots]
        return rc == 0 and got == want, "rc=%d got=%s" % (rc, got)

    def case_regen_failure():
        """生成器失败（rc=2）时钩子仍 exit 0，且 stderr 明说兜底是下一次 --check 会红。"""
        calls, fake = fail_recorder()
        buf = io.StringIO()
        saved = sys.stderr
        sys.stderr = buf
        try:
            rc = handle(json.dumps({"session_id": "s5", "tool_name": "Write",
                                    "tool_input": {"file_path": "docs/记录/自检.md"}}),
                        regen=fake)
        finally:
            sys.stderr = saved
        text = buf.getvalue()
        ok = rc == 0 and len(calls) == 1 and "--check" in text and "rc=2" in text
        return ok, "rc=%d calls=%d stderr_has_check=%s" % (rc, len(calls), "--check" in text)

    run_case("irrelevant-path", case_irrelevant_path)
    run_case("covered-path", case_covered_path)
    run_case("bad-json", case_bad_json)
    run_case("machine-excluded", case_machine_excluded)
    run_case("outside-root", case_outside_root)
    run_case("all-covered-roots", case_all_roots)
    run_case("regen-failure-nonblocking", case_regen_failure)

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
    if sys.stdin is None or (hasattr(sys.stdin, "isatty") and sys.stdin.isatty()):
        # 手工运行时 stdin 是终端：读它会挂住终端。静默退出（这不是错误）。
        return EXIT_OK
    try:
        raw = sys.stdin.read()
    except (OSError, UnicodeDecodeError) as exc:
        warn("读 stdin 失败（%r）—— 本次不记账" % (exc,))
        return EXIT_OK
    return handle(raw)


if __name__ == "__main__":
    sys.exit(main())
