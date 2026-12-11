<#
.SYNOPSIS
  ALLIN-daily-brief 计划任务包装器（每日 08:30，2026-12-12）。
  只做三件事：仓根自发现 → Python 解析 → 以隐藏窗口跑 brief.py 并把产物落到 ops\。

.DESCRIPTION
  - 跨机可复制：仓根由 $PSScriptRoot 上溯两级得到，解释器按
    仓内 .venv → $env:ALLIN_PYTHON → PATH 逐级探测；零盘符字面量（g01 门禁）。
  - 不依赖 WorkBuddy / npm / 任何第三方调度：简报本体是纯标准库 Python
    （`tools/brief.py`），本文件只是「让它在每天 08:30 自己跑一次」的那层壳。
  - 产物（两个出口，与 `brief.py --out/--append-log` 一一对应）：
      ops\brief-latest.json   最新一份完整简报（原子替换；含 dod.checks 六条与 next）
      ops\brief-runs.jsonl    每次运行追加一行摘要（8 字段；趋势/「哪天开始红」）
    两者都是运行态产物，`.gitignore` 已排除；`ops\pending.json` 是**源**，仍入库。
  - 解释层（`-Explain`，**默认关**）：加 `--explain` 让本机 Ollama 把简报事实压成 3 条
    中文要点，落到 ops\brief-latest.explain.md。**冷启动首问约 2 分钟**（4.7G 模型要先进内存），
    默认关；要开就在注册任务时加 `-Explain`（register-tasks.ps1 的 -BriefExplain）。
    它是**软层**：模型失败只写 explain.error，不改本脚本退出码、不影响 dod.ok。
  - 不弹窗、不阻塞：ProcessStartInfo(UseShellExecute=$false, CreateNoWindow=$true)
    + WaitForExit(300s) 超时保护，超时则 Kill 并在任务历史里明说（不静默挂住）。
  - **退出码纪律**：任务本身恒 0。DoD 红不是「任务失败」——红的信号在
    brief-latest.json 的 dod.ok 与 runs.jsonl 的 dod_ok 字段里，那里才是「事实」；
    让计划任务变红只会把「今天判据红了」与「这台机器的任务坏了」混成同一种告警。
    唯一的例外是**装都没装对**（仓根/解释器/brief.py 找不到）：那时按
    monthly-audit-task.ps1 的既有约定 exit 3 —— 那是有先例的配置错误口径，不是新约定。

.NOTES
  兼容 Windows PowerShell 5.1；本文件不自动注册，注册见同目录 register-tasks.ps1
  的第 7 项（任务名 ALLIN-daily-brief）。
  中文注释 ⇒ 必须 UTF-8 BOM（check_ps1_bom 门禁）。

  为什么不用 `Start-Process -PassThru`：PS 5.1 下只要带了 -RedirectStandardOutput，
  返回的 Process 对象 **读不到 ExitCode**（2026-12-12 实测恒为空）—— 那样摘要里的
  `python exit=` 会永远空着，而「子进程到底退了几」正是排障要的第一条信息。
  改用 .NET 的 ProcessStartInfo 直起：ExitCode 与两条流都可控，
  CreateNoWindow=$true 等价于 -WindowStyle Hidden（同样不弹窗）。

  无控制台时为什么要 RedirectStandardInput：任务计划拉起的进程**没有控制台**，
  继承给子进程的 stdin 句柄是坏的，而且会一路坏到孙进程
  （brief.py → bash → python → git）。2026-12-12 实测：`git config --get core.hooksPath`
  在这种链路上读回空值，于是 run_fast_gates 报 `BLOCK C2 core.hooksPath = (未设置)`
  —— 一条**假红**（同一命令在交互式会话里读得到 tools/gate/hooks，见同日诊断记录）。
  给子进程一个有效的空 stdin 管道（随后立刻 Close）即可让整条链恢复正常；
  对本仓无副作用：brief.py 与各门禁都不读 stdin。
#>
param(
  # 仓库根；缺省按脚本位置自发现（跨机 clone 后无需改路径）
  [string]$RepoRoot = $env:ALLIN_ROOT,
  # 子进程上限（秒）：实测 `--full` 六条约 17s，300s 足够宽；超时即 Kill，不让任务挂住
  [int]$TimeoutSec = 300,
  # 解释层开关（默认关）：冷启动首问约 2 分钟，要开就在注册任务时加 -Explain。
  # 关着时解释层完全不联网（brief.py 收到 error=disabled 的 explain 字段）。
  [switch]$Explain,
  # 解释层自己的 HTTP 超时（秒，默认 180）：brief.py 的缺省是 60s —— 那是给**手跑**用的
  # （宁可快速失败），而定时任务每天第一次跑必定撞上冷启动（~118s），60s 只会稳定拿到
  # 一条「超时」。180s 让「每天第一份解释」也能落盘，且仍远小于上面的 $TimeoutSec 300。
  [int]$ExplainTimeoutSec = 180
)

$ErrorActionPreference = 'Stop'

if (-not $RepoRoot) {
  $RepoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
}
if (-not (Test-Path -LiteralPath (Join-Path $RepoRoot 'tools\brief.py'))) {
  Write-Error "brief-daily: 仓根缺 tools\brief.py：$RepoRoot"
  exit 3
}

# 解释器解析链：仓内 .venv 优先于 $env:ALLIN_PYTHON。
# 与 monthly-audit-task.ps1（env 优先）**有意不同**：brief.py 会 import 仓内的
# kernel.services.status_service，任务场景下「仓自己的解释器」比「用户全局 env」更是
# 正确答案；ALLIN_PYTHON 留作逃生口（.venv 坏了 / 在别处时用）。
$py = $null
foreach ($cand in @((Join-Path $RepoRoot '.venv\Scripts\python.exe'),
                    (Join-Path $RepoRoot '.venv\bin\python'))) {
  if (Test-Path -LiteralPath $cand) { $py = $cand; break }
}
if (-not $py -and $env:ALLIN_PYTHON) { $py = $env:ALLIN_PYTHON }
if (-not $py) {
  $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
  if (-not $cmd) { $cmd = Get-Command python -ErrorAction SilentlyContinue }
  if (-not $cmd) {
    Write-Error 'brief-daily: 找不到 Python 3.9+；请 setx ALLIN_PYTHON <解释器>'
    exit 3
  }
  $py = $cmd.Source
}

$opsDir  = Join-Path $RepoRoot 'ops'
$outPath = Join-Path $opsDir 'brief-latest.json'
$logPath = Join-Path $opsDir 'brief-runs.jsonl'
$explainPath = Join-Path $opsDir 'brief-latest.explain.md'
New-Item -ItemType Directory -Force -Path $opsDir | Out-Null

function Format-Arg([string]$Value) {
  # 含空白或引号才加引号（Windows 命令行惯例）；路径由 env / 仓根给出，正常无空格。
  if ($Value -match '[\s"]') { return '"' + ($Value -replace '"', '\"') + '"' }
  return $Value
}

# -m 而不是脚本路径：brief.py 是 `tools` 命名空间包里的模块（无 __init__.py，PEP 420），
# 用 -m 时 sys.path[0] 就是工作目录（$RepoRoot），`import kernel.*` 与
# `tools.brief` 都能解析；g15 门禁也是 -m 调用，形态一致。
$pyArgList = @('-m', 'tools.brief', '--full', '--json',
               '--out', $outPath, '--append-log', $logPath)
# 解释层默认**不加**：冷启动首问约 2 分钟，日更简报不该天天等模型。
# 打开时显式给 --explain-out，保证产物与 latest.json 落在同一个 ops\（不依赖 brief.py 的仓根推导）。
if ($Explain) {
  $pyArgList += @('--explain', '--explain-out', $explainPath, '--explain-timeout', [string]$ExplainTimeoutSec)
  if ($TimeoutSec -le $ExplainTimeoutSec) {
    Write-Warning ("-TimeoutSec {0}s 未大于 -ExplainTimeoutSec {1}s：解释层可能还没返回就被 Kill（建议 -TimeoutSec 保持 300）" -f $TimeoutSec, $ExplainTimeoutSec)
  }
}
$argLine = (($pyArgList | ForEach-Object { Format-Arg ([string]$_) }) -join ' ')

$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName               = $py
$psi.Arguments              = $argLine
$psi.WorkingDirectory       = $RepoRoot
$psi.UseShellExecute        = $false        # 不经过 shell：不弹窗、退出码可信
$psi.CreateNoWindow         = $true         # ≡ -WindowStyle Hidden
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError  = $true
# 必须给子进程一个**有效**的 stdin（哪怕立刻关掉）——见 .NOTES「无控制台」一节：
# 任务计划跑起来的进程没有控制台，继承下去的 stdin 句柄是坏的，坏会一路传到孙进程
# （bash → python → git），实测 `git config --get core.hooksPath` 因此读空，
# 让 run_fast_gates 报出假红 `BLOCK C2 core.hooksPath = (未设置)`。
$psi.RedirectStandardInput  = $true
# 显式按 UTF-8 解码子进程输出：PS 5.1 默认按 OEM 码页（gb2312）解，中文当场变乱码。
$psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
$psi.StandardErrorEncoding  = [System.Text.Encoding]::UTF8

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$timedOut = $false
$code = $null
$stdout = ''
$stderr = ''
$proc = $null
try {
  $proc = [System.Diagnostics.Process]::Start($psi)
  try { $proc.StandardInput.Close() } catch { }   # 立刻 EOF：子进程不读 stdin，但句柄必须有效
  # 先起异步读：简报 JSON 有十几 KB，超过管道缓冲，不并行抽干会让子进程写阻塞到超时。
  $outTask = $proc.StandardOutput.ReadToEndAsync()
  $errTask = $proc.StandardError.ReadToEndAsync()
  if (-not $proc.WaitForExit($TimeoutSec * 1000)) {
    $timedOut = $true
    try { $proc.Kill() } catch { }
    try { $proc.WaitForExit(10000) | Out-Null } catch { }
  }
  if ($proc.HasExited) { $code = [int]$proc.ExitCode }
  try { if ($outTask.Wait(10000)) { $stdout = [string]$outTask.Result } } catch { }
  try { if ($errTask.Wait(10000)) { $stderr = [string]$errTask.Result } } catch { }
} catch {
  Write-Warning ("brief-daily: 子进程起不来：{0}" -f $_.Exception.Message)
  $code = $null
} finally {
  if ($null -ne $proc) { try { $proc.Dispose() } catch { } }
}
$sw.Stop()
$elapsedMs = [int]$sw.ElapsedMilliseconds

# 从刚写下的 latest.json 里取读数做那「一行人类可读摘要」——
# 摘要**只用产物里有的数**（不在这里重新判断红绿，判据只在 brief.py 里）。
$head = '?'
$dirty = '?'
$dodText = '未知(无产物)'
$next0 = '(无)'
$explainText = if ($Explain) { '未知(无产物)' } else { '未启用' }
if (Test-Path -LiteralPath $outPath) {
  try {
    $brief = Get-Content -LiteralPath $outPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($null -ne $brief.head) { $head = [string]$brief.head }
    $dirty = @($brief.dirty).Count
    $checks = @($brief.dod.checks)
    $okN = @($checks | Where-Object { $_.ok }).Count
    if ([bool]$brief.dod.ok) {
      $dodText = ('绿 {0}/{0}' -f $checks.Count)
    } else {
      $dodText = ('红 {0}/{1}' -f $okN, $checks.Count)
    }
    $steps = @($brief.next)
    if ($steps.Count -gt 0) { $next0 = [string]$steps[0] }
    # 解释层读数只**转述**产物里的 explain 字段（不在这里重判模型好坏）；
    # 它失败也好、超时也好，都不影响下面那行 exit= / DoD= 的读数与最终退出码。
    if ($null -ne $brief.explain) {
      if ([bool]$brief.explain.ok) {
        $explainText = ('ok · {0} · {1}ms · {2}' -f $brief.explain.model, $brief.explain.ms, $brief.explain.path)
      } else {
        $explainText = ('失败 · {0}' -f $brief.explain.error)
      }
    }
  } catch {
    $dodText = ('未知(latest.json 读不了：{0})' -f $_.Exception.Message)
  }
}

# 控制台编码：本机 OEM 码页（gb2312）下直接打印中文会花；任务历史的编码另说。
$prevOut = [Console]::OutputEncoding
try { [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false) } catch { }

$stamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
$codeText = if ($null -eq $code) { 'n/a' } else { [string]$code }
if ($timedOut) {
  Write-Output ("[{0}] allin 每日简报：**超时** >{1}s 已 Kill（latest.json 仍是上一次的完整简报）" -f $stamp, $TimeoutSec)
} else {
  Write-Output ("[{0}] allin 每日简报：python exit={1} · head={2} · dirty={3} · DoD={4} · next[0]={5} · {6}ms · 产物 ops\brief-latest.json + ops\brief-runs.jsonl（+1 行）" `
    -f $stamp, $codeText, $head, $dirty, $dodText, $next0, $elapsedMs)
}
if ($stderr -and $stderr.Trim()) {
  $tail = ($stderr.Trim() -split "`n" | Select-Object -Last 5) -join ' | '
  Write-Output ("[$stamp] brief.py stderr(尾 5 行)：{0}" -f $tail)
}
if ($Explain) {
  Write-Output ("[{0}] 解释层（软层，不进判据）：{1}" -f $stamp, $explainText)
}

try { [Console]::OutputEncoding = $prevOut } catch { }

# 恒 0：DoD 红 / 超时 / 子进程非零都**不是**任务失败（事实在产物里，见 .DESCRIPTION）。
exit 0
