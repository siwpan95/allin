# 机器事实 · `DESKTOP-KQABATS`

> **时点** 2026-12-08 07:43（**@`DESKTOP-KQABATS` 存量红五项逐一核实处置 + 全量治理收口** ——
>   承 2026-12-07 19:20 时点块的 5 项存量红，用户指令「存量红逐一核实再动手；推送放行」：
>   ① allin 治理批次两笔已推送双端核验（bf4e2a3 治理批 + bf4e2a3 后追加月账落账，rebase 远端
>   遣返批次后重落地）；② **check_tags**：13 笔轻量 tag 核实（轻量+已推无 ^{} 解引用+主线
>  +BOM ok，与 1.0.4–1.0.9 同构）→ LEGACY_TAGS 豁免登记，fail=0；
>   ③ **check_machine_trailer**：核实 9 笔窗口内红（3 笔本机（DESKTOP-KQABATS）@ 格式错已推不可改写、666564aa
>   SIWPAN 跨机、3 笔 SIWPAN 无 trailer 改 KQABATS 分区、3 笔授权代机遣返批（交接卷 2026-12 第 263 节））→
>   修 judge 顺序缺陷（UNKNOWN-MACHINE 先计 blocking 后豁免的双重重计数）+ 仓内台账
>   `tools/gate/governance/exceptions.yml`（EX-001..017）+ runner 显式 --exceptions 同源 →
>   blocking=0，selfcheck+mutation PASS；④ **machine_content_audit**：核实 pkm.entry.yml
>   owner 为联邦 schema 功能字段、.govrule-baseline.json 为棘轮证据键、例外台账为 D2.4-b
>   证据 → 三处豁免 → clean；⑤ **publish_area_gate**：6 阻断核实 = 4 豁免（cordis-browser
>   扫描器模式串自指 / peasy-ai 护栏必抓用例 / allin-PKM 知识库仓×2）+ 2 真修另推
>   （superengine `__init__` 0.1.0→0.1.2 对齐 tag v0.1.2；ai-dacao README 补 MIT-0 许可段）
>   → PASS blocking=0；⑥ **repo_hygiene**：66 条核实 = 真修 2 仓另推（ai-dacao output 产物
>   解除跟踪、llm-dialogue-history 补不入仓声明）+ 7 行豁免（57 vendor 同构 / icon 源资产 /
>   38.6KB zip 误伤 / 双字体阅读器运行资产 / H5×2 URL 路径段与证据文本假阳性）→ 通过
>   存量 0。**可机检断言**（现场复测 2026-12-08 07:43）：trailer blocking=0（exempt 11→17
>   含台账新增）；tags fail=0（exempt 25）；内容审计 clean；publish_area PASS（豁免 7）；
>   hygiene 通过（豁免 241/47 行）；发布区 67 目录不变；修复外推 4 仓均 HEAD=ls-remote
>   （superengine 2130e2d / ai-dacao affa5cd→7d52e1d / llm-dialogue-history 69f2018 /
>   allin 本批）。
> **收口补记（2026-12-08 08:37）**：全量门禁终测 fail 10→7→2→**1**。rebase 远端遣返批次带入的 7 项新红已逐项处置：mcp memory.promotable（记忆卷解散态如实降级 + 自检 id 偏移纠正，SELFTEST OK）、复评台账 E1（清卷悬空行号改描述式，audit-check 通过）、docs_index D14（裸节号引用改描述式，blocking=0）、pytest 三文件合跑与 relative_refs 首轮（改树窗口污染，复跑绿）。relative_refs 15 条新死链中本机 KQABATS 分区 4 条已修（遣返相对层级 + 记忆卷解散描述式），他机分区 11 条棘轮冻结 + 交接卷 2026-12 第 264 节跟进（new=0）。**唯一存留红**：check_machine_ledger 29 条 = DESKTOP-8RSV60V 机月账引用清卷后悬空节号（他机分区跨机不动），交接卷 2026-12 第 264 节已发请求，待该机收敛后闭合。本机提交链已全部推双端（HEAD b55f184）。
> **留痕**：[交接卷 2026-12 按机索引 @`DESKTOP-KQABATS`](../../../记录/交接/2026-12.md)（§264 交接项）。

> **时点** 2026-12-07 19:20（**@`DESKTOP-KQABATS` weor 回归发布区 + gitee 远端重建 + 全量治理批次** ——
>   用户指令「从 agent 入手跑一遍管理治理」，前序指令链「dse-engine 重构 weor → 转入发布区 → 建仓推送转公开」：
>   ① weor 自 `repos-backup/_archive-ai-dacao` 迁回发布区 `repos/weor`（本地 git 历史未断，HEAD `a6f992d`）；
>   ② gitee 远端重建：命名空间真相 = 登录空间 `siwpan98`（旧 URL `siwpan/weor` 失效 404），
>   凭据管理器 siwpan98 凭据实测可作 API access_token；发布链 = API 建私仓 → 历史强推（仅覆盖建仓参数
>   自动生成的 LICENSE 初始提交）→ PATCH 转公开（`private=false` 须带 `name` 字段）→ 匿名核对
>   （页面 200 / 匿名克隆 / 树一致）；匿名核对抓到 README 本机路径残留（`D:/projects/repos，共 133 仓`）
>   与分级索引死链（gitee siwpan/allin → github siwpan95/allin），已整改推送；
>   ③ weor 内核化重构 1.1.0：PyPI 引入 `dse-engine 0.1.0`，五子系统 Service 化（`weor/kernel.py`），
>   测试 7 项全过；registry `weor.yaml` 恢复登记（publish.repo `siwpan98/weor`），
>   `facts.json.projects` 投影重生成 `--write`（79=79 对齐）；
>   ④ 治理批次修复 7 项红：facts_drift / facts_drift --selftest / build_projects --check
>   （投影 `--write` 重生成 79=79）、`core.hooksPath` 未设（`git config core.hooksPath
>   tools/gate/hooks`）、agent_regression 0.96→1.0（allin venv 的 allin-governance 元数据
>   2.5.34 → PyPI 官方 2.5.35 wheel 安装，其 sha256 `d9278724…` 与 BOM 1.0.29 逐字符相符，
>   同件落位 allin-governance `dist_wheel/` 完成远端在途落地 + README 当前版本字样同步）、
>   product_version 30 BOM 0 红（官方 wheel 落位后哈希对账过；此前手搓 wheel 哈希不符，
>   已被官方件替换）、check_arch_assets 全绿（system-architecture.svg 内
>   packages/allin-governance 版本字样 2.5.34→2.5.35）；peasy-ai.yaml 公共文件机器名泛化
>   （machine_content_audit 26→25 处，余项存量见下）；
>   ⑤ **可机检断言**（现场复测 2026-12-07 19:20）：仓根 `E:\projects\repos\allin` 现存；
>   发布区 `E:\projects\repos` **67 个目录**（实测 `ls | wc -l`；含 weor 回归 +1；
>   12-01 时点 62 与本值差为 ai-dacao/write 系回归检出等后续变动，非计数错误）；
>   `core.hooksPath`=`tools/gate/hooks`（实测 `git config core.hooksPath`）；
>   allin venv 元数据 = 2.5.35（实测 `importlib.metadata`）。
>   **存量红待裁决**（非本轮引入，台账见交接卷 2026-12）：check_tags 13 笔轻量 tag
>   （release-v1.0.17…29，改写须推 tag 高风险）、publish_area_gate 6 阻断（ai-dacao/allin-PKM/
>   cordis-browser/peasy-ai/superengine 各仓内容问题）、repo_hygiene 基线外新增 65 条（多仓），
>   machine_content_audit 余 25 处（.govrule-baseline.json 24 处为门禁基线对历史月账草稿的
>   记录性引用，改写须基线放行流程；pkm.entry.yml L6 SIWPAN 属他机分区，跨机不动），
>   check_machine_trailer 3 笔历史红（666564aa 跨机越权属 SIWPAN 机；629f7a3e/ba0041bc
>   trailer `@DESKTOP-KQABATS` 格式错——已推不可改写，后续提交 trailer 一律 `Machine: DESKTOP-KQABATS`
>   不带 @）。
> **留痕**：[交接卷 2026-12 按机索引 @`DESKTOP-KQABATS`](../../../记录/交接/2026-12.md)。

> **时点** 2026-12-07 09:06（**@`DESKTOP-KQABATS` 月账定时任务提示词并入交接卷 §262.2 同步护栏** ——
>   @`DESKTOP-KQABATS` 月账任务实名「KQABATS 月账草稿周更」（WorkBuddy automation `88562d94`，周一 09:30；
>   @`DESKTOP-KQABATS` 无独立 T+1 tick 任务，月账落账由该任务与人工会话承担）：五步护栏
>   fetch → 一致直落 / 纯落后 `--ff-only` / 分叉 rebase（冲突或非 ledger 未推提交即停）→ 全绿落账 → 不推送等放行，
>   另补放行提交后只读核验 HEAD 确含账本文件防假成功；交接卷 2026-12 按机索引已追记（不改 §262 本节），
>   月账流水详见 `月账/2026-12.md` 2026-12-07 节）。
> **留痕**：[交接卷 2026-12 按机索引 @`DESKTOP-KQABATS`](../../../记录/交接/2026-12.md)（§262 已跟进追记）。

> **时点** 2026-12-01 14:56（**@`DESKTOP-KQABATS` 合集收敛删除 9 仓 + 发布区计数订正 79 → 70 + `ALLIN_ROOT` 环境变量订正** ——
>   用户指令「11 个冻结仓联网调研有无更好实现：有则归对应合集并删远端本地，无则改档；bilibili 改档」落地：
>   ① 改档 3 仓（调研无更好实现接任）④止损 → ②保留：bilibili-helper-py（用户指认已为活跃仓）/ csmusic（成品库
>   数据资产本体即价值）/ radio_special_instruments（CC0 采样包定向收藏），三仓 README 冻结横幅已摘；
>   ② 收敛删除 9 仓（调研有更好实现）：crawl-hub / image-scraper / photo / novel-down → dev-toolkit，
>   midjourney_video → media-prototypes，music-prompt-generator / mp / sfx-download / wav_music_gen → music-prototypes；
>   每仓流程：全目录备份于 `E:\projects\_repos_frozen_backup_2026-12-01\<仓>` → 合集容器内建 `archive/<仓>` 分支
>   推送远端并 SHA 逐一复核相符 → Gitee API 删除（HTTP 204）→ 带令牌复核 404 → 删本地目录；
>   ③ `PORTFOLIO.md` 带令牌通道重生成 70 仓（78 − 9 + four-repo-env 上远端 +1；匿名 API 已限流 403）；
>   ④ 用户级环境变量 `ALLIN_ROOT` 由失效旧值 `E:\projects\allin` 订正为 `E:\projects\repos\allin`（setx，新会话生效）；
>   ⑤ tiering 12 条改档 + 9 条 retired_at 留痕提交推送（`3550921` / `af1af77`）；g14/g16/g19 门禁为存量红
>   （HEAD stash 对照同红，与本轮改动无关，docs_index 全绿）。
>   **GitHub 侧镜像未删**：@`DESKTOP-KQABATS` 凭据管理器无 github.com 条目（无 delete_repo 权限令牌），9 仓 GitHub 镜像匿名
>   404（私有不可见），留待用户提供令牌或网页手动删除。
>   **可机检断言**（判据见 `g20-facts`，现场复测 2026-12-01，10 项）：
>   仓根 `E:\projects\repos\allin` **现存**；
>   旧根 `E:\projects\allin` **已不存在**；
>   发布区 `E:\projects\repos` **62** 个目录（原 70，2026-12-01 时点；2026-12-04 ai-dacao 迁移移出 8 目录至发布区外备份区 `E:\projects\repos-backup\_archive-ai-dacao`，交接卷 §259）；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**；
>   仓内门禁解释器 `E:\projects\repos\allin\.venv\Scripts\python.exe`（3.13.14）**现存**。）
> **留痕** 实施流水 [`纪实-2026-12.md`](纪实-2026-12.md) §252（自交接卷遣返，@`DESKTOP-KQABATS`，无跨机传递项）

> **时点** 2026-11-30 09:50（**@`DESKTOP-KQABATS` 周更月账自动化 + 发布区计数漂移订正 78 → 79** ——
>   周一 09:30 自动化按指令落地：① allin `git pull --ff-only` 快进 `bee52a0 → c35a98f`
>   （远端仅订正 @`DESKTOP-KQABATS` 月账 3 处交接卷链接层级）；`requirements-dev.txt` 公共核钉值 `2.5.24`
>   与 `.venv` 已装版本一致，未升级；② `allin-governance ledger draft`（2.5.24）从
>   `<HOME>\WorkBuddy` 聚合 2026-11 会话日报 → `docs/记录/月账草稿/2026-11-30-月账草稿-DESKTOP-KQABATS.md`
>   （21 天 / 107 节 / 补记 0 / 时钟可疑 20），登记 `REC-ML-03`（INDEX 记录份数自述 93 → 94、合计 148 → 149，`docs_index` blocking=0）；
>   ③ 对照 @`DESKTOP-KQABATS` 月账：已入账 13 天、未入账 8 天（草稿有而月账无：11-03/04/05/16/17/18/19/20）；
>   ④ 草稿与 INDEX 改动**均未提交**，提交推送待用户放行。
>   **g20 红项消解**：门禁实测发布区 `E:\projects\repos` **79** 个目录而上一时点块记 78 ——
>   漂移源为 **`_untracked_backup_20261129`**（2026-11-30 05:50 新出现的未跟踪备份目录，
>   收纳批量拉取前的未跟踪目录副本，**非项目仓、非 @`DESKTOP-KQABATS` 本会话创建，来源待考**）；按铁律 6 以实测计数订正，
>   该目录如何处置（移出发布区或删除）留待用户裁决，@`DESKTOP-KQABATS` 不动。
>   **可机检断言**（判据见 `g20-facts`，现场复测 2026-11-30，10 项）：
>   仓根 `E:\projects\repos\allin` **现存**；
>   旧根 `E:\projects\allin` **已不存在**；
>   发布区 `E:\projects\repos` **79** 个目录（11-29 时点 78，2026-11-30 新增 `_untracked_backup_20261129` 备份目录 +1）；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**；
>   仓内门禁解释器 `E:\projects\repos\allin\.venv\Scripts\python.exe`（3.13.14）**现存**。）
> **留痕** 实施流水 [@`DESKTOP-KQABATS` 月账 2026-11](月账/2026-11.md)（@`DESKTOP-KQABATS` 自留痕，无跨机传递项）

> **时点** 2026-11-29 20:20（**@`DESKTOP-KQABATS` 双检出清退入备份区 + `ALLIN_ROOT` 订正 + 月账草稿落地** ——
>   用户四项指令 + 两次补充一次落地：① pyinstaller / zhuangtaiji 两检出按 `py_test_runner` 惯例移入既定备份区
>   `E:\projects\_repos_frozen_backup_2026-11-24\`（移动前预检 origin 在、HEAD 非空；zhuangtaiji 携带
>   11-23 许可段补写的未提交改动随档保全）；发布区 78 → 76、备份区 67 → 69；
>   ② 用户指认远端 78 项目、@`DESKTOP-KQABATS` 本机缺 `paixu` ⇒ 克隆补检出（HEAD `ad5a5d6`），随后
>   `discover_repos.mjs` 三面对账 local=78 / remote=78 **全零差集**（登记以扫描为准，未手写）；
>   ③ `ALLIN_ROOT` User 级更新为 `E:\projects\repos\allin`（Machine 级需提权写注册表被拒，旧值残留
>   无害——Windows 非路径变量 User 级优先于 Machine 级，生效值已正确，待用户提权清理）；
>   ③ 月账草稿机制落地：`allin-governance ledger draft` 从 `<HOME>\WorkBuddy` 聚合
>   2026-11 会话日报（20 天 / 106 节，已入账 4 天、未入账 16 天），登记 `REC-ML-02`；
>   ④ 11-28~29 未提交订正复核后全部有效，随本批提交推送。
>   **可机检断言**（判据见 `g20-facts`，现场复测 2026-11-29，10 项）：
>   仓根 `E:\projects\repos\allin` **现存**；
>   旧根 `E:\projects\allin` **已不存在**；
>   发布区 `E:\projects\repos` **78** 个目录（11-28 时点 78：清退 pyinstaller + zhuangtaiji −2、
>   补 `paixu` 检出 +1；`discover_repos.mjs` 三面对账 local=78 / remote=78 全零差集，登记以扫描为准）；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**；
>   仓内门禁解释器 `E:\projects\repos\allin\.venv\Scripts\python.exe`（3.13.14）**现存**。）
> **留痕** [交接卷 2026-11 §二百三十九](../../../记录/交接/2026-11.md)（@`DESKTOP-KQABATS` 清退回执）；
>   实施流水 [@`DESKTOP-KQABATS` 月账 2026-11](月账/2026-11.md)（@`DESKTOP-KQABATS` 自留痕）

> **时点** 2026-11-28 20:04（**@`DESKTOP-KQABATS` 双仓双次远端拉取 + 公共核升级 + `agent` 总入口检出 + 事实源订正** ——
>   用户指令链「allin 和本仓拉取远端新增内容」→「暂存后拉取」→「`siwpan/agent` 拉取到 repos，
>   总入口，以后统一走这里」：allin 两批快进 `a9c5304 → 37aa7e8 → e250999`（新增 `.govrule.yml`、
>   `platform/registry/projects/agent.yaml`、prototype-01 归档、`agent.contract.yml`、
>   `platform/scripts/import_catalog.py` 等，g09 红项 `tools/build_portfolio.py:71` 已随远端修复；
>   `requirements-dev.txt` 公共核钉值终升 `2.5.6`）；govrule 检出两批
>   （WorkBuddy 会话区 `<HOME>\WorkBuddy\2026-11-27-05-42-02\govrule`）
>   `4f50231 → eadd693 → f940a3c`（新增 `agent_contract.py`、`observed_contract.py`、`runs.py`、
>   `agent-entrypoint` / `ledger-ownership` / `registry-observed` / `registry-snapshot` 规则与 CI，
>   tag 至 v0.97.0）。
>   **公共核升级**：@`DESKTOP-KQABATS` `.venv` `2.4.2` → `2.5.1` → 按钉值升 `2.5.6`，
>   `pip check` 干净（顺带清理 site-packages 内旧 2.0.2 中断卸载的损坏分发残留 `~llin_governance*`）。
>   ⚠ 流程教训：首轮门禁误用旧 2.4.2 套件（误报 g15 红）——拉取后必先升公共核再跑门禁，
>   门禁结论必须连同公共核版本一起记。
>   **总入口检出**：按用户指令克隆 `siwpan/agent` → `E:\projects\repos\agent`
>   （HEAD `3af4e49`，远端 registry 已带 `agent.yaml` 登记）。
>   **门禁终态**（公共核 2.5.6）：拉取后 19/20（仅剩 g17 pyinstaller）；
>   总入口检出后 18/20 —— g20 当场抓到发布区计数漂移，本时点块随之订正。
>   存量红仅剩 g17 `repos/pyinstaller`（注册表项已被远端删除而 @`DESKTOP-KQABATS` 检出仍在，
>   同 `py_test_runner` 跨机同步场景，待清退）。
>   ⚠ **发现**：`ALLIN_ROOT` 环境变量（**User + Machine 双级**）仍指旧根
>   `E:\projects\allin`（已不存在）——locate 第 1 步「其下 `docs/MEMORY.md` 存在」守卫必然失守，
>   回退按仓根判定仍正确，未见误用。@`DESKTOP-KQABATS` 分区文件 §1/§3/§5.1/§6 旧根表述
>   已就地订正（旧值以「原 …」保留）；环境变量本身未代改，待用户裁决。
>   **可机检断言**（判据见 `g20-facts`，现场复测 2026-11-28，10 项）：
>   仓根 `E:\projects\repos\allin` **现存**；
>   旧根 `E:\projects\allin` **已不存在**；
>   发布区 `E:\projects\repos` **78** 个目录（11-25 时点 77，2026-11-28 新增 `agent` 总入口检出 +1）；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**；
>   仓内门禁解释器 `E:\projects\repos\allin\.venv\Scripts\python.exe`（3.13.14）**现存**。）
> **留痕** [交接卷 2026-11 §二百三十九](../../../记录/交接/2026-11.md)（@`DESKTOP-KQABATS` 跨机结论）；
>   实施流水 [@`DESKTOP-KQABATS` 月账 2026-11](月账/2026-11.md)（@`DESKTOP-KQABATS` 自留痕）

> **时点** 2026-11-25 19:35（**@`DESKTOP-KQABATS` allin + allin-governance 双仓迁入发布区 —— 发布区 76 → 77** ——
>   用户指令「将 allin 和 allin·governance 移到 repos 下」：两仓从工作区同级迁入 `E:\projects\repos\`。
>   先拆 `repos/allin` junction（只删链接不动真身），allin 逐顶层项移动；`docs/` 因句柄占用
>   走 Copy-Item（394 文件 / 5,758,912 字节，新旧逐数校验一致），4 个自引用 junction
>   （facts/records/spec/历史）按新仓根重建；旧 `docs/` 残留因单文件句柄占用待清理（不影响新仓）。
>   `allin-governance` 从 Gitee 克隆的同源检出一同迁入，g17 判未登记 ⇒ 按判据补 `allin-governance.yaml`。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\repos\allin` **现存**；
>   发布区 `E:\projects\repos` **77** 个目录（含 `allin` + `allin-governance`）；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md) 第二百三十七节（@`DESKTOP-KQABATS` 双仓迁入发布区 · 自留痕）

> **时点** 2026-11-24 17:35（**@`DESKTOP-KQABATS` 拉取远端 squash 后对齐 + `py_test_runner` 残留清理 —— 发布区 76** ——
>   用户指令「拉取远端新增内容，若没有改善，再完成修复推进；删本地仓，记账；提交推送放行」：
>   远端把 secrets-scan 那批 6 笔 squash 为 `1d15ce4`（含两处夹具修复，g04/g09 红项自愈）；
>   @`DESKTOP-KQABATS` 本地旧 6 笔以 `backup/pre-squash-20261124` 留档后 `reset --hard` 对齐，无 force push。
>   g17 仍报 `repos/py_test_runner` 未登记（该仓上游 404 已删、能力已上提 `tools/_shared/pytrunner`）⇒
>   同 [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百九十五节 的清理口径（后续批次同理），把残留干净克隆（113 MB、无未提交改动）**移入**既定备份区
>   `E:\projects\_repos_frozen_backup_2026-11-24\py_test_runner`（可随时恢复，零数据销毁）。
>   **可机检断言**（判据见 `g20-facts`，计数口径以最新时点块为准）：
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百九十八节（@`DESKTOP-KQABATS` 拉取对齐 + 残留清理 · 自留痕）

> **时点** 2026-11-24 07:55（**@`DESKTOP-KQABATS` 执行用户指令「本地批量清理」—— [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百九十五节 的 g17 跨机待决落地 —— 发布区 143 → 77** ——
>   以 g17 精确复算清单为准（66 条 unregistered-repo，与门禁逐一对应）；
>   移动前预检 **66/66 均有 origin 远端且 HEAD 非空**（历史保全双证：远端 + 归档仓）；
>   按安全流程**移动到备份区而非删除**：当时 **66 个目录**已计入备份区（计数口径以最新时点块为准）；
>   （同盘 rename 瞬时完成，可随时恢复，零数据销毁）。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   （计数口径历史：当时发布区 **77**、备份区 **66**；当日 17:35 清理后为 **76 / 67**，计数断言以最新时点块为准。）
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百九十六节（@`DESKTOP-KQABATS` 本地批量清理 · 自留痕）

> **时点** 2026-11-24 02:30（**@`DESKTOP-KQABATS` 验证「仓根迁入发布区」在本机布局下的向后兼容性** ——
>   用户指令「推进 @`DESKTOP-KQABATS` 交接内容」：落实交接卷 §186.7 留给 @`DESKTOP-KQABATS` 的真机验证项。@`DESKTOP-KQABATS` 的 allin 父目录为 `projects`
>   （非 `repos`）⇒ 发布区推导按设计回退到 `<本仓>/../repos` = `E:\projects\repos`，实测生效；
>   `check-repos` 因新增 `allin.yaml` / `worldwright.yaml` 主张 `E:\projects\repos` 下的路径而红 ⇒
>   按「补检出而非改声明」：`worldwright` 从 Gitee 克隆入发布区；
>   `allin` 用 **junction** `E:\projects\repos\allin → E:\projects\allin` 挂接
>   （单一工作树，不建第二份克隆；LinkType=Junction、Target 实测、可遍历 44 项）。
>   发布区目录数（当时 141 → 143，+worldwright +allin junction；当日 07:55 批量清理后为 77，计数断言以最新时点块为准）。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百八十七节（@`DESKTOP-KQABATS` 真机验证 · 自留痕）

> **时点** 2026-11-23 18:55（**@`DESKTOP-KQABATS` 新仓 `anatomy3d` 建仓入册（用户指令「按独立项目建仓推进」）—— 发布区 140 → 141** ——
>   Gitee 新建 `siwpan/anatomy3d`（公开 + MIT，令牌经 wincred 取得，不落盘不回显）；
>   @`DESKTOP-KQABATS` 本机检出 `/repos/anatomy3d`，首推 `494363c`（M0 框架底座，24 文件）；
>   `git ls-remote` 与本地 HEAD 逐字符相等（IN_SYNC）；匿名克隆复验：三件套齐、
>   `python selfcheck.py` exit 0、产物零混入、公开生效。
>   治理同步：registry 新增 `projects/anatomy3d.yaml`（manual、无 port）；
>   `tiering.yaml` / 组合分级决策索引 / PORTFOLIO.md（142 仓口径）/ SPEC-204 /
>   `architecture/system-architecture.svg` 计数均已随本块刷新；
>   facts 投影重建（tiering=141 / projects=149，`--check` 双绿）。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   发布区 `E:\projects\repos` **141** 个目录；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md)（@`DESKTOP-KQABATS` anatomy3d 建仓 · 本机自留痕）

> **时点** 2026-11-22 11:35（**@`DESKTOP-KQABATS` 新人上手指南全链复跑 · 发布区对齐** ——
>   用户指令「基于最新版新人开发上手指南实际跑一遍」：第 0 章复跑时 `g20-facts` 抓到唯一漂移 ——
>   发布区目录数 **137 → 138**；随后 `platform check-repos` 抓到 `docx-converter` / `piano`
>   声明 `checkout: local` 但本机无目录（11-22 早间的补检出做在 `@SIWPAN`），按「补 clone 而非改声明」
>   从 Gitee 补齐 2 仓 ⇒ 发布区 **140** 个目录（逐目录实测 `.git` **140/140**，与 2026-11-22 早间
>   `@SIWPAN` 侧「140 检出」口径一致）；其余可机检断言现场复测全部现存（7/7）。
>   本仓 `master` HEAD 已快进至 `ec6bd01`（工作树含本轮指南复跑与订正改动）。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   发布区 `E:\projects\repos` **140** 个目录；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百八十一节（@`DESKTOP-KQABATS` 指南复跑 · 计数漂移订正，本机自留痕）
> **时点** 2026-11-09 16:55（**@`DESKTOP-KQABATS` 全量现场复测 · 刷新主机事实文档** ——
>   用户指令「刷新本机主机事实文档」（@`DESKTOP-KQABATS`）：按 `机器分区索引.md` 的归属纪律
>   「改事实源前先复测」与头部失效条款，用公共核 facts 采集器（当时的 tools 下 facts 采集脚本，2026-11-25 已随公共核提仓迁出）自动采集
>   （`Get-Volume` / `Get-Disk` / `Get-Command` / `git config`）+ PowerShell `Get-CimInstance` /
>   `Test-Path` / 逐仓 `.git/config` 复测 + Gitee 匿名 API 分页，与 2026-11-08 19:15 块逐项比对。
>   ✅ **未漂移**：hostname、系统 10.0.26300（build 26300）、C·D·E 三卷与 F·G 伪盘、
>   单块 NVMe 954 GB + 2 USB、仓根、发布区 **137** 目录（**137/137** 含 `.git`、**137/137** 含 origin）、
>   远端 **138** 仓（匿名 API page1=100 / page2=38 / page3=0；跨机共识值唯一登记处仍为 `机器分区索引.md`）、
>   主 Python 3.14.7（Tk 9.0）、便携 3.13.14 与仓内 `.venv` 3.13.14、node v22.22.2 / npm 10.9.7、
>   git 两份（vendor 2.55.0.windows.3 / 系统 2.55.0.windows.5）、`pushurl` **2** 条、
>   三个跨仓环境变量均未设置、`calculator` 已由用户移除。
>   ⚠ **两处动态量漂移**：`D:` 可用 247 → **246** GB；`E:` 可用 312 → **308** GB
>   （容量 200 / 377 / 377 GB 未变；可用空间随用随变，属动态量，已在盘位表就地订正并保留旧值）。
>   本仓 `master` HEAD 因本日三次远端拉取快进至 `1e10d4b`（0 ahead / 0 behind，工作树干净），
>   属版本控制状态推进，不是机器事实改动。
>   `E:\projects\repos\calculator` **已不存在**（2026-11-08 用户确认自行移除，裁决已闭环）。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   发布区 `E:\projects\repos` **137** 个目录；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百五十节（@`DESKTOP-KQABATS` 本机自留痕）
> **时点** 2026-11-08 19:15（**@`DESKTOP-KQABATS` `calculator` 漂移闭环（用户确认）+ registry 条目删除** ——
>   用户确认：`E:\projects\repos\calculator` 已移除（由用户自行删除，非异常漂移），上块「成因待用户确认」就此闭环；
>   registry 条目 `calculator.yaml` 按用户指令删除（注册表 **146 → 145**；该仓本就不在 Gitee 远端，
>   发布区无该目录 ⇒ 无未登记工作树，g17 完备性不受影响）。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   发布区 `E:\projects\repos` **137** 个目录；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百四十五节（calculator 漂移闭环 + registry 条目删除，@`DESKTOP-KQABATS` 本机自留痕）
> **时点** 2026-11-08 18:30（**@`DESKTOP-KQABATS` 发布区全量拉齐（用户指令）+ 事实源订正** ——
>   用户指令「将 `E:\projects\repos` 缺失项目全部拉齐源码，除 allin；拉取完源码之后利用 `E:\projects\allin` 完成管理与治理；记账后提交推送」：
>   远端 Gitee 匿名 API 分页实测 **138** 仓（page1=100 / page2=38 / page3=0，含本仓 `allin` 自身）；
>   拉齐前发布区 **23** 目录 ⇒ 缺失清单 **115** 仓（远端 137 项目仓 − 在位 22）⇒ 批量克隆 **115/115 成功、零失败**
>   ⇒ 拉齐后发布区 `E:\projects\repos` **137** 个目录（逐目录实测 `.git` **137/137**、origin **137/137**，
>   与远端 137 项目仓双向差集 = 0）；本仓平台注册表 **146** 条已全覆盖 137 仓名（g17 完备性零新增）。
>   ⚠ **漂移观察**：`E:\projects\repos\calculator` 已不存在（本会话开始时实测仍在该盘位，agent 全程仅执行读操作与向新目录的克隆、未做任何删除或移动；成因待用户确认。
>   该仓本就不在 Gitee 远端，registry 条目 `calculator.yaml` 保留，其生命周期状态留待用户裁决）。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存**；`E:\projects\foolproof-operation-master` **现存**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百四十四节（发布区全量拉齐 + 治理收口，@`DESKTOP-KQABATS` 本机自留痕闭合 D17）
> **时点** 2026-11-06 19:30（**@`DESKTOP-KQABATS` 分区文件夹化** —— 结构治理：本文件由 `机器/DESKTOP-KQABATS.md`
>   迁入 `机器/DESKTOP-KQABATS/DESKTOP-KQABATS.md`（一机一目录，参照业界「一机一档」惯例；收敛口径见
>   [`../../事实源/机器分区索引.md`](../../机器分区索引.md) §7 布局沿革）。本文件夹
>   `E:\projects\allin\docs\事实源\机器\DESKTOP-KQABATS` 现已存在；`附属/`（一次性产物随档保管区）
>   **@`DESKTOP-KQABATS` 本机暂无实物，未建**（空目录不入库，扩位判据见同目录 `README.md`）。
>   迁移用 `git mv` 保留历史（R100），**未改任何事实取值**；仅因层级深一层，修正了文件内 4 处
>   相对路径引用（`../机器分区索引.md` → `../../机器分区索引.md`；`./DESKTOP-8RSV60V.md` → `../DESKTOP-8RSV60V.md`；
>   `./SIWPAN.md` → `../SIWPAN/SIWPAN.md`）。[`机器分区索引.md`](../../机器分区索引.md) **§5.1** 待修项由 @`SIWPAN` 于 2026-11-06 登记，本机**自迁自改**（铁律 6）。
>   **迁移前复测**（[`机器分区索引.md`](../../机器分区索引.md) **§0** 归属纪律：改事实源前先复测）：仓根 `E:\projects\allin` **现存**；
>   发布区 `E:\projects\repos` **23** 个目录（逐目录实测 `.git` **23/23**）；
>   主 Python `D:\Python314\python.exe` **现存**；`D:\musickit` **现存**；
>   `D:\private-radio-stations` **现存**；`E:\projects\reference` **现存**；
>   `E:\projects\_governance` **现存** —— **7 项断言与 2026-11-03 记值一致，事实未漂移**。）
> **留痕** [交接卷 2026-11](../../../记录/交接/2026-11.md) 第一百三十三节（分区文件夹化自迁 + 远端对齐，@`DESKTOP-KQABATS` 本机自留痕闭合 D17）
> **时点** 2026-11-03 05:55（**@`DESKTOP-KQABATS` 跨机待修项自修 + 远端对齐** —— 用户指令「对齐远端，完成交接，完成后提交推送」：
>   远端 Gitee 匿名 API 分页实测 **138** 仓（page1=100 / page2=38 / page3=0，含本仓 `allin` 自身）；
>   本机发布区 `E:\projects\repos` **23** 个目录（逐目录 `Test-Path .git` 与 `git remote get-url origin` 全通，与 2026-11-02 记数一致，本轮无增减）；
>   本机 `.git` 总数 **25**（发布区 23 + 仓外 2 处，逐目录实测）；
>   远端 master 已快进对齐 `b3eedf1`（本机 0 ahead / 0 behind），推送仍为**双核**（`origin` 两条 pushurl：Gitee + GitHub SSH）。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   发布区 `E:\projects\repos` **23** 个目录；主 Python `D:\Python314\python.exe` **现存**；
>   `D:\musickit` **现存**；`D:\private-radio-stations` **现存**；
>   `E:\projects\reference` **现存**；`E:\projects\_governance` **现存**。）
> **时点** 2026-11-02 19:55（**发布区目录数复测** —— 新增检出 `pywallpaper`（Gitee `siwpan/pywallpaper`，首提 `d486ab4`「docs: 补充 v1.1.0 发行说明」，2026-11-02 16:04）⇒ 发布区目录数 **22 → 23**；本机 `.git` 总数 **24 → 25**；其余可机检断言沿用 2026-11-01 实测，未复测。）
> **时点** 2026-11-01（**本机转双核后实测** —— 用户指令「配置本机 github，实现双核推送」：
>   `ssh -T git@github.com` ⇒ `Hi siwpan95!`（密钥指纹 `SHA256:J3AOgf16/jQBC8tBkV7Uit+wwxQYveGOtxTjakQ+Q6w`，
>   GitHub key id `168363891`）；`remote.origin.pushurl` **2 条**（Gitee + GitHub SSH）+ 独立 remote `github`；
>   双侧 `ls-remote` 与 `rev-parse HEAD` **逐字符相等**（`d45faf1`）。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   发布区 `E:\projects\repos` **23** 个目录；主 Python `D:\Python314\python.exe` **现存**；
>   `D:\musickit` **现存**；`D:\private-radio-stations` **现存**；
>   `E:\projects\reference` **现存**；`E:\projects\_governance` **现存**。）
> **时点** 2026-10-30 17:00（**公共核 facts 采集器自动采集 + 人工裁决**（当时的 tools 下 facts 采集脚本，2026-11-25 已随公共核提仓迁出）—— 机器 `DESKTOP-KQABATS`；
>   本段为**采集原始值**，凡与上一版不符者须逐项复测后再改，**不要直接覆盖**。
>   **可机检断言**（判据见 `g20-facts`）：仓根 `E:\projects\allin` **现存**；
>   发布区 `E:\projects\repos` **23** 个目录；主 Python `D:\Python314\python.exe` **现存**；
>   `D:\musickit` **现存**；`D:\private-radio-stations` **现存**；
>   `E:\projects\reference` **现存**；`E:\projects\_governance` **现存**。）
> **时点** 2026-10-30 上午（**本机独有事实全量补录** —— 章节语义与另两台分区文件对齐：
>   §1 标识 / §2 盘位 / §3 工作区 / §4 仓数 / §5 运行时（§5.1 解释器）/ §6 环境变量 / §7 推送 / §8 差异。
>   ⚠ **本块的两处结论已被上块修正**：① `$env:COMPUTERNAME` 在 **WorkBuddy 宿主内实测非空**
>   （= `DESKTOP-KQABATS`；Python `os.environ` 与 `platform.node()` 一致）—— 当日凌晨曾读到**空**，
>   ⇒ 该变量**随宿主而异**，仍**不可**用于区分机器（与 `DESKTOP-8RSV60V.md` 同一结论）；
>   ② git 在 **PATH 上有两份**（WorkBuddy vendor PortableGit 优先 / 系统安装版次之），
>   实测解析到哪一份**取决于调用进程**，不是单一现值。）
> **时点** 2026-10-29（**机器名登记**：机器名 `DESKTOP-KQABATS`；`pushurl` **0 条** ⇒ 只推 Gitee 单核。）
> **观测工具** 公共核 facts 采集器（当时的 tools 下 facts 采集脚本，2026-11-25 已随公共核提仓迁出；`Get-Volume` / `Get-Disk` / `Get-Command` / `git config`）、
>   `Get-CimInstance Win32_*`、`git rev-parse --show-toplevel`、Gitee API 匿名查询、
>   `python -c "import tkinter"` 实测
> **失效条件** 换机、加减盘、重装系统、换运行时版本后**立即失效**；每次涉及机器事实的动作前
>   **现场复测**，不要照抄本文件。
> **上位判据** [`../../../规范/SPEC-006-机器与路径约定.md`](../../../规范/SPEC-006-机器与路径约定.md)。
> **本文件只记录 `DESKTOP-KQABATS` 这台**；其他机器见 [`../../机器分区索引.md`](../../机器分区索引.md) §1。

---

## 1. 本机标识（2026-10-30 复测）

| 项 | 实测值 | 观测方式 |
| --- | --- | --- |
| **主机名** | **`DESKTOP-KQABATS`** | `Win32_ComputerSystem.Name` / `platform.node()` / `hostname` 三者一致 |
| `$env:COMPUTERNAME` | **非空** = `DESKTOP-KQABATS` | ⚠ **随宿主而异**：WorkBuddy 宿主内非空，当日凌晨在另一类会话内读到**空** ⇒ **不可**用于区分机器，取名仍用 `Win32_ComputerSystem.Name` |
| 用户目录 | `<HOME>` | `$env:USERNAME` = `13122` |
| 厂商 / 主板 | Lecoo / `ADPT1L` | `Win32_BaseBoard` |
| CPU | 13th Gen Intel Core i5-13420H | `Win32_Processor` |
| 内存 | 15.7 GB | `Win32_ComputerSystem.TotalPhysicalMemory` |
| 系统 | Microsoft Windows 11 家庭版 中文版 10.0.26300（build 26300） | `Win32_OperatingSystem`（measure.py 一致） |
| 物理盘 | 1 块 NVMe `TWSC TSC3AN1T0-F6Q10S`（954 GB）+ 2 个 USB 读不到容量 | `Get-Disk`（measure.py） |
| 本仓仓根 | **`E:\projects\repos\allin`**（原 `E:\projects\allin`，2026-11-25 迁入发布区） | `git rev-parse --show-toplevel` |
| **受管凭据库** | `<HOME>\.dsvault\vault.enc`（**DPAPI CurrentUser 信封加密**，密文与本用户+本机绑定；工具 `~/.dsvault/dsvault.py`；**明文零落盘**，取用走子进程 stdout、退出即清） | `dsvault.py list` / `selftest` |
| 发布区 | `E:\projects\repos` | 与仓根同级 |

## 2. 盘位（布局 2026-10-30 实测；可用空间 2026-11-09 16:55 复测）

| 盘 | 卷标 | 文件系统 | 容量 GB | 可用 GB | 角色 |
| --- | --- | --- | --- | --- | --- |
| `C:` | （无） | NTFS | 200 | 101 | 系统盘；`<HOME>` 家目录（含 `.workbuddy` 便携工具链） |
| `D:` | 本地磁盘 | NTFS | 377 | **246**（原 247） | **工具与数据盘**：Python / node / musickit / 各工具现役落点 |
| `E:` | 本地磁盘 | NTFS | 377 | **308**（原 312） | **工作区 / 项目盘** |

- 另有一个 **0.3 GB FAT32 无盘符分区**（系统/恢复类，未挂盘符）。
- `measure.py` 的卷表另列 `F:` / `G:` 两项（**0 容量、无文件系统、无盘符**）⇒ 那是**读不到盘符**，
  **不是真盘**；本机**无 F: / G:** ⇒ 引用那两盘的脚本在本机必然失败。

## 3. 工作区落点（2026-10-30 实测）

| 落点 | 内容 |
| --- | --- |
| `E:\projects\repos\allin` | **本仓**（治理 / 文档枢纽 / preset 载体），远端 `siwpan/allin`（原 `E:\projects\allin`，2026-11-25 迁入发布区） |
| `E:\projects\repos` | **发布区：137 个仓**（2026-11-08 全量拉齐，见 §4；原 23 个仓，部分检出） |
| `E:\projects\reference` | 参考源码区：`blender/`、`blender-legacy-bloom/`、`blender-notes.md`（**非 git 仓**） |
| `E:\projects\_governance` | 2026-10-26 的体检输出存档（`repocheck_allin_selfA/B.txt`、`check_repos*.txt`、`repocheck_repos.json`） |
| `E:\projects\foolproof-operation-master` | `foolproof-operation` 的**源码副本（无 `.git`**，含 README/LICENSE/CHANGELOG） |
| `E:\projects\foolproof-operation-portable-v1.1.2` | 同上的便携版副本（无 `.git`） |
| `E:\projects\`（顶层一个敏感文件） | ⚠ **敏感文件，仓外**（102 字节，2026-10-06）。**不进版本控制**；本条只登记存在性 |

### 3.1 工具与数据盘 `D:\`

| 路径 | 内容 |
| --- | --- |
| `D:\musickit` | **git 仓**（origin `https://gitee.com/siwpan/music.git`，HEAD `605efc4`，2026-08-21）—— 见 §6 的版本差异说明 |
| `D:\private-radio-stations` | **git 仓**（origin `https://gitee.com/siwpan/private-radio-stations.git`，HEAD `678ab24`） |
| `D:\private-radio-stations-2.0` | 同上的 2.0 分支副本 |
| `D:\Python314` | **本机唯一带 tkinter 的 Python**（见 §5.1） |
| `D:\node` | 独立 node 安装（`node.exe` + `corepack` + `node_modules`） |
| `D:\deep seek` / `D:\leidian` / `D:\sdm` / `D:\VLC` | 各类工具现役落点 |

### 3.2 便携工具链（`<HOME>\.workbuddy\binaries\`）

| 组件 | 落点 |
| --- | --- |
| Node | `node\versions\22.22.2-6\node.exe` |
| Python | `python\versions\3.13.12\python.exe`（**目录名是 3.13.12，实际版本 3.13.14**） |
| PortableGit | `PortableGit\versions\{1.3.0, current}\`（**不在 PATH**） |

## 4. 仓数口径（2026-11-08 复测，2026-11-09 16:55 复核一致）

| 项 | 值 | 依据 |
| --- | --- | --- |
| **远端仓总数**（Gitee `siwpan`） | **138** | 跨机共识值，唯一登记处见 [`../../机器分区索引.md`](../../机器分区索引.md) §5；2026-11-08 本机匿名 API 分页复核一致（page1=100 / page2=38 / page3=0） |
| **本机发布区目录数** | **137**（原 23，2026-11-08 全量拉齐 +115，另 `calculator` 实测已不在，见头部时点块） | `Get-ChildItem E:\projects\repos -Directory` |
| 含 `.git` | **137 / 137**（原 23 / 23） | 逐目录 `Test-Path .git` |
| 含 `origin` | **137 / 137**（原 23 / 23） | 逐仓读 `.git/config` 判 `[remote "origin"]` |
| 本机 `.git` 总数 | **139**（原 25） | 137（发布区）+ `D:\musickit` + `D:\private-radio-stations` |

本机发布区口径（2026-11-08 起）：**远端 137 个项目仓的全量检出**（双向差集 = 0）。
拉齐前的 23 仓名（历史口径，其中 `calculator` 现已不在发布区）：`3dworld`、`3dworld-demos`、`3dworld-globe`、`an-engine`、`arcade`、`ashen-beacon`、
`bloodmusic`、`calculator`、`cordis-py`、`dict-scene-engine`、`dse-core`、`haha`、`Idle`、`lab`、
`lonely-desert-road`、`maga`、`niulai`、`peasy-ai`、`pywallpaper`、`running-group-simulator`、
`weiqi_lab`、
`worldbuilder`、`zhuangtaiji`。

- **口径**：提「远端仓数」一律查索引 §5；提「本机发布区仓数」一律**现场实测**。
  本机自 2026-11-08 起转为**全量检出** —— 远端 138（含 `allin` 自身）与本机 137 项目仓 + 治理仓自身的口径已一致。
- ⚠ **与 `DESKTOP-8RSV60V` 的差异**：`calculator` 原在本机发布区是独立目录，那台已把它收拢进
  `arcade` 并转 `archived`；2026-11-08 本机实测该目录已不在发布区（成因待用户确认，见头部时点块漂移观察）。

## 5. 运行时与工具链（2026-10-30 实测，2026-11-09 16:55 复测；PATH 实际解析，非文档声称）

| 工具 | 现值 | 备注 |
| --- | --- | --- |
| Python | **`D:\Python314\python.exe` → 3.14.7**（**有 tkinter，Tk 9.0**） | 本机唯一带 tkinter 的解释器；清单见 §5.1 |
| Node | `<HOME>\.workbuddy\binaries\node\versions\22.22.2-6\node.exe`（v22.22.2） | 便携工具链 |
| npm | 同目录（**10.9.7**） | 与 node 同版本目录 |
| git | **PATH 上有两份**：WorkBuddy vendor `…\resources\vendor\PortableGit\mingw64\bin\git.EXE`（2.55.0.windows.3，**Python 等子进程解析到此**）与系统安装版 `C:\Program Files\Git\cmd\git.exe`（**PowerShell 会话解析到此**） | ⚠ **解析到哪一份取决于调用进程**；`git --version` 两处分别报 2.55.0.windows.3 / 2.55.0.windows.5 |
| pwsh | **不在 PATH** | 本机无 PowerShell 7；`powershell` = 系统 Windows PowerShell 5.1 |

### 5.1 Python 解释器清单（2026-10-30 实测；选型前先测 `import tkinter`）

| 解释器 | 版本 | tkinter | 定位 |
| --- | --- | --- | --- |
| `D:\Python314\python.exe` | **3.14.7** | **有**（Tk 9.0） | ✅ **本机主 Python**（唯一带 tkinter 的） |
| `<HOME>\.workbuddy\binaries\python\versions\3.13.12\python.exe` | 3.13.14 | **无** | WorkBuddy 便携工具链（**精简构建**）；路径里的 `3.13.12` 是**目录名**，判版本一律 `python -V` |
| `E:\projects\repos\allin\.venv\Scripts\python.exe` | 3.13.14 | **无** | **本仓门禁套件实际使用的解释器**（`scripts/run_all_gates.sh` 钉死它；原 `E:\projects\allin\.venv`，随 2026-11-25 迁入） |
| `<HOME>\AppData\Local\Microsoft\WindowsApps\python.exe` | —— | —— | ⚠ **Microsoft Store 占位符**，执行即报「Python was not found」—— **不是解释器**，脚本里别误选 |

- ⚠ **本机没有"随便哪个都行"的余地**：唯一带 tkinter 的是 `D:\Python314\python.exe`（3.14.7）；
  便携 3.13.14 与仓内 `.venv` **都无 tkinter**。
- ✅ **`repocheck` CLI 在本机可跑**：公共核 repocheck 主入口（当时的 tools 下 repocheck 脚本，2026-11-25 已随公共核提仓迁出）的 `import tkinter` 位于 **GUI 分支**
  （`main.py:26`），CLI 路径经 `cli.py` / `scanner.py` / `rulebase.py`（三者均**不 import tkinter**）
  ⇒ **无 tkinter 也能跑 CLI 体检**；本仓门禁在便携 3.13.14 上实测通过率 100%。
- ⚠ **选解释器先跑 `-c "import tkinter"`**，别只看版本号 —— 本机两个 3.13.14 都没有 tkinter。

## 6. 跨仓环境变量（2026-10-30 实测）

| 变量 | 本机状态 | 依据 |
| --- | --- | --- |
| `ALLIN_ROOT` | **User 级已更新 = `E:\projects\repos\allin`**（2026-11-29 用户放行）；**Machine 级旧值 `E:\projects\allin` 残留待提权清理**（写 HKLM 需管理员，注册表访问被拒；Windows 非路径变量 User 级优先于 Machine 级，生效值已正确） | 2026-11-28 复测发现双级旧根；2026-11-29 User 级 `[Environment]::SetEnvironmentVariable(…,'User')` 成功、Machine 级被拒 |
| `KONTAKT_TRANSCODE_ROOT` | **未设置**，且**本机 0 个消费者** | `D:\musickit\remix\tools\make_{brass,bst,bww1}_wanted.py` 三脚本**均不读** `os.environ`（逐文件 grep 实测） |
| `RIME_SRC` | **未设置**，本机**无落点** | 扫 `D:\`、`E:\` 与常见 RIME 路径（`AppData\Roaming\RIME` 等）均无 rime-ice |
| `GITEE_TOKEN` | **未设置** | `gitee_release.py` 走 `~/.git-credentials` 首段 hex 的 `--token-file` 口径 |

- ⚠ **与 `DESKTOP-8RSV60V` 侧的记载不同**：那台记「`KONTAKT_TRANSCODE_ROOT` 由 `<REPOS_ROOT>\musickit`
  的 3 个脚本各读一次」，而本机这份检出**没有该读取**。成因是**两机检出不同步** ——
  本机 `D:\musickit` HEAD = `605efc4`（**2026-08-21**），三个脚本最后改动 2026-08-20；那台更新。
  ⇒ **该变量属那台机器的现状，不适用本机**。
- **读法约定**：跨仓脚本引用数据根时**优先环境变量、未设则按 cwd 相对解析**（铁律 5 同口径）。

## 7. 推送与远端镜像（@`DESKTOP-KQABATS` 侧，**2026-11-01 补配双核后实测**）

| 项 | 现值 |
| --- | --- |
| `remote.origin.url` | `https://gitee.com/siwpan/allin.git`（fetch 侧，不变） |
| `remote.origin.pushurl` 条数 | **2**：Gitee `https://gitee.com/siwpan/allin.git` + GitHub `git@github.com:siwpan95/allin.git`（SSH） |
| 独立 remote | `github` = `git@github.com:siwpan95/allin.git`（fetch/push） |
| 推送口径 | **双核**：一次 `git push origin master` **依次打两条**（Gitee + GitHub 镜像） |
| 核对口径 | **两侧都要核**：`ls-remote` 两边与 `rev-parse HEAD` **逐字符相等** + `rev-list --left-right --count` 0/0 + 工作树干净 |
| SSH 前提 | `~/.ssh/id_ed25519`（ED25519，指纹 `SHA256:J3AOgf16/jQBC8tBkV7Uit+wwxQYveGOtxTjakQ+Q6w`）在 GitHub 已注册（key id `168363891`）；`ssh -T git@github.com` ⇒ **`Hi siwpan95!`**；`~/.ssh/config` 有 `github.com` 与 `ssh.github.com:443` 两段（`IdentitiesOnly yes`，原配置备份 `config.bak-20261101`） |

- **作业口径（2026-11-01 用户指令，取代 2026-10-29 的「不补配」）**：该机**改为双核**，
  与 [`../DESKTOP-8RSV60V/DESKTOP-8RSV60V.md`](../DESKTOP-8RSV60V/DESKTOP-8RSV60V.md) §9、[`../SIWPAN/SIWPAN.md`](../SIWPAN/SIWPAN.md) §7 **三台口径一致**。
  ⚠ 2026-10-29「该机不补配 GitHub pushurl」的交代**已被本条取代**（**逐机指令，不外推**——
  这是 `@SIWPAN` 在 `2a6da31` 里踩过并已写明的教训）。
- ⚠ **git 语义坑（实测）**：remote 一旦配了**显式 pushurl**，`url` 就不再是推送目标
  ⇒ 双核必须是**两条 pushurl**（Gitee + GitHub），不是「url + 一条 pushurl」。
- ⚠ **跨机漂移现行（2026-10-30 实证）**：本机作业期间远端多次被其它机推进
  （`8b46e67→7f3fecc` PURE_BEHIND、`705f888→e245410` PURE_BEHIND）⇒ **动手前 fetch 对齐是硬纪律**，
  DIVERGED 时 `g04` 会拦。**双核后 `g04` 已改为核所有推送目标**（2026-11-01，原先只读
  `remote.*.url` ⇒ 镜像那一路不被覆盖）。


## 8. 与另两台的实测差异（仅列事实，不作定性）

| 维度 | `DESKTOP-KQABATS`（本机） | `DESKTOP-8RSV60V` | `SIWPAN` |
| --- | --- | --- | --- |
| CPU / 内存 | i5-13420H / 15.7 GB | i5-12600KF / 16 GB | i7-9750H / 31.9 GB |
| 系统 | 家庭版 26300 | 专业版 26300 | 专业版 26100 |
| 工作区盘 | `E:` | `G:` | `D:` |
| 发布区规模 | **137（全量检出）**（原 23（部分检出），2026-11-08 拉齐） | 137 | **137（全量检出）** |
| git 在 PATH | WorkBuddy vendor PortableGit **与**系统安装版**两份并存** | `<G_DRIVE>/Git\cmd\git.exe` | WorkBuddy vendor PortableGit |
| pwsh | **不在 PATH** | `<G_DRIVE>/powershell\7` 在 PATH | `C:\Program Files\PowerShell\7` 在 PATH |

> **关系定性（用户 2026-10-29 求证）**：三台**并存**；`SIWPAN` 曾改名（现名 `SIWPAN`）。
> **本机与 `DESKTOP-8RSV60V` 的软件布局同构、盘符映射不同**（那台工作区 G: + 数据 D: + 依赖 F:，
> 本机工作区 E: + 工具数据 D:）⇒ **两机的事实不可互相照抄**。

## 9. 本机重要产出（归属留痕，非机器事实）

- **组合做大做强战略研究（REC-AU-20，2026-10-31，本机完成）**：本机对 `siwpan/allin` 组合做了一次战略研究
  （Gitee API **137** 仓实查 + 发布区 **22** 仓实测 + PyPI/pypistats 实查），结论"瓶颈在转化不在产能"，
  给出五断层诊断、三条战略路线（推荐 B 影响力先行 + A 单旗舰并行、C 后置）、90 天 11 项作战计划，并提"冻结新增仓"停手令。
  完整报告见 [`../../../记录/审计/组合做大做强战略研究_2026-10-31.md`](../../../记录/审计/组合做大做强战略研究_2026-10-31.md)。
  ⚠ **这是本机（`DESKTOP-KQABATS`）的工作成果，不是上游/他机带来的** —— 登记（`docs/INDEX.md` 的 `REC-AU-20`）
  与提交（`8d140ab`）均在本机完成；其归属归本机，不在机器分区索引的跨机共识里。

---

## 10. 本机事件台账（指针；2026-11-25 由 SIWPAN 侧**从交接卷代为归档**，本机复验后可订正）

> 归档说明：以下条目的**完整经过**住交接卷（括号内节号），此处只存指针与一句话摘要。
> 本机复验后如有出入，**直接改本节**（铁律 6：本机事实本机写）；代归档内容以交接卷原文为准。

| 日期 | 事件 | 详录 |
| --- | --- | --- |
| 2026-11-22 | `bootstrap.sh` 首跑 exit 1：本机无 `pwsh` ⇒ `cmd mklink /J` 兜底，中文真身目录（规范/事实源/记录）经 Git Bash→cmd 编码转换必败（UTF-8 按 cp936 解读）；ASCII 路径同命令成功（隔离复证） | 交接卷 §181 |
| 2026-11-22 | `bootstrap.sh` 修复后 exit 0：Windows 分支改 **pwsh → powershell 5.1 → mklink** 三级回落（4 junction 全建） | 交接卷 §181 |
| 2026-11-22 | `g20-facts` 红：本机分区文件称发布区 **137** 目录、实测 **138** ⇒ 按门禁自述路径追加本机时点块后转绿 | 交接卷 §181 |
| 2026-11-22 | `publish_area_gate` 红：本机发布区 **blocking=50**（57→0 的整改修在 SIWPAN 的发布区副本，各仓独立未同步）⇒ 属环境事实未代改；`platform check-repos` 另抓到 `docx-converter` / `piano` 缺检出，补 clone 转绿（发布区 140 目录） | 交接卷 §181 |
| 2026-11-23 | `publish_area_gate` **50 → 0**（README 缺段补写 25 仓 / 许可 19 处 / 依赖 6 仓 / 旧根路径清洗 96 文件 / `3dworld` 版本升齐 / `photo` 16 wheel 解除跟踪）；`console smoke` / `console:plugins` / `console:lifecycle` 真跑全过 | 交接卷 §182 |
| 2026-11-23 | Electron 零输出瞬退的**误诊作废**：真因是托管会话里 `env -u` 被宿主吞掉（隔离复证），内建 `unset` 才有效；`ELECTRON_RUN_AS_NODE` 用 `$env:… = $null` 清 | 交接卷 §182 |
| 2026-11-24 | `allin` 仓根不在 `repos/` 下（`E:\projects\allin`）⇒ 发布区用 **junction** 挂载 `<发布区>\allin`（LinkType=Junction 可遍历；junction 不入库，换机需重建） | 指南 FAQ 25 |
| 2026-11-24 | `console smoke`/`plugins`/`lifecycle` 在宿主托管会话内无法真跑（Electron 被沙箱隔离），留待真机终端复验 | 交接卷 §181 |
| 2026-11-23（订正上行） | **上行「沙箱隔离」系误诊，作废**：真因是托管会话里 `env -u` 被宿主吞掉；改用内建 `unset ELECTRON_RUN_AS_NODE && npm run smoke` 后 smoke/plugins/lifecycle **真跑全过**（两截图落盘） | 交接卷 §182 |
| 2026-11-24 | 「仓根迁入发布区」本机真机验证：父目录非 `repos` 时回退推导生效；`worldwright` 补 clone + `allin` 用 junction 挂发布区（单一工作树），发布区 141 → 143 | 交接卷 §187 |
| 2026-11-24 | 远端 squash（6 笔→`1d15ce4`）后留备份分支本地对齐（未 force push）；`py_test_runner` 残留移入既定备份区（发布区 77 → 76、备份 66 → 67）；5 个 `archive/*` tag 登记豁免 | 交接卷 §198 |
| 2026-11-25 | 公共核从 0.0.0a2 升到线上 **2.0.2** 恢复门禁；**V1 六条 E2E 第二台机复跑**（仓外干净 venv）按分级判据全通过；**V2 本机台账自验**订正过期误诊并补齐；全链两处尾款（忽略的测试夹具误判 / 运行时产物路径断言）清理 | 交接卷 §223；本机月账 2026-11 |
| 2026-12-04 | **write / paixu / peasy-ai 三仓远端迁移跟进（§259 交接，四项全闭合）**：①分区文件与月账 grep 复核——无旧远端（siwpan/write、siwpan95/write、siwpan/paixu、siwpan/peasy-ai）引用，口径无需改；②三仓本地检出（均干净、历史完整）已归档 `E:\projects\repos\_archive-ai-dacao\{write,paixu,peasy-ai}`（.git 保留；write 用 robocopy /MOVE——`mv` 报 Device busy，5976 文件全量入档，残壳空目录因当日 10:00 自动化进程占 cwd 暂留，待释放后删）；③新仓 `ai-dacao` 已 clone 至 `E:\projects\repos\ai-dacao`（234M，HEAD `479e888`，`packages/write` 2779 文件与交接口径一致）；④「廓者未名夜·正文日更」自动化**改道新仓**：改名加「· ai-dacao 新仓」、cwd→ai-dacao、prompt 全改 `packages/write/` 前缀、推送改 origin 单端并去 github 镜像（当日 10:00 旧口径运行注定失败一次，属迁移窗口内预期） | 交接卷 §259（2026-12 卷） |

---
| 2026-11-07 | SPEC-005 v1.8 落地 D16/D17 时，本机分区文件的**留痕缺口**按铁律 6 登记统辖索引待修项（当轮双入口基线棘轮挂账） | SPEC-005 §11 修订记录 v1.8 行 |

---




> **月账归属（2026-11-25 起）**：本机月账写 `docs/事实源/机器/DESKTOP-KQABATS/月账/YYYY-MM.md`（本机自持，铁律 6）；共有月账 `docs/记录/记忆/` 已于 2026-12-07 解散（内容归位，git 历史可检出）。
> 约定与理由见 [`机器分区索引.md`](../../机器分区索引.md)「月账与交接的归属」。

*本文件是 DESKTOP-KQABATS 这台的**唯一**事实源。改前先复测，并把旧值以"（原 …）"形式留在同格内。*
