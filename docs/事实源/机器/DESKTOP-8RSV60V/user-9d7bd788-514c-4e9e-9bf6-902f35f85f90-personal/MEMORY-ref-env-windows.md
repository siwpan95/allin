# ref-env-windows（扩展卷 · 沙箱 / 工具链 / Git / 磁盘 / pnpm 陷阱全表）
> 触发：shell 行为异常、进程/任务挂起、Git 凭据/推送卡住、临时目录清理、symlink/pnpm 链路、无人值守任务设计。核心卷见 MEMORY.md。2026-12-07 整理。

## Bash / shell（Git Bash 2.55.0）
- **反斜杠会被吞**：`printf '%s\n' "G:\\repos"` 实际输出 `G:/repos`（MSYS 路径转写）；`\s` 等被破坏致正则静默零命中。→ 含 Windows 路径/正则的检索走脚本文件（Write 后 python/bash 执行）；零命中≠不存在，加阳性对照（先筛一条已知命中）。
- **反引号命令替换**：`python -c "...@`XXX`..."` 会把 `XXX` 当命令执行、吞掉内容且"自报成功"。→ 中文正文/含反引号内容一律 Write/Edit 工具或脚本文件写盘，写完必须回读（2026-12-07 三犯教训）。
- MSYS 路径改写：`taskkill /F /T /PID` 被改成 `C:/Program Files/Git/F/T/...` → 前缀 `MSYS_NO_PATHCONV=1`；robocopy 同理 + `/MT:16`。
- `timeout` 是 Windows 命令（非 GNU）：`timeout /t 3 /nobreak` 用 `2>nul`（cmd 语义），Git Bash 要注意 `>nul` 被当文件。
- 字符串会被跳过的命令形态（沙箱加固）：PowerShell cmdlet 的 `-Path $env:TEMP` 等 → 改用 Python tempfile；`mkdir -p .tmp` 后写文件会被守卫拦 → 写系统临时目录。
- `ps`/`pkill` 只列 MSYS 进程，看不见 Windows 原生进程（node/electron/python 残留）→ `PowerShell Get-CimInstance Win32_Process` 按 CommandLine 定位（父进程链：PyInstaller bootloader → subprocess → node/electron），再 `Stop-Process`。杀之前先溯源贴证据，日志会大量 "still running"。
- Bash 整体不可用的历史事故（2026-10-09，已修复）：`G:\Git\usr\bin` 先被清空、随后 python 缺失——受管 binaries（.workbuddy/binaries）会残缺/被清。**「上次能用」的路径先现场验证**（`python -c "print(1)"`），别假设还在。
- Git Bash 里 `cat /dev/null` 可用；`>nul` 会生成文件。

## PowerShell
- **Bash 里调 powershell/pwsh 会被安全策略拦** → 用 PowerShell 工具。
- PowerShell 工具 stdout/Write-Host **不回传** → cmdlet 输出用 `Set-Content -Encoding utf8` 落文件再 Read（GBK 解码显式指定）。写 heredoc 单行内容 `"'...'"` 双层引号会冲突 → 显式 Set-Content。
- `pwsh -File` 相对路径按脚本目录解析（不是 cwd）。

## Git（推送/凭据/改名）
- **push 卡死 20min+ 零输出零 CPU** = 系统级 `credential.helper-selector` 死等 → `GIT_CONFIG_SYSTEM=/dev/null git push`（Git for Windows 2.40+ 起）。报告"推送超时/失败"必须附 elapsed；推送成功与否**以 `git ls-remote origin refs/heads/<b>` 为准**，不信任何"成功"字样。
- push 正常耗时长尾：helper 两层各 20s 取凭据 + ~260s 完成 → 命令超时 ≥300s；fetch/push 慢≠失败，别中途重试打断。
- 沙箱内 push 配方（防 GCM/终端卡死）：`GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=<脚本> GIT_CONFIG_SYSTEM=/dev/null git -c credential.interactive=never -c credential.helper= push origin <branch>`；ASKPASS 脚本用 PowerShell `Get-CimInstance`/`CredReadW` 取 token。凭据在 Windows 凭据管理器（git:https://gitee.com、LegacyGeneric:target=git:https://gitee.com），非明文文件。
- 手工 `git init + remote add` 的仓缺 `remote.origin.fetch`（fetch 全空、refs/remotes/origin 不建）→ `git config remote.origin.fetch '+refs/heads/*:refs/remotes/origin/*'`；远程分支已存在时 `git fetch origin`（不传 refspec）。
- `git reset --hard` 会拍平 junction（同库第二工作树视图被换目录，JunctionTarget 丢失）→ 换工作树版本之外的手段：对象级重建（下条）。
- **深分叉重建用对象级操作**：从目标 master 树 `git read-tree` → `git add` 自己的文件 → `git write-tree` → `git commit-tree -p <master>` → `git update-ref`（干净单笔提交，无 rebase 冲突面）。`GIT_INDEX_FILE` 指向临时索引别用（沙箱临时目录清理锁不住）。
- **别把工作树整体换成 master 版本**（如 `git read-tree --reset -u`）：会把 master 独有配置灌进来搞崩应用（2026-10-09 private-radio-stations）。只针对目标文件。
- 两套独立演化（如 PAX 老仓 vs 新仓）= 收敛级合并：别 cherry-pick，按「当前主仓最新状态」补差异；先 `git merge-tree --write-tree` 预演冲突；分叉越深越该直接以最新为基础重建，而不是反复 rebase。
- CRLF 仓（autocrlf）：文本补丁=读取→归一 LF 匹配→替换→写回 CRLF，`count==1` 校验（零命中/多命中都拒写）；对比用 `diff --strip-trailing-cr`；`git diff --check` 查尾随空白。
- `fs.rmSync` 递归删除偶发挂起（一例 36 分钟未完成），**不支持通配符**（路径含 `*` 不报错但删不掉）；批量删除撞 safe-delete 限速器（3.2 次/秒）→ 先 `mv` 出目录，删除可延后。
- 推送前 fetch+ls-remote 两端核对（2026-10-16 superengine：先 fetch 发现远端远超本地，直接 push 会拒）。

## 磁盘 / 文件系统 / symlink
- 盘符事实（09-28，需以当次实测为准）：D 空 260GB、G 空 18.9GB、C 紧（本次清理 2GB）；外置 USB 盘×3 机械、掉盘/BSOD 2026-09-26 记录（0xc0000006，FSCTL_LOCK_VOLUME 后读写崩）——**现状未复测**，在 chkdsk 前禁止批量跨盘 IO；另一块盘 2026-08-23 也已 0xc0000006 崩过。
- diskpart：GUID 不带花括号且大写；带花括号/小写/额外模式串报"参数错误"。
- GNU tar 不支持盘符路径（报 `Cannot open: No such file or directory`）→ 用相对路径或 PowerShell `tar -cf D:\x.tar -C D:\parent sub`。
- v2rayN 等代理在 localhost 开代理会劫持本机 HTTP（urllib/requests 拿到 502 Bad Gateway 而浏览器正常）→ 探测本机服务用 `urllib.request.build_opener(urllib.request.ProxyHandler({}))`；`127.0.0.1` vs `localhost` 行为可能不同。
- **os.symlink 在沙箱内静默产出空目录**（2026-08-12）。**2026-10-10 复查：开发者模式开启后 file symlink 本机可用**；稳妥仍用 `mklink /J`（junction，目录、免提权、`os.path.islink`=False、`shutil.rmtree` 会跟进删目标、解析 `os.path.realpath`，Windows 11 非提权 junction 可能不可遍历→装点防护提示「不受信任装入点」，需提权重建）。
- symlink/junction 换基址必须先删后建（`ln -sfn` 会顺着旧链接建）；**重建前 `rm -rf`/`git clean -fdx` 会删穿链接目标**（csmusic 教训）。
- 启动脚本里的相对路径依赖调用方 cwd（用户双击 vs 系统计划任务 `StartIn` 为空）→ 全 Absolute + 脚本内 `Set-Location -LiteralPath $PSScriptRoot`。

## pnpm / Node / 打包链
- 沙箱（agent 进程）内 `pnpm install` 无法完成：链接阶段等 `nut-js` 原生件构建，冻结在 `…\Temp\pnpm…`，清理写盘被拒 → **交给用户终端跑 install**，agent 只做检测。
- pnpm 非直觉行为：① `pnpm run` 不自动进包目录（要 `pnpm -C <dir> run`）；② 脚本 PATH 无 node_modules/.bin；③ `pnpm install pkg` 会清掉未声明在 package.json 的 store 链接 → 手动恢复；④ `import.meta.resolve` 抛异常 → `createRequire(join(process.cwd(),'index.js')).resolve()`。
- pnpm/npm 镜像：`G:\repos\...\npmrc` 配置 `electron_mirror` 指向 npmmirror，但 **nexus 代理下 electron 下载仍注册超时**（2026-10-09）→ 先 `npm view electron version --registry=https://registry.npmmirror.com` 看 registry 通不通，再决定镜像。
- `NODE_OPTIONS` 可能被宿主注入 `--require ...node_options_shim.cjs`，该 shim 读 `%TEMP%\node_options_orig.txt`，文件被清理后**所有 node 调用崩**（spawnSync undefined）→ 隔离：`NODE_OPTIONS= <node>`（置空）。
- Electron/Node 环境变量总开关：`ELECTRON_RUN_AS_NODE=1`、`PLAYWRIGHT_BROWSERS_PATH`、`PYTHONIOENCODING=utf-8`。

## 进程与无人值守任务
- **后台任务不跨轮存活**（宿主会在轮次结束时清理）：完成判据三选一——同轮前台闭环（timeout 内跑完且输出可见）/ 独立命令复验 / 结果证据在输出可见；否则拆步或明确告知用户。
- 无人值守 spawnSync 卡死风险（node 已退出但 python 子进程不退出；GUI/OpenGL 程序跑完不退出）→ `spawn` + watchdog（超时 `taskkill /T /F` 杀树）+ UI 侧 `AbortSignal.timeout`（多段 await 用 `signal.throwIfAborted()` 检查）。
- 设了参数≠生效：真实状态读回验证（pyglet filter 教训——属性说一套，GL 做一套，用 `glGetTexParameteriv` 真值验收）。

## GitHub（网络与限流）
- github.com HTTPS 走代理常 502 Bad Gateway → **SSH 22 端口完全可用**（id_ed25519 已配，ssh -T 问候通过）；`git remote set-url github git@github.com:siwpan95/<repo>.git`。跑代码时别把代理环境变量顺手打开。
- 批量建仓（创建**内容**）触发 GitHub 二级限流（不是 REST 一级）：约 8 个文件后突变；批量内容创建 45s/仓 + 撞限收工 + 每小时滴灌；自动建仓建 PR 的 API 不受影响。
- shallow clone push 必炸（`shallow update not allowed`）→ `git fetch --unshallow` 或其失败则 `--depth=2147483647`。
- 多会话并发进度文件（.batched/steps.json）会互相覆盖污染 → 完成判定要独立核验（逐仓 ls-remote），不能信进度文件自报。

## 沙箱通用
- 日志/临时文件不写宿主管控目录（安全删除守卫 3.2 次/秒，>12 个进程批量删锁整机）→ 写系统临时目录，用完删。
- 探测本机服务前先确认没代理劫持（见上）；`curl` 到的 502 不一定是服务死了。
- 凭据/日志输出纪律：token 不打印、不落盘、只注入子进程环境变量；日志脱敏。
- 深分叉重建（2026-12-10 自核心卷下移）：`read-tree`→`add` 自己的文件→`write-tree`→`commit-tree -p <master>`（对象级干净提交）；别把工作树整体换成 master 版本。
