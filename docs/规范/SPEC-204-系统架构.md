# SPEC-204 · allin 系统架构

> **编号** SPEC-204 ｜ **效力** 准则 ｜ **状态** 生效
> **生效** 2026-11-04 ｜ **最后修订** 2026-11-30 ｜ **适用面** allin 仓全部子系统的结构与边界（含 `facts/` 数据面与 NetBox / Dolt / GraphRAG 派生层）
> **承载体** `architecture/system-architecture.svg` · `architecture/data-flow.svg`（图源）+ `architecture/adr/`（现行决策）
> **引用格式** SPEC-204 §1（总览）· §2（分层模块）· §4（安全边界）

> **出处**：本规范正文迁自 `architecture/README.md`（ADR-0007，2026-11-04）——
> 架构叙事此前刻意置于 `docs/` 之外避开文档门禁，结果是权威叙事数字漂移两代
> （124→135→138）且漏掉两个新子系统而无人能拦。迁入后受 D3 头部契约 / D9 章节锚点 /
> g19 文档即测试判据约束。
> ⚠ 文中仓数等数字标注实测时点，**现值唯一事实源 = [`../事实源/机器分区索引.md`](../事实源/机器分区索引.md)**。
> 组件级图与数据流图在 `architecture/`（SVG 二进制资产，契约之外；**改图必同改本规范**）。

## 1. 总览

`allin` 是 70 个 Gitee 仓（PORTFOLIO.md 2026-12-02 刷新口径；冻结子项已归档进 4 个合集仓，dse-core 已并入 novel-generator）的 **「制度 + 文档枢纽 + 执行器 + 数据面」四位一体** 治理仓：

- **制度**在 `docs/规范/`（铁律、协作流程、治理准则、文档契约、本机边界、platform 契约、事故响应）。
- **文档枢纽**在 `docs/`（`INDEX.md` 总目录 + 规范/事实源/记录/历史 四分类）。
- **执行器**有两条执行面（互不耦合）：Python/Cordis 内核 CLI（`kernel/` + `allin_cli.py`）与
  Node 集成平台（`platform/` 门户）；外加 `tools/gate/` 治理门禁作「监工」。
  **`console/`（2026-11-22 起）是 platform 的可视客户端**，不是第三条执行面（见 §2.3.1）。
- **治理大脑（Agent）** 以**双形态**落地：WorkBuddy 侧 skill 与 DSH 侧 preset 治理段，同源同步。
  **2026-11-30 起真身已迁出本仓，住 `agent` 仓**（见 §2.1）——本仓不再持有大脑，
  只保留 17 个专项技能真身（`.workbuddy/skills/`），供大脑跨仓路由。
- **可安装产物**（`packages/`，2026-10-31 起）：`allin-governance`（PyPI），源码经 package-dir
  映射自本仓（对账门禁见 ADR-0008）；**对外站点**（`website/`，2026-11-02 起）：本地部署的
  开发与维护服务官网（端口 9042，AES-256-GCM 加密存储），与治理子系统零代码耦合，
  归属为「对外交付物」（ADR-0006 同批审查结论，演进边界独立）。

```text
            ┌──────────────────────────────────────────────────────────┐
 治理事实源 │  docs/ 规范(SPEC-*) · 事实源(机器分区) · 记录(审计/决策) │◄── 开卷必读
            │         INDEX.md 总目录                                  │
            └──────────────────────────────────────────────────────────┘
                              ▲ 单写者渲染判据 (refresh-gov-block.py --check exit 3 / check:preset-sync)
            ┌───────────────────────────────────────────────────────┐
  治理大脑  │  ⚠ 2026-11-30 起住 agent 仓（总入口），不在本仓：     │
   (Agent)  │  agent/preset/allin/allin.patch.yml GOVERNANCE 段     │
            │        ──渲染──▶ agent/.workbuddy/skills/…/SKILL.md   │
            │  + 路由台账 agent/tools/orchestration/routes.yaml     │
            │  + 对账门禁 agent/tools/gate/agent_parity.py (g21)    │
            └───────────────────────────────────────────────────────┘
                 │ 调度/放行                       │ 治理段文本注入(非运行时耦合)
        ┌───────────────────┐         ┌──────────────────────────────────┐
 执行面A│  allin CLI        │         │  执行面B: platform 集成平台      │
        │  allin_cli.py     │         │  portal :9000 (node:http 零依赖) │
        │  kernel/ Cordis   │         │  Host围栏+loopbackOnly 安全边界  │
        │  4 pillars:       │         │  @allin/core (registry/launch/   │
        │  docs/platform/   │         │  workshop/probe/gitee)           │
        │  preset/tools     │         │  data/ running.json tasks.log    │
        └───────────────────┘         └──────────────────────────────────┘
                 │ subprocess                      │ 读写共享状态
            ┌───────────────────────────────────────────────────────┐
 治理门禁   │  tools/gate: g00–g20(20道,缺g02) · docs_index(D1–D19) │
  (监工)    │  repocheck(30规则) · repo_hygiene(H1–H8)              │
            └───────────────────────────────────────────────────────┘
                 │ 校验对象 / 推送目标
            ┌───────────────────────────────────────────────────────┐
 外部       │  repos/<仓名> (78 成员仓, 独立进程) + Gitee API       │
            │  divergence-events.jsonl 分歧事件源                   │
            └───────────────────────────────────────────────────────┘
```

（组件级架构图见 [`architecture/system-architecture.svg`](../../architecture/system-architecture.svg)；
数据流图见 [`architecture/data-flow.svg`](../../architecture/data-flow.svg)。现行架构决策见
[`architecture/adr/README.md`](../../architecture/adr/README.md)，与 `docs/记录/决策/` 的分工是「现行 vs 冻结」。）

## 2. 核心模块（按层）

### 2.0 治理事实源 —— `docs/`
- `docs/规范/`（`SPEC-NNN` 编号 + 效力声明头）：铁律（SPEC-001）、协作流程（SPEC-002）、
  治理准则（SPEC-003）、文档索引契约（SPEC-005）、本机边界（SPEC-006）、
  platform 契约（SPEC-203）、治理模式建设指南（SPEC-105）、事故分级与响应（SPEC-106）。
- `docs/事实源/`：机器类现值（盘位 / 运行时 / 工具链），如 `机器分区索引.md`。
- 仓根 `facts/`（2026-11-09 起）：**结构化事实唯一真身** `facts.json` + 契约 `facts.schema.json`；
  与 `docs/` 并列为数据面，契约见 `SPEC-005 §3.11`。Markdown 生成物是其派生物，不是第二份事实。
- `docs/记录/`：审计 / 决策 / 交接 / 专题（只增不改）。
- `docs/INDEX.md`：总目录，全部文档一张表；是文档索引契约门禁的登记面。

### 2.1 治理大脑（Agent）—— 双形态落地，真身住 `agent` 仓（2026-11-30 迁出）

> **归属变更**：按「大脑必须丢进 agent 总入口」定调（2026-11-30），大脑四件套已从本仓
> 迁至 `agent` 仓：`preset/allin/`（DSH 部署包 + GOVERNANCE 手改真身 + 渲染器）、
> `.workbuddy/skills/allin-governance-agent/`（WorkBuddy 形态）、
> `tools/orchestration/routes.yaml`（路由台账）、`tools/gate/agent_parity.py`（g21 对账）。
> 理由：本仓 `agent.contract.yml` 的 `forbids` 明列「会话总控」——大脑是总控人格，
> 放本仓一直是历史违例；迁出后四仓边界与契约一致。
> **本仓语义澄清**：大脑人格文本里说的「本仓」仍指**它治理的 allin 工作区**（不是 agent 仓）；
> 只是文件物理位置换了，治理对象不变。

- **真身位置**（`agent` 仓）：`preset/allin/allin.patch.yml` 的 `GOVERNANCE:BEGIN/END` 段
  （`config.id: allin`，插入 `@deepseek-ai/dsh-agent-preset`），是**唯一手改源**。
- **双形态**：WorkBuddy 侧 `agent/.workbuddy/skills/allin-governance-agent/SKILL.md` 是它的事实投影
  （2026-11-25 单写者口径：`refresh-gov-block.py --targets workbuddy` **渲染**而来，非字节拷贝；
  是**事实子集** —— 仓名 / 定位仓根 / 开卷必读四份 / 铁律与规范编号 / 门禁道数与入口 / 派生副本清单 6 条，
  散文不被覆盖但不得与投影表矛盾）。
- **漂移判据**：`agent/preset/allin/refresh-gov-block.py --check`（落后 exit 3），
  已并入 agent 仓测试 `tests/test_brain_parity.py`。
- **专项技能真身仍在本仓**：本仓有 **17 个专项 skill**（`dsh-deploy-repair` / `c-drive-scan-clean` /
  `cordis-v4-integration` / `electron-portable-gitee-release` / `gitee-blocked-file-fetch` /
  `gitee-push-from-extracted-dir` / `github-release-source-archive-download` /
  `lab-tournament-daily-automation` / `multilang-board-engine-lab` / `pluginplayer-win-build` /
  `pyglet-app-package-dist` / `pypi-publish-prep` / `repo-sync-remote-to-local` /
  `venv-security-audit` / `windows-node-env-diagnose` / `allin-audit-doc-check` /
  `github-sync-audit`），匹配即转交、不重造。大脑跨仓路由到它们（控制面编排执行知识）。
- **对账判据（跨仓）**：`agent/tools/gate/agent_parity.py` 核「本段声明的 N == `routes.yaml` 条数
  == 两仓 `.workbuddy/skills/` 目录并集 − 1（路由者自身，由台账 `router:` 字段声明）」。
  它跨仓读本仓的 `docs/规范/SPEC-204-系统架构.md` 作声明载体之一——**真身在 agent、
  叙事在被治理仓**是迁移后的既定形态，E106/E107/E108 任一不满足即红。
- Agent 自身负责：治理放行判断、四事实源阅读、门禁总调度、文档新增流程、推送/发版纪律把守。


### 2.2 执行面 A —— allin Cordis CLI（`kernel/` + `allin_cli.py`）
- **前门**：`allin_cli.py`（`argparse` 子命令 `tools` / `docs` / `platform` / `preset`），
  先强制 UTF-8 输出（与门禁同口径），再 boot Cordis 内核后按域分发。
- **引导**：`kernel/tree.py` 用 Cordis 原生 `Loader` 按 `kernel/configs/cordis.allin.yml`
  挂载配置树；`mount_tree()` 一行式引导 + `await_ready()` 就绪等待。
- **支柱清单唯一数据源（ADR-0006）**：`WANT_ALL` 从 yml entry id 推导，导入期校验
  `ids ⊆ registry.SERVICES`；`kernel/registry.py` 的 `SERVICES` 是唯一代码边界。
- **封闭白名单**：Cordis 的 `Loader` 会把每条 entry 的 `name` 直接 `import`，
  故 `tree.py` 用 `ALLOWED_NAME_PREFIXES` / `ALLOWED_NAME_EXACT` 钉死命名空间
  （`配置即代码` 评审绕过风险）。
- **四大服务**（`kernel/services/`）用子进程封装底层工具：
  - `DocsService`：`build_portfolio.py` / `make_doc_aliases.ps1` / `docs_index.py`。
  - `PlatformService`：`npm run check:repos` 等 Node 工具。
  - `PresetService`：preset 组合包只读盘点（`list`/`show`/`apply` 默认 dry-run；apply 落地未实现，
    见 `preset_service.py` TODO）。
  - `ToolService`：`gitee_release.py` / 凭据脚本 / `venv_security.py` / 已吸收技能清单；
    令牌取自 `GITEE_TOKEN` 或 `git credential fill`，**绝不硬编码**。

### 2.3 执行面 B —— platform 集成平台（`platform/`，Node + Cordis，聚合不融合）
- **门户**：`platform/apps/portal/src/index.js` —— 零依赖 `node:http`，绑 `127.0.0.1:9000`
  （`PORT` 环境变量；`PORT=0` 按需端口 + 自动开浏览器；9000 已 retired 为可选手动值，
  见 `docs/事实源/ports.yaml`）。
- **安全边界（防 DNS rebinding）**：
  - `hostAllowed()`：`LOOPBACK_HOST = /^(127\.0\.0\.1|localhost|\[::1\])(:\d+)?$/i`，
    非回环 Host 一律 403（GET 读取面同样受保护，不止写操作）。
  - `loopbackOnly()`：写操作额外校验远端地址是 `127.0.0.1` / `::1` / `::ffff:127.0.0.1`。
  - 静态文件用「路径分隔符边界」前缀校验（防 `public-evil` 同级前缀绕过）。
- **内核 `@allin/core`**（`platform/packages/core`）：
  - `registry.js`：`loadRegistry()` / `validateEntry()`（fail-loud，必填字段 + id 形状 +
    launch.command + 端口查表 + 归属核对）/ `resolvePath()`（**去盘符**，唯一路径解析入口）。
  - **2026-11-07 判据同源**：`isTombstone()`（archived/retired）与 `skipLocalExistence()`
    （另加 `checkout: remote-only`）**只豁免 `path` 存在性** —— 必填字段 / 禁盘符 / id 形状 /
    端口查表一个不放。`check_repos.mjs` 复用同一判定跳过墓碑条目的远端锚点检查：
    registry 是全局清单、各机检出集不同，已归档仓的 `publish.repo` 仅留作撤退记录。
  - `launch.js`：`startEntry()`（detached 子进程）/ `stopEntry()`（优雅停止优先，回退树杀）/
    `isRunning()` / `runningInfo()` / `shutdownAll()` / `logTask()`（日志即事实源，超 5MB 轮转）。
  - `workshop.js`：`listWorkshop()` / `subscribe()` / `unsubscribe()`（先停再删，杜绝孤儿进程）/
    `update()` / `rollback()` / `auditWorkshop()` / `checkUpdate()`（60s 缓存，避免打满 Gitee API）。
  - `probe.js`：`probeEntry()` / `probePort()`（宽限期探测）。
  - `gitee.js`：`fetchBranchCommit()`。
- **CLI**：`platform/apps/cli/src/index.js`（`list` / `search` / `status` / `start` / `stop`）。
- **聚合不融合纪律**：平台零业务代码；项目是独立进程（子进程隔离），绝不 `import` 项目代码；
  新端口先查 `registry/ports.yaml`（外部端口分配表，唯一事实源）。
- **API 契约**：见同仓 `platform/apps/portal/openapi.yaml`（OpenAPI 3.0.3，13 条路径，
  含请求/响应 schema 与示例；由真实源码生成，非推测）。

#### 2.3.1 治理控制台 —— `console/`（2026-11-22 起，platform 的**客户端**）

不是第四条执行面，而是 `platform` 的可视客户端：把 83 条登记从命令行搬到可点操作面。
契约见 [`SPEC-205`](SPEC-205-allin-console契约.md)。

- **复用不复制**：项目清单读 `@allin/core` 的 `loadRegistry`；启停走 `startEntry` / `stopEntry`，
  **不自建 pid 表 / 端口表 / 项目清单** —— 与门户、CLI 共享 `running.json`，console 重启后状态自动恢复。
- **CLI 是唯一总线**：`info` / `version` / `selfcheck` / `launch` / `stop` / `logs`，子命令白名单收口在主进程；
  83 条规则里只有 31 个真实现了 `info`（该覆盖数为 2026-11-22 口径，本轮未复测；其余属 B0′/B3 待补批次）。
- **插件**：`packages/cordis-js`（`@cordisjs/core` 3.18.1）只开三个扩展点
  `console.command` / `console.panel` / `console.on`，能力经 `ctx.deps` 注入。
  ⚠ 与 `kernel/` 的 cordis-py 4.0.0 **不是同一条版本线**，也不共用插件。
- **边界（SPEC-205 §0 的反向判据）**：删掉所有网页标签页它依然成立。**不做** Chromium 内核分支、扩展商店、
  DRM、账号同步 —— 那些是浏览器产品的成本，与本仓的治理价值无关。
- **进程模型**：`BaseWindow` + `WebContentsView`；渲染层 `contextIsolation` + `sandbox` + 无 Node，
  主进程独占 spawn。P1 的多标签位已预留，尚未接。

### 2.4 治理门禁（监工）—— `tools/gate/`
- **20 道治理门禁** `g00-meta` … `g20-facts`：`node scripts/gates.mjs` 聚合（薄壳从 `allin-governance` 包取 `_gatesuite/run.ts`；套件源码 2026-11-25 已迁出本仓），
  `npm run check:governance` 驱动，全绿 `exit 0`；`check:governance:selfcheck` 自证。
  ⚠ **20 道聚合口径不变**：2026-11-09 起新增的 `facts`/`docs_index` 之外的独立对账门禁
  （`g21` 三方对账、`cli.py validate` / `facts_parity.py` / `relative_refs_gate.py` / `offline-check`）
  一律照 `g21` 模式以**独立脚本**接 `scripts/run_all_gates.sh`，不占 g00–g20 编号，也不改八处「20 道」自述。
- **文档索引契约** `docs_index.py`：D1–D19（随 SPEC-005 演进；份数/登记/头部/别名/锚点/计数/计划闭环/事实源留痕…）。
- **仓库体检** `allin-governance repocheck`（原 `repocheck/main.py`，2026-11-25 随公共核迁出本仓）：30 规则，0–10 健康分，text/json/csv/html 导出。
- **仓库卫生** `repo_hygiene.py`：H1–H8 基线棘轮（`--all` 跑全量）。

### 2.5 治理模式载体 —— `agent/preset/allin/`（2026-11-30 迁出本仓）
- **整目录已迁 `agent` 仓**（见 §2.1 归属变更），本节只留索引；本仓不再有 `preset/`。
- `allin.patch.yml`：DSH 声明式可重装副本（`config.id: allin`），含 `GOVERNANCE` 治理段（唯一手改源）。
- `agent.cordis.yml`、`locate-root.ps1`（零配置跨机定位仓根）、`make-bundle.ps1`
  （封装 npm bundle，`-Check` 拦落后）、`verify-mount.ps1`（三层校验 + 漂移层）、
  `verify-upstream-merge.ps1`（上游 PR 合并门禁）、`bundle/`、`安装说明.md`。

### 2.6 可安装产物 —— `packages/allin-governance`（2026-10-31 起）
- PyPI 包 `allin-governance`（现版本 1.0.1，演进见根 `CHANGELOG.md`）：
  子命令 `init`（生成最小治理骨架）/ `repocheck` / `verify`。
- **一份源码一处真身**：`tools/repocheck` 与治理门禁套件已于 2026-11-25 整体迁入独立仓
  `allin-governance`（PyPI 包 2.5.0，子包 `_repocheck` / `_gatesuite`），本仓只消费包、
  不再保留源码副本；因此「包 ↔ 仓内真身逐文件 sha256」的对账对象已然消失，
  ADR-0008 那条对账脚本随之退役，现行判据是 CI 的「可安装包 init 端到端」（装 wheel →
  与仓无关的目录 init → 门禁 exit 0）。

### 2.7 对外站点 —— `website/`（2026-11-02 起）
- Node/Express + `node:sqlite`，默认端口 9042；四页导航 + 注册/登录/会话 +
  **AES-256-GCM 信封加密**存储（KEK→HKDF→DEK，AAD 绑定业务主键，fail-loud）。
- 与治理子系统零代码耦合，定位「对外交付物」；治理挂钩 = CI `website-smoke` job +
  repocheck 排除清单。加密层单测 `npm test`（2026-11-04 起）；密钥灾备见
  `website/README.md` 的「6.5 密钥灾备」节。

### 2.8 数据面 —— `facts/` 与三栈派生层（2026-11-09 新增）

**唯一写入权威** = 仓根 `facts/facts.json`（纯文本入 Git、可 diff/review/merge）。
其余全部是**可重建派生物**，任何时刻删掉重 build 都应得到同一结果（离线北极星）：

| 派生物 | 职责 | 谁写 | 不入库原因 |
|---|---|---|---|
| NetBox（资产 / 关系视图） | Device / Service / Port / Changelog / 只读 MCP | Git → NetBox 单向同步（`--apply` 才写） | 服务态数据，随 clone 不可复现 |
| Dolt（版本历史） | 事实行 commit DAG / `AS OF` / `dolt_diff_*`（transaction time） | CI 单向导入，须显式 `DOLT_COMMIT()` | `.dolt/` 是二进制 chunk，破坏文本 diff |
| `facts/build/facts.sqlite` | 本机离线查询缓存 / FTS5 trigram | `cli.py build` | 派生物，`.gitignore` 忽略 |
| `facts/generated/*.facts.md` | 人类可读生成物（marker + `--check`） | `cli.py render` | 派生物，g23 已全量启用阻断（真身反转 P0-A 收口后，在场即查 marker 漂移 + generated=true 引用完备性） |
| GraphRAG 索引 | **仅叙述层**的实体图 / 社区摘要 / 四模式检索 | 按月卷增量 | 需 LLM、概率性，不可作事实来源 |

**三栈并列下游、互不替代**：NetBox 不承担版本化，Dolt 不承担文件存储与关系 UI，
GraphRAG 不承担精确取值，Git 不承担运行态采集。统一溯源键 `source_git_sha` 贯穿四系统；
citation 带 `source_type` 与 `state_kind`（**声明态 / 意图态 / 运行态三态分离**，禁止混答）。
NetBox 非 Apache 的 `branching` / `Custom Objects` 插件按用户决策**不引入**，
分支能力全部由 Dolt 承担（离线可 `dolt clone`）。

**B 期落地（2026-11-09）**：三栈配置与单向导入器已从工作区落仓到 `deploy/`
（`dolt/schema.sql` + `import_from_git.py` / `netbox/sync_from_git.py` + compose override /
`graphrag/settings.yaml` + `qa.yaml` + `build_input.py`），新增 `tools/gate/facts_provenance.py`
（g25：fact 的 `source_file:line` 完整性 + 下游 state 的 `source_git_sha` 可解析）。
Dolt 2.7.2 已在本机以单二进制落地并真机执行 schema + 导入；**Docker Desktop / WSL2 / NetBox
服务仍按 O8 边界未安装**，NetBox 侧保持配置就绪与 dry-run 可用。
派生库目录、下游 state、GraphRAG 语料全部由 `.gitignore` 排除，随 clone 只带配置不带运行态。

## 3. 数据流

### 3.1 平台启停与分歧事件链路（`platform`）
```text
registry/projects/*.yaml
   │  loadRegistry()        → 读全部 *.yaml，逐条 validateEntry()（fail-loud，_valid 标记）
   ▼
probeEntry(entry)          → 端口/进程探测（宽限期 STARTING_GRACE_MS）
   │
   ▼  [启动]
startEntry(entry)          → detached 子进程；原子写 running.json + tasks.log（日志即事实源）
   │
   ▼  [运行态]
running.json (DATA_DIR)    → 各项目运行态；portal 与 CLI 经回环 HTTP + 共享 running.json 同步
   │
   ▼  [分歧事件]
各项目 data/divergence-events.jsonl   → readAlerts() 聚合（按 ts 倒序，封顶 100 条）
   │
   ▼
GET /api/alerts            → 前端工坊页订阅分歧事件（订阅方）
```
> 门户与 CLI **不依赖数据库**：状态靠 `running.json`（原子写：temp + fsync + rename + .bak 回退）
> 与 `tasks.log`（超 5MB 轮转）在文件系统上共享。引擎视图（`/api/engine`）经
> `PLATFORM_ALLIN_ENGINE_CWD` 指向外部 an-engine 项目，调用 `allin_engine dump-profile --json`，
> 缓存 30s（`execFile` 异步，不阻塞事件循环）。

### 3.2 治理放行链路（Agent）
```text
开卷读四事实源 (INDEX → SPEC-001 → SPEC-002 → 机器分区索引)
   │
   ▼  按铁律/SPEC 放行判断（先问→计划→review→执行→复盘；高风险动作逐项确认）
路由到专项 skill 或亲自执行门禁命令 (scripts/run_all_gates.sh / check:governance / docs_index)
   │
   ▼  改动后过两道门禁：check:governance + docs_index（全绿才算过）
推送 / 发版 → allin-governance gitee（幂等可重入；令牌绝不回显；一次性 URL 推送不加 -u）
```

### 3.3 双形态派生链路
```text
preset/allin/allin.patch.yml  GOVERNANCE 段  ──渲染──▶  .workbuddy/skills/allin-governance-agent/SKILL.md
        （唯一手改源）              refresh-gov-block.py          （事实投影，非字节副本）
        │                                                              │
        └──────── 文本注入式（治理论述被注入 Agent 上下文），非运行时耦合 ────────┘
            漂移判据：preset/allin/refresh-gov-block.py --check（落后 exit 3），已并入 npm run check:preset-sync
```

### 3.4 数据面单向流（2026-11-09 新增）

```text
facts/facts.json   ← 唯一写入权威（Git 文本，SPEC-005 §3.11）
   │  cli.py validate（JSON Schema；判据只有一份）
   ├── cli.py build    → facts/build/facts.sqlite（可重建，不入库）
   ├── cli.py render   → facts/generated/*.facts.md（marker + --check）
   ├── facts sync      → NetBox REST（默认 dry-run，changelog_message 带 source_git_sha）
   ├── facts import    → Dolt（须显式 DOLT_COMMIT，commit message 带 source_git_sha）
   └── build_input.py  → GraphRAG input/（仅叙述层，排除结构化取值）
写入路径唯一：任何下游都不得反向写回 Git。
```

## 4. 安全边界汇总

| 边界 | 落点 | 防护 |
| --- | --- | --- |
| 机器路径 | `g01-paths` 门禁 / `SPEC-006` | 禁止写死盘符路径（铁律 5）；`resolvePath()` 去盘符 |
| 门户暴露面 | `portal/index.js` | Host 围栏 + loopbackOnly 防 DNS rebinding；静态文件边界校验 |
| 配置即代码 | `kernel/tree.py` `ALLOWED_NAME_*` | entry name 白名单，等同代码边界 |
| 端口纪律 | `registry/ports.yaml` | 未登记端口拒绝登记；归属核对 |
| 凭据红线 | 公开仓 + `.gitignore` | 令牌 env / `git credential fill`，绝不进仓、绝不回显 |
| 公开仓铁律 | `SPEC-001` 铁律 0 | 默认公开+MIT；真实凭据一律不得落入 |
| website 加密面 | `website/src/crypto/*` | HKDF 派生 + AAD 绑定 + 认证标签 + 明文哈希三重校验；密钥灾备见其 README §6.5 |
| 结构化真身 / 派生层 | 仓根 `facts/` + `.gitignore` | `visibility` 字段分级；Dolt / NetBox 公开远端只推 `public`；派生 SQLite 一律不入库；`g03-credentials` 扫描面扩到 `.json` |
| 服务缺席 | `scripts/run_all_gates.sh` | 三栈全停仍须全绿；SKIP 如实计数，不冒充通过 |

## 5. 依赖与可移植性

- **kernel**：依赖 vendored Cordis（`vendor/cordis`，经 `.pth` 暴露；`CORDIS_SRC` 可覆盖；
  watchdog 缺席时 HMR 自动退 mtime 轮询——2026-11-04 修复其导入期崩溃，回归测试
  `kernel/tests/test_kernel_no_watchdog.py`）。
- **platform**：唯一三方依赖 `js-yaml`（`npm install --registry=npmmirror`）。
- **tools**：Python 标准库 / Node 自带（零三方，拷走即用）。
- **website**：express / ejs / multer（有 lockfile；Dependabot 周期盯，见根 `.github/dependabot.yml`）。
- **路径/端口全部 env 可覆盖**（跨机/CI 友好）：
  `ALLIN_CONFIGS` · `ALLIN_ROOT` · `PLATFORM_ROOT` · `PLATFORM_PORTS` ·
  `PLATFORM_REPOS_ROOT` · `PLATFORM_REGISTRY` · `PLATFORM_PATH_CHECK` ·
  `PLATFORM_ALLIN_ENGINE_CWD` · `PLATFORM_PYTHON` · `PLATFORM_PORTAL_AUTO_OPEN`。
- **CI/异机模式**：`PLATFORM_PATH_CHECK=absolute` 仅校验路径形状（登记 path 指向外部目录，
  天然不存在，跳过存在性检查），`check:governance` 同理只校验形状，不 fail-loud 误杀。

- **服务缺席降级（2026-11-09 新增）**：三栈均**不是**门禁前置依赖。`cli.py --source auto`
  在派生库缺失时自动回落纯 JSON 真身并标注 `source=json(readonly)`；JSON 档下 `query`
  明确拒答。`offline-check` 把「拔网 + 停三栈 + 删派生库」做成 6 项可复跑断言。
  验收：删掉 `facts/build/`、停掉所有服务后跑 `scripts/run_all_gates.sh` 仍须 `status=clean`。
  三栈配置骨架当前**仍在工作区、未落仓、未在真机执行**，见 `记录/交接/2026-11.md` 第一百四十六节。

## 6. 三面贯通增量（2026-11-05，ADR-0010）

在 §1 分层之上**加边不加层**，四个贯通点全部只读、写路径唯一：

| 贯通点 | 数据流 | 方向 |
|---|---|---|
| G1 治理看板 | 浏览器 → website `/member/dashboard`（requireAuth）→ 服务端 BFF 代理（3s 超时+快照缓存）→ portal `/api/overview` | website→platform，只读 |
| G2 门禁留痕上板 | `tools/gate/audit/gate-runs.jsonl` → portal `/api/gate-history` → website 管理台 | kernel→platform→website，只读 |
| G3 跨面 CLI 汇总 | `allin status` 纯文件只读 running.json / gate-runs.jsonl / g21-runs.jsonl，platform 离线可降级（退出码 0 缺失 / 1 损坏 / 2 `--strict`） | 文件事实源 ← kernel，只读 |
| G4 编排健康可视化 | `tools/orchestration/routes.yaml` + g21 产物 `tools/gate/audit/g21-runs.jsonl`（JSONL 尾行，行内自含 routes 数组）→ portal `/api/orchestration` → website 编排健康卡 | 台账→portal→website，只读 |
| G5 事实查询面（2026-11-09） | `facts/facts.json` → `python -m allin_governance facts` → MCP `facts.get` / `facts.asof` 与同源 CLI 子命令 | 数据面→查询面，只读；`--source auto` 可离线回落纯 JSON |
| G6 溯源对账（2026-11-09） | `source_git_sha` ⇄ Git HEAD / Dolt `dolt_log` / NetBox `changelog_message` / GraphRAG citation | 四系统对齐，只读；`request_id` 与 commit hash 语义不对等，不得 naive join |

- **编排事实源**：`tools/orchestration/routes.yaml`（17 条专项 skill 路由，受控 YAML 子集；
  顶层 `router:` 声明路由者自身，故 17 = 18 个 skill 目录 − 1）；
  **g21 门禁**（`tools/gate/agent_parity.py`，Python 标准库）做四方对账
  （routes.yaml ⇄ SKILL.md `<!-- route:<id> -->` 锚点 ⇄ GOVERNANCE 段锚点，计数=1；
  外加「目录真身 ⇄ 台账 ⇄ 散文声明数」），
  与 verify-mount（正文↔安装）、refresh-gov-block（正文↔副本）失败域分离。
- **写路径唯一**：website admin+CSRF → BFF 代理 → portal 既有启停端点；浏览器零新增暴露面
  （只认 website 单源），portal Host 围栏/loopbackOnly 代码零改动。
- **北极星验收**：`npm run smoke:e2e`（6 检查点，证据 `tools/gate/audit/e2e-runs.jsonl`）。
- **部署守护面**：Task Scheduler **5 个** `ALLIN-*` 任务（登录自启/失败重启）+ 每日备份
  （robocopy /MIR → 仓外异盘，checkpoint + manifest sha256 + 7 天轮转；密钥唯一通道 backup-key）；
  脚本在 `tools/deploy/`，注册由人执行。ADR-0010 冻结的是**首版 4 任务**，第 5 个为
  2026-11-07 增量（不回改冻结决策）：`ALLIN-monthly-audit` = ERP 调研 P2 的**备用路线**，
  把月度盘点从 WorkBuddy 会话侧定时自动化（换机即失效）改为**跨机可复制的仓内调度**：
  `tools/deploy/monthly_audit.py` 复用 `verify_facts`(g20) / `docs_index`(D1–D19) /
  repocheck / 组合分级表内自洽（137 = 140 − 3），留痕
  `tools/gate/audit/monthly-audit-runs.jsonl`；纯标准库、零 npm / bash / WorkBuddy 依赖。
  触发器取「每周一」+ Python 侧月度幂等守卫（同月已有 `status=ok` 即 skip），
  发布区目录数按各机差异记为观测项而非硬判据。配方随仓 clone，注册动作仍由人在各机执行。

---

*本规范正文与 `architecture/system-architecture.svg` / `data-flow.svg` 同步编写（2026-10-27 起草，
2026-11-04 迁入 SPEC-204 并修正数字口径），数据源为本仓真实代码
（`allin_cli.py` / `kernel/*` / `platform/apps/portal/src/index.js` /
`platform/packages/core/src/*` / `preset/allin/allin.patch.yml` / `.workbuddy/skills/allin-governance-agent`）。*
