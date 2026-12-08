---
name: windows-gui-exit-hang-diagnose
description: 诊断 Windows 上 GUI/OpenGL 程序（pyglet 等）"跑完不退出的进程挂起"，以及 stdout 神秘第三方消息（如 can't open file for write !）。覆盖最小复现压缩、沙箱对照、模块枚举溯源、线程结构对比、窗口站探测。当用户反馈"进程不退出""命令行不返回""测试跑到最后卡住""demo 输出 EXIT_OK 后不退出""奇怪的写文件失败消息"时使用。
agent_created: true
---

# Windows GUI 程序退出挂起 / 神秘消息 诊断

## 适用场景
- GUI 程序（pyglet / OpenGL / 窗口类）在逻辑完成后**进程不退出**，须强杀
- 自动化验收拿不到退出码（`timeout` 报 RC=124）
- stdout 出现来源不明的第三方消息（如 `can't open file for write !`）

## 本机已确认结论（2026-10-08 实测，先看这里，别重复劳动）

### 1. pyglet 窗口程序退出挂起 = 本机系统级现象
- **触发**：任何创建 pyglet 窗口的进程（`visible` 与否、`close` 与否、`app.run()` 与否**均复现**）
- **不触发**：纯逻辑、仅 `import pyglet.gl`（不建窗）
- **已排除**：WorkBuddy 沙箱（非沙箱同样挂）、`dpi_scaling` 选项、残留线程（挂起时线程数=1）、非交互窗口站（实测 WinSta0\Default）
- **机理**：解释器 finalize 之后的 C 层主线程卡死（atexit 已跑完、faulthandler 定时器失效、py-spy 找不到解释器）
- **实操**：跑 3dworld 验收/测试时加 `timeout`，以程序自身输出标记（`EXIT_OK` / `ALL_..._PASSED`）判成功，**不要等它自然退出**

### 2. `can't open file for write !` = 搜狗输入法组件噪音
- 来源：`C:\Program Files (x86)\SogouInput\Components\PicFace\...\PicFace64.dll`（进程加载图形栈即被注入）
- 特征：`\r\r\n` 结尾（C 运行时文本模式输出，非 Python print）；与项目无关，直接忽略

### 3. 3dworld 测试基线
- `python -m tests.run_tests` → 36/36 全过；`python -m tests.test_engine` → 26/26 全过（含真实 GL）
- 两套件均"跑得过、退不出"（属现象 1，非测试失败）

## 诊断流程

### 第 0 步：分诊（逻辑完成 ≠ 进程退出）
```bash
timeout 30 <cmd> > out.log 2>&1; echo "RC=$?"
```
- `RC=124` → 被强杀 = 挂起；对照 `out.log` 里程序自身的完成标记
- `RC=0` → 正常；其它值 → 程序错误码
- ⚠️ 别用 `| tail` 判挂起（管道缓冲会吞输出）；重定向到文件 + `PYTHONUNBUFFERED=1`

### 第 1 步：最小复现压缩
逐成分删减（窗口 → gl 加载 → close → dpi → app.run），确定触发临界点。
本次结论：`pyglet.window.Window(64,64,visible=False)` 创建即触发（连 close 都不需要）。

### 第 2 步：环境对照
- **非沙箱对照**（需用户批准的危险参数）：区分"沙箱产物" vs "真实问题"
- **窗口站**：`scripts/winsta_probe.py`（`WinSta0` + `Default` = 交互桌面，正常）
- **线程结构**：`scripts/enum_threads.py`（1 线程 + 挂起 = 主线程 native 卡死；多线程 = 查线程互锁）

### 第 3 步：消息溯源（stdout 有神秘消息时）
1. 字节特征：`<cmd> 2>&1 | od -c | tail`（`\r\r\n` = C 运行时输出，排除 Python）
2. 全字节扫描（项目 + venv，含二进制）：`scripts/scan_needle.py <root>`
3. 0 命中 → 进程模块枚举 + 对每个模块文件字节扫描：`scripts/dll_probe2.py`
   - **ctypes 陷阱**：必须设 `GetCurrentProcess.restype = wintypes.HANDLE`，否则句柄被截断 → `TOTAL_MODULES=0`
4. 命中即来源（例：SogouInput 的 PicFace64.dll）

### 第 4 步：测试级二分（宽泛"某测试触发"时）
对目标测试文件的 `test_*` 函数**逐个在独立子进程**中运行（子进程退出时才暴露退出阶段消息），检测哪个测试的子进程输出含目标字符串。本次在 3dworld 上把 36 个测试压缩到 8 个命中者，再以"共同加载面"锁定图形栈。

## 工具陷阱（全实测踩过）
- **py-spy 对 finalize 后的挂起进程无效**：报 `Failed to find a python interpreter in the .data section`
- **faulthandler.dump_traceback_later 对退出阶段挂起无效**（不输出）
- **PowerShell 工具本机输出可能丢失** → 换 bash + python/ctypes 实现
- **reg.exe 可能被沙箱黑名单**（BLOCKED BY SECURITY POLICY）→ 勿重试、勿绕道
- **taskkill 在 Git Bash 要双斜杠**：`taskkill //PID <pid> //F`
- **杀任务树会带走子进程**：TaskStop 后台任务后，探针子进程常已随之消失，`taskkill` 报"没有找到进程"属正常

## 收尾纪律
- 探针/挂起进程及时清理（`taskkill //PID <pid> //F` 或 TaskStop）
- 探针脚本留档（本 skill `scripts/` 与工作区），勿删

## 结论定论（2026-10-08 已闭环）
- **用户交互终端：不挂**（用户实测确认，命令 `closed` 后立即返回命令行）→ 日常使用不受影响。
- **WorkBuddy bash 执行环境：挂**（含非沙箱；主线程 native 卡死，见上文证据链）。
  - pyglet 版本相关：**3.0.dev11 门槛更低**——无窗口仅 import 图形栈即挂（3.0: 2/2 挂 vs 2.1.16: 0/2，2026-10-08 同机对照实测）。
  - winpty 对照实验不可行：环境无 conout 句柄（`assertion "conout != INVALID_HANDLE_VALUE" failed`），侧面印证该环境无真实控制台——是否即挂起根因**未定**，勿再猜测。
  - 进一步定位需 native 调试器（procdump/windbg 看主线程 native 栈）或宿主机级排查；**若再遇到，直接按下方实操处理，不要重新做全套实验**。
- 在 WorkBuddy 环境跑本项目窗口类程序/验收时：一律用 `timeout` + 程序输出标记（`EXIT_OK` / `ALL_..._PASSED`）判完成，**不要等它自然退出**。
