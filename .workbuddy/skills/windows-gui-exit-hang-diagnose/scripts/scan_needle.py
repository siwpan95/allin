# -*- coding: utf-8 -*-
"""扫 .venv 下所有文件（含二进制）找指定字节串，定位 can't open file for write ! 来源。"""
import os
import sys

NEEDLE = b"can't open file for write"
# 默认扫当前目录；G 盘等机器特定路径一律由调用方显式传入。
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
MAXSZ = 80 * 1024 * 1024

hits = []
scanned = 0
for dirpath, dirnames, files in os.walk(ROOT):
    for f in files:
        p = os.path.join(dirpath, f)
        try:
            if os.path.getsize(p) > MAXSZ:
                continue
            with open(p, 'rb') as fh:
                data = fh.read()
            scanned += 1
            if NEEDLE in data:
                hits.append(p)
        except Exception:
            pass

print("scanned files:", scanned)
for h in hits:
    print("HIT:", h)
print("scan done, hits =", len(hits))
