<#
.SYNOPSIS
  注册 7 个 ALLIN-* 计划任务的配方脚本（P3 部署实施方案 §2 落地物）：
  ① ALLIN-website-autostart  登录拉起 website 常驻（9042）
  ② ALLIN-portal-autostart   登录拉起 portal 常驻（PORT=0 临时端口）
  ③ ALLIN-daily-backup       每日 02:00 备份 + 7 天轮转 + 日志 14 天清理
  ④ ALLIN-weekly-e2e         每周日 smoke:e2e 三面贯通防漂移（SC6）
  ⑤ ALLIN-monthly-audit      每周一触发 + 月度幂等守卫 = 月度治理盘点（ERP P2 备用路线）
  ⑥ ALLIN-monthly-restore-drill 每周一触发 + 包装器幂等守卫 = 月度恢复演练（审查残留 #21）
  ⑦ ALLIN-daily-brief        每日 08:30 跑一次接手简报（tools/brief.py，2026-12-12）

.DESCRIPTION
  - 全部免管理员：当前用户、登录/定时触发、不提权（不注册「不登录也运行」类任务——拍板口径）。
  - 路径参数化：-RepoRoot / -BackupRoot / -LogDir，缺省读 ALLIN_ROOT / ALLIN_BACKUP_ROOT / ALLIN_LOG_DIR；
    缺参 fail-loud 给注册指引；盘符只进任务计划参数（注册期实参），绝不进仓内代码（g01）。
  - 回滚：-Unregister 一键注销全部 ALLIN-* 任务（P3 §5 回滚方案第 1 条）。
  - 本脚本只负责注册；运行行为由各包装器与 backup-allin.ps1 决定。
  - 任务⑤ 是**跨机可复制的仓内调度**：配方随仓 clone，注册动作仍由人在各机执行；
    不依赖 WorkBuddy 会话侧定时自动化（换机即失效，故 ERP P2 改走本备用路线）。
  - 任务⑥ 同款仓内调度：每周一触发、月度语义由 restore-drill-task.ps1 的幂等守卫保证；
    只证明「演练脚本逻辑按月回归」，**不替代 P3 §4.1 人工 SEV1 全链演练**。
  - 任务⑦ 是**每日**触发器（-Daily -At 08:30，不是每周一）：简报本身没有月度语义，
    每天一份 latest.json + 一行 runs.jsonl 才有「哪天开始红」的时间序列。
    它也是唯一**幂等**的一项：已存在则先 Unregister 再建（改时刻 / 换机后重跑不会报
    「任务已存在」）；①-⑥ 保持首次注册语义不变（重复注册报错是既有行为，不动）。
  - `-BriefExplain`（默认关）只影响任务⑦：给包装器多传一个 -Explain，让简报额外产出一份
    ops\brief-latest.explain.md（本机 Ollama 转述的 3 条中文要点）。代价是**冷启动首问约 2 分钟**，
    且**软层**：模型失败只落在 explain.error 里，不影响 dod.ok、不影响任务退出码。
  - -DryRun：只打印「会注册什么」，不碰任务计划；用于确认参数，也用于在
    「本机策略要求提升权限」时**跳过**任务⑦ 的非零退出（见任务⑦ 的 catch 分支）。

.NOTES
  兼容 Windows PowerShell 5.1；本文件只写不自动执行注册——由人确认参数后在计划任务机器上运行。
#>
param(
  # 仓库根（ALLIN_ROOT）
  [string]$RepoRoot   = $env:ALLIN_ROOT,
  # 备份根（ALLIN_BACKUP_ROOT 或注册期实参；不给盘符默认值）
  [string]$BackupRoot = $env:ALLIN_BACKUP_ROOT,
  # 计划任务日志目录（ALLIN_LOG_DIR；缺省时包装器自行回退到本机应用数据目录）
  [string]$LogDir     = $env:ALLIN_LOG_DIR,
  # 任务③ 每日触发时刻
  [string]$DailyAt    = '02:00',
  # 任务④ 周触发日
  [string]$WeeklyDay  = 'Sunday',
  # 任务④ 周触发时刻
  [string]$WeeklyAt   = '09:00',
  # 任务⑤ 周触发时刻（月度语义由 monthly_audit.py 的幂等守卫保证）
  [string]$MonthlyAt  = '09:00',
  # 任务⑥ 周触发日 / 时刻；缺省错开任务⑤ 一小时（见任务⑥ 注释理由）
  [string]$DrillWeeklyDay = 'Monday',
  [string]$DrillAt        = '10:00',
  # 任务⑦ 每日触发时刻（简报每天一份：latest.json 覆盖 + runs.jsonl 追加一行）
  [string]$BriefAt        = '08:30',
  # 任务⑦ 解释层开关（默认关）：开则给 brief_daily.ps1 传 -Explain，每日简报多一份
  # ops\brief-latest.explain.md（本机 Ollama 转述的 3 条要点，**软层**：不进判据、不改退出码）。
  # 代价是冷启动首问约 2 分钟 —— 这也是它默认关的唯一理由。
  [switch]$BriefExplain,
  # 只打印「会注册什么」，不碰任务计划（见 .DESCRIPTION 最后一条）
  [switch]$DryRun,
  # 回滚开关：注销全部 ALLIN-* 任务
  [switch]$Unregister
)

$ErrorActionPreference = 'Stop'
$Prefix = 'ALLIN-'

# ---------- 回滚路径：一键注销（P3 §5） ----------
if ($Unregister) {
  Get-ScheduledTask -TaskPath '\' -ErrorAction SilentlyContinue |
    Where-Object { $_.TaskName -like "$Prefix*" } |
    ForEach-Object {
      Unregister-ScheduledTask -TaskName $_.TaskName -Confirm:$false
      Write-Output "已注销计划任务: $($_.TaskName)"
    }
  Write-Output '回滚完成：ALLIN-* 计划任务已全部注销（仓内脚本与 env 未动，按 P3 §5 第 2/3 条另行回退）。'
  return
}

function Fail([string]$Message) { throw "register-tasks: $Message" }

# ---------- 0) 入参（fail-loud，给注册指引；不给盘符默认值，见 g01） ----------
if (-not $RepoRoot)   { Fail '仓库根未提供：请 setx ALLIN_ROOT <REPO_ROOT> 或传 -RepoRoot <REPO_ROOT>' }
if (-not $BackupRoot) { Fail ('备份根未提供：请 setx ALLIN_BACKUP_ROOT <BACKUP_ROOT> 或传 -BackupRoot <BACKUP_ROOT>' +
                             '（注册期实参，盘符只进任务计划参数不进仓内代码，见 tools/deploy/README.md）') }
if (-not $LogDir)     { Write-Warning '未设置 ALLIN_LOG_DIR——包装器将回退到本机应用数据目录 allin\logs（建议 setx 统一）' }

$deployDir   = Join-Path $RepoRoot 'tools\deploy'
$websiteDir  = Join-Path $RepoRoot 'website'
$platformDir = Join-Path $RepoRoot 'platform'
# 部署物在位校验：backup-allin / restore-allin / test_restore_drill 三方都 dot-source
# exclusion-policy.ps1（共享排除策略单一真相源），缺它会在**运行期** exit 1。这里把它列入
# 校验，是让「缺哪个文件」在**注册期**就指名报错（诊断纵深增强）——不是修假绿漏洞：
# 链路本身已 fail-loud（缺文件时 drill 自己 exit 1，包装器记 status=failed 并透传退出码）。
foreach ($f in @('backup-allin.ps1', 'start-website-task.ps1', 'start-portal-task.ps1',
                 'monthly-audit-task.ps1', 'monthly_audit.py',
                 'test_restore_drill.ps1', 'restore-drill-task.ps1',
                 'exclusion-policy.ps1', 'brief_daily.ps1')) {
  if (-not (Test-Path -LiteralPath (Join-Path $deployDir $f))) {
    Fail "缺少 $f —— 请确认 tools/deploy/ 部署物已随仓检出"
  }
}
$psExe = (Get-Command powershell.exe).Source

function New-AllinTask {
  param(
    [string]$Name, [hashtable]$Action, [object]$Trigger, [hashtable]$Settings, [string]$Description
  )
  if ($DryRun) {
    # -DryRun 必须**一处不漏**地不落库：否则「干跑」会悄悄改掉一台机器的计划任务，
    # 那是比不干跑更坏的语义（用户以为什么都没发生）。
    Write-Output "[dry-run] 将注册计划任务: $Name（触发与动作见上）"
    return
  }
  $a = New-ScheduledTaskAction @Action
  $s = New-ScheduledTaskSettingsSet @Settings
  Register-ScheduledTask -TaskName $Name -Action $a -Trigger $Trigger -Settings $s -Description $Description | Out-Null
  Write-Output "已注册计划任务: $Name"
}

# ---- 任务① website 常驻（登录触发 + 失败重启 5 次/1 分钟；ExecutionTimeLimit Zero 关闭默认 72h 时限，防到点杀常驻） ----
$t1 = $Prefix + 'website-autostart'
New-AllinTask -Name $t1 `
  -Action @{ Execute           = $psExe
             Argument          = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}"' -f (Join-Path $deployDir 'start-website-task.ps1'))
             WorkingDirectory  = $websiteDir } `
  -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME) `
  -Settings @{ RestartCount       = 5
               RestartInterval    = (New-TimeSpan -Minutes 1)
               ExecutionTimeLimit = [TimeSpan]::Zero
               MultipleInstances  = 'IgnoreNew'
               StartWhenAvailable = $true } `
  -Description 'allin website 9042 登录自启 + 失败重启（P3 §2.3）'

# ---- 任务② portal 常驻（PORT=0 临时端口 + portal.port 发现；零新增常驻端口，已拍板） ----
$t2 = $Prefix + 'portal-autostart'
New-AllinTask -Name $t2 `
  -Action @{ Execute           = $psExe
             Argument          = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}"' -f (Join-Path $deployDir 'start-portal-task.ps1'))
             WorkingDirectory  = $platformDir } `
  -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME) `
  -Settings @{ RestartCount       = 5
               RestartInterval    = (New-TimeSpan -Minutes 1)
               ExecutionTimeLimit = [TimeSpan]::Zero
               MultipleInstances  = 'IgnoreNew'
               StartWhenAvailable = $true } `
  -Description 'allin portal 登录常驻（PORT=0 临时端口 + portal.port 文件发现，P3 §2.4）'

# ---- 任务③ 每日备份（02:00；-StartWhenAvailable 关机补跑；备份根为注册期实参） ----
$t3 = $Prefix + 'daily-backup'
New-AllinTask -Name $t3 `
  -Action @{ Execute           = $psExe
             Argument          = ('-NoProfile -ExecutionPolicy Bypass -File "{0}" -BackupRoot "{1}"' -f (Join-Path $deployDir 'backup-allin.ps1'), $BackupRoot)
             WorkingDirectory  = $RepoRoot } `
  -Trigger (New-ScheduledTaskTrigger -Daily -At $DailyAt) `
  -Settings @{ ExecutionTimeLimit = (New-TimeSpan -Hours 1)
               MultipleInstances  = 'IgnoreNew'
               StartWhenAvailable = $true } `
  -Description 'allin 每日数据备份 + 7 天轮转 + 日志 14 天清理（P3 §2.5；备份根为注册期实参，密钥唯一通道 backup-key）'

# ---- 任务④ 周度 smoke:e2e（周日 09:00；防长周期漂移——「B) 红了 30 天」事故对冲，已拍板） ----
# 内联命令说明：单引号字符串内嵌（PS 5.1 -Command 解析安全），运行时展开 $env:*；
# 与常驻 website（9042）不冲突——冒烟自身用临时端口，不占常驻口。
$t4 = $Prefix + 'weekly-e2e'
$e2eInner = 'Set-Location $env:ALLIN_ROOT; & npm.cmd run smoke:e2e 2>&1 | Out-File -Append -Encoding utf8 (Join-Path $env:ALLIN_LOG_DIR (''e2e-'' + (Get-Date -Format yyyy-MM-dd) + ''.log'')); exit $LASTEXITCODE'
New-AllinTask -Name $t4 `
  -Action @{ Execute           = $psExe
             Argument          = ('-NoProfile -ExecutionPolicy Bypass -Command "{0}"' -f $e2eInner)
             WorkingDirectory  = $RepoRoot } `
  -Trigger (New-ScheduledTaskTrigger -Weekly -DaysOfWeek $WeeklyDay -At $WeeklyAt) `
  -Settings @{ ExecutionTimeLimit = (New-TimeSpan -Hours 2)
               MultipleInstances  = 'IgnoreNew'
               StartWhenAvailable = $true } `
  -Description 'allin 周度 smoke:e2e 三面贯通防漂移（P3 §2.6；SC6 北极星；CI 侧 gates-windows 单 step 双向对齐）'

# ---- 任务⑤ 月度治理盘点（ERP 调研 P2 备用路线，2026-11-07）----
# 触发器取「每周一」而不是「每月 1 日」：New-ScheduledTaskTrigger 没有 -Monthly，
# 改走 XML / schtasks 会引入第二套配方与用户上下文；这里用纯 cmdlet 触发 +
# monthly_audit.py 的「同月已有 status=ok 则 skip」守卫实现月度语义。附带好处：
# StartWhenAvailable 关机补跑落到本月任意一天都照样能真跑，不会被「非 1 日」误 skip。
$t5 = $Prefix + 'monthly-audit'
New-AllinTask -Name $t5 `
  -Action @{ Execute           = $psExe
             Argument          = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -RepoRoot "{1}"' -f (Join-Path $deployDir 'monthly-audit-task.ps1'), $RepoRoot)
             WorkingDirectory  = $RepoRoot } `
  -Trigger (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At $MonthlyAt) `
  -Settings @{ ExecutionTimeLimit = (New-TimeSpan -Hours 1)
               MultipleInstances  = 'IgnoreNew'
               StartWhenAvailable = $true } `
  -Description 'allin 月度治理盘点（ERP P2 备用路线）：verify_facts + docs_index + repocheck + 组合分级对账；留痕 tools/gate/audit/monthly-audit-runs.jsonl；每周一触发，同月已 ok 则 skip'

# ---- 任务⑥ 月度恢复演练（审查残留 #21，2026-11-08）----
# 触发器同样取「每周一」：-Monthly cmdlet 不存在，月度语义由包装器
# restore-drill-task.ps1 读 tools/gate/audit/restore-drill-runs.jsonl 的
# 「同月已有 status=ok 则 skip」幂等守卫实现（与任务⑤ 同一套配方）。
# 触发时刻缺省 10:00，与任务⑤ 的 -MonthlyAt 缺省 09:00 错开一小时：两任务都会
# 唤醒仓内脚本并写 tools/gate/audit/ 下的 JSONL，且演练含备份+恢复两轮 robocopy；
# 错开可避免同刻并发的高 IO 与同目录留痕写入，MultipleInstances=IgnoreNew 只防
# 单任务自身重入、不防跨任务并发。若显式改动两个时刻，请自行保持错开。
if ($DrillAt -eq $MonthlyAt -and $DrillWeeklyDay -eq 'Monday') {
  Write-Warning '任务⑤/⑥ 触发时刻相同：建议 -DrillAt 与 -MonthlyAt 错开（缺省 09:00 / 10:00）'
}
$t6 = $Prefix + 'monthly-restore-drill'
New-AllinTask -Name $t6 `
  -Action @{ Execute           = $psExe
             Argument          = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -RepoRoot "{1}"' -f (Join-Path $deployDir 'restore-drill-task.ps1'), $RepoRoot)
             WorkingDirectory  = $RepoRoot } `
  -Trigger (New-ScheduledTaskTrigger -Weekly -DaysOfWeek $DrillWeeklyDay -At $DrillAt) `
  -Settings @{ ExecutionTimeLimit = (New-TimeSpan -Hours 2)
               MultipleInstances  = 'IgnoreNew'
               StartWhenAvailable = $true } `
  -Description 'allin 月度恢复演练（审查残留 #21）：把 test_restore_drill.ps1 当子进程按月真跑一次；月度语义由包装器幂等守卫保证（每周一触发 + 同月已 ok 则 skip）；留痕 tools/gate/audit/restore-drill-runs.jsonl；2h 时限含备份+恢复两轮 robocopy。只证明演练脚本逻辑按月回归，不替代 P3 §4.1 人工 SEV1 全链演练（真实灾备切换/密钥唯一通道/异地恢复仍需人工按剧本执行）'

# ---- 任务⑦ 每日接手简报（2026-12-12）----
# 触发器用**每日**（-Daily -At 08:30），不是每周一：简报没有月度语义，
# 需要的是「每天一个点」的时间序列 —— latest.json 覆盖成最新一份完整简报，
# runs.jsonl 追加一行摘要（8 字段），红/绿随时间的变化才看得出来。
# 幂等：①-⑥ 保持首次注册语义（重复注册报「已存在」是既有行为，不动）；
# ⑦ 是「每天都要在」的日常任务，会被反复 re-register（改时刻 / 换机 / 修完重装），
# 所以先注销同名任务再建 —— 否则重跑本脚本会直接抛错中断在最后一项。
$t7 = $Prefix + 'daily-brief'
$briefWrapper = Join-Path $deployDir 'brief_daily.ps1'
# -BriefExplain 只影响这一项：加在 -RepoRoot 之后（包装器 param 是位置无关的命名参数）。
# 缺省不加 = 定时任务不碰模型（解释层在 brief.py 里是 opt-in，默认零网络）。
$briefExplainArg = if ($BriefExplain) { ' -Explain' } else { '' }
if (Get-ScheduledTask -TaskName $t7 -ErrorAction SilentlyContinue) {
  if ($DryRun) {
    Write-Output "[dry-run] 同名任务已存在，将先 Unregister 再注册: $t7"
  } else {
    Unregister-ScheduledTask -TaskName $t7 -Confirm:$false
    Write-Output "已注销同名旧任务（幂等重建）: $t7"
  }
}
try {
  New-AllinTask -Name $t7 `
    -Action @{ Execute           = $psExe
               Argument          = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -RepoRoot "{1}"{2}' -f $briefWrapper, $RepoRoot, $briefExplainArg)
               WorkingDirectory  = $RepoRoot } `
    -Trigger (New-ScheduledTaskTrigger -Daily -At $BriefAt) `
    -Settings @{ ExecutionTimeLimit = (New-TimeSpan -Minutes 30)
                 MultipleInstances  = 'IgnoreNew'
                 StartWhenAvailable = $true } `
    -Description ('allin 每日接手简报（08:30）：不弹窗跑 tools/brief.py --full，产物 ops/brief-latest.json（最新一份完整简报，原子替换）+ ops/brief-runs.jsonl（每次追加一行摘要）；任务退出码恒 0，DoD 红绿看 latest.json 的 dod.ok 与日志行；解释层（本机 Ollama 的 3 条要点）{0}' -f $(if ($BriefExplain) { '已开（-Explain，冷启动首问约 2 分钟，产物 ops/brief-latest.explain.md）' } else { '默认关（注册时加 -BriefExplain 才开）' }))
} catch {
  # 免管理员是缺省路线（本脚本其余任务同款）。若本机策略/组策略要求提升权限，
  # **不强行注册**、也不假装成功：打印提示与可复制的命令，并以 4 非零退出
  # （-DryRun 可跳过：干跑本来就没打算落库）。
  Write-Warning ("任务⑦ 注册失败：{0}" -f $_.Exception.Message)
  Write-Output ''
  Write-Output '需要提升权限才能注册 ALLIN-daily-brief。请以「管理员身份」打开 PowerShell 后执行其一：'
  Write-Output ('  A) 重跑本脚本（需同时提供 -RepoRoot / -BackupRoot）：')
  Write-Output ('     powershell -NoProfile -ExecutionPolicy Bypass -File "{0}" -RepoRoot "{1}" -BackupRoot "<BACKUP_ROOT>"' -f $PSCommandPath, $RepoRoot)
  Write-Output ('  B) 只注册这一个任务：')
  Write-Output ('     $a = New-ScheduledTaskAction -Execute "{0}" -Argument ''-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{1}" -RepoRoot "{2}"{3}'' -WorkingDirectory "{2}"' -f $psExe, $briefWrapper, $RepoRoot, $briefExplainArg)
  Write-Output ('     $g = New-ScheduledTaskTrigger -Daily -At "{0}"' -f $BriefAt)
  Write-Output ('     Register-ScheduledTask -TaskName "{0}" -Action $a -Trigger $g -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable) -Description "allin 每日接手简报（08:30）"' -f $t7)
  Write-Output '  C) 先不注册、只确认参数：加 -DryRun 重跑本脚本（exit 0，不碰任务计划）'
  if (-not $DryRun) { exit 4 }
}

# ---------- 收口提示 ----------
Write-Output ''
Write-Output '全部注册完成。验证命令：'
Write-Output '  Get-ScheduledTask -TaskName "ALLIN-*" | Format-Table TaskName,State'
Write-Output '  Get-ScheduledTaskInfo -TaskName ALLIN-website-autostart,ALLIN-portal-autostart,ALLIN-daily-backup,ALLIN-weekly-e2e,ALLIN-monthly-audit,ALLIN-monthly-restore-drill,ALLIN-daily-brief | Format-Table TaskName,LastRunTime,LastTaskResult'
Write-Output '试跑：Start-ScheduledTask -TaskName ALLIN-daily-backup；Start-ScheduledTask -TaskName ALLIN-daily-brief（或直接跑 tools\deploy\brief_daily.ps1 看 ops\ 产物）；Start-ScheduledTask -TaskName ALLIN-monthly-restore-drill；月度盘点首跑建议先手工执行 monthly-audit-task.ps1 -Force 看产物，恢复演练首跑建议手工执行 restore-drill-task.ps1 -Force 看产物（tools/gate/audit/restore-drill-runs.jsonl）；回滚：pwsh -File register-tasks.ps1 -Unregister'
