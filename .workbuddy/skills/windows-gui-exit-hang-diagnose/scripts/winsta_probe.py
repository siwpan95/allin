# -*- coding: utf-8 -*-
"""探测当前进程的窗口站与桌面名称（判断是否交互式 WinSta0\\Default）。"""
import ctypes
from ctypes import wintypes

user32 = ctypes.WinDLL('user32', use_last_error=True)
k32 = ctypes.WinDLL('kernel32', use_last_error=True)

UOI_NAME = 2


def uoi_name(handle):
    buf = ctypes.create_unicode_buffer(512)
    need = wintypes.DWORD()
    ok = user32.GetUserObjectInformationW(handle, UOI_NAME, buf,
                                          ctypes.sizeof(buf),
                                          ctypes.byref(need))
    return buf.value if ok else f'<err {ctypes.get_last_error()}>'


h_winsta = user32.GetProcessWindowStation()
print('winsta  :', uoi_name(h_winsta))

tid = k32.GetCurrentThreadId()
h_desk = user32.GetThreadDesktop(tid)
print('desktop :', uoi_name(h_desk))

# 对比：能否看到交互桌面的窗口（用 GetForegroundWindow 是否可用）
fg = user32.GetForegroundWindow()
print('foreground window handle:', fg)
print('[DONE]')
