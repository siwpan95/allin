# SPEC-007 四仓产品版本与 BOM 契约

> **编号** SPEC-007 ｜ **效力** 铁律 ｜ **状态** 生效
> **生效** 2026-11-30 ｜ **最后修订** 2026-11-30 ｜ **适用面** 四仓整体打包、回滚、定位
> **承载体** `tools/gate/product_version.py`（BOM 生成与门禁）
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
4. **版本现场一致**：每个组件的 `version` 能从该仓现场文件读到且相等（allin/agent → package.json/pyproject.toml，govrule → `_version.py`，governance → `VERSION`）。
5. **四仓齐备**：必须正好四个组件，缺仓/多仓判红（防止只登记三仓造成回滚漏一个）。
6. **时点有效**：`generated_at` 可解析为带时区的 ISO 8601。

退出码：`0` 全绿 · `1` 有违规 · `2` 用法错。与所有in门禁一致，**SKIP 不算通过**。

## 5. 回滚与定位流程

- **定位**：安装包日志打产品版本 → 打开对应 BOM → 查到四仓 commit + 组件版本。
- **回滚**：取旧产品版本的 BOM → 四仓各自 checkout 到记录的 commit → 重新安装打包。
- BOM 里的 commit 是回滚的唯一依据，因此**禁止修改已发布 BOM**（门禁不检查「是否被改」，靠 append-only + git 历史保证）。

## 6. 已知边界

- BOM 记录的是**发布时点**的快照，不是运行时状态；打包时若某仓有未提交改动，BOM 抓到的 commit 不含它——打包脚本应自己检查工作区干净。
- 产品版本 SemVer 的语义针对**整体打包产物**，不针对任何单个组件；组件 breaking change 不必升产品 MAJOR，除非安装包形态/布局不兼容。
- 多机场景：BOM 所在 allin 仓三端同步，其他机器拉到的是同一份 BOM，不按机器分叉。
