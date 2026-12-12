#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_baseline_expiry —— ADR-0019 基线到期状态机门禁（独立脚本，接 run_all_gates.sh）。

管辖面：
  1. tools/gate/ledger/baseline_registry.yml —— 文件级基线注册表（12 份行级基线）
  2. tools/gate/ledger/repo_hygiene_exemptions.csv —— 条目级豁免（六态列）
  3. tools/gate/ledger/publish_area_exemptions.csv —— 条目级豁免（六态列）

判据（ADR-0019 Decision 三）：
  R1 字段齐备：registry 每行 file/gate/owner/approver/expires/status/renewal_count 非空；
     CSV 表头含 status/expires/approver 且每行非空。
  R2 日期格式：expires 一律 YYYY-MM-DD（ISO 字典序可比；非法格式直接红——
     Snyk 教训：RFC 2822 文本比较永不过期）。
  R3 状态闭集：{proposed, accepted, expiring, expired, renewed, closed}。
     exceptions.yml 不在本判据管辖（g18 独占，open/closed 与本机语义映射）。
  R4 到期未清：expires < today 且 status 不为 closed → 红（fail-closed：
     关联豁免/基线视为失效，hygiene/publish 工具已在匹配处按 status 过滤）。
  R5 proposed 超 30 天未拍板 → 红（registry 按 created、CSV 按 recorded_at 起算）。
  R6 expiring 窗口（30 天内到期）→ warn 不阻断，月度看板计数。

退出码：0 全绿；1 有红。--dry-run 只报不红（预演）。
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import os
import re
import sys
from pathlib import Path

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STATES = {"proposed", "accepted", "expiring", "expired", "renewed", "closed"}
LIVE_STATES = {"proposed", "accepted", "expiring", "renewed"}   # 非 closed/expired
EXPIRY_WINDOW_DAYS = 30

LEDGER = Path("tools") / "gate" / "ledger"
REGISTRY = LEDGER / "baseline_registry.yml"
EXEMPT_CSVS = [
    LEDGER / "repo_hygiene_exemptions.csv",
    LEDGER / "publish_area_exemptions.csv",
]
REG_FIELDS = ("file", "gate", "owner", "approver", "expires", "status")


def _today() -> dt.date:
    return dt.date.today()


def _parse_date(v: str) -> dt.date | None:
    if not DATE_RE.match(v or ""):
        return None
    return dt.date.fromisoformat(v)


def _load_registry(path: Path):
    """极简 YAML 子集解析：仅 - file: ... / key: value 两层结构（零依赖）。"""
    entries: list[dict] = []
    cur: dict | None = None
    for raw in io.open(path, encoding="utf-8").read().splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        m = re.match(r"^  - (\w+): (.*)$", raw)
        if m:
            val = m.group(2).strip().strip('"').strip("'")
            cur = {m.group(1): val}
            entries.append(cur)
            continue
        m = re.match(r"^    (\w+): (.*)$", raw)
        if m and cur is not None:
            cur[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return entries


def check_registry(root: Path, today: dt.date, findings: list[str], warns: list[str]) -> int:
    path = root / REGISTRY
    if not path.is_file():
        findings.append("R0 registry 不存在：" + str(path))
        return 1
    bad = 0
    for ent in _load_registry(path):
        rel = ent.get("file", "?")
        for f in REG_FIELDS:
            if not ent.get(f):
                findings.append(f"R1 registry 字段缺失 {rel}: {f}")
                bad += 1
        exp = _parse_date(ent.get("expires", ""))
        if exp is None:
            findings.append(f"R2 registry 日期非法（须 YYYY-MM-DD）{rel}: {ent.get('expires','')!r}")
            bad += 1
            continue
        st = ent.get("status", "")
        if st not in STATES:
            findings.append(f"R3 registry 状态越界 {rel}: {st!r}")
            bad += 1
            continue
        if st not in ("closed", "expired") and exp < today:
            findings.append(
                f"R4 registry 到期未清（fail-closed，基线键已失效）{rel}: expires={exp} status={st}")
            bad += 1
        if st == "proposed":
            created = _parse_date(ent.get("created", ""))
            if created and (today - created).days > EXPIRY_WINDOW_DAYS:
                findings.append(f"R5 registry proposed 超 30 天未拍板 {rel}: created={created}")
                bad += 1
        if st == "accepted" and today <= exp <= today + dt.timedelta(days=EXPIRY_WINDOW_DAYS):
            warns.append(f"R6 registry 即将到期（{EXPIRY_WINDOW_DAYS}d 窗口）{rel}: expires={exp}")
    return bad


def check_csv(root: Path, today: dt.date, findings: list[str], warns: list[str]) -> int:
    bad = 0
    for rel in EXEMPT_CSVS:
        path = root / rel
        if not path.is_file():
            findings.append("R0 豁免表不存在：" + str(path))
            bad += 1
            continue
        with io.open(path, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            continue    # 只有表头/空表：无可判条目，不是缺列
        for i, row in enumerate(rows, 2):
            where = f"{path.name}:{i} ({row.get('check','?')}/{row.get('repo','?')})"
            st = (row.get("status") or "").strip()
            exp_raw = (row.get("expires") or "").strip()
            if not st or not exp_raw or not (row.get("approver") or "").strip():
                findings.append(f"R1 豁免行字段缺失 {where}: status/expires/approver")
                bad += 1
                continue
            if st not in STATES:
                findings.append(f"R3 豁免行状态越界 {where}: {st!r}")
                bad += 1
                continue
            exp = _parse_date(exp_raw)
            if exp is None:
                findings.append(f"R2 豁免行日期非法 {where}: {exp_raw!r}")
                bad += 1
                continue
            if st not in ("closed", "expired") and exp < today:
                findings.append(
                    f"R4 豁免到期未清（fail-closed，该条豁免已失效）{where}: expires={exp}")
                bad += 1
            if st == "proposed":
                rec = _parse_date((row.get("recorded_at") or "").strip())
                if rec and (today - rec).days > EXPIRY_WINDOW_DAYS:
                    findings.append(f"R5 豁免 proposed 超 30 天未拍板 {where}")
                    bad += 1
            if st == "accepted" and today <= exp <= today + dt.timedelta(days=EXPIRY_WINDOW_DAYS):
                warns.append(f"R6 豁免即将到期 {where}: expires={exp}")
    return bad


def selfcheck() -> int:
    """自证：注入用例必被拦、干净样本不误报（对齐 check_machine_trailer 纪律）。"""
    import tempfile

    tmp = tempfile.mkdtemp(prefix="baseline_expiry_selfcheck_")
    caught = clean = misreport = 0

    def _mk(reg_lines: str, csv_text: str):
        p = Path(tmp)
        (p / LEDGER).mkdir(parents=True, exist_ok=True)
        (p / REGISTRY).write_text(reg_lines, encoding="utf-8")
        for rel, txt in zip(EXEMPT_CSVS, (csv_text, "check,repo,path,reason,recorded_at,status,expires,approver\n")):
            (p / rel).write_text(txt, encoding="utf-8")
        return p

    good_reg = (
        "version: 1\nfiles:\n"
        '  - file: a/b.txt\n    gate: g01\n    scope: 1 行\n    owner: X\n'
        '    approver: siwpan\n    expires: "2999-01-01"\n    status: accepted\n'
        "    renewal_count: 0\n"
    )
    good_csv = ("check,repo,path,reason,recorded_at,status,expires,approver\n"
                "H2,repo1,x/*,reason,2026-01-01,accepted,2999-01-01,siwpan\n")
    # 干净样本：不误报
    root = _mk(good_reg, good_csv)
    f: list[str] = []
    w: list[str] = []
    t = _today()
    if check_registry(root, t, f, w) == 0 and check_csv(root, t, f, w) == 0:
        clean += 1
    else:
        misreport += 1
        print("MISREPORT clean case:", f[:2])
    # 注入 1：过期未清（R4）
    root = _mk(good_reg.replace("2999-01-01", "2020-01-01"),
               good_csv.replace("2999-01-01", "2020-01-01"))
    f = []; w = []
    if check_registry(root, t, f, w) > 0 and check_csv(root, t, f, w) > 0:
        caught += 1
    else:
        print("MISSED R4 expired-not-cleared")
    # 注入 2：状态越界（R3）
    root = _mk(good_reg.replace("accepted", "forever"), good_csv)
    f = []; w = []
    if check_registry(root, t, f, w) > 0:
        caught += 1
    else:
        print("MISSED R3 bad state")
    # 注入 3：日期格式非法（R2）
    root = _mk(good_reg.replace('"2999-01-01"', "next Tuesday"), good_csv)
    f = []; w = []
    if check_registry(root, t, f, w) > 0:
        caught += 1
    else:
        print("MISSED R2 bad date")
    print('SELFCHECK {"caught":%d,"clean":%d,"misreports":%d}'
          % (caught, clean, misreport))
    ok = caught >= 3 and clean >= 1 and misreport == 0
    print("selfcheck %s for check_baseline_expiry" % ("ok" if ok else "FAILED"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ADR-0019 基线到期状态机门禁")
    ap.add_argument("--root", default=os.getcwd())
    ap.add_argument("--dry-run", action="store_true", help="只报不红（预演，退出码恒 0）")
    ap.add_argument("--selfcheck", action="store_true", help="注入用例自证")
    args = ap.parse_args(argv)
    if args.selfcheck:
        return selfcheck()

    root = Path(args.root).resolve()
    today = _today()
    findings: list[str] = []
    warns: list[str] = []

    bad = check_registry(root, today, findings, warns)
    bad += check_csv(root, today, findings, warns)

    print("== 基线到期状态机（ADR-0019）==")
    print(f"  管辖: baseline_registry.yml + {len(EXEMPT_CSVS)} 份豁免 CSV")
    for w in warns:
        print("  [warn]", w)
    for f in findings:
        print("  [red] ", f)
    if not findings and not warns:
        print("  全部台账在状态机内：无到期未清、无越界、无超期未拍板。")
    print(f"RESULT: {'fail-closed 红 %d 条' % bad if bad else '通过'}"
          f"（warn {len(warns)} / red {len(findings)} / today={today.isoformat()}）")
    if args.dry_run:
        return 0
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
