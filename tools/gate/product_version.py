#!/usr/bin/env python3
"""四仓产品版本 BOM 门禁（SPEC-007）。

两种模式：
  --bump <产品版本>   从四仓**现场**读 commit + 组件版本 + 发行 wheel 哈希，生成 BOM（只增不改）
  默认                校验所有 BOM：版本格式/文件名一致、commit 真实、版本现场一致、四仓齐备、
                      最新 BOM 的 wheel 字段合规

为什么生成与校验同一个脚本：BOM 字段必须机器现场取，手写就会漂移；
同一个读取函数既写又验，才不会出现「生成器写 A、门禁查 B」的两套口径。

wheel_sha256 判据形态裁定（2026-12-01，实证留痕）：同源连建两次 wheel 哈希不同
（pip 构建时间戳未规范化），**「现场重建比对」机制上不成立**。因此：
  - BOM 的 wheel_sha256 是**发行事实记录**（--bump 那一刻构建/持有的发行 wheel）；
  - 门禁弱判据：最新 BOM 三 pip 仓须有 wheel/wheel_sha256（64 hex），allin 为 null；
    本地若存在同名 wheel 产物则哈希必须吻合；
  - 强判据用 --verify-wheels <目录>：对**保留的发行产物**（bundle/wheels、
    Release 附件解包）逐个比哈希——验证的是发布出去的那份，不是重建出来的。

零第三方依赖。退出码：0 全绿 / 1 有违规 / 2 用法错。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]          # allin 仓根
REPOS = ROOT.parent                                 # 发布区根
FACTS = ROOT / "docs" / "事实源"
BOM_PREFIX = "产品版本-"
GATE = "product-version"

EXIT_OK, EXIT_BLOCKING, EXIT_USAGE = 0, 1, 2

COMPONENTS = ("allin", "agent", "govrule", "allin-governance")
# 可 wheel 化的组件（allin 无打包面，wheel 字段恒 null——见项目书 §7.2）
WHEEL_COMPONENTS = ("agent", "govrule", "allin-governance")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def bom_path(version: str) -> Path:
    return FACTS / f"{BOM_PREFIX}{version}.yml"


def list_boms() -> list[Path]:
    return sorted(FACTS.glob(f"{BOM_PREFIX}*.yml"))


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=20)
    if r.returncode != 0:
        raise RuntimeError(f"{repo.name}: git {' '.join(args)} 失败：{(r.stderr or '').strip()[:120]}")
    return r.stdout.strip()


def _read_version_file(repo: Path) -> str:
    """现场读组件版本——每个仓的版本文件不同，按 SPEC-007 §3 口径。"""
    if repo.name == "allin":
        data = json.loads((repo / "package.json").read_text(encoding="utf-8"))
        return str(data["version"])
    if repo.name == "agent":
        text = (repo / "pyproject.toml").read_text(encoding="utf-8")
    elif repo.name == "govrule":
        text = (repo / "govrule" / "_version.py").read_text(encoding="utf-8")
    else:  # allin-governance
        return (repo / "VERSION").read_text(encoding="utf-8").strip().splitlines()[0].strip()
    m = re.search(r'^\s*(?:version|__version__)\s*=\s*["\']([^"\']+)["\']', text, re.M)
    if not m:
        raise RuntimeError(f"{repo.name}: 读不到组件版本")
    return m.group(1)


def _find_tag(repo: Path, commit: str) -> str | None:
    r = subprocess.run(["git", "-C", str(repo), "tag", "--points-at", commit],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=20)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    tags = [t for t in r.stdout.strip().splitlines() if t]
    return tags[0] if tags else None


def _atomic_write_text(path: Path, text: str) -> None:
    """同目录临时文件 + os.replace：失败只留原文件，不留半份 BOM。"""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:  # gov-python: allow (binary I/O; encoding N/A) P3 L-1
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _wheel_fact(repo: Path, version: str) -> tuple[str, str] | None:
    """组件的发行 wheel 事实（文件名, sha256），三线优先级：

    1. **PyPI 实传哈希**（JSON API）——发行事实的第一权威。Trusted Publishing
       CI 通道（2026-12-01 落地）里构建发生在 runner 上，wheel 又不可复现
       （同源两次哈希不同），本地 dist/ 不再必然等于在线事实；账目必须跟在线走。
    2. 本地 dist/ 版本匹配产物（本地上传通道刚构建的那份）。
    3. 现场 pip wheel --no-deps 构建（兜底，产物到 dist_wheel/）。
    """
    dist_name = PYPI_DIST_NAMES.get(repo.name, repo.name)
    pypi = _pypi_wheel_fact(dist_name, version)
    if pypi:
        return pypi
    dist = repo / "dist"
    if dist.is_dir():
        for f in sorted(dist.glob("*.whl")):
            parts = f.name.split("-")
            if len(parts) >= 3 and parts[1] == version:
                return f.name, _sha256(f)
    out = repo / "dist_wheel"
    out.mkdir(exist_ok=True)
    r = subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "-q",
                        "-w", str(out), str(repo)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"{repo.name}: wheel 构建失败：{(r.stderr or '')[-300:]}")
    for f in sorted(out.glob("*.whl")):
        parts = f.name.split("-")
        if len(parts) >= 3 and parts[1] == version:
            return f.name, _sha256(f)
    return None


#: import 仓目录名 → PyPI 发行名（发行名≠包名/目录名，agent 仓于 2026-12-01 改名）
PYPI_DIST_NAMES = {"agent": "siwpan-agent", "govrule": "govrule",
                   "allin-governance": "allin-governance"}


def _pypi_wheel_fact(dist_name: str, version: str) -> tuple[str, str] | None:
    """PyPI JSON API 实传哈希（零第三方依赖，urllib）。网络不可达/版本未上线 → None。"""
    import json as _json
    import urllib.request
    url = f"https://pypi.org/pypi/{dist_name}/{version}/json"
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            data = _json.load(r)
    except (OSError, ValueError):
        return None
    for f in data.get("urls", []):
        fname = f.get("filename", "")
        if fname.endswith(".whl") and len(fname.split("-")) >= 2 and fname.split("-")[1] == version:
            sha = (f.get("digests") or {}).get("sha256")
            if sha:
                return fname, sha
    return None


def collect(repos: Path) -> dict:
    components = {}
    for name in COMPONENTS:
        repo = repos / name
        if not (repo / ".git").exists():
            raise RuntimeError(f"缺仓：{repo}")
        commit = _git(repo, "rev-parse", "HEAD")
        version = _read_version_file(repo)
        wheel: tuple[str, str] | None = None
        if name in WHEEL_COMPONENTS:
            wheel = _wheel_fact(repo, version)
        components[name] = {
            "commit": commit,
            "version": version,
            "tag": _find_tag(repo, commit),
            "wheel": wheel[0] if wheel else None,
            "wheel_sha256": wheel[1] if wheel else None,
        }
    return components


def render(version: str, components: dict, now: str) -> str:
    lines = [
        f"# 产品版本 {version} · BOM（SPEC-007）—— 只增不改，回滚唯一依据",
        "# 字段由 tools/gate/product_version.py --bump 现场生成，禁止手写。",
        f"product_version: {version}",
        f'generated_at: "{now}"',
        "components:",
    ]
    for name in COMPONENTS:
        c = components[name]
        tag = "null" if c["tag"] is None else c["tag"]
        wheel = "null" if c.get("wheel") is None else c["wheel"]
        wsha = "null" if c.get("wheel_sha256") is None else c["wheel_sha256"]
        lines += [
            f"  {name}:",
            f'    commit: "{c["commit"]}"',
            f'    version: "{c["version"]}"',
            f"    tag: {tag}",
            f"    wheel: {wheel}",
            f"    wheel_sha256: {wsha}",
        ]
    return "\n".join(lines) + "\n"


def parse(text: str) -> dict:
    """极简 YAML：只读本脚本写出的固定形态，不认识的键报错。"""
    out: dict = {"components": {}}
    cur: str | None = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip() if raw.lstrip().startswith("#") else raw.rstrip()
        if not line.strip():
            continue
        s, indent = line.strip(), len(line) - len(line.lstrip())
        if "\t" in line[:indent]:
            raise ValueError("BOM 不允许 tab 缩进")
        m = re.fullmatch(r"([\w-]+):\s*(.*)", s)   # 组件名含连字符（allin-governance）
        if not m:
            raise ValueError(f"无法解析：{s!r}")
        k, v = m.group(1), m.group(2).strip()
        v = v.strip('"')
        if indent == 0:
            if k in ("product_version", "generated_at"):
                out[k] = v
            elif k == "components":
                continue
            else:
                raise ValueError(f"未知顶层字段：{k!r}")
        elif indent == 2 and v == "":
            cur = k
            out["components"][cur] = {}
        elif indent == 4 and cur:
            out["components"][cur][k] = None if v == "null" else v
        else:
            raise ValueError(f"意外缩进（{indent}）：{s!r}")
    return out


def _tag_holds_bom(tag: str, bom: Path, allin: Path) -> tuple[bool, str]:
    """产品版本 tag 必须指向**包含该 BOM 文件**的提交（防 BOM 与 tag 脱钩）。"""
    r = subprocess.run(["git", "-C", str(allin), "cat-file", "-e", f"{tag}:docs/事实源/{bom.name}"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    if r.returncode != 0:
        return False, f"tag {tag} 指向的提交树里没有 {bom.name}"
    return True, ""


STUDIO_PREFIX = Path("tnt-lang") / "src" / "tntlang"
STUDIO_NAMES = {"allin-governance": "gates", "cordis-py": "dse", "allin-PKM": "pkm", "SOP": "sop"}


def _resolve_component(repos: Path, name: str) -> tuple[Path | None, bool]:
    """组件仓定位：(路径, 是否已被 tnt 吸收)。

    2026-12-12：六域已并入 tnt-lang/src/tntlang 并从发布区删除，
    它们不再有独立 .git 与 wheel 事实。吸收态只保留"版本文件"这一条可核判据，
    commit/tag 判据不适用（不是放宽，是对象变了）。
    """
    direct = repos / name
    if (direct / ".git").exists():
        return direct, False
    absorbed = repos / STUDIO_PREFIX / STUDIO_NAMES.get(name, name)
    if absorbed.is_dir():
        return absorbed, True
    return None, False


def check(repos: Path) -> tuple[bool, list[str]]:
    boms = list_boms()
    problems: list[str] = []
    # tag 绑定只在真实仓根下判：自测用临时目录，没有 git 上下文
    check_tags = repos.resolve() == REPOS.resolve()
    if not boms:
        return False, ["没有任何 BOM 文件——整体打包无版本可定位（SPEC-007 §4）"]

    # 只有**最新** BOM 与现场比对（2026-12-01 修，SPEC-007 冲突 A）。
    # 「只增不改」+「版本必须与现场一致」两条判据不能同时成立：旧 BOM 永久保留
    # 生成时的组件版本，组件只要发过版，旧 BOM 就与今天现场不一致，且**改环境消不掉**
    # （实测：把 venv 与 requirements 都降回 2.5.24 仍然红 —— 因为 live 读的是对端仓的
    #  pyproject.toml，那是「已发布事实」）。旧 BOM 是历史快照，只校验 commit 真实。
    def _ver_key(v: str) -> tuple:
        return tuple(int(x) for x in v.split("."))
    latest_ver = max((p.name[len(BOM_PREFIX):-len(".yml")] for p in boms), key=_ver_key)

    for p in boms:
        version = p.name[len(BOM_PREFIX):-len(".yml")]
        label = p.name
        if not SEMVER.fullmatch(version):
            problems.append(f"{label}: 文件名产品版本不是 SemVer")
        try:
            data = parse(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            problems.append(f"{label}: 解析失败 {exc}")
            continue
        if data.get("product_version") != version:
            problems.append(f"{label}: product_version={data.get('product_version')!r} 与文件名不一致")
        try:
            _dt.datetime.fromisoformat(data.get("generated_at", ""))
        except ValueError:
            problems.append(f"{label}: generated_at 不是带时区的 ISO 8601")
        comps = data.get("components") or {}
        if tuple(sorted(comps)) != tuple(sorted(COMPONENTS)):
            problems.append(f"{label}: 组件不是四仓齐备（{sorted(comps)}）")
            continue
        for name in COMPONENTS:
            c = comps[name]
            commit, ver = c.get("commit", ""), c.get("version", "")
            if not HEX40.fullmatch(commit):
                problems.append(f"{label}/{name}: commit 不是 40 位 hex")
                continue
            repo, absorbed = _resolve_component(repos, name)
            if repo is None:
                problems.append(f"{label}/{name}: 仓不存在 {repos / name}")
                continue
            if not absorbed:
                r = subprocess.run(["git", "-C", str(repo), "cat-file", "-t", commit],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
                if r.returncode != 0 or r.stdout.strip() != "commit":
                    problems.append(f"{label}/{name}: commit {commit[:8]} 在该仓不存在")
            if version == latest_ver:
                # 仅最新 BOM 要求与现场一致；旧 BOM 是历史快照（见上方 latest_ver 注释）
                try:
                    live = _read_version_file(repo)
                    if live != ver:
                        problems.append(f"{label}/{name}: BOM 版本 {ver} ≠ 现场 {live}")
                except (OSError, ValueError, RuntimeError) as exc:
                    problems.append(f"{label}/{name}: 现场版本读不到：{exc}")
            # wheel 字段判据（2026-12-01）：仅最新 BOM（旧 BOM 早于本字段，属历史快照）。
            # wheel_sha256 是发行事实记录，不是可复算承诺（同源重建哈希不同，见模块 docstring）。
            if version == latest_ver:
                w, ws = c.get("wheel"), c.get("wheel_sha256")
                if name not in WHEEL_COMPONENTS:
                    if w is not None or ws is not None:
                        problems.append(f"{label}/{name}: 无打包面组件不应有 wheel 字段")
                elif not (isinstance(w, str) and w.endswith(".whl")):
                    problems.append(f"{label}/{name}: wheel 字段缺失或不是 .whl 文件名")
                elif not (isinstance(ws, str) and HEX64.fullmatch(ws)):
                    problems.append(f"{label}/{name}: wheel_sha256 缺失或不是 64 位 hex")
                else:
                    # 本地存在同名产物则强比（发行事实可核）；不存在不强求
                    for wf in (repo / "dist" / w, repo / "dist_wheel" / w):
                        if wf.is_file():
                            if _sha256(wf) != ws:
                                problems.append(f"{label}/{name}: 本地 {wf.parent.name}/{w} 哈希与 BOM 不符")
                            break
        if check_tags:
            # 只对**已进入 HEAD 提交树**的 BOM 要求 tag（2026-12-01 修，SPEC-007 冲突 B）。
            # tag `release-v<版本>` 必须锚定「含该 BOM 的提交」，而该提交要先过本门禁
            # → 死锁。刚 --bump 出来的 BOM 尚未提交，此时不可能有 tag，应跳过；
            # 一旦提交（进 HEAD），就必须有锚定它的 tag —— 这样
            # 「提交 → 打 tag → 复跑」是单向可完成的。
            # 判据用 `cat-file -e HEAD:<path>` 而**不是** `ls-files`：后者在 `git add`
            # 之后就会成功（文件已进索引），但那时还没提交、不可能有 tag（2026-12-01 踩到）。
            tracked = True
            try:
                rel = p.resolve().relative_to((repos / "allin").resolve()).as_posix()
                r2 = subprocess.run(
                    ["git", "-C", str(repos / "allin"), "cat-file", "-e", f"HEAD:{rel}"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
                tracked = r2.returncode == 0
            except (ValueError, OSError, subprocess.SubprocessError):
                tracked = True  # 判不清就按「已进 HEAD」处理，宁可要求 tag 也不放过
            if not tracked:
                continue  # 尚未提交：正在准备发布，tag 尚不存在属正常
            ok_tag, why = _tag_holds_bom(f"release-v{version}", p, repos / "allin")
            if not ok_tag:
                problems.append(f"{label}: {why}（产品版本 tag 必须锚定含该 BOM 的提交）")
    return not problems, problems


def resolve(version: str, repos: Path) -> int:
    """产品版本 → 四仓定位：打印快照内容与可直接执行的回滚命令（只读）。"""
    p = bom_path(version)
    if not p.is_file():
        print(f"没有产品版本 {version} 的 BOM（{p}）", file=sys.stderr)
        return EXIT_BLOCKING
    try:
        data = parse(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"BOM 解析失败：{exc}", file=sys.stderr)
        return EXIT_BLOCKING
    comps = data.get("components") or {}
    print(f"产品版本 {version}（生成于 {data.get('generated_at', '-')}）")
    print(f"{'组件':<18}{'版本':<12}{'tag':<14}commit")
    for name in COMPONENTS:
        c = comps.get(name) or {}
        print(f"{name:<18}{c.get('version','-'):<12}{str(c.get('tag') or '-'):<14}{c.get('commit','-')}")
    print("\n# 回滚到该产品版本（逐仓执行，先确认工作区干净）：")
    for name in COMPONENTS:
        c = comps.get(name) or {}
        commit = c.get("commit", "")
        if commit:
            print(f"git -C {repos / name} checkout --detach {commit}")
    print("\n# 核对：checkout 后各仓组件版本应等于上表；不一致说明快照被改过。")
    return EXIT_OK


def verify_wheels(artdir: Path) -> int:
    """强判据：对**保留的发行产物**目录（bundle/wheels、Release 附件解包）
    逐个比哈希。验证的是发布出去的那份，不是重建出来的。"""
    boms = list_boms()
    if not boms:
        print("没有 BOM，无从核对", file=sys.stderr)
        return EXIT_BLOCKING
    latest = max(boms, key=lambda p: tuple(int(x) for x in p.stem[len(BOM_PREFIX):].split(".")))
    try:
        data = parse(latest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"BOM 解析失败：{exc}", file=sys.stderr)
        return EXIT_BLOCKING
    comps = data.get("components") or {}
    problems: list[str] = []
    for name in WHEEL_COMPONENTS:
        c = comps.get(name) or {}
        w, ws = c.get("wheel"), c.get("wheel_sha256")
        if not w or not ws:
            problems.append(f"{name}: BOM 缺 wheel 事实（先 --bump 重新生成）")
            continue
        f = artdir / w
        if not f.is_file():
            problems.append(f"{name}: {w} 不在 {artdir}")
            continue
        got = _sha256(f)
        if got != ws:
            problems.append(f"{name}: {w} 哈希不符（BOM {ws[:12]}… vs 产物 {got[:12]}…）")
        else:
            print(f"[OK] {name}: {w} 哈希与 BOM 一致")
    if problems:
        for q in problems:
            print(f"[product-version] {q}", file=sys.stderr)
        print(f"== verify-wheels: FAIL（{len(problems)} 处）")
        return EXIT_BLOCKING
    print(f"== verify-wheels: PASS（{latest.name} vs {artdir}）")
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="product-version", description="四仓产品版本 BOM 门禁")
    ap.add_argument("--bump", metavar="VERSION", help="从四仓现场生成新 BOM（只增不改）")
    ap.add_argument("--resolve", metavar="VERSION", help="产品版本 → 四仓定位与回滚命令（只读）")
    ap.add_argument("--verify-wheels", metavar="DIR", type=Path,
                    help="强判据：发行产物目录（bundle/wheels、附件解包）逐个比哈希")
    ap.add_argument("--repos", type=Path, default=REPOS, help="发布区根（默认仓的父目录）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selfcheck", action="store_true", help="夹具自测：篡改 BOM 必须判红")
    args = ap.parse_args(argv)

    if args.selfcheck:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            ok0, p0 = check(t)                       # 空目录必须红
            if ok0 or not p0:
                print("[FAIL] 空 BOM 未判红（零 BOM 不能当通过）")
                return EXIT_BLOCKING
            # 造一份假 BOM：commit 伪造 + 版本不符
            fake_bom = (
                'product_version: 9.9.9\ngenerated_at: "2026-11-30T00:00:00+08:00"\n'
                'components:\n  allin:\n    commit: "' + "0" * 40 + '"\n'
                '    version: "0.0.0"\n    tag: null\n'
                '  agent:\n    commit: "' + "0" * 40 + '"\n'
                '    version: "0.0.0"\n    tag: null\n'
                '  govrule:\n    commit: "' + "0" * 40 + '"\n'
                '    version: "0.0.0"\n    tag: null\n'
                '  allin-governance:\n    commit: "' + "0" * 40 + '"\n'
                '    version: "0.0.0"\n    tag: null\n')
            (t / f"{BOM_PREFIX}9.9.9.yml").write_text(fake_bom, encoding="utf-8")
            ok1, p1 = check(t)
            if ok1 or len(p1) < 4:
                print(f"[FAIL] 伪造 BOM 未判红（只报 {len(p1)} 处）")
                return EXIT_BLOCKING
        print(f"[OK] product-version selfcheck: 空 BOM 判红、伪造 BOM 判红（{len(p1)} 处）")
        return EXIT_OK

    if args.resolve:
        return resolve(args.resolve, args.repos)

    if args.verify_wheels:
        if not args.verify_wheels.is_dir():
            print(f"目录不存在：{args.verify_wheels}", file=sys.stderr)
            return EXIT_USAGE
        return verify_wheels(args.verify_wheels)

    if args.bump:
        if not SEMVER.fullmatch(args.bump):
            print(f"产品版本必须是 SemVer（X.Y.Z）：{args.bump!r}", file=sys.stderr)
            return EXIT_USAGE
        out = bom_path(args.bump)
        if out.exists():
            print(f"BOM 已存在且只增不改：{out}", file=sys.stderr)
            return EXIT_USAGE
        # 版本号占用检查：产品版本 tag 已存在 ⇒ 该版本号已被别人用过。
        # 2026-12-01 实测踩过：两台机器**同时** bump 到 1.0.8，本机那一份推上去覆盖了
        # 远端那一份，而 tag release-v1.0.8 锚定的是远端的提交 ⇒
        # 「tag 指向的提交树里没有该 BOM」判红，且两边各写一份同名 BOM，谁也不认谁的。
        # ⇒ 已被占用就换号，别硬写。
        #
        # ① **先同步远端 tag**：本地 tag 可能落后 —— 只查本地会漏掉「别的机器刚打过 tag」
        #    （2026-12-01 撞车时本机就没那个 tag，是 fetch --tags 之后才看到的）。
        allin = args.repos / "allin"
        try:
            subprocess.run(["git", "-C", str(allin), "fetch", "--tags", "--quiet"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        except (OSError, subprocess.SubprocessError):
            pass                                  # 离线时降级为「只查本地」，不阻断 bump
        tag_name = f"release-v{args.bump}"
        try:
            existing = subprocess.run(
                ["git", "-C", str(allin), "tag", "-l", tag_name],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            existing = ""
        if existing:
            print(f"版本号已被占用：tag {tag_name} 已存在（多半是另一台机器刚 bump 过）。"
                  f"请换一个产品版本号再 bump —— 同名两份 BOM 会让 tag 与 BOM 脱钩。",
                  file=sys.stderr)
            return EXIT_USAGE

        # ② **远端同名 BOM**：比 tag 更早出现 —— 别的机器可能已经推了 BOM、还没打 tag。
        #    2026-12-01 的真实撞车正是这种：远端 5c037ed 先推了 1.0.8.yml，tag 随后才打。
        bom_rel = f"docs/事实源/产品版本-{args.bump}.yml"
        for ref in ("@{upstream}", "origin/master"):
            try:
                r = subprocess.run(["git", "-C", str(allin), "ls-tree", "--name-only",
                                    ref, bom_rel],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
                if r.returncode == 0 and bom_rel in r.stdout:
                    print(f"版本号已被占用：远端 {ref} 已有 {bom_rel}（tag 可能还没打）。"
                          f"请换一个产品版本号再 bump —— 同名两份 BOM 会互相覆盖。",
                          file=sys.stderr)
                    return EXIT_USAGE
            except (OSError, subprocess.SubprocessError):
                pass
        try:
            comps = collect(args.repos)
        except (RuntimeError, OSError, ValueError) as exc:
            print(f"现场采集失败：{exc}", file=sys.stderr)
            return EXIT_USAGE
        now = _dt.datetime.now().astimezone().isoformat(timespec="seconds")
        out.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write_text(out, render(args.bump, comps, now))
        print(f"[OK] 已生成 {out}（四仓现场 commit + 版本）")

        # 生成后**立刻**登记进 INDEX.md 并同步自述份数。
        # 2026-12-01 实测：只生成不登记 ⇒ g15 的 D1（未登记）+ D8（自述份数不符）必红，
        # 手工补过四轮（1.0.4/1.0.5/1.0.6 → 1.0.7/1.0.8），每轮都是「插一行 + 改两个数字」。
        # 2026-12-02：失败必须回退新 BOM——半份交付比没有交付更危险（tag 会锚定半成品）。
        try:
            import version_surface
        except ImportError as exc:
            out.unlink(missing_ok=True)
            print(f"[FAIL] 找不到 version_surface，BOM 已回退，禁止留下未登记半成品：{exc}",
                  file=sys.stderr)
            return EXIT_USAGE
        try:
            def _ver_key(v: str) -> tuple:
                return tuple(int(x) for x in v.split("."))
            older = sorted((p for p in list_boms() if p != out),
                           key=lambda p: _ver_key(p.name[len(BOM_PREFIX):-len(".yml")]))
            prev = (parse(older[-1].read_text(encoding="utf-8")).get("components", {})
                    if older else None)
            for line in version_surface.register_bom_in_index(
                    args.bump, comps, docs=FACTS.parent, date=now[:10], prev=prev,
                    generated_at=now):
                print(f"[OK] INDEX 已同步：{line}")
        except (OSError, RuntimeError, ValueError) as exc:
            out.unlink(missing_ok=True)
            print(f"[FAIL] INDEX 登记失败，BOM 已回退（不许留下未登记半成品）：{exc}",
                  file=sys.stderr)
            return EXIT_USAGE
        return EXIT_OK

    ok, problems = check(args.repos)
    if args.json:
        print(json.dumps({"gate": GATE, "ok": ok, "problems": problems}, ensure_ascii=False))
    else:
        for q in problems:
            print(f"[{GATE}] {q}")
        print(f"== {GATE}: {'PASS' if ok else 'FAIL'}（{len(list_boms())} 个 BOM，"
              f"{len(problems)} 处问题）")
    return EXIT_OK if ok else EXIT_BLOCKING


if __name__ == "__main__":
    raise SystemExit(main())
