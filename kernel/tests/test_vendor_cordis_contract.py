# -*- coding: utf-8 -*-
"""契约测试：vendored cordis（vendor/cordis）的四条语义仍成立。

为什么值得单独钉一遍：`vendor/cordis` 是本仓唯一一份 Python Cordis，
kernel 与将来的任何宿主都靠它。它的 VENDOR.md 只锁了「来源 + commit」，
没锁「行为」——升级/替换时，来源对得上、行为却变了，是最难查的一种。

钉的四条（都是 DSH 文档写明的契约，也是 ADR-0015 决定「借契约」的对象）：

1. **inject 强制**：未声明 `inject` 就取服务，直接 `AttributeError`
   （实测文案：`cannot get property "facts" without inject`）。
2. **Service 占名**：类插件以 `(ctx, config)` 实例化，`Service.__init__(ctx, name)` 占住服务名。
3. **effect 可逆**：`ctx.effect(fn)` 的 fn 在 fiber 卸载时执行。
4. **卸载幂等**：同一 fiber 重复 `dispose()`，dispose 只执行一次。

用标准库 unittest（`scripts/run_all_gates.sh` 以 `unittest discover` 跑本目录，不依赖 pytest）。
异步用 `asyncio.run` 驱动，不需要 pytest-asyncio。
"""
from __future__ import annotations

import asyncio
import io
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "vendor", "cordis", "src"))

from cordis import Context, Service  # noqa: E402


class _Facts(Service):
    """服务插件：占住 `facts` 这个服务名。"""

    def __init__(self, ctx, config=None):        # cordis 以 (ctx, config) 实例化
        super().__init__(ctx, "facts")

    def read(self) -> str:
        return "3 machines"


def _quiet(coro):
    """cordis 出错时会打印 outer stack，测试里不想要这份噪音。"""
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        return asyncio.run(coro)


class VendorCordisContractTest(unittest.TestCase):
    def test_service_provides_name_and_is_readable_after_inject(self):
        seen: list[str] = []

        async def scenario() -> str:
            root = Context()
            await root.plugin(_Facts)

            def consumer(ctx, config):
                # 插件返回值会被当作「可回收副作用」；返回字符串会 TypeError: Invalid effect。
                # 所以取值写进外部变量，函数本身不返回（实测踩到，2026-12-01）。
                seen.append(ctx.facts.read())

            consumer.inject = ["facts"]          # 声明了才能用
            await root.plugin(consumer)
            return root.facts.read()

        self.assertEqual(_quiet(scenario()), "3 machines")
        self.assertEqual(seen, ["3 machines"])

    def test_inject_is_enforced(self):
        """没声明 inject 就取服务必须抛——这条是「依赖显式」纪律的运行时保证。"""
        async def scenario():
            root = Context()
            await root.plugin(_Facts)

            def consumer(ctx, config):
                return ctx.facts                      # 未声明 inject，应抛

            await root.plugin(consumer)

        with self.assertRaises(AttributeError) as cm:
            _quiet(scenario())
        self.assertIn("without inject", str(cm.exception))

    def test_effect_runs_on_dispose_and_only_once(self):
        calls: list[str] = []

        async def scenario():
            root = Context()

            def plugin(ctx, config):
                ctx.effect(lambda: calls.append("disposed"), "probe")

            fiber = await root.plugin(plugin)
            effects = fiber.get_effects()
            await fiber.dispose()
            await fiber.dispose()                     # 幂等：不应再加一次
            return effects

        effects = _quiet(scenario())
        self.assertEqual(effects, [{"label": "probe", "children": []}])
        self.assertEqual(calls, ["disposed"])


if __name__ == "__main__":
    unittest.main()
