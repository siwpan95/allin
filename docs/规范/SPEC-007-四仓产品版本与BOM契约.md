# SPEC-007 四仓产品版本与 BOM 契约

> **编号** SPEC-007 ｜ **效力** 铁律 ｜ **状态** 生效
> **生效** 2026-11-30 ｜ **最后修订** 2026-11-30 ｜ **适用面** 四仓整体打包、回滚、定位
> **承载体** `tools/gate/product_version.py`（`--bump` 生成 / 默认校验 / `--resolve` 反查 / `--selfcheck` 自测）
> **引用格式** SPEC-007 §N

## 0. 一句话

**组件版本各管各的，产品版本统管整体。** 装一个包只报一个号，出事靠这一个号把四仓拉回同一快照。

## 1. 为什么两层版本

四仓当前版本线完全不同源：

| 仓 | 组件版本 | 形态 |
|---|---|---|
| allin | 0.1.0 | monorepo，package.json，非 PyPI 包 |
| agent | 1.0.2 | pyproject，不发 PyPI |
| govrule | 1.31.15 | PyPI 包，已发 166 个版本 |
| allin-governance | 2.5.24 | PyPI 包，VERSION 单源 |

强行把四个号改成同一个是错的：

- SemVer 要求每个包按**自己的公共 API 变更**递增组件版本；把一个发了 166 个号的包退回 1.0.0 只会抹掉历史。
- Windows Installer 的组件规则要求共享资源跨版本保持稳定身份，产品版本与组件版本本来就是两层。

所以引入**产品版本**：四仓整体作为一个产品对外发布时的唯一版本号，与组件版本并存、互不覆盖。

## 2. 两个术语（不得混用）

- **产品版本**：整体打包/安装包的版本，SemVer `MAJOR.MINOR.PATCH`。安装包日志、回滚单、发布公告只认它。起始 `1.0.0`。
- **组件版本**：各仓自己的版本，继续按各自纪律递增（govrule/governance 走 PyPI，agent 走 pyproject，allin 走 package.json）。**不要求与产品版本相等**。

## 3. BOM（物料清单）

产品版本通过 BOM 落到具体组件。BOM 是**事实源**，不是散文：

- 路径：`docs/事实源/产品版本-<产品版本>.yml`，一个产品版本一个文件，**只增不改**（回滚要能查老版本）。
- 内容：产品版本、生成时点、四仓的 HEAD commit + 组件版本 + tag。
- **组件版本与 commit 必须由机器现场读取生成，禁止手写**——手写就会漂移，BOM 立刻失去定位价值。
- 生成命令：`python tools/gate/product_version.py --bump <产品版本>`（在发布区根执行）。

字段契约（门禁逐项校验）：

```yaml
product_version: 1.0.0          # SemVer，与文件名一致
generated_at: "..."             # ISO 8601 带时区
components:
  allin:            { commit: <40-hex>, version: "0.1.0",  tag: null }
  agent:            { commit: <40-hex>, version: "1.0.2",  tag: v1.0.0 }
  govrule:          { commit: <40-hex>, version: "1.31.15", tag: v1.31.15 }
  allin-governance: { commit: <40-hex>, version: "2.5.24", tag: v2.5.24 }
```

## 4. 门禁判据（`tools/gate/product_version.py`）

1. **存在性**：至少一个 BOM 文件；空目录 = 未发布，判红（不是「没有版本」）。
2. **版本格式**：`product_version` 符合 SemVer，且与文件名 `<产品版本>` 逐字一致。
3. **commit 真实**：每个组件的 commit 在其仓 `git cat-file -t` 返回 `commit`；仓不存在或 commit 伪造 → 判红。
4. **版本现场一致**（**仅最新 BOM**）：组件 `version` 要能从该仓现场文件读到且相等（allin/agent → package.json/pyproject.toml，govrule → `_version.py`，governance → `VERSION`）。**只对产品版本最大的那份 BOM 生效** —— 见 §4.1 冲突 A。
5. **四仓齐备**：必须正好四个组件，缺仓/多仓判红（防止只登记三仓造成回滚漏一个）。
6. **时点有效**：`generated_at` 可解析为带时区的 ISO 8601。
7. **tag 绑定**（2026-11-30 补，2026-12-01 修订范围）：BOM 必须有同名产品版本 tag `v<版本>`，且该 tag 指向的提交树里**包含这个 BOM 文件**（`git cat-file -e v<版本>:docs/事实源/<文件>`）。防「BOM 与 tag 脱钩」。**该判据只对已被 git 跟踪的 BOM 生效** —— 见 §4.2 冲突 B。

退出码：`0` 全绿 · `1` 有违规 · `2` 用法错。与所有门禁一致，**SKIP 不算通过**。

### 4.1 冲突 A：「只增不改」×「版本现场一致」不能同时成立（2026-12-01 修订）

旧判据要求**每一份** BOM 的组件版本都与现场一致。但 BOM 是 append-only 的历史快照，
组件只要发过版，旧 BOM 就与今天现场不一致，而且**改环境消不掉**。

**现象**：某组件发过新版本后，把消费仓的 venv 与依赖声明都降回旧版本，
门禁仍报旧 BOM 与现场不一致 —— 因为「现场」读的是**对端仓的版本文件**
（`pyproject.toml` / `_version.py` / `VERSION`），那是「已发布事实」，不是本机环境。
照旧判据，旧 BOM 会永久红且无合法动作可消除。（本机观测经过进各机月账，不写进公共规范。）

**修订**：版本现场一致只校验**最新 BOM**（按 `product_version` 取最大）。
旧 BOM 仍校验存在性 / SemVer / commit 真实 / 四仓齐备 / 时点有效 —— 这些是历史快照该有的约束。

### 4.2 冲突 B：tag 与提交互锁（2026-12-01 修订）

tag 必须锚定「含该 BOM 的提交」，而该提交要先过本门禁；刚 `--bump` 出来的 BOM
尚未提交，此时不可能存在锚定它的 tag → 死锁。

**修订**：tag 判据只对**已进入 HEAD 提交树**的 BOM 生效
（`git cat-file -e HEAD:<path>`）。尚未提交 = 正在准备发布，跳过；
一旦提交（进 HEAD），就必须有锚定它的 tag。这样「bump → 提交 → 打 tag → 复跑」单向可完成。

> 判据必须用 `cat-file -e HEAD:` 而**不是** `git ls-files --error-unmatch`：
> 后者在 `git add` 之后就会成功（文件已进索引），但那时还没提交、不可能有 tag
> —— 该变体当场把一个准备发布的 BOM 判红（2026-12-01 踩到，已改）。

## 5. 回滚与定位流程

- **定位**：`python tools/gate/product_version.py --resolve <产品版本>` 打出四仓版本/tag/commit 与回滚命令。
- **回滚**：取旧产品版本的 BOM → 四仓各自 checkout 到记录的 commit → 重新安装打包。
- BOM 里的 commit 是回滚的唯一依据，因此**禁止修改已发布 BOM**（门禁不检查「是否被改」，靠 append-only + git 历史保证）。

## 5.1 tag 口径（2026-11-30 定，全哥拍板）

**allin 是一整个项目。** 带进来的内容（repocheck / platform / 内嵌 allin-governance 等）
随 allin 整体一体化推进，**不再单独发版打标**——它们各自的 tag 体系已于 2026-11-30
取缔删除（7 个：`repocheck-v1.0.0/v2.0.0`、`platform-v1.0.0`、
`allin-governance-v1.0.0/v1.0.2/v1.0.3`、`allin-v0.1.0`；完整对象备份见
`.backup/tags-removed-20261130.txt`，含恢复命令）。

allin 仓内 tag 只允许三种，语义互斥：

| 类别 | 形态 | 例子 | 性质 |
|---|---|---|---|
| **产品版本** | `release-vX.Y.Z` | `release-v1.0.0` | 整体打包/回滚锚点，打在含对应 BOM 的提交 |
| **开发纪念** | 无命名约束 | `nothing`（2026-08-27 分支转 tag 遗留，全哥拍板留作纪念） | 非发布、非版本 |
| **存档保全** | `archive/*` | `archive/keep-pre-rebase-1030-20261103` | pre-rebase / stash 历史保全（铁律 70），不是发布 tag |

**产品版本为什么带 `release-` 前缀**（两条既有判据逼出来的）：

1. `tools/gate/check_tags.py` 明确禁止 monorepo 使用裸 `vX.Y.Z`——会与并入仓的 tag 撞名；
2. `allin_governance repocheck` 的版本一致性判据只把**裸** `vX.Y.Z` 当"本仓自身发布版本"，拿它跟 `package.json` 比对。产品版本是四仓整体的号，不该被当成 allin 单仓的发布版本。

四仓里其余三仓（agent / govrule / allin-governance 独立仓）仍按各自组件版本打标
（如 `v1.31.15`），BOM 如实记录它们的 tag 与 commit——那是**组件版本**，
与 allin 的产品版本是两层，互不覆盖。

## 5.2 发版节奏

- **产品版本只在「整体打包」时递增**，不随组件发版走。组件一年发几十版，产品版本可能只发几版——两者节奏本来就不同，不要为了对齐而连发产品版本。
- 递增判据：安装包布局/依赖/入口不兼容 → MAJOR；整体新增能力 → MINOR；装出来的东西不变、只修组件 bug → PATCH。
- **禁止清理或归档旧 BOM**。单份 BOM 约 0.7 KB，一年 12 版不足 10 KB；删旧 BOM 等于删掉对应产品版本的回滚能力。GitHub 官方对 release 的方向是 *immutable releases*（发布后资产与 tag 不可改），清理与这个方向相反。

## 5.3 发版前集成门禁

产品版本对应的是「四仓作为一个整体」，所以发版前必须跑：

1. `python -m agent check`（四仓例行判据）
2. `python -m agent wiring`（接线自检，0 fail）
3. `bash scripts/run_all_gates.sh`（allin 全量，`status=clean`）

结果写进该产品版本的 release notes / CHANGELOG，**不塞进 BOM**——BOM 是纯快照，门禁结果会过期，混进去会让「BOM 是否可信」变得不可判。

## 6. 已知边界

- BOM 记录的是**发布时点**的快照，不是运行时状态；打包时若某仓有未提交改动，BOM 抓到的 commit 不含它——打包脚本应自己检查工作区干净。
- 产品版本 SemVer 的语义针对**整体打包产物**，不针对任何单个组件；组件 breaking change 不必升产品 MAJOR，除非安装包形态/布局不兼容。
- 多机场景：BOM 所在 allin 仓三端同步，其他机器拉到的是同一份 BOM，不按机器分叉。
