# -*- coding: utf-8 -*-
"""allin 统一命令行接口 —— cordis 内核 boot 后按子命令调度四大支柱服务。

用法（经 venv 的 python 运行，见 allin.bat）：
  allin tools gitee-release -- status --name guji_puller
  allin tools credential gitee get
  allin tools skills
  allin docs portfolio [--apply]
  allin platform check-repos
  allin preset list
  allin preset show <name>
  allin status [--json] [--strict]
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# 与治理门禁同一套退出码词汇：0 干净 / 1 finding / 2 用法错 / 3 环境错。
EXIT_OK, EXIT_BLOCKING, EXIT_USAGE, EXIT_ENV = 0, 1, 2, 3

from kernel.tree import mount_tree, WANT_ALL, config_path, ALLIN_CONFIG  # noqa: E402


def _configure_stdio() -> None:
    """强制 UTF-8 输出，与治理门禁 govlib.configure_stdio() 同一口径。

    为什么不靠系统默认：PowerShell 7.4+ 按 UTF-8 解码子进程输出，而 Python 在
    cp936 控制台下会写 GBK 字节 ⇒ `allin --help` 的中文全变乱码。门禁侧早已统一
    强制 UTF-8，CLI 作为同一仓的前门也照此办理（2026-10-26 实测）。
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, 'reconfigure', None)
        if reconfigure is not None:
            reconfigure(encoding='utf-8', errors='replace', newline='\n')


async def _boot():
    return await mount_tree(config_path(ALLIN_CONFIG), want=WANT_ALL)


def _exit_code(rc):
    """把服务返回值归一为进程退出码。

    约定（2026-11-10 深度审计 H-4 后明确）：服务方法「正常执行完且无退出码」
    返回 ``None`` ⇒ 0；子进程结果取 ``returncode``；显式整数原样透传。
    **「未命中的子命令分支」不走这里** —— dispatch 末尾现在显式返回 EXIT_USAGE，
    不再把「什么都没做」伪装成一次成功的 None。
    """
    if isinstance(rc, int):
        return rc
    if hasattr(rc, 'returncode'):
        return rc.returncode
    return 0


def dispatch(args) -> object:
    ctx = asyncio.run(_boot())
    if args.domain == 'tools':
        svc = ctx.tools
        parts = [a for a in args.args if a != '--']
        if not parts:
            print('用法: allin tools <gitee-release|github-release|github-sync|credential|venv-audit|shared-env|skills> ...')
            return 1
        tool = parts[0]
        rest = parts[1:]
        if tool == 'gitee-release':
            return svc.gitee_release(rest)
        if tool == 'github-release':
            return svc.github_release(rest)
        if tool == 'github-sync':
            return svc.github_sync(rest)
        if tool == 'credential':
            name = rest[0] if rest else 'gitee'
            action = rest[1] if len(rest) > 1 else 'get'
            return svc.credential(name, action)
        if tool == 'venv-audit':
            return svc.venv_audit(rest)
        if tool == 'shared-env':
            return svc.shared_env(rest)
        if tool == 'auto-flow':
            return svc.auto_flow(rest)
        if tool == 'skills':
            return svc.skills()
        print(f'未知工具: {tool}')
        return 2
    if args.domain == 'docs':
        svc = ctx.docs
        if args.action == 'portfolio':
            return svc.portfolio(apply=args.apply)
        if args.action == 'aliases':
            return svc.aliases()
        if args.action == 'index':
            return svc.index()
        if args.action == 'backlinks':
            return svc.backlinks(getattr(args, 'target', None), hub=args.hub,
                                 as_json=args.json, limit=args.limit)
        if args.action == 'audit-check':
            docs = [a for a in (getattr(args, 'docs', None) or []) if a != '--']
            return svc.audit_check(docs=docs, as_json=getattr(args, 'json', False),
                                   quiet=getattr(args, 'quiet', False))
    if args.domain == 'platform':
        svc = ctx.platform
        if args.action == 'check-repos':
            return svc.check_repos()
        if args.action == 'registry-count':
            return svc.registry_count()
    if args.domain == 'preset':
        svc = ctx.preset
        if args.action == 'list':
            return svc.list()
        if args.action == 'show':
            return svc.show(args.name)
        if args.action == 'apply':
            result = svc.apply(args.name, dry_run=not args.yes)
            # WJ-01：apply 返回结构化结果；真实落地未实现（dry_run=False）时
            # ok=False ⇒ 映射非零退出（2），避免「--yes 零动作」假绿；dry-run 成功 ⇒ 0。
            if isinstance(result, dict):
                return 0 if result.get('ok') else 2
            return 0
    if args.domain == 'status':
        return ctx.status.summary(as_json=args.json, strict=args.strict)
    # 2026-11-10 深度审计 H-4：此前这里是 `return None`，经 _exit_code 映射为 0 ——
    # 「CLI 路由缺了一条分支、什么都没做」被编码成「成功」。CI / agent 无法区分
    # 「列出了 0 个」与「分支根本没命中」。改为显式用法错 + 可读诊断，fail-closed。
    print(
        f'allin: 未命中的子命令分支：domain={args.domain!r} '
        f'action={getattr(args, "action", None)!r}（CLI 路由缺失，拒绝把「什么都没做」映射为成功）',
        file=sys.stderr,
    )
    return EXIT_USAGE


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog='allin', description='allin 统一调度 CLI（cordis 内核）')
    sub = parser.add_subparsers(dest='domain', required=True)

    p_tools = sub.add_parser('tools', help='工具调度（gitee_release.py / 凭据脚本 / venv 安全巡检 / 全流程推进 / 技能）')
    p_tools.add_argument('args', nargs=argparse.REMAINDER,
                         help='工具名 + 透传参数，如 gitee-release --name X status / credential gitee get '
                              '/ venv-audit scan <目录> / shared-env plan --env X / auto-flow [--quick] / skills')

    p_docs = sub.add_parser('docs', help='文档构建/索引')
    ds = p_docs.add_subparsers(dest='action', required=True)
    ds_pf = ds.add_parser('portfolio')
    ds_pf.add_argument('--apply', action='store_true')
    ds.add_parser('aliases')
    ds.add_parser('index')
    ds_bl = ds.add_parser('backlinks', help='反向链接/影响面：谁引用了我（纯查询、不写盘）')
    ds_bl.add_argument('target', nargs='?', help='文档路径或名称片段，如 SPEC-001')
    ds_bl.add_argument('--hub', action='store_true', help='输出全图被引排行')
    ds_bl.add_argument('--json', action='store_true', help='机读输出')
    ds_bl.add_argument('--limit', type=int, default=30)
    ds_ac = ds.add_parser('audit-check', help='审计/报告类文档错漏自动检查（E1 证据锚点 / E2 章节 / E3 排序 / E4 无源 / E6 口径 / E7 疑点）')
    ds_ac.add_argument('docs', nargs='*', help='待检文档路径（相对仓根）；省略则检查 docs/记录/审计/ 下全部')
    ds_ac.add_argument('--json', action='store_true', help='机器可读输出')
    ds_ac.add_argument('--quiet', action='store_true', help='只输出结论，不展开基线明细')

    p_plat = sub.add_parser('platform', help='platform 治理/门禁')
    pl = p_plat.add_subparsers(dest='action', required=True)
    pl.add_parser('check-repos')
    pl.add_parser('registry-count')

    p_pre = sub.add_parser('preset', help='治理模式组合包')
    pr = p_pre.add_subparsers(dest='action', required=True)
    pr_l = pr.add_parser('list')
    pr_s = pr.add_parser('show')
    pr_s.add_argument('name')
    pr_a = pr.add_parser('apply')
    pr_a.add_argument('name')
    pr_a.add_argument('--yes', action='store_true')

    p_stat = sub.add_parser('status', help='三面贯通只读状态汇总（纯文件事实源，不依赖网络）')
    p_stat.add_argument('--json', action='store_true', help='输出机器可读 JSON（供 smoke:e2e 断言）')
    p_stat.add_argument('--strict', action='store_true',
                        help='数据源损坏时退出码升级为 2（缺省损坏=1、缺失=0 降级；fail-loud 供机器消费方）')
    return parser


def main() -> int:
    _configure_stdio()
    args = build_parser().parse_args()
    try:
        rc = dispatch(args)
    except (AttributeError, FileNotFoundError, ImportError, RuntimeError, ValueError) as exc:
        # 2026-11-08 深度审核：_boot / 服务方法的异常此前全部裸 traceback，
        # 机器消费方无法区分故障类型。统一为可读诊断 + 环境错误码。
        print(f'allin: 命令执行失败：{exc.__class__.__name__}: {exc}', file=sys.stderr)
        return 3
    return _exit_code(rc)


if __name__ == '__main__':
    sys.exit(main())
