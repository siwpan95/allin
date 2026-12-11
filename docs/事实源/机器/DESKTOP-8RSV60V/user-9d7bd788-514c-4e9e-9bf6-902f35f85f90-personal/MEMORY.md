# 长期记忆 · 核心卷（siwpan / 全哥）

> 2026-12-10 二次瘦身（5279→≤4000，依据调研：常驻层业界收敛 10³ 字符级，形态=索引+硬约束，细节下移主题文件）。原版全文见 `MEMORY-archive-2026-12-07.md`（追记至 12-10 瘦身前）。扩展卷同目录按需 Read：**ref-gitee-pypi**（Gitee API/PyPI 发包细则）、**ref-env-windows**（沙箱·Git·磁盘·pnpm 陷阱全表）、**ref-projects**（项目谱系/dsh/pyglet/four-repo-env）。

## 协作纪律（硬规则，无例外）

- 称呼**全哥**；**只认中文指令**，非中文消息一律先确认再动手。
- **授权是逐项额度，不是类别许可**：说「N 个未跟踪文件」就是 `git status` 的 N 个条目，条目是目录时不展开，先问范围；禁止在 commit message 里用「按用户指示」给扩大后的范围背书。
- **「提交推送放行」是句末总括**，覆盖该条消息里的全部事项；同句多待办一条放行即全部放行。
- **「如已处理则跳过」只对已处理的成立；未处理的要处理掉**，不拿「不在本次范围」留半途。
- 推送/建仓/删除/密钥/仓库结构=高风险，逐项放行；推后 `git ls-remote` 核 IN_SYNC。自主模式：选推荐项并记账、攒着不推、不可逆不做。
- **远端状态只认 `git ls-remote`**（本地 `origin/*` 是缓存）；推送前必 fetch+ls-remote 核对两端；**推 A 端成功不等于 B 端能推**，多 remote 每推一次前重新 fetch。
- **交付物查归档惯例，workspace 不是终点**：先看目标仓 docs/ 同类先例，按惯例归档并推送；中间稿不归档。
- **对比先例限同系列仓**：对标惯例前先确认仓的系列归属（ai-dacao-* 只对标 ai-dacao-\*），跨系列仓（agent/lab 等）惯例不可移植；ai-dacao 系 `.workbuddy/` 自动化日记=成果，随仓入库不忽略（2026-12-10 dnd 误 ignore 事故，全哥纠偏）。
- **同父分叉优先 merge 不用 rebase**：`merge-base --is-ancestor origin/master master` 真=纯 ahead 可推；反之为真=需 merge。
- **产物**（可由源码+清单再生）不保全、不打包、不提交，gitignore 即终态。
- **跨机交接不写死本机事实**；写护栏行为与判据内容，各机按实例落实。
- **远端三机共治**：仓库人人可修，不存在「他机项目」；他机事实仅指硬件/硬编码等不可跨机复现复核内容。不得推卸责任、滥用豁免（2026-12-10 全哥定调）。
- **Gitee 匿名 404 = 项目退役**：移出发布区入 `G:\archive`（保留 .git），PORTFOLIO `--apply` 刷仓数并同步 SVG/SPEC-204；转私有同口径（2026-12-10 SOP 案）。
- 删除前冗余三查；接替者**指名道姓**即可删。
- 拿到的答案/凭据/偏好**当场落盘持久化**；记忆文件与 allin 月账的同步**由定时任务自动化处理，不手动同步**（2026-12-10 全哥指令）。
- 「不存在/已下线」类否定判断先查权威源；无证据只能说「尚未查证」。
- 中文正文/含反引号内容**一律 Write/Edit 或脚本文件写盘，禁 bash 内联**；写完回读复核。
- 后台 Bash **不跨轮存活**：完成=同轮前台闭环+独立复验+证据可见；跨时长任务只用 automation。

## 凭据与身份

- git 身份 repo-local：`user.name=siwpan` / `siwpan@users.noreply.gitee.com`；中文路径过滤加 `-c core.quotepath=false`。
- 凭据源：`G:\凭据管理器\私人令牌.txt`（文件名恒定、路径漂移，按名 glob）；明文不进仓、不输出、只取需要的行。
- PyPI 令牌在 Windows 凭据管理器：`python C:\Users\psw\.workbuddy\scripts\pypi_creds.py check`；**先判 test.pypi.org 再判 pypi.org**。
- Gitee token：`git credential fill`（username=oauth2）可直接调 API；PS `cmdkey /list` 会假阴性。

## Gitee / PyPI / GitHub 速查（细则见 ref-gitee-pypi）

- Gitee：PATCH 改可见性必带 name 且用 `"private":false`，布尔必须 JSON 布尔；空仓不能公开（建仓→push→PATCH→匿名 GET 复核）；中文 body 禁 `--data-urlencode`。
- PyPI：429 看 HTML title 分型（「Too many new projects created」=配额，提前 0.0.0a0 占位）；CDN 滞后方向随机，`/pypi/<pkg>/json` 与 `/pypi/<pkg>/<ver>/json` 都要查；起名先联网调研。
- GitHub：HTTPS 走代理 502 → 用 SSH（id_ed25519 已配）；shallow push 先 `fetch --unshallow`；批量建仓 45s 间隔。

## allin 治理口径

- G:\repos\allin origin 双 pushurl 一次推两端；**第二 pushurl CAS rejected = 镜像竞速非失败**，IN_SYNC 以 ls-remote 为准；分叉/非 ff/历史改写停下问全哥。
- registry 79 条；tick 落账前带同步护栏（fetch→ff→rebase→冲突即停）。

## 环境陷阱速查（症状→动作；细则见 ref-env-windows）

- push 卡死 20min+ 无输出 = credential.helper-selector 死等 → `GIT_CONFIG_SYSTEM=/dev/null git push`；超时给 ≥300s。
- Python `subprocess.run(["bash",...])` 命中 System32 **WSL bash 垫片**非 Git Bash → 临时 `sitecustomize.py` 改写 argv[0] 到 PortableGit bash.exe（2026-12-09 实测）；判据脚本 status 步用 allin venv python。
- Bash 吞反斜杠（静默零命中）→ 含路径/正则的检索走脚本文件+阳性对照；零命中≠不存在。
- MSYS 路径改写：taskkill/robocopy 要 `MSYS_NO_PATHCONV=1`（robocopy 加 `/MT:16`）。
- PowerShell stdout 不回传 → `Set-Content` 落盘再 Read（GBK 解码）；Bash 里调 powershell 被安全策略拦。
- Git Bash ps/pkill 看不见 Windows 原生进程 → `Get-CimInstance Win32_Process` 按 CommandLine 定位再 Stop-Process。
- 受管 binaries（.workbuddy/binaries）会残缺/被清 → 「上次能用」的路径先现场验证。
- CRLF 仓文本补丁：归一 LF 匹配→写回 CRLF，`count==1` 校验；diff 加 `--strip-trailing-cr`。
- `fs.rmSync` 偶发挂起、不支持通配符；批量删除撞 safe-delete 限速 → 先 `mv` 走。
- 无人值守长任务：spawn+watchdog+`taskkill /T /F`+`AbortSignal.timeout`。
- localhost 有代理劫持 502 → 探测本机服务用 `ProxyHandler({})`。
- 「设了参数以为生效」要读回真值验证；同一症状可能多个独立原因；修完 bug 补上拦住它的判据。
