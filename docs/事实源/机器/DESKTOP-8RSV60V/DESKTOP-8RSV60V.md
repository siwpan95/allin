# 机器事实 · `DESKTOP-8RSV60V`（台式机）

> **时点** 2026-12-03（**@`DESKTOP-8RSV60V` 70 仓注入 VM 后的计数复核** ——
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 现场复测，**三口径闭合**（目录数 / 含 `.git` / 含 origin = 70/70/70）；
>   上一时点 69 → 70 的增量来自远端新增仓。历史时点块不判不改，故在此补新块。
>   同期 @`DESKTOP-8RSV60V` 已把 `<REPOS_ROOT>` 全部 70 仓以 `--depth 1` 注入四仓 VM
>   `<VM_SRC>`（源码快照 + 四仓 venv 验证，实录见当日工作日志）。
>   **现场复测实例值（每行单事实）**：
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 `.git` 目录 **70**。
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 origin 远端 **70**。
>   > **留痕** [交接卷 2026-12.md](../../../记录/交接/2026-12.md)（70 仓注入 VM 全程）。

> **时点** 2026-12-01（**@`DESKTOP-8RSV60V` 现场复测：发布区仓数复核 + 四仓 VM 主机名改名闭环** ——
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 现场复测，**两侧口径闭合**（目录数 / 含 `.git` / 含 origin 三者相等）；
>   前一值时点已过期，历史时点块不判不改，故在此补新块。
>   同期 @`DESKTOP-8RSV60V` 四仓虚拟机的主机名改名已闭环（改名经 `Merge-VHD` 合入黄金父盘，`reset` 后不回退），
>   实录见 [交接卷 2026-12.md](../../../记录/交接/2026-12.md) 第二百五十七节。
>   **现场复测实例值（每行单事实）**：
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 `.git` 目录 **69**。
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 origin 远端 **69**。
>   > **留痕** [交接卷 2026-12.md](../../../记录/交接/2026-12.md) 第二百五十七节（主机名改名闭环）。

> **时点** 2026-11-28（**@`DESKTOP-8RSV60V` agent 独立建仓后的计数更新** ——
>   新增仓 `agent`（四仓分工的总控/总入口）；退役 `zhuangtaiji`（状态机已被 govrule 吃掉，仅留 PyPI 1.1.1）。**净计数 78 → 79 → 78**。
>   **现场复测实例值（每行单事实）**：
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 `.git` 目录 **78**。
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 origin 远端 **78**。
>   > **留痕** [交接卷 2026-11.md](../../../记录/交接/2026-11.md) · 新仓已补 registry 条目 `agent.yaml`。
>
> **时点** 2026-11-26（**@`DESKTOP-8RSV60V` 现场复测：对齐远端 + 公共核升 2.5.0 + `pyinstaller` 仓退役** ——
>   @`DESKTOP-8RSV60V` 拉取远端 43 笔至 `34df901`，双远端同 SHA、0/0、工作树干净；
>   @`DESKTOP-8RSV60V` 公共核 `allin-governance` 升 **2.5.0**（`scan` 区语义 + `pack` 子命令；PyPI 已发，单版本端点 200）。
>   **现场复测实例值（每行单事实，避免路径与正反断言同行）**：
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 `.git` 目录 **77**（本地检出 77 / 远端 Gitee 77 个 `path`，**两侧口径闭合**）。
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 origin 远端 **77**。
>   @`DESKTOP-8RSV60V` registry 条目 **82**（`pyinstaller.yaml` 随仓退役删除）。
>   @`DESKTOP-8RSV60V` 仓内 venv 已装 `allin-governance` **2.5.0**（与 `requirements-dev.txt` 钉值一致）。
>   @`DESKTOP-8RSV60V` `facts/machine/DESKTOP-8RSV60V.json` 的 `repos` 段复验通过：`write-agent` 仍在位、双远端。
>   > **留痕** [交接卷 2026-11.md](../../../记录/交接/2026-11.md) 第二百二十五节（状态结论）· [@`DESKTOP-8RSV60V` 月账](月账/2026-11.md)（复测流水）。
> >
> **时点** 2026-11-25（**@`DESKTOP-8RSV60V` V1/V2 交接验证：六条 E2E 复跑 + 本机事件台账自验 + 月账落地** ——
>   按交接卷 §二百二十 第二组接手本机待办；仓外干净 venv `<G_DRIVE>/_8rsv60v_e2e_20261125`（Python 3.14.7）
>   装线上 `allin-governance==2.0.2`，cwd 不在仓内跑六条 E2E：
>   `facts measure` exit 0 · `init` exit 0 · `scan --root <REPOS_ROOT>` exit 1（finding 语义）·
>   `repocheck --root <REPOS_ROOT>` exit 0 · `deps --root <REPOS_ROOT>` exit 1（finding 语义）·
>   `verify --root skeleton` exit 0（一致 37 / 改动 0 / 缺失 0）⇒ **@`DESKTOP-8RSV60V` 第二台机验证成立**。
>   **现场复测实例值（每行单事实）**：
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 `.git` 目录 **75**。
>   @`DESKTOP-8RSV60V` 发布区 `<REPOS_ROOT>` 含 origin 远端 **75**。
>   @`DESKTOP-8RSV60V` registry 条目 **82**。
>   @`DESKTOP-8RSV60V` 主 Python `<G_DRIVE>/Python314/python.exe` 在位（3.14.7）；`E:` 卷已不存在。
>   @`DESKTOP-8RSV60V` 全局 git 身份已配置（`siwpan` / `siwpan@users.noreply.gitee.com`）。
>   @`DESKTOP-8RSV60V` 月账新建 `docs/事实源/机器/DESKTOP-8RSV60V/月账/2026-11.md`。
>   > **留痕** [交接卷 2026-11.md](../../../记录/交接/2026-11.md) 第二百二十五节（V1/V2 本机推进 + 定时任务切换）。
> >
> **时点** 2026-11-24（**@`DESKTOP-8RSV60V` 仓根迁入发布区 + 发布区两次清理收口** ——
>   **@`DESKTOP-8RSV60V` 补做上游 `6d05645` 的交接项**：本仓由 `<工作区>/allin` 迁至 `<工作区>/repos/allin`。
>   **迁移前快照**：HEAD `19ea3e6`、追踪文件 1085、体积 922 MB、工作区干净；迁移后三项逐一复测相同（零丢失）。
>   @`DESKTOP-8RSV60V` **原仓根下无 junction 阻断**（符号链接 0 个，上游当时为 10 个），直接 `Move-Item` 同盘改名完成。
>   **迁移连带修复**：`.venv` 重建（旧 `Scripts/*.exe` 内嵌 `<G_DRIVE>/allin` 绝对路径 ⇒ console_scripts 全废；
>   `uv venv --python 3.13.14` + `requirements-dev.txt`，`pip 26.3` / `pytest 9.2.0` 复验可用）；
>   `platform/node_modules/@allin/{cli,core,portal}` 三个 Junction 原指向旧绝对路径 ⇒ 按新根重建、3/3 可遍历。
>   **发布区实例值（2026-11-24 现场实测，每行单事实）**：
>   本仓仓根现为 `repos/allin`，父目录名是 `repos` ⇒ 门禁 `repos_root` 统一推导得发布区根。
>   发布区含 `.git` 目录 **75**。
>   发布区含 `origin` 远端 **75**。
>   registry 条目 **81**。
>   远端 Gitee owner `siwpan` 仓数 **76**（带令牌分页实测，含本仓 `allin`）。
>   差额 **1** = `anatomy3d` 属 remote-only（该仓在 @`DESKTOP-KQABATS` 建仓维护，@`DESKTOP-8RSV60V` 有意不检出，铁律 6）。
>   `check_repos.mjs`：**通过，81 条清单的本地/远端锚点一致**，exit 0。
>   **本轮两次清理（发表区 140 → 75）**：58 个「gitee 远端 404」的冻结仓三侧删除；
>   9 个 README 带「已归档（Archived — 仅作参考）」标记且接任仓 `archive/<name>` 分支实测存在的归档仓三侧删除。
>   两批均先移入备份区并逐仓 `git bundle create --all` + `verify` 留档，再删远端；详见交接卷 2026-11 的第一百九十七节之 197.3 与 197.5 小节。
>   `py-test-runner` registry 条目删除（远端与本地仓均已删，能力已上提 `tools/_shared/pytrunner`）。
>   > **留痕** [交接卷 2026-11.md](../../../记录/交接/2026-11.md) 第一百九十七节（能力上提 / 权威关系 / 冻结仓与归档仓清理 / 仓根迁移）。
>
> **时点** 2026-11-13（**@`DESKTOP-8RSV60V` 用 `piano` 验证扫描登记 + 新仓正式入库闭环** ——
>   用户原话「piano 已转移到 repos，需要用 piano 项目验证 allin 的扫描登记」，随后放行「完整推进含建仓推送」。
>   **发行区实例值（19:40 现场实测，每行单事实）**：
>   `repos/piano` 由 `<工作区>/local/piano` 迁入并 `git init -b main`（本地首提交 `6f5b124`，20 文件，三件套 README/LICENSE/.gitignore 齐备）。
>   发行区含 `.git` 目录 **138**。
>   registry 条目 **146**。
>   新增登记文件 `platform/registry/projects/piano.yaml`。
>   远端 Gitee owner `siwpan` 仓数 **139**（带令牌分页实测，含 `piano`；匿名 API 本机 403 限流）。
>   `--offline --apply`：`generated=[piano] / written=1 / skipped=0`。
>   `--offline --audit --strict --json`：**138 仓 / 138 已登记 / 0 未登记 / 145 条审计 / drift=0**，exit 0。
>   `branch_check_applicable=false` ⇒ **SKIP ≠ 通过，不算全绿**。
>   `check.mjs` exit 0；`build_projects.py --write` WROTE **146**、`--check` clean、二次 `--write` 幂等（`facts.json` 仅 +9 行 piano 项）。
>   `build_tiering.py --check` 用仓内 `.venv`（PyYAML 6.0.3）clean ⇒ 组合分级未变，不伪造分级变更。
>   **远端复核三路**：带令牌 API `private=False / public=True / default_branch=main`；匿名仓库页面 HTTP 200；
>   `git ls-remote` 与本地 HEAD 同为短 SHA `6f5b124` ⇒ IN_SYNC。
>   **分层纪律**：@`DESKTOP-8RSV60V` 仍不覆盖 `platform/registry/scan-snapshot.json`（承载 @`SIWPAN` 的 138 仓基线）；
>   `--verify-snapshot` exit 1 属跨机实例差异（saved `fc094c4f…` ≠ current `2c7329aef…`），非登记漂移；全程未跑 `--snapshot`。
>   > **留痕** [交接卷 2026-11.md](../../../记录/交接/2026-11.md) 第一百六十六节（验证 / 判据订正 / 建仓推送 / 登记投影 / 边界）。
>
> **时点** 2026-11-13（**@`DESKTOP-8RSV60V` 发行区实例值登记 —— 全量扫描登记 + 实例层重建 + 异组合验收** ——
>   用户原话「在本机实现扫描登记」（此处「本机」= @`DESKTOP-8RSV60V`），随后放行三步走。
>   **对齐前提**：@`DESKTOP-8RSV60V` 的 `<G_DRIVE>/allin` 两轮 `git pull --ff-only` 快进
>   `617cc0f → 8e36761 → 8cbb10d`，三处 SHA 逐字符相等、0/0、工作树干净；
>   第二笔拉入 @`SIWPAN` 的第一百六十四节「全量扫描登记 + 快照」能力。
>   **发行区实例值（2026-11-13 现场实测，每行单事实）**：
>   `<REPOS_ROOT>` 含 `.git` 的目录：本时点实测值 137（16:5x 时点快照；现值见本文件最新时点块）。
>   registry 条目 **145** 份（唯一仓名 **139** + 仓内条目 **1**）。
>   远端 Gitee owner `siwpan` 仓数 **138**（16:5x 三面对账 `remote=ok`；17:2x 审计时匿名 API 403 限流）。
>   三面对账 `local_only=0` / `remote_undeclared=0` / `declared_missing_remote=0` / `retired_local=0`。
>   `declared_missing_local=2`（`happy-childrens-day` / `sin-virtue-game`）为墓碑 / remote-only 豁免，`unexcused=0`。
>   `--offline --apply` 扫描登记：`generated=0` / `needs_manual_review=0` / `written=0` ⇒ 当前组合零候选。
>   `--audit --json` 全量扫描：`137 仓 / 137 已登记 / 0 未登记 / 144 条目 / 137 含人工字段 / 70 入口不可探测 / drift=0`。
>   人工保留层分布：`manual 133` / `verify 96` / `note 47` / `version 137` / `category 137` / `name 137` / `gameplay 43`。
>   分支判据 `branch_check_applicable=false`（远端 403 ⇒ **SKIP ≠ 通过，不算全绿**）。
>   **实例层**：`build_projects.py --check/--write` 与 `build_tiering.py --check/--write` 均 clean / 幂等，
>   `git diff` 内容为空；`PORTFOLIO.md` 已是 2026-11-13 生成的 138 仓版本，
>   `--apply` 因 Gitee 匿名 API 403 未重跑（待远端恢复），不伪造生成结果。
>   **分层纪律**：@`DESKTOP-8RSV60V` 不覆盖 `platform/registry/scan-snapshot.json`
>   （该路径在脚本内写死、承载 @`SIWPAN` 的 138 仓快照，铁律 6 机器事实各归各机）。
>   > **留痕** [交接卷 2026-11.md](../../../记录/交接/2026-11.md) 第一百六十五节（三步走验收总账）。
>
> **时点** 2026-11-06（**@`DESKTOP-8RSV60V` 分区文件夹化自迁 + 迁移前全量复测** ——
>   **迁移**：`git mv` 自家分区文件入同名文件夹（**R100 保留历史**）⇒
>   `机器/DESKTOP-8RSV60V.md` → `机器/DESKTOP-8RSV60V/DESKTOP-8RSV60V.md`；
>   文内 **10 处**相对链接改深（`../机器分区索引.md` → `../../机器分区索引.md`、
>   `../../规范/…` → `../../../规范/…`、他机指针 `./DESKTOP-KQABATS.md` →
>   `../DESKTOP-KQABATS/DESKTOP-KQABATS.md`；**链接目标与显示文本同步改**），
>   同目录补 `README.md`（@`DESKTOP-8RSV60V` 本机无 `附属/` 实物，**未建空目录**）。
>   **迁移前复测 8 项可机检断言**（每条断言**单行单事实**，避免判据按「首个路径 × 首个计数」配对而错判）：
>   `<REPOS_ROOT>` 顶层 **137** 个目录 / **137** 个含 `.git` / **137** 个含 origin
>   （逐仓 `git remote get-url origin` 全通）· 远端 Gitee 匿名分页 **138**（page1=100 / page2=38 / page3=0）
>   · 四台 Python 解释器全部在位（3.14.6 / 3.14.7 / 3.13.14 / 3.14.6）· git 2.55.0.windows.2 ·
>   `D:\deepseek-harness` **89** 项 · `<G_DRIVE>/local` **3** 项 · `<G_DRIVE>/assets` **6** 项 · `<F_DRIVE>/notpython` **46** 项 ·
>   `<G_DRIVE>/` 顶层 **55** 项 ⇒ **仓数与解释器口径与 2026-11-03 / 11-05 记值一致，事实未漂移**。
>   ⚠ **计数口径已订正（2026-11-06）**：`D:\deepseek-harness` **70 → 89**、
>   `<G_DRIVE>/` 顶层 **54 → 55** —— 原值系 **bash `ls` 不含点开头项**的口径；
>   门禁判据按 `iterdir()`（含点开头项）计，故新值以判据口径为准：
>   `D:\deepseek-harness` 含 19 个点开头项（`.git` / `.agents` / `.claude` / `.dsh-*` 等）、
>   `<G_DRIVE>/` 顶层含 `.pnpm-store`。**唯一实质漂移**：`<G_DRIVE>/archive` **43 → 49**，见 §2.2 订正块。
>   门禁实证：`run_all_gates.sh` ⇒ **exit 0**（20/20 clean）；`docs_index.py` ⇒ **blocking=0**。
>   详见交接卷 `记录/交接/2026-11.md` 第一百三十五节。）
>
> **时点** 2026-11-05（**@`DESKTOP-8RSV60V` 本机全量治理对账复测** ——
>   `<REPOS_ROOT>` **137 个仓（无增减）**：实测 **137 目录 / 137 含 `.git` / 137 含 origin**（逐仓 `git remote get-url origin` 全通）。
>   远端 Gitee 匿名 API 分页实测 **138** 仓（page1=100 / page2=38 / page3=0，含本仓 `allin` 自身）；
>   承 2026-11-03 结论：远端 137 项目仓与本机 137 目录**双向差集 = 0**，差额 = 本仓自身，对账式 **137 = 140 − 3** 不变。
>   本轮新增事实：**allin agent 挂载校验 PASS**（`verify-mount.ps1 -Boot` 五层；
>   漂移层经 `DSH_REPO` 接通现役检出后 **PASS：insert plugin 20 ⊆ shipped 22、同序、零破坏性指纹**，
>   `time-context`/`tool-schedule` 为上游新增未引用——演进非破坏；profile 用户层含 5 条平台层插件行 + 治理 preset 本体）。
>   门禁实证：`npm run check` 四件套全绿 + `check:agent` 6/6 + `smoke:e2e` 6/6。详见交接卷 §131。）

> **时点** 2026-11-03（**@`DESKTOP-8RSV60V` 仓数口径复测 —— 计数未变，改的是陈旧口径** ——
>   `<REPOS_ROOT>` **137** 个仓（原 136，2026-11-02 记 137，本轮**无增减**）：
>   实测 **137 目录 / 137 含 `.git` / 137 含 origin**（逐仓 `git remote get-url origin` 全通，无 origin 缺失）。
>   远端 Gitee 匿名 API 分页实测 **138** 仓（page1=100 / page2=38 / page3=0，含本仓 `allin` 自身）；
>   **远端 137 个项目仓与本机 137 目录双向差集 = 0**（远端有本机无 0，本机有远端无 0）——
>   ⇒ 远端 138 与本机 137 的差额恰为**本仓自身**（`allin` 落在 `<G_DRIVE>/allin`，不在 `<REPOS_ROOT>`）。
>   对账式仍成立：**137 = 140 − 3**（FACT-08 分级对象 136 + 4 容器 = 140；差额 3 = `calculator` /
>   `happy-childrens-day` / `sin-virtue-game` 三仓已归档移出，不在本机 `repos` 顶层）。
>   门禁实证：`npm run check:governance` = **20/20 clean**。）

> **时点** 2026-11-02（**@`DESKTOP-8RSV60V` 本机 +1 仓并完成远端** —— `<REPOS_ROOT>` **137** 个仓（原 136），
>   新增 `dsh-release-archiver`（DSH 发布源码归档自动化建项，首提交 `3755c4c`，tag `v1.0.0`，
>   远端 `gitee.com/siwpan/dsh-release-archiver` **已推送并匿名核对转公开**）。
>   实测口径：**137 目录 / 137 含 `.git` / 137 含 origin**（推送前为 136 含 origin；铁律 3 放行后补齐）。
>   `组合分级决策索引`（FACT-08）同日补 **#140** ⇒ 对账式 **137 = 140 − 3**；§2 表行与 §2.1.1 差额对账已同步订正。

> **时点** 2026-10-30（**本文件由 `本机事实.md` 按机器分区建立** —— 原 §0–§9 中属该机的内容迁入，
>   **章节编号保持不变**（§1 盘位仍是 §1），历史引用只需换文件路径、章节号自动对应。）
> **时点** 2026-10-30 11:50（**@`DESKTOP-8RSV60V` 本机全量复测，P7 执行** —— 订正 9 处、新增 5 处。
>   观测宿主 = **WorkBuddy PowerShell 7.6.6**；凡与 DSH 会话内实测不一致者，一律标注为**宿主差异**，不写成机器常量）
>   ① `$env:COMPUTERNAME` **本宿主内实测非空**（= `DESKTOP-8RSV60V`），与 2026-10-29 DSH 会话内实测「空」**相反**
>   ⇒ 该变量**随宿主而异**，仍**不可**用于区分机器（原结论"不是机器区分特征"仍成立，理由需换）
>   ② **`<TOOLS>/powershell\7\pwsh.exe` 现已存在**（完整安装，`pwsh.exe` 301,360 B）—— 原记"实测不存在…R5 卡住的物理成因"**作废**；
>   两处 pwsh 并存，`Get-Command pwsh -All` 顺序为 **`<G_DRIVE>/powershell\7` 在前、`<TOOLS>/powershell\7` 在后**
>   ③ git 实为 **`<G_DRIVE>/Git\cmd\git.exe` / `2.55.0.windows.2`**（原记 PortableGit `2.55.0.windows.5`）
>   ④ Node **三份并存**：`.old.56124`（v22.22.2，PATH **首选**）/ `22.22.2-6`（v22.22.2）/ **`<G_DRIVE>/nodejs\node.exe`（v26.10.0，本文件此前未记）**；
>   `versions/current` 实测为**空目录**（非符号链接、非 junction，`LinkType`/`Target` 均空）—— 原记"`current` 指向 22.22.2-6"**作废**
>   ⑤ `<REPOS_ROOT>` **136**（原 135）—— 分级表同日补录 4 个归档聚合仓后总数为 **139**，对账式为 **136 = 139 − 3**（见 §2.1.1）
>   ⑥ `<G_DRIVE>/archive` **43 项**（原 39），新增 4 项可点名
>   ⑦ **D: 侧工作区落点整表作废**：`D:\allin` 现仅 `dabao` 1 项；素材归集实际在 **`<G_DRIVE>/assets`（6 项）**
>   ⑧ `<G_DRIVE>/local` 已清理至 **3 项**（原记"含 markdown / cordis-player 等本地仓"不再成立）
>   ⑨ G 盘顶层 **54 项**，已非纯工作区：含 `SteamLibrary`、`Work_area`（471 项）、`found.000`–`found.009`（chkdsk 恢复碎片）等
> **时点** 2026-10-29（**@`DESKTOP-8RSV60V` 现场复测订正 5 处** —— `$env:COMPUTERNAME` 实测**为空**
>   （原记 = 机器名；KQABATS 亦为空 ⇒ 该变量**不能**用来区分机器。⚠ **该条已被上条 ① 限定为「仅在 DSH 宿主内成立」**）、
>   系统 10.0.**26300**（原 26200）、
>   `D:` **NTFS**（原 exFAT）、Node 现役 **22.22.2-6**（原 22.22.2-3；⚠ **该条已被上条 ④ 改写为「三份并存、PATH 首选 `.old.56124`」**）、
>   `<REPOS_ROOT>` **135 仓**（原 117；⚠ **已被上条 ⑤ 更新为 136**）；
>   原 §9「pushurl 0 条」系 `@DESKTOP-KQABATS` 单机事实被写成通用条款，该机实测 **2 条**。）
> **观测工具** `Get-Volume` · `Get-Disk` · `Get-CimInstance Win32_*` ·
>   `git config --get remote.origin.url` · `Test-Path` 真实路径读写 · Gitee API 匿名查询 ·
>   `Get-ChildItem .git/config` 逐仓扫
> **失效条件** 换机、加减盘、重装系统、换运行时版本后**立即失效**；每次涉及机器事实的动作前
>   **现场复测**，不要照抄本文件。
> **上位判据** [`../../../规范/SPEC-006-机器与路径约定.md`](../../../规范/SPEC-006-机器与路径约定.md)。
> **本文件只记录 `DESKTOP-8RSV60V` 这台**；其他机器见 [`../../机器分区索引.md`](../../机器分区索引.md) §1。

---

## 0. 本机是"新机"还是"旧机" —— 判据

> ⚠ **本文件只记录 `DESKTOP-8RSV60V` 这台机器** —— 它是**另一台并存电脑**（不是过期，也不是别机的别名）。
> 其余两台见 [`../../机器分区索引.md`](../../机器分区索引.md) §1。引用任何数字前，先确认它说的是哪台机器。

**结论：它 = 新机（台式机）。**

判据是 `<G_DRIVE>/allin` 下**两份腾讯电脑管家导出件**的逐项对照（两份均于 2026-09-27 23:17 / 23:25 导出）：

| 项 | 旧机（笔记本） | **新机 = `DESKTOP-8RSV60V` 那台（台式）** |
| --- | --- | --- |
| 导出件 | siwpan旧机电脑硬件信息 - 腾讯电脑管家检测结果.txt（外部导出件·未入仓，按需从本机导出） | siwpan新机电脑硬件信息 - 腾讯电脑管家检测结果.txt（外部导出件·未入仓，按需从本机导出） |
| CPU | i7-9750H 六核 @2.60GHz | **i5-12600KF 十核 @3686MHz** ＝ `Win32_Processor` 实测一致 ✅ |
| 内存 | 32 GB | **16 GB (8G×2 3600MHz)** ＝ 实测 15.9 GB 一致 ✅ |
| 主板 | 未知（笔记本） | **微星 MS-7D42** ＝ `Win32_ComputerSystem` 实测一致 ✅ |
| 主硬盘 | M.2 SSD 1TB | GALAX 500G |
| 外置盘 | 无记录 | **闪迪 8001G + 西数 Game Drive 4000G ×2** ＝ 对应 D: / F: / G: ✅ |
| 电池 | 有（Lion 57750 mWh） | 无（台式机） |
| 系统安装 / 最近启动 | 2026-07-13 / 2026-09-24 | 2026-07-28 / 2026-09-27 |

- **该机身份（`DESKTOP-8RSV60V`）**：`Win32_ComputerSystem.Name = DESKTOP-8RSV60V`
  （⚠ **`$env:COMPUTERNAME` 随宿主而异，不可用于区分机器**：2026-10-29 在 **DSH 会话内**实测为「空」，
  2026-10-30 在 **WorkBuddy PowerShell 7.6.6 宿主内**实测 = `DESKTOP-8RSV60V`（= 机器名，非空）。
  同一台机器、同一变量、两种宿主两种结果 ⇒ 原记「实测为空」只在 DSH 宿主下成立，**不能写成机器特征**；
  KQABATS 在 DSH 宿主内亦为空 —— 三条观测同源，结论仍是「不可靠」），
  用户 `psw`（`<HOME>`），Windows 11 专业版 10.0.**26300**（原 10.0.26200，累积更新后上浮；
  2026-10-29 @同机复测；**2026-10-30 复测仍为 26300，未变**）。
- **变化点（2026-09-28）**：旧机那份导出件**原先没有"旧机"标识**（文件名与正文都无），已改名为
  `siwpan旧机电脑硬件信息 - 腾讯电脑管家检测结果.txt`，与"新机"那份成对，避免日后误用。
  该改名以 `git mv` 语义入库（`R` 记录），并已在 commit 说明中留痕。


## 1. 盘位（2026-09-28 实测；2026-10-29 @`DESKTOP-8RSV60V` 复测订正 `D:` 文件系统）

| 盘 | 卷标 | 文件系统 | 容量 | 角色 |
| --- | --- | --- | --- | --- |
| `C:` | （系统） | NTFS | 465 GB | 系统盘；`<HOME>` 在家目录（含 `.workbuddy` 便携工具链） |
| `D:` | `save` | **NTFS**（原 exFAT） | 7,452 GB | 个人数据盘，**不是工作区**。⚠ **2026-10-29 @`DESKTOP-8RSV60V` 复测：文件系统已由 exFAT 变为 NTFS** ⇒ 原「exFAT ⇒ 不支持硬链接与目录联接」的限制**在该机不再成立**（是否为转换工具所为未取证，只记实测） |
| `F:` | `trash` | NTFS | 3,726 GB | 大依赖盘（Python / node / VS2022 / mingw64 / models …） |
| `G:` | `allin` | NTFS | 3,726 GB | **工作区 / 项目盘** |

**证据命令**：`Get-Volume | Select DriveLetter,FileSystemLabel,FileSystem,Size`；`Get-Disk` 复核总线类型（系统盘 NVMe，其余 USB）。

**2026-10-29 @`DESKTOP-8RSV60V` 复测实测**：`C:` NTFS 465 GB / `D:` `save` **NTFS** 7452 GB / `F:` `trash` NTFS 3726 GB / `G:` `allin` NTFS 3726 GB —— 四卷齐全、卷标未变，**唯一变化是 `D:` 的文件系统**（exFAT → NTFS）。

**2026-10-30 11:50 @`DESKTOP-8RSV60V` 复测（新增：可用空间 + 物理盘映射）**

| 盘 | 卷标 | 文件系统 | 容量 GB | 可用 GB | 对应物理盘（`Get-Disk`） |
| --- | --- | --- | --- | --- | --- |
| `C:` | （系统） | NTFS | 465 | 268 | #0 `GALAX BA1M0500F` NVMe 466 GB |
| `D:` | `save` | NTFS | 7,452 | 6,773 | #1 `SanDisk Desk SSD` USB 7,452 GB |
| `F:` | `trash` | NTFS | 3,726 | 1,049 | #2 `WD Game Drive` USB 3,726 GB |
| `G:` | `allin` | NTFS | 3,726 | 2,170 | #3 `WD Game Drive` USB 3,726 GB |

- 四卷齐全、卷标未变、`D:` 仍为 NTFS ⇒ 本节主表结论维持。
- ⚠ **订正「外置盘」口径**：§0 判据表记「闪迪 8001G + 西数 Game Drive 4000G ×2」，那是硬件导出件的**标称值**；
  `Get-Disk` 实测 **7,452 / 3,726 / 3,726 GB** ⇒ **提容量一律以 `Get-Volume` 实测为准**，标称值只作型号线索。
- ⚠ **`F:` 可用仅 1,049 GB（剩 28%）**，四卷中最紧，而它承担「大依赖盘」角色（Python / models / VS2022 / mingw64 / node）。
  涉及往 `F:` 写大件（模型、依赖、构建产物）前先看这一行。

> ⚠ **本节与两份 09-24 快照矛盾，以本节为准**（见 §5 冲突裁决）。

---

## 2. 工作区落点：**代码在 G:；数据侧已收缩**（2026-09-28 实测；2026-10-30 复测订正）

> **⚠ 2026-10-30 复测：本节标题原为「跨 G: 与 D: 两块盘」，现已不成立。**
> `D:\allin` 只剩 `dabao` 1 项，`D:` 侧**不再承担工作区数据根职能**；素材归集回到 **`<G_DRIVE>/assets`**（6 项）。
> `D:` 目前只保留两处**仍在位**的外部资产：`D:\deepseek-harness`（70 项）、`D:\deepseek harness GitHub`（69 项）。
> 详见 **§2.2 顶部订正块**。

> ⚠ 文档里"整个工作区在 <G_DRIVE>/ 一块盘上、目录契约一项不缺"的表述**已过期**。实测：**代码在 G:，数据在 D:。**

### 2.1 `<G_DRIVE>/`（项目盘，NTFS）—— 代码与工具链

| 目录 | 内容 |
| --- | --- |
| `<REPOS_ROOT>` | **137 个仓**（`仓名 = 目录名`，每个都有 `.git`）—— 项目主落点。**2026-11-03 @`DESKTOP-8RSV60V` 复测**：**137 目录 / 137 含 `.git` / 137 含 origin**（与 2026-11-02 一致，**本轮无增减**；远端 Gitee 实测 **138**，差额 = 本仓自身 `allin`，落在 `<G_DRIVE>/allin` 不在 `<REPOS_ROOT>`；远端 137 个项目仓与本机 137 目录**双向差集为 0**）。（2026-11-02：+1 仓 = `dsh-release-archiver`，当日建远端并推送 ⇒ origin 已补齐；原 2026-10-30 记 136/136/136）。（原 **117**，2026-10-14：117 目录 / 117 含 `.git` / 116 含 origin，唯一无 origin 的是 `pomdmer`；更早 116（2026-10-06）、114（2026-09-28））⇒ **15 天净增 18 个**；其中 2 个尚未进 `组合分级决策索引`（FACT-08，133 仓口径）：`write-agent`（2026-10-29 新建）、`sin-virtue-game`（已标退役、内容并入 `sin-virtue-cordis-host`，目录仍未归档） |
| `<G_DRIVE>/allin` | **本仓**（索引 / 治理 / 文档枢纽 / preset 载体），远端 `siwpan/allin`。**保留在仓根**：它是 preset 载体的自发现基准，搬它风险最高、收益最小（见 §6 P1） |
| `<G_DRIVE>/local` | **纯本地区**（2026-09-28 用户明确）：本地专用、**默认不对外发布**。含 `markdown`、`test\cordis-player` 等**本地仓**及若干暂存/归档目录。**要公开发布必须先迁到 `/repos/<仓名>` 并在那里建远端仓**（判据见 `SPEC-006 §3`） |
| `<G_DRIVE>/tools` | 工作区工具（**非仓**，含 `gate/`） |
| `<G_DRIVE>/Python314` `<G_DRIVE>/nodejs` `<G_DRIVE>/Git` `<G_DRIVE>/go` `<G_DRIVE>/cargo` | 运行时与工具链 |

> **2026-10-30 新增观察：`<G_DRIVE>/` 顶层已有 54 项，不再是"纯工作区盘"**
> 工作区之外还混着四类内容，判"某物在哪"时容易被它们干扰：
> 1. **游戏/下载**：`SteamLibrary`、`BaiduNetdiskDownload`
> 2. **磁盘检查恢复碎片**：`found.000`–`found.009`（共 **10 个**；`found.000` 12 项、`found.005` 2 项、`found.006` 3 项，其余空）
>    —— 这是**文件系统曾出过错的物证**，不是工作区内容，不要误当项目目录扫
> 3. **`_` 前缀临时/备份区**：`__archive_before_cleanup_20261026`、`_git_backup`、`_go_tmp`、`_safety_backup`、
>    `_guard_trash_test.txt`、`_tmp_<pid>_<hash>` ×5
> 4. **`Work_area`（471 项）**：含 `_INCIDENT-home-delete-2026-10-09.log`、`_RETRO-cordis-sync-and-incident.md` 等历史事故留证
> ⇒ 凡做"全盘扫描 / 去符盘 / 仓数统计"，**必须以 `<REPOS_ROOT>` 为根，不能以 `<G_DRIVE>/` 为根**。

### 2.1.1 `<REPOS_ROOT>` **137** 的差额对账（2026-10-30 首测，2026-11-03 更新）

> **2026-10-30 12:00 更新**：`组合分级决策索引` 已补录 4 个归档聚合仓（#136–#139，层 `③b 容器`），
> 分级表**总仓数 135 → 139**。本机对账式随之简化为 **136 = 139 − 3**（下表的「+4」已入表，不再是"表外项"）。
>
> **2026-11-02 更新**：本机新增 `dsh-release-archiver`（自动化建项，当日建远端并推送、转公开），分级表同日补 **#140**（层 `②`）
> ⇒ 本机 **137**、分级表 **140**，对账式 **137 = 140 − 3**；下表 3 项"表有本机无"不变。
>
> **2026-11-03 复测**：本机 `<REPOS_ROOT>` 仍 **137 目录 / 137 含 `.git` / 137 含 origin**（无增减）；
> 远端 Gitee 匿名 API 实测 **138**（含本仓 `allin` 自身）⇒ 远端 137 个**项目**仓与本机 137 目录
> **双向差集仍为 0**。分级表 140 条数据行编号 1–140 连续，对账式 **137 = 140 − 3** 不变。

把 `组合分级决策索引` 的 140 条数据行与本机 137 个目录做**双向差集**，两侧都没有"无法解释"的余项：

| 方向 | 项 | 解释 |
| --- | --- | --- |
| 分级表有 · 本机无（**3**） | `calculator`、`happy-childrens-day` | 2026-10-29 收拢进 `arcade`（`games/calculator`、`games/sixone`），远端仓已删（HTTP 204，复核 404） |
| | `sin-virtue-game` | 2026-10-29 目录移入归档区 `archive/sin-virtue-game-retired-20261029`（**移动非删除**，历史保全） |
| 本机有 · 分级表无（**0**） | — | 原 4 个表外项（`dev-toolkit` / `game-prototypes` / `media-prototypes` / `music-prototypes`）已于 2026-10-30 补录为 #136–#139，**表内已全覆盖** |

⇒ **137 = 140 − 3**，双向差集**零缺项、零表外仓**。

> ⚠ **方法（保留）**：只做单向差集会把"已收拢/已归档"误判成"分级表出错"，也会把"新建聚合仓"误判成"漏登记"。
> 必须先跑双向差集，逐项给出**处置来源**（收拢 / 归档 / 新建），才能说这个数是干净的 —— 同 `记录/记忆/2026-10.md` 2026-10-29「未分级要先用双向差集定性」条。
> **本次是反例转正例**：上一轮差集出来的 4 个"表外项"不是噪声，而是**表本身缺一类对象**（容器），补表比补差集更彻底。

### 2.2 `D:\`（数据盘，**NTFS**；原记 exFAT）—— ⚠ 工作区数据根**已不在** `D:\allin\`

> **⚠ 2026-10-30 复测：本节下表整表作废（历史留档）**
> `D:\allin` 现**仅剩 1 项 `dabao`**。下表所列 `D:\allin\{archive,assets,web,workbuddy,Temp,tmp,logs,job,_job,shurufa,venvs,powershell}`
> **全部不存在**（`Test-Path` 逐项实测 MISSING）。
>
> **现行落点（2026-10-30 实测）**：
> - **素材归集 = `<G_DRIVE>/assets`（6 项）**：`csmusic_stems` / `musicdown` / `musickit_transcode` / `radio_music_stems` / `transcode_work` / `yasuobao`
> - **归档区 = `<G_DRIVE>/archive`（**49 项**，原 43）** —— 唯一落点，见 §2.2 末行与 §6 P3
>   ⚠ **2026-11-06 复测订正**：**43 → 49**。按门禁判据口径（`iterdir()`，含点开头项）计 **49 项**
>   （**37 目录 + 12 文件**）；bash `ls` 口径为 46（差 3 项隐藏属性目录：
>   `allin-git-backup-before-filter-20260925` / `musickit_git_broken_bak` /
>   `{75C21EF1-43D8-4E80-8EB6-A205EAF38138}`）⇒ **原 43 与新 49 的差额 = 口径差异 + 2 项实质新增**，
>   其中**实质新增可点名 2 项**（ctime = 2026-11-03 05:37，即 2026-11-02 `dsh-release-archiver`
>   建项当日的收尾）：`musickit-fix-20260817-retired-20261103` / `musickit-installer-retired-20261103`。
>   ⇒ **口径纪律**：提归档区项数一律写明口径（判据口径 = `iterdir()`），否则口径不明。
> - **参考源码 = `<F_DRIVE>/notpython`（46 项 = 44 目录 + 2 文件）** —— 与旧记一致，仍在位
> - `D:\deepseek-harness`（70 项）、`D:\deepseek harness GitHub`（69 项）—— **仍在位**，与本表一致
> - `<G_DRIVE>/web`、`<G_DRIVE>/notpython`、`<G_DRIVE>/platform` —— 三者 `Test-Path` 均 **MISSING**（`<G_DRIVE>/platform` 已于 2026-09-28 并入 `<REPOS_ROOT>\platform`，见 §6 P1）
>
> ⇒ **判"东西在哪"必须看目录，不能看文档说它在哪** —— 本表的"D 侧旧称/新称"两列都建立在"D:\allin 是数据根"这个已失效前提上。

| 目录 | 内容 | 文档里的旧称 |
| --- | --- | --- |
| `<F_DRIVE>/notpython` | 本地参考源码（**44 个目录 + 2 文件**，`来源与许可表` 的主体）。**2026-10-08 复测订正**：原值 `D:\allin\notpython` **不存在**（`D:\allin` 现仅剩 `dabao`），`<G_DRIVE>/notpython` 亦不存在；现落点为 `<F_DRIVE>/notpython`，其 README 记录 2026-08-20 收容 18 个非 Python 项目 | 旧写 `<G_DRIVE>/notpython`、`D:\allin\notpython` |
| `D:\allin\archive` | ⚠ **2026-10-29 @`DESKTOP-8RSV60V` 复测：该目录当时\*\*不存在\*\***（`D:\allin` 下仅剩 `dabao`），原记「归档区 33 项」**不在 D: 侧**。实测归档区在 **`<G_DRIVE>/archive`**：含 `docs-nondoc-20260924`、`legacy-mirrors-20260928`（5 仓 789 MB）、`local-d-rebuild-20260924`、`allin-git-backup-before-filter-20260925` 等 ⇒ 原注「旧写 `<G_DRIVE>/archive`」所记的迁移**未发生或已回迁**。同日曾为归置 `sin-virtue-game` 临时新建此目录，**随即按统一管理并入 `<G_DRIVE>/archive` 并 `rmdir` 删除空目录** ⇒ **归档只有一个落点 = `<G_DRIVE>/archive`（39 项，2026-10-29）**，D 侧不再保留归档区 | 原记「旧写 `<G_DRIVE>/archive`」——**现行正是 G: 侧** |
| `D:\allin\assets` | 素材归集 | 旧写 `<G_DRIVE>/assets` |
| `D:\allin\web` | 网页类外部项目 | 旧写 `<G_DRIVE>/web` |
| `D:\allin\workbuddy` `CodeBuddy` | 另两套 AI 工作区 | 旧写 `<G_DRIVE>/workbuddy` |
| `D:\allin\Temp` `tmp` `logs` `job` `_job` `shurufa` `venvs` `powershell` | 临时区 / 日志 / 输入法 / 虚拟环境 | 旧写 `<G_DRIVE>/…` 同名 |
| `D:\deepseek harness GitHub` | **DSH release 源码归档区（周更自动化写入）**：64 个 `dsh-v*-source.zip/.tar.gz` + `extracted/`（20+ tag 的解包树）+ `.done_tags.txt`（已完成 tag 清单）。由 automation「deepseek-harness release 源码归档同步」每周一 09:00 增量拉取 GitHub `deepseek-ai/deepseek-harness` 的新 release。**2026-10-26 补录**：此前本表未收录该落点，导致「D 盘已不存在」的误判（见 `../记录/交接/2026-10.md`） | — |
| `D:\deepseek-harness` | **DSH 现役 checkout**（5.7 GB，HEAD 26d266ce，v1.1.0），运行中的那一份，**唯一的**。**2026-10-26**：旧检出 `<REPOS_ROOT>\deepseek-harness`（2.5 GB，同 commit）已合并其独有运行时状态后**移除** ⇒ 双检出隐患消解（此前「两份 DSH 检出同时在用」曾致 mid-session failure，见 `../记录/交接/2026-10.md`） | 旧写 `<REPOS_ROOT>\deepseek-harness` 为现役 |

### 2.3 已清理的残留（**2026-09-28 执行完毕**，留档备查）

| 路径 | 实测（清理前） | 处置 |
| --- | --- | --- |
| `D:\local\`（整树 124 文件） | `docs`/`tools` 有 `.git` 但**零提交**；`repos`/`platform`/`assets` 空；`archive\allin-preset-retired-20260924` 1 项 | ✅ **已删**。删除前用 SHA256 逐文件比对归档 `D:\allin\archive\local-d-rebuild-20260924\{docs,tools}`：**7/7 + 7/7 一致，零缺失零差异**（见 `记录/交接/2026-09.md` §80.4） |
| `<G_DRIVE>/local\tools-backup\{radio-20260823, radio-pre-merge}` | 互为完全相同，HEAD `eaabce9a` | ✅ **已删**。权威 `ls-remote` 证明该 HEAD 是远端 `refs/heads/3.0` 的祖先（内容已保留在远端） |
| `<G_DRIVE>/local\tools-backup\{video-20260823, video-pre-merge}` | 互为完全相同，HEAD `b1ef7f7c` | ✅ **先推后删**：2026-09-28 已把该分支推成远端 `refs/heads/video`（`ls-remote` 复核 = `b1ef7f7c`），**确认后才删本地两份** |
| `<REPOS_ROOT>\musickit\archived\tools-music-git-backup` | 107 文件 / 0.12 MB / 内含 1 提交的 `.git`；**本就被 `musickit/.gitignore:30 archived/*` 忽略、且不在索引里**（无需补规则） | ✅ **已移入归档**（用户判定「可回滚备份，删除也不影响项目主体」）：→ `archive/musickit-tools-music-git-backup-retired-20260928/`，`.git` 与那 1 个提交随迁，**可回滚性保留** |

---

## 3. 仓数口径（远端 ↔ 本地对账，2026-09-28 实测）

> **✅ 现行口径（2026-11-03 更新）**：
> - **远端仓总数 = 138** —— 跨机共识值，**唯一登记处**见 [`../../机器分区索引.md`](../../机器分区索引.md) §5
>   （2026-11-03 @`DESKTOP-8RSV60V` 匿名 API 分页实测：page1=100 / page2=38 / page3=0；
>   本节以下的 115 / 118 / 121 / 137 **全为历史时点值**）。
> - **本机 `<REPOS_ROOT>` 顶层 = 137**（2026-11-03 @`DESKTOP-8RSV60V` 复测：**137 目录 / 137 含 `.git` / 137 含 origin**；
>   与 2026-11-02 记 137/137/137 一致，本轮无增减。**远端 138 与本机 137 的差额 = 本仓自身** ——
>   `allin` 落在 `<G_DRIVE>/allin`，不在 `<REPOS_ROOT>`。
>   差额对账见 **§2.1.1**：137 = 140 − 3，双向差集零缺项）。
> - **远端 137 个项目仓与本机 137 目录双向差集为 0**（2026-11-03 实测：远端有本机无 = 0，本机有远端无 = 0）。
> - 提「远端仓数」一律查索引 §5；提「`/repos` 顶层」一律**现场实测**（随各机检出情况而变）。



> **2026-10-06 · 凭据落点（现行唯一事实源位置）**：本机凭据**只由 Windows 凭据管理器持有**
> （`cmdkey /list` 只列目标名，实测两条：`git:https://gitee.com`（用户 `siwpan`）、
> `git:https://oauth2@gitee.com`）。旧文件式登记（`<G_DRIVE>/私人令牌.txt` 六类密钥清单）
> **已失效**：2026-10-06 复测 `<G_DRIVE>/私人令牌.txt`、`<G_DRIVE>/allin\私人令牌.txt`、`<G_DRIVE>/platform\私人令牌.txt`
> **三处均不存在**；`/repos` 全 116 仓按 `调试铁律 52` 权威判据（正则 `https://[^/\s]+:[0-9a-zA-Z]{20,}@`
> 扫 `.git/config` 全文，含 `[branch]` 段）**0 命中**。
> **两条链独立**（`调试铁律 47`）：`git push` 走 GCM 自动取用；`gitee_release.py` 必须显式
> `--token` / `--token-file` / `GITEE_TOKEN`（本机 `GITEE_TOKEN` **未设置**）。
> 规则侧见 `SPEC-003 §敏感信息检查` 与 `SPEC-101 §0/§2`。

> **2026-10-06 复测（只测这两项，口径不变）**：远端仓总数 = **118**（匿名 API 分页，含本轮新增的
> `siwpan/3dworld`）；`<REPOS_ROOT>` 顶层 = **116** 目录，且 **116/116 含 `.git`、116/116 含 origin**。
> （原值：远端 116、`/repos` 顶层 114 —— 均按 §7.5 与 2026-09-28 实测口径。）
> 复测工具：`Invoke-RestMethod https://gitee.com/api/v5/users/siwpan/repos?per_page=100&page=N&type=all`
> + `Get-ChildItem /repos -Directory` 与逐仓 `.git/config` 扫。

> ⚠ **D: 侧本次不记账**：用户当时正在转移数据（数据根于转移期名为 `allin-1`，原名 `allin`），
> 其 `.git` 分布处于**变动中的中间态**，此刻记账会立刻过期。**待转移结束再补测。**

```
远端 gitee.com/siwpan                          = 115
   = 原 121 − 7（2026-09-28 已删的 7 个 *-legacy 镜像仓）+ 1（新增 lab）
   ⚠ 其中 lab 是**新增远端仓**：PORTFOLIO（2026-09-26 全量快照）里**没有** lab 条目 ⇒ 09-26 之后建的

本机 G: 侧 .git 总数（实测）                    = 125
   ├─ <REPOS_ROOT> 顶层                             = 114   ← 每个都有 .git、且**每个都有远端**
   ├─ <G_DRIVE>/allin                                  =   1
   └─ G: 其它位置（local\tools-backup 等）        =  10
D: 侧                                          =  未记账（转移中）

远端未被本地检出的                              =   0    ← 2026-09-28 前是 7（全是 *-legacy）；
                                                          那 7 个已镜像归档后删远端，差额自然归零
```

- **对账结论**：`115 已检出 = 115 远端` ✅ **完全平衡、未检出 0**；
  **不存在"本地有远端、远端无此仓"的仓**（`<REPOS_ROOT>` 实测**无远端仓数 = 0**）。
- **口径统一（2026-09-28 时点口径，⚠ 已被本节顶部的现行口径取代）**：提「远端仓数」一律 **115**；提「`<REPOS_ROOT>` 顶层」一律**现场实测**（2026-09-28 起 **114**）；提「本机 `.git` 总数」**以现场实测为准**（**不等于**项目数，含归档与非项目仓）。
- ⚠ 文档里的「`<REPOS_ROOT>` 108 仓」「111 仓」「113 仓」均为旧值，**已过期**。
- ⚠ 早先写的「无远端 3 = local\markdown、local\test\cordis-player、repos\musickit\archived\tools-music-git-backup」
  中，**第三项已处置**：该目录于 2026-09-28 移入归档区（用户判定"可回滚备份"），
  已不在 `<REPOS_ROOT>` 下。
- **口径统一（⚠ 与上一条自相矛盾，属更早时点，已被取代；保留作历史留档）**：提「远端仓数」一律 **121**；提「`<REPOS_ROOT>` 顶层」一律**现场实测**（2026-09-28 起 **113**）；提「本机 `.git` 总数」**以现场实测为准**（清理后约 129，含归档与非项目仓，**不等于**项目数）。
- ⚠ 文档里的 `/projects/<仓名>` 写法在盘位变更期曾指"项目盘下的仓目录"；**实测不存在 `projects` 目录**。

---

## 4. 运行时与工具链（2026-09-28 实测；2026-10-08 复测订正，解释器见 §4.1）

| 工具 | 现值 | 备注 |
| --- | --- | --- |
| Python | **本机主 Python = `<F_DRIVE>/Python\pythoncore-3.14-64\python.exe` → 3.14.6**；共 3 台，见 **§4.1 解释器清单** | 选型见 `SPEC-004 §48/§49`；**tkinter 是关键判据** |
| Node | **三份并存**，PATH 顺序即下列次序：① `...\node\versions\22.22.2-3.old.56124\node.exe`（v22.22.2，**`node` 命令首选**）② `...\node\versions\22.22.2-6\node.exe`（v22.22.2）③ **`<G_DRIVE>/nodejs\node.exe`（v26.10.0）** | 随 WorkBuddy 便携工具链 ×2 + G 盘独立安装 ×1。**2026-10-30 @`DESKTOP-8RSV60V` 复测重写**：<br>⚠ **原记「`versions/current` 指向 22.22.2-6」作废** —— `current` 实测为**空目录**（`LinkType`/`Target` 均空、`Attributes=Archive`），不是符号链接也不是 junction，**不能拿它判现役版本**。<br>⚠ **原记「`node` 命令未解析到任何版本」作废** —— 现实测 `Get-Command node` 首命中即 `.old.56124`（旧目录），`node -v` = v22.22.2、`npm -v` = 10.9.7 **均来自旧目录**。<br>⚠ **本文件此前完全未记 `<G_DRIVE>/nodejs\node.exe` = v26.10.0** —— 它是全机最高版本，排 PATH 第三，`npm run` 不会用到它，但直接调绝对路径会拿到 v26 ⇒ 版本相关故障先确认走的是哪一份。<br>⇒ 纪律：**判现役 Node 一律 `Get-Command node -All` 看顺序 + 逐个 `& <exe> -v`，不看 `current`、不看 PATH 单值** |
| npm | 同上目录 | |
| pnpm / tsx | `D:\deepseek-harness\node_modules\.bin\` | 由 DSH checkout 提供，非全局。**2026-10-08 复测订正**：现役 checkout 是 `D:\deepseek-harness`（原值 `<REPOS_ROOT>\deepseek-harness` 那次检出仍在盘上，但已不是运行中的那份，且它带着一个从 G: 启动的 esbuild 子进程）。|
| pwsh | **两处并存**：`<G_DRIVE>/powershell\7\pwsh.exe`（PATH **首选**）、`<TOOLS>/powershell\7\pwsh.exe` | 7.6.6。**2026-10-30 @`DESKTOP-8RSV60V` 复测重写**：⚠ **原记「`<TOOLS>/powershell\7\pwsh.exe` 实测不存在 —— 这正是 R5 卡住的物理成因」整条作废** —— `<TOOLS>/powershell\7` 现存**完整安装**（`pwsh.exe` 301,360 B + 全套 `System.*.dll`），`Get-Command pwsh -All` 返回两条，顺序是 **G: → D:**。<br>⇒ R5 风险的**准确表述**应改为：**PATH 首选 `G:` 侧 pwsh**，DSH 每条命令都从该映像启动，因此**对 G: 做离线修复前必须先确认 G: 侧 pwsh 没在跑**；这与「D: 侧缺失」无关（D: 侧是可用的备用/第二安装，不是不存在） |
| git | **`<G_DRIVE>/Git\cmd\git.exe`** | **2.55.0.windows.2**。**2026-10-30 复测订正**：原记 `<HOME>\.workbuddy\binaries\PortableGit\versions\2.55.0\cmd\git.exe`、版本 `2.55.0.windows.5` —— **路径与版本双错**。<br>⇒ 凡脚本里写死 PortableGit 路径的，在该机上会指向**非实际使用的**那份；判 git 一律 `Get-Command git` + `git --version` |

### 4.1 Python 解释器清单（**2026-10-08 实测**；选型前先测 `import tkinter`）

| 解释器 | 版本 | tkinter | pytest | 定位 |
| --- | --- | --- | --- | --- |
| `<F_DRIVE>/Python\pythoncore-3.14-64\python.exe` | **3.14.6** | **有**（Tk 8.6） | 9.1.1 | **本机主 Python**（用户指认；完整构建，位于 F: 大依赖盘） |
| `<G_DRIVE>/Python314\python.exe` | 3.14.7 | **有**（Tk 9.0） | 9.1.1 | ⚠ 含 `SPEC-004 §48` 的 CPython 缺陷；`foolproof-operation/.venv` 用的就是它 |
| `<HOME>\.workbuddy\binaries\python\versions\3.13.12\python.exe`（**目录名如此，实际 3.13.14**） | 3.13.14 | **无** | 无 | WorkBuddy 便携工具链；**精简构建**。⚠ 路径里的 `3.13.12` 是**目录名**，不是版本 —— 判版本一律 `python -V`（`SPEC-004 §49`） |
| `<F_DRIVE>/Python314_embed_backup\python.exe` | 3.14.6 | **有**（Tk 8.6） | 有（pip 26.2.1） | **旧路径 `<F_DRIVE>/Python314` 的备份/对应物**（embeddable 布局：带 `python314.zip` + `._pth`；44 项 / 1626 MB） |

**2026-10-30 11:50 @`DESKTOP-8RSV60V` 逐台复测（`-V` + `import tkinter` 双验）**——四台全部在位、版本与 tkinter 状态**与上表完全一致**，无订正：

| 解释器 | 实测版本 | tkinter |
| --- | --- | --- |
| `<F_DRIVE>/Python\pythoncore-3.14-64\python.exe` | 3.14.6 | tk 8.6 ✅ |
| `<G_DRIVE>/Python314\python.exe` | 3.14.7 | tk 9.0 ✅ |
| `<HOME>\.workbuddy\binaries\python\versions\3.13.12\python.exe` | 3.13.14 | **`ModuleNotFoundError: No module named 'tkinter'`** ❌（本次直接复现） |
| `<F_DRIVE>/Python314_embed_backup\python.exe` | 3.14.6 | tk 8.6 ✅ |

- ⚠ **新增（PATH 口径）**：`Get-Command python -All` 只命中 **`<G_DRIVE>/Python314\python.exe`** 与
  `<HOME>\AppData\Local\Microsoft\WindowsApps\python.exe`（**Microsoft Store 存根**，不是真解释器）。
  ⇒ **`<F_DRIVE>/Python` 那台虽是"用户指认的主 Python"，却不在 PATH 首位、根本不在 PATH 里**；
  裸跑 `python` 拿到的是 **3.14.7（G: 侧）**，不是 3.14.6。
  ⇒ 纪律：**凡要用「主 Python 3.14.6」，必须写绝对路径或 `sys.executable`，不能靠 `python` 二字**。

- ⚠ **`.workbuddy` 的 3.13.14 没有 tkinter ⇒ 依赖 tkinter 的项目不要用它**。
  实证（2026-10-08）：`foolproof-operation` 用它建 venv 后 `smoke_test.py` / `gui.py` 直接
  `ModuleNotFoundError: No module named 'tkinter'`；改回 3.14.7 建的 venv 后同一套测试
  **310 passed / 1 failed（已证既有）/ 5 skipped**。
  **同类坑今天出现两次**（另一次是某仓 bat 的候选解释器链）⇒ **选解释器先跑 `-c "import tkinter"`，别只看版本号**。
- ⚠ **`<F_DRIVE>/Python314` 本身已不存在**（2026-10-08 实测）。2026-10-06 全工作区去符盘时改掉的 61 处
  `<F_DRIVE>/Python314\python.exe` 引用，**指向的都是这个已消失的解释器**；现存对应物是上表第 4 行的
  `<F_DRIVE>/Python314_embed_backup`（3.14.6，功能完整）。若确需"恢复旧行为"，**也不要把绝对路径写回代码**
  ——按 `SPEC-001 §铁律 5` 用 env / 相对路径 / `sys.executable`。
- ✅ **已实测（2026-10-08，用 `§48` 自己的最小复现，四台同跑）**：3.14.7 / 3.14.6 ×2 / 3.13.14 **全部 `exit 0`**
  ⇒ **`§48` 的"3.14.7 必崩"截至今日不成立**（可能已被上游修复，但 `python -V` 仍报 3.14.7）⇒ 该条**降级为判定线索**，
  选型见 `SPEC-004 §49`（已按本轮实测重排，并新增"**先测 `import tkinter`**"纪律）。
  唯一失败的台是 `<F_DRIVE>/Python314_embed_backup`：**相对与绝对导入都 exit 1 带 traceback** ——
  根因是 **embeddable 布局的 `._pth` 隔离**（脚本目录不进 `sys.path`），**不是** `§48` 的缺陷
  ⇒ **embeddable 构建不能当普通解释器用**（这也解释了当年那些基于 `<F_DRIVE>/Python314` 的 venv 为何从不工作）。

> ⚠ **`$env:ELECTRON_RUN_AS_NODE` 在 DSH 会话内被注入**（仅 Process 作用域）：验证 Electron 或启动 Electron 应用前必须清掉（`SPEC-004 §14`）。

---

## 5. 冲突裁决（**本节是"以实测为主"的落点**）

### 5.1 盘位：两份 09-24 快照自称"<F_DRIVE>/G: 已移除"，与实测相反

| 声明出处 | 声明内容 | 实测（2026-09-28） |
| --- | --- | --- |
| `记录/快照/新机配置汇总_2026-09-24.md` 顶部订正块 | 「<F_DRIVE>/G: 与大 D: 均已移除，现行 **C/D/E 三盘**、工作区根 `/projects/`」 | **C/D/F/G 四卷均在**；`E:` 不存在；`<G_DRIVE>/projects` 不存在 |
| `记录/快照/本机硬件与差异摘要_2026-09-24.md` 顶部订正块 | 同上 | 同上 |
| `记录/快照/新机挂载事实_2026-09-24.md` | 「G: 卷标 `allin` = 项目盘；F: 卷标 `trash` = 大依赖盘」 | ✅ **与实测一致** |
| 新机硬件导出件（2026-09-27） | 硬盘清单含**两块西数 Game Drive 4000G** + 闪迪 8001G | ✅ **与实测一致**（即 <F_DRIVE>/<G_DRIVE>/D:） |

**裁决**：以实测 + 硬件导出件为准 ⇒ **<F_DRIVE>/<G_DRIVE>/D: 在位，`新机挂载事实` 正确，两份快照的订正块错误**。
按 `SPEC-004 §57/58`：快照内容**按历史保全不改正文**，其"事实源"自我声明作废；现行值以本文件为准。

> **为何两边都"看着像事实源"**：09-24 至 09-27 期间盘位观测出现过互相矛盾的记录（`SPEC-004 §57/58` 已完整留档，
> 含"同晚另一会话全程 C/D/F/G 在位"的实测）。本文件不重写那段历史，只声明**现行值**。

### 5.2 仓数：108 / 111 / 121 三个数字各有出处

| 数字 | 出处 | 是什么 |
| --- | --- | --- |
| **108** | `SPEC-001 §铁律 4`（2026-09-24 实测）、多处旧文 | 当时 `<REPOS_ROOT>` 的**顶层仓数**，已过期 |
| **111** | 2026-09-28 实测 | 现在 `<REPOS_ROOT>` 的顶层仓数 |
| **121** | 远端 Gitee API 匿名全量（2026-09-28 复核仍为 121） | **远端仓总数** |

三者**不冲突**（口径不同），但旧文未标口径 → 已在本文件统一：**提"远端仓数"一律 121；提"`repos` 顶层"一律现场实测**。
⚠ **订正（2026-11-03）**：这里的 **121** 是 **2026-09-28 的时点值**；**现行远端仓总数 = 138**（2026-11-03 匿名 API 分页实测）
（2026-10-30 实测，唯一登记处见 [`../../机器分区索引.md`](../../机器分区索引.md) §5），本表仅作历史留档。

---

## 6. 待裁项（本次不擅自处置）

| # | 事项 | 现状 | 需谁定 |
| --- | --- | --- | --- |
| P1 | 仓布局统一"一仓一目录" | ✅ **已执行（2026-09-28）**：`allin-platform` 与 `novel-run` 已 `Move-Item` 并入 `<REPOS_ROOT>\`（保留 `.git` 与历史，搬前均 `ls-remote` 核实 IN_SYNC）。**`<G_DRIVE>/allin` 本仓保留在仓根**（preset 载体自发现基准，风险最高收益最小） | 已办 |
| P2 | 重复检出与残留脚手架 | ✅ **已执行**：`D:\local` 整树（124 文件）已删（删除前 SHA256 逐文件比对归档 **7/7 + 7/7 一致**）；`radio-20260823`/`radio-pre-merge` 已删（内容在远端 `3.0`）；`video-*` **先推后删**（已推成远端 `video` 分支并复核） | 已办 |
| P3 | 远端 7 个 `*-legacy` 仓 | ✅ **已执行（2026-09-28）**：5 个可判冗余的已**先镜像归档（789 MB，5/5 完整性核对通过）再删远端**（HTTP 204 × 5，`ls-remote` 复核 404）。`literary-legend-legacy` 与 `requirements-legacy` 按三查结论**保留**。详见 §7.5 | 部分已办（余 2 个按判据不可删） |
| P4 | `本机硬件与差异摘要` / `新机配置汇总` 两份快照的订正块是否加"本条与实测相反"批注 | 未改（按历史保全原则；裁决已记录在 §5.1） | 待定 |
| P5 | `novel-run` 的 `.gitignore` 漏覆盖 `_prov_tmp/` `_sec_out/` `_sec_poc/` | ✅ **已执行**（`novel-run` 提交 `c6b29b4` 并推送）：补 4 组规则，`git check-ignore` 逐条验证 —— 8 项应忽略全部忽略、2 份交付物正确纳入跟踪。⚠ 顺带实测到一个 gitignore 锚定陷阱（含内部斜杠的模式锚定在 .gitignore 所在目录），已写进文件注释 | 已办 |
| P6 | `allin-platform` 的既有门禁阻断 2 条（H8 行尾假改动、H6 借鉴记账缺项） | 未动（建议单独排期；H8 的真因是 `core.autocrlf=true` 而仓内无 `.gitattributes`） | 待定 |
| **P7** | **补录各机独有观测** —— 分区结构已于 2026-10-30 建立（索引 + 每机一件，见 [`../../机器分区索引.md`](../../机器分区索引.md)） | ✅ **已完成（2026-10-30 11:50 @`DESKTOP-8RSV60V` 全量复测）** —— 本机侧订正 9 处、新增 5 处：<br>① `$env:COMPUTERNAME` 改为**宿主观测**（DSH 空 / WorkBuddy 非空）；② `<TOOLS>/powershell\7\pwsh.exe` **现存**，R5 表述改写；③ git 路径+版本双订正；④ Node 三份并存 + `current` 为空目录 + 新记 `<G_DRIVE>/nodejs` v26.10.0；⑤ `<REPOS_ROOT>` **136** 并附 §2.1.1 差额对账；⑥ `<G_DRIVE>/archive` **43**；⑦ **D 侧落点整表作废**，素材归 `<G_DRIVE>/assets`；⑧ `<G_DRIVE>/local` 已清理至 3 项；⑨ G 盘顶层 54 项非纯工作区。<br>另新增：盘位可用空间 + 物理盘映射（§1）、Python PATH 口径（§4.1）、44/46 项复核（§2.2） | **已办** |

---

## 7. 重复项查重结论（2026-09-28 实测，供逐项报批用）

> 按 `SPEC-003 §冗余/退役判定三查`：**列功能面 → 逐面找实证接任者 → 无接任者不可删**。
> 判据一律用**权威** `git ls-remote`（远端 ref 哈希）判祖先性，**不用 `origin/BR` 缓存**。

### 7.1 `<G_DRIVE>/local\tools-backup\` 四个检出（origin 全是 `siwpan/private-radio-stations`）

| 目录 | 分支 / HEAD | 两两关系 | 权威远端是否已包含该 HEAD | 判定 |
| --- | --- | --- | --- | --- |
| `radio-20260823` | `3.0` / `eaabce9a` | 与 `radio-pre-merge` **完全相同** | ✅ 是 `refs/heads/3.0`（`8cfa5454`）的祖先 | **可删**（接任者 = 远端 `3.0` 分支，且比本地更新） |
| `radio-pre-merge` | `3.0` / `eaabce9a` | 同上 | ✅ 同上 | **可删**（同上） |
| `video-20260823` | `video` / `b1ef7f7c` | 与 `video-pre-merge` **完全相同** | ❌ **不是任何远端分支的祖先**（对 `2.0`/`3.0`/`archived`/`archived-video`/`master` 五个权威哈希逐一验过） | **⚠ 不可删 —— 唯一副本** |
| `video-pre-merge` | `video` / `b1ef7f7c` | 同上 | ❌ 同上 | **⚠ 不可删**（同上） |

- **`video-*` 的正确处置顺序**：先把这 4 个提交推成远端分支（如 `video` 或并入 `archived-video`）→ 用 `ls-remote` 复核 → **之后**才谈删除。**先推后删，不可颠倒**（2026-09-02 musickit radio 直播面误删即此类事故）。
- **本次踩到并纠正的坑（值得记）**：第一次判祖先性时我用了本地 `refs/remotes/origin/video`，得出"已被远端包含"的**错误**结论；而权威 `ls-remote` 里**根本没有 `video` 分支**（只有 `archived-video`）—— 那个 ref 是**过期缓存**。`git fetch --prune` 后它消失。⇒ 印证 `SPEC-004 §调试铁律 25/37/47`：**同步与包含关系只信 `ls-remote`**。

### 7.2 `D:\local\` 残留脚手架

| 路径 | 实测 | 判定 |
| --- | --- | --- |
| `D:\local\docs` | 有 `.git` 但**零提交**（`rev-parse HEAD` 解不出）；6 个文件在 `<G_DRIVE>/allin\docs` 均无同名对照 | **可删**（内容已存档于 `D:\allin\archive\local-d-rebuild-20260924\docs`，69 文件） |
| `D:\local\tools` | 有 `.git` 但**零提交**；仅 `.githooks` + `gate/` | **可删**（存档 51 文件） |
| `D:\local\{repos,platform,assets}` | 空目录 | **可删** |
| `D:\local\archive\allin-preset-retired-20260924` | 1 项 | 建议随存档一并并入 `D:\allin\archive\` |

### 7.3 无远端的本地仓（原 3 个 → **2026-10-30 复测：实际已不成立**）

> **2026-10-30 @`DESKTOP-8RSV60V` 复测订正**：本表前两行的仓**已不在盘上**。
> `<G_DRIVE>/local` 现存 **3 项**：`_CLEANUP_MANIFEST_20261026.md`（清理清单）、`archived\localplayer.pem`（1 个 pem）、
> `miu2d\`（**有 origin、非本机自有**：`https://github.com/luckyyyyy/miu2d.git`，`main` 分支，404 提交）。
> ⇒ `<G_DRIVE>/local\markdown` 与 `<G_DRIVE>/local\test\cordis-player` 的"唯一副本、不可删"约束**随之解除**（已按清单处置），
> 原判定仅作历史留档。**第三行 `musickit\archived\tools-music-git-backup` 未复核**（不在 `<G_DRIVE>/local` 范围，待单独查）。

| 路径 | 实测（2026-09-28） | 判定（历史，⚠ 前两行已失效） |
| --- | --- | --- |
| `<G_DRIVE>/local\markdown` | 2 提交、无 origin | **不可删**：是唯一副本。建议先建远端仓（铁律 0/4）再谈归置 —— ⚠ **2026-10-30 复测：目录已不存在** |
| `<G_DRIVE>/local\test\cordis-player` | 6 提交、无 origin、最后提交 2026-09-28 | **不可删**：同上 —— ⚠ **2026-10-30 复测：目录已不存在** |
| `<REPOS_ROOT>\musickit\archived\tools-music-git-backup` | 1 提交、无 origin、`archived/` 下 | **不可删**：同上；且已在归档目录内，处置优先级最低 |

### 7.4 远端 `*-legacy`（7 个，本地均未检出）—— **内容级查重已完成**

> 依据：`冗余/退役判定三查`（`SPEC-003`）—— 列功能面 → **逐面在接任者里找实证** → 无接任者不可删。
> 数据来源：Gitee 匿名 API 实拉（2026-09-28）—— 各仓**全部分支**（= 集合仓的功能面）+ **`master` 顶层树**；
> 候选接任者按顶层项**逐项比对重合率**。原始输出：`legacy_branches.json` / `legacy_trees.json`（会话工作区）。

**集合仓的形态事实**：这 7 个仓是 2026-08-27「集合仓拆 91 仓」时退役改名的。
**每个项目 = 一个分支**（拆分时转成独立仓）；`master` 是**集合态**，多数已清成 stub。

| legacy 仓 | `master` 内容 | 项目分支 | 分支接任者 | `master` 接任者（重合率） | 判定 |
| --- | --- | --- | --- | --- | --- |
| `ai-collection-legacy` | **无 master** | 5：gan / ling-train / novel_generator / procedural_video / weor | 全部同名独立仓 ✅ | — | **可判冗余** |
| `game-collection-legacy` | 仅 stub（`.gitignore`+LICENSE+README） | 7：MCclone / arcade / cordis_snake / dwarf_scrolls / fish / mahjong / sandbox | 全部同名独立仓 ✅ | 无内容可比 | **可判冗余** |
| `literary-legend-legacy` | **真实项目 22 项** | 仅 `master` | ⚠ 无同名仓 | `legend`：**仅 32%**（顶层交集 7/22） | ⚠ **不可删 —— 需深核** |
| `media-collection-legacy` | 仅 stub（LICENSE+README） | 6：cellular_automaton / midi / mp / photo / shikonghuaban / yuanbao | 全部同名独立仓 ✅ | 无内容可比 | **可判冗余** |
| `music-legacy` | **真实项目 17 项** | 2：musickit / radio | `musickit` ✅ / `radio` → `private-radio-stations` ✅ | `music-prompt-generator`：**100%**（17/17 全中） | **可判冗余** |
| `requirements-legacy` | **真实项目 22 项** | 仅 `master` | ⚠ 无同名仓 | `foolproof-operation`：**91%**（20/22） | ⚠ **先转移 2 个文件再删** |
| `tools-collection-legacy` | 仅 stub（LICENSE+README） | 25：art_video_gen / audiotool / … / yasuo | 全部同名独立仓 ✅ | 无内容可比 | **可判冗余** |

**两个"不可直接删"的具体缺口（实证）**

1. **`literary-legend-legacy`（重合率 32%）**：`legend` 是**重写版**（顶层是 `ecs` / `mvc` / `mvvm` / `common` / `skills` 等新架构），
   而 legacy 独有 **12 项旧实现**：`domain/`、`parsing/`、`rendering/`、`save_load/`、`commands/`、`events/`、`network/`、
   `data_loader.py`、`expand_content.py`、`expand_xlsx.py`、`gen_xlsx.py`、`game_data_expanded.xlsx`。
   ⇒ **旧实现只此一份**，删掉即永久丢失（这正是「无接任者不可删」的字面情形）。要删，须先确认这些面**确实被 `legend` 弃用且不需要留证**，或先把它们归档到本地 `archive/`。
2. **`requirements-legacy`（重合率 91%）**：仅 2 项未被接任 —— `requirements_categories.json`、`失败日志.txt`。
   ⇒ 先判断这两项是否还有价值（前者可能是分类数据、后者是当时的失败样本），有价值就**先转移到 `foolproof-operation`** 再谈删仓。

**另外四条即使"可判冗余"也要明白在删什么**：删掉的是**拆分前的历史快照**（每个项目分支在 2026-08-27 那一刻的形态）。
独立仓此后已各自演进，快照不可再生。`SPEC-003 §创新三原则 3` 明文「历史与资产（legacy 仓、tag、release、归档区）**永远保全**」——
因此本项与用户"备份仓查重后移除"的指示存在**规则冲突**，须用户显式拍板；**本次一律不动**。

**若要执行移除，最小安全路径**（逐仓、可验）：
① 先本地 `clone --mirror` 该 legacy 仓到数据盘 `archive/`（保住全部分支与历史）→ ② `ls-remote` 复核镜像完整 →
③ 再用 API 删远端仓 → ④ 在 `archive/` 留 `MANIFEST.md` 记录原仓名与删除日期。这样"移除"退化为"降级为离线归档"，与"历史永远保全"不再冲突。

### 7.5 P7 执行结果（2026-09-28，用户放行后执行）

按上面 §7.4 的"最小安全路径"**逐仓执行完毕**，**只删了 5 个"可判冗余"的**：

| 步骤 | 结果 |
| --- | --- |
| ① `git clone --mirror` → `archive/legacy-mirrors-20260928/` | ✅ 5 仓合计 **789 MB** |
| ② 完整性核对 | ✅ **5/5 全绿** —— 权威 `ls-remote` 的每个 ref 在镜像里按哈希命中（5/11/11/4/26 个），`git fsck --connectivity-only` 干净 |
| ③ 写 `MANIFEST.md`（原远端 URL / 体量 / 分支标签数 / 完整性判据 / 恢复命令 / ref 快照） | ✅ 5 份 |
| ④ `DELETE /repos/siwpan/<name>` | ✅ **HTTP 204 × 5** |
| ⑤ 删后复核（**权威判据：匿名 `ls-remote`**） | ✅ **5/5 `404 not found!`** ⇒ 确认已删 |

- **已删（2026-09-28，共 7 个）**：`ai-collection-legacy`、`game-collection-legacy`、`media-collection-legacy`、`music-legacy`、`tools-collection-legacy`，以及当日晚些时候用户明确「这两个其实是备份」后追加的 `literary-legend-legacy`、`requirements-legacy`。
  - `literary-legend-legacy`：仓 README 顶部自带退役横幅 ——「**本仓为 legacy 归档仓**（2026-08-27 退役）。现行项目见 siwpan/legend（文字传奇）；本仓仅保留历史，不再更新。」
  - `requirements-legacy`：用户口径「它就是 `foolproof-operation`」。其实测另有 2 份未被接任的文件（`requirements_categories.json`、`失败日志.txt`），随镜像一并保全。
- ⚠ **一条判定订正（2026-09-28）**：我起初给出的删除理由是「与并存的同名仓 `literary-legend` / `requirements` 逐 ref 哈希完全相同」。**那个论证是错的** —— 事后查 `PORTFOLIO.md`（2026-09-26 全量快照）发现这两个名字**从来没有独立条目**，它们根本是**同一批仓的旧名**；Gitee 改名后保留旧路径**重定向**，所以 `ls-remote <旧名>` 返回同样哈希。真正的依据是**仓自述 + 用户口径**。**教训：判断「两个仓是否重复」第一步要确认它们是不是两个仓 —— 只看哈希会得出假结论。**
- 远端仓总数 **121 → 116**。
- ⚠ **复核判据的教训**：首版用匿名 `GET /repos/{owner}/{repo}` 判存在性 —— 该接口**对匿名请求恒返回 403（限流）**，
  删除前后同值 ⇒ **不携带信息**；一度被误读成"删了却还在"。改用 `ls-remote` 才得到决定性证据。
  已立为 `SPEC-004 §调试铁律 65`。

---

## 8. 跨仓环境变量（2026-10-08 复测）

| 变量 | 用途 | 宿主仓 / 读取点 | 未设时的行为 |
| --- | --- | --- | --- |
| `KONTAKT_TRANSCODE_ROOT` | Kontakt 音色库（NKX/NCW）转码的数据根 | **`<REPOS_ROOT>\musickit`** → `remix\tools\make_{brass,bst,bww1}_wanted.py`（3 个脚本各读一次 `os.environ.get(...)`） | 回落到相对路径 `kontakt_transcode`（**按 cwd 解析**） |
| `RIME_SRC` | 中州韵/雾凇拼音（rime-ice）源码根 | **未定位**（见下） | —（找不到消费者） |

- **命名一致性复核（2026-10-08）**：`KONTAKT_TRANSCODE_ROOT` 只出现在**一个仓、一个名字**下，3 个脚本写法完全一致
  ⇒ **不存在"同一含义多个名字"的分叉，因此没有需要"统一"的命名**。原登记（交接档 §107.4 P2）预设的"命名不一致"未获证实。
- **`RIME_SRC` 未获证实**：2026-10-08 扫 `<F_DRIVE>/notpython`(44 目录)、`<G_DRIVE>/local`、`<G_DRIVE>/tools`、`<G_DRIVE>/allin`、`D:\allin`、
  `<REPOS_ROOT>\{musickit,allin-platform,lab}` 与 `<F_DRIVE>/shurufa`（rime-ice 本体就在 `<F_DRIVE>/shurufa\rime-ice-main`）
  —— **0 处定义点、0 处读取点**。在找到真实读取点之前**不写进任何仓文档**，避免为不存在的变量造文档。
- **宿主不可回滚**：`<F_DRIVE>/notpython\kontakt_transcode` **不是 git 仓**（无 `.git`），改它之前先按 §0 口径备份。
- 读法约定：跨仓脚本引用数据根时**优先环境变量、未设则按 cwd 相对解析**（与 `调试铁律 5`「去符盘」同一口径）。
- **2026-10-30 11:50 @`DESKTOP-8RSV60V` 现值实测（三者均未设置）**：
  `KONTAKT_TRANSCODE_ROOT` = **空**（未设置 ⇒ 回落 `kontakt_transcode` 相对 cwd 解析）；
  `RIME_SRC` = **空**（仍未获证实，与 2026-10-08 结论一致）；
  `GITEE_TOKEN` = **未设置**（`gitee_release.py` 必须显式 `--token` / `--token-file`，与 §3 凭据链一致）。
- ⚠ **机器归属**：本节记的是 **`DESKTOP-8RSV60V` 那台**的现状；另一台（`DESKTOP-KQABATS`）的
  `KONTAKT_TRANSCODE_ROOT` **无消费者**（该机 musickit 检出较旧，2026-08-21），差异见
  [`../DESKTOP-KQABATS/DESKTOP-KQABATS.md`](../DESKTOP-KQABATS/DESKTOP-KQABATS.md) §6。

---

## 9. 推送与远端镜像（@`DESKTOP-8RSV60V` 侧，2026-10-29 复测）

| 项 | 现值 |
| --- | --- |
| `remote.origin.url` | `https://gitee.com/siwpan/allin.git` |
| `remote.origin.pushurl` 条数 | **2**：Gitee + `git@github.com:siwpan95/allin.git` |
| 独立 remote | 另有 `github` = `git@github.com:siwpan95/allin.git`（fetch/push） |
| 推送口径 | **一次 `git push` 依次打两条**（Gitee + GitHub 镜像） |
| 核对口径 | **Gitee 与 GitHub 两侧 `ls-remote` 都要核** |

- **作业口径**：`git rev-parse HEAD` 与 **Gitee 与 GitHub 两侧** `git ls-remote` 均逐字符相等、
  `rev-list --left-right --count` 为 0/0、工作树干净。
- **它正是上游 `bab074d` 所说的「远端侧」**，GitHub 镜像由它推送。
- **2026-10-30 11:50 @`DESKTOP-8RSV60V` 复测：上表四项全部维持** ——
  `remote.origin.url` = `https://gitee.com/siwpan/allin.git`；`--get-all remote.origin.pushurl` **2 条**
  （Gitee + `git@github.com:siwpan95/allin.git`）；独立 `github` remote 仍在；一次 `git push` 依次打两条。
  ⇒ 本条**无订正**，与 `@DESKTOP-KQABATS` 侧（pushurl 0 条）**仍是对照口径，勿套用**。
- **另一台的对照**（口径相反，勿套用）：[`../DESKTOP-KQABATS/DESKTOP-KQABATS.md`](../DESKTOP-KQABATS/DESKTOP-KQABATS.md) §7。

---

## 10. 本机事件台账（换机落点复核 + 硬件导出件脱敏；2026-11-25 由 SIWPAN 侧**从 SPEC-003/004 代为归档**，本机复验后可订正）

> 归档说明：完整经过以本节为准（原记录在 SPEC-003/004 正文，已按「起因经过归各机、
> 规范只留怎么解决」的口径收敛为中性表述）；本机复验后如有出入直接改本节。

### 10.1 换机落点复核实测（2026-09-25，本机 / 用户 psw）—— SPEC-003 案例归档

照抄原型机的落点表，逐条实测核出四处不符（**都不是文档笔误**，是「换机后没做落点复核」的必然结果）：

| 文档所写（原型机） | 本机实测 | 后果 |
|---|---|---|
| Python = `<F_DRIVE>/Python314\python.exe` | **F: 卷不存在**；实际 `<TOOLS>/Python314\python.exe`（已在 PATH，含 openpyxl 3.1.5） | 照抄即「找不到文件」 |
| 凭据 `~/.git-credentials`（`/Users/13122/…`） | `/Users/13122` 不存在；`~/.git-credentials` 也不存在；`credential.https://gitee.com.helper=store` 未配 | 照抄取令牌必失败 |
| 全局已配 `user.name` / `user.email` | **全局为空**；各仓靠仓库级配置（siwpan / siwpan@users.noreply.gitee.com） | 新 clone 的仓 commit 报 `Author identity unknown` |
| 「F/G 盘已移除，仅 C/D/E 三卷」 | <F_DRIVE>/G: 都在（原型机的外置盘已接到本机） | 结论方向相反 |

两条纪律的正文见 SPEC-004 调试铁律 46（同一批文档、同一次实测）。

### 10.2 硬件导出件入库「脱敏四步」（2026-09-27/28）—— SPEC-004 案例归档

- 新增：`siwpan新机电脑硬件信息 - 腾讯电脑管家检测结果.txt`（台式机 DESKTOP-8RSV60V，
  腾讯电脑管家导出 2026-09-27 23:17:37），置于仓根，与旧机版（6f69fc7 笔记本导出件）并列成对。
- 脱敏处置（照 6f69fc7 方法论第二次执行）：4 块硬盘序列号（GALAX 500G / 闪迪 8T / 西数 4T x2）
  与有线网卡 MAC 一律掩为「已脱敏」，文件头加脱敏声明行；CPU 序列号是 CPUID 签名（同型号相同）
  保留；主板序列号为出厂占位符原样保留；UTF-8 BOM 与 CRLF 行尾字节级保持，只做定点替换。
- 实测：脚本断言 5 标识各命中 1 次（无放大无遗漏）、落盘后独立复核掩码 6 处、复扫残留 0；
  `git grep -F` 遍历全历史核对，6 标识全部 absent——本次推送即其首次公开。
  **推送前全历史逐标识人工核对是这类内容唯一防线**（repo_hygiene 的 H5 只认密钥形态）。
- 提交与推送：c47ae3e 推送成功，`ls-remote` 核对 IN_SYNC。
- 遗留待办闭环（2026-09-28 00:15 全哥确认）：原始未脱敏导出件已由全哥删除，
  `git status` 工作树全净，遗留待办关闭。
- **沉淀（脱敏四步，两台机器两次执行零偏差，后续照此办理）**：
  ① 掩码唯一标识（各盘序列号 / MAC / 唯一识别码）；
  ② 保留非唯一事实（CPUID 签名 / 出厂占位符 / 型号·频率·日期等）；
  ③ 字节级保持 BOM 与行尾，只做定点替换并以计数断言防放大遗漏；
  ④ 推送前 `git grep -F` 遍历全历史逐标识核对，确认全部 absent。

### 10.3 2026-11-25 复验订正（只增不改；上两节为当时快照，本节为现值）

> @`DESKTOP-8RSV60V` 按交接卷 §二百二十 V2 要求对上两节逐条现场复测，四处已漂移，在此补现值；
> 旧值不删、不回写上文（史实只增不改）。

| # | 当时记值（§10.1 / §10.2） | 2026-11-25 实测现值 | 判读 |
| --- | --- | --- | --- |
| 1 | `<TOOLS>/Python314/python.exe` 已在 PATH | `E:` 卷不存在；主解释器 `<G_DRIVE>/Python314/python.exe`（3.14.7）在位，PATH 首位为 WorkBuddy 便携 3.13.12 | 换机后盘位重排，**不是文档笔误** |
| 2 | 全局 `user.name` / `user.email` 为空，各仓靠仓库级配置 | 全局与仓库级同为 `siwpan` / `siwpan@users.noreply.gitee.com` | 全局身份已补配（何时补配未查，不臆断） |
| 3 | `~/.git-credentials` 不存在且 Gitee helper 未配 | 两项实测仍不存在/未配；Gitee 认证实际走 GCM store 的其他落点 | 结论不变，但「取令牌必失败」的推论已过期（仓内推送实跑可用） |
| 4 | registry 145 条目 / 发布区 138 仓（§10 归档时点） | registry **82** / 发布区 **75** 仓（75/75 含 `.git` 与 origin） | §11-24 两次清理（冻结 58 + 归档 9）后的新基线，见交接卷 §一百九十七 |

---


> **月账归属（2026-11-25 起）**：本机月账写 `docs/事实源/机器/DESKTOP-8RSV60V/月账/YYYY-MM.md`（本机自持，铁律 6）；共有月账 `docs/记录/记忆/` 已于 2026-12-07 解散（内容归位，git 历史可检出）。
> 约定与理由见 [`机器分区索引.md`](../../机器分区索引.md)「月账与交接的归属」。

*本文件是 DESKTOP-8RSV60V 这台的**唯一**事实源。改前先按 §0 复测，并把旧值以"（原 …）"形式留在同格内。*
