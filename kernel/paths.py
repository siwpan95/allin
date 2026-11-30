# -*- coding: utf-8 -*-
"""allin 仓库根与常用路径常量（kernel 包内共用）。"""
from __future__ import annotations

import os

#: allin 仓库根（本文件在 allin/kernel/ 下，上溯两层）
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TOOLS_DIR = os.path.join(ROOT, 'tools')
PLATFORM_DIR = os.path.join(ROOT, 'platform')
#: 治理大脑 2026-11-30 迁入 agent 总入口（全哥定调），preset 实体随之迁到 ../agent/preset。
#: 本仓保留 ``allin preset`` 入口（只读盘点），故此处跨仓解析：本仓有就用本仓
#: （兼容迁出前布局），没有就落到 agent 仓；两处都无时由 preset_service 给可读错误。
PRESET_DIR = os.path.join(ROOT, 'preset')
if not os.path.isdir(PRESET_DIR):
    PRESET_DIR = os.path.normpath(os.path.join(ROOT, '..', 'agent', 'preset'))
DOCS_DIR = os.path.join(ROOT, 'docs')
VENV_PY = os.path.join(ROOT, '.venv', 'Scripts', 'python.exe')
