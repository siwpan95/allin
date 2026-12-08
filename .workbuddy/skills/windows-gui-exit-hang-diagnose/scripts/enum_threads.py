# -*- coding: utf-8 -*-
"""枚举探针进程的线程数（Toolhelp32Snapshot），对比 hang vs 正常。"""
import ctypes
import os
import sys
from ctypes import wintypes

# PID 文件目录：参数 > 环境变量 > 当前目录。不写死任何机器路径——
# 2026-12-08 清 g01.dead-root：原默认为旧机 C:\Users\psw\...，换机即失效。
TMP = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("WORKBUDDY_TMP", ".")
TH32CS_SNAPTHREAD = 0x00000004


class THREADENTRY32(ctypes.Structure):
    _fields_ = [
        ('dwSize', wintypes.DWORD),
        ('cntUsage', wintypes.DWORD),
        ('th32ThreadID', wintypes.DWORD),
        ('th32OwnerProcessID', wintypes.DWORD),
        ('tpBasePri', ctypes.c_long),
        ('tpDeltaPri', ctypes.c_long),
        ('dwFlags', wintypes.DWORD),
    ]


k32 = ctypes.WinDLL('kernel32', use_last_error=True)
k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
k32.Thread32First.argtypes = [wintypes.HANDLE, ctypes.POINTER(THREADENTRY32)]
k32.Thread32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(THREADENTRY32)]
k32.Process32First.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
k32.CloseHandle.argtypes = [wintypes.HANDLE]


def threads_of(pid):
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    if snap == 0xFFFFFFFFFFFFFFFF:
        return None
    te = THREADENTRY32()
    te.dwSize = ctypes.sizeof(THREADENTRY32)
    out = []
    ok = k32.Thread32First(snap, ctypes.byref(te))
    while ok:
        if te.th32OwnerProcessID == pid:
            out.append(te.th32ThreadID)
        ok = k32.Thread32Next(snap, ctypes.byref(te))
    k32.CloseHandle(snap)
    return out


def alive(pid):
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if h:
        k32.CloseHandle(h)
        return True
    return False


for name in ('p_sleep', 'p_hang'):
    path = TMP + '\\' + name + '.txt'
    try:
        pid = int(open(path).read().strip())
    except Exception as e:
        print(f'{name}: PID file unreadable: {e}')
        continue
    is_alive = alive(pid)
    t = threads_of(pid) if is_alive else None
    n = len(t) if t is not None else '-'
    print(f'{name}: pid={pid} alive={is_alive} threads_count={n}')
    if t:
        print('   tids:', t[:20], '...' if len(t) > 20 else '')
print('[DONE]')
