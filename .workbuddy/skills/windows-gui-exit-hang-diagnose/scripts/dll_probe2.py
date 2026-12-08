# -*- coding: utf-8 -*-
"""修正版：枚举当前进程模块（修复 ctypes 句柄截断）并对每个模块文件搜目标字符串。"""
import ctypes
from ctypes import wintypes

NEEDLE = b"can't open file for write"

from pyglet.gl import GL_TRIANGLES  # noqa: E402

k32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)

k32.GetCurrentProcess.restype = wintypes.HANDLE

psapi.EnumProcessModules.argtypes = [wintypes.HANDLE,
                                     ctypes.POINTER(wintypes.HMODULE),
                                     wintypes.DWORD,
                                     ctypes.POINTER(wintypes.DWORD)]
psapi.EnumProcessModules.restype = wintypes.BOOL
psapi.GetModuleFileNameExW.argtypes = [wintypes.HANDLE, wintypes.HMODULE,
                                       wintypes.LPWSTR, wintypes.DWORD]
psapi.GetModuleFileNameExW.restype = wintypes.DWORD

proc = k32.GetCurrentProcess()
buf = (wintypes.HMODULE * 4096)()
need = wintypes.DWORD(0)
ok = psapi.EnumProcessModules(proc, buf, ctypes.sizeof(buf), ctypes.byref(need))
print('[A] EnumProcessModules ok =', ok, 'err =', ctypes.get_last_error())
n = need.value // ctypes.sizeof(wintypes.HMODULE)
print('[B] TOTAL_MODULES =', n)

mods = []
for i in range(n):
    b = ctypes.create_unicode_buffer(1024)
    r = psapi.GetModuleFileNameExW(proc, buf[i], b, 1024)
    if r:
        mods.append(b.value)

print('[C] module list (non-system marked with *):')
for m in sorted(set(mods), key=str.lower):
    mark = '' if m.lower().startswith(r'c:\windows') else ' *'
    print('   ', m + mark)

print('[D] scanning all loaded module files for needle ...')
hits = 0
for f in sorted(set(mods)):
    try:
        data = open(f, 'rb').read()
    except Exception as e:
        continue
    if NEEDLE in data:
        print('    MOD_HIT:', f)
        hits += 1
print('[D] hits =', hits)
print('[DONE]')
