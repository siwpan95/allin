# ADR-0015 —— agent 不引入 Cordis 运行时：借契约、留一份 Python Cordis

- 状态：**proposed**（待全哥确认；2026-12-01 起草）
- 时点：2026-12-01 ｜ 决策人：全哥（提出 DSH「一切皆插件」+ `learn-cordis4py` 可用于 agent）+ 本机起草
- 相关：ADR-0001（治理内核留 Python，本决策的直接前身）、ADR-0006（支柱清单以 yml 为唯一数据源）、
  ADR-0014（四仓对标 PDE）、`kernel/`（Python Cordis 服务图）、`vendor/cordis/`、
  `kernel/tests/test_vendor_cordis_contract.py`（本决策附带的行为锁）
- 上位约束：SPEC-003 §创新三原则 1「**借鉴必记账**」
- 范围：只定**agent 要不要用 Cordis 做插件宿主**；不动 kernel、不动门禁口径、不加依赖

## Problem

DeepSeek Harness（下称 DSH）采用「一切皆插件 + Cordis 驱动」的架构：插件是导出
`apply(ctx)` 的模块，用 `inject` 声明依赖的服务，用 `ctx.effect()` 登记可逆副作用，
由 `cordis.yml` 的 `insert:` 列表装配。其设计见论文 *A Programming Paradigm for
Spatiotemporal Composability*。Python 侧有两份可用的 Cordis 实现。

四仓处于**开发者预览**、快速迭代、破坏性变更可预期。问题很具体：
**`agent`（总入口 / 控制面）该不该把 Cordis 作为插件宿主？**
可选的三条路径是：① 引入 `learn-cordis4py`；② 复用家族已 vendored 的 `vendor/cordis`；
③ 都不引入，只借契约。

## 事实（本机实测，2026-12-01）

| 项 | 实测结果 |
| --- | --- |
| 家族已有 Python Cordis | `allin/vendor/cordis`：cordis-py **4.0.0**，commit `a3d0c17` 钉死，MIT，**16 个模块**（context / fiber / registry / events / service / loader / hmr / timer / include / reflect / logger / logger_console / traceable / utils / create / dispose），**4,267 行** |
| 它的第三方依赖 | 全仓只有 `include.py` 一处 `import yaml` —— 其余纯标准库 |
| 已有消费方 | `allin/kernel/`（服务图 + `cordis.allin.yml` 挂载子服务）；Node 侧另有 `console/` 用 `@cordisjs/core` |
| `learn-cordis4py` | Cordis 的 Python **复刻**（非移植）+ 教程 + 配置驱动智能体核；**10 个文件（9 模块 + `__init__`）**，**无 loader / hmr / timer / include**；Python ≥ 3.11；运行时依赖 **PyYAML**；75 测试 |
| 运行时契约（实测） | ① 未声明 `inject` 取服务直接 `AttributeError: cannot get property "facts" without inject`；② `ctx.effect(fn)` 在 fiber 卸载时执行、且 `dispose()` 幂等；③ **插件返回值被当作可回收副作用**，返回字符串触发 `TypeError: Invalid effect` |
| `agent` 的硬约束 | `pyproject.toml` 的 `dependencies = []`（2026-12-01 当天刚因 `brief` 顶层 `import yaml` 修过一次） |

## Decision

**三条一起成立才算本决策：**

### 1. `agent` 不引入任何 Cordis 运行时

既不采用 `learn-cordis4py`，也不再 vendor 第二份。三条理由，按权重排序：

1. **`agent` 是一次性进程的 CLI，不是长驻宿主。** Cordis 的全部核心收益都以「宿主长期存活」为前提：
   fiber 的 load / unload / reload、可逆副作用的时点回收、服务就绪前的等待、HMR 热替换。
   CLI 跑完即退——**进程退出就是全部回收**，这套机制在这里没有可兑现的收益，只剩一层间接。
   真正吃这套收益的是长驻面：`allin/console/`（Node）与 `allin/kernel/`（Python）。
2. **家族只留一份 Python Cordis。** 本仓反复吃过的亏是「派生副本手抄必漂」；
   再加一份 = 第二份需要同步的实现，而两份实现的分歧**不会报错，只会让行为各偏一格**。
3. **零依赖是 `agent` 的硬约束**，而两份 Python Cordis 都要 PyYAML。
   为「优雅」把可复制性赌进去，与 ADR-0001 判定「不迁 Node Cordis」是同一立场。

### 2. 现在借两条契约（借契约，不借运行时）

| DSH / Cordis 的做法 | 四仓里已有的等价物 | 状态 |
| --- | --- | --- |
| `inject` 显式声明依赖的服务 | `capabilities.yml` + 能力目录 C3/C4（登记↔实物双向校验），`agent.contract.yml` 的 `owns`/`forbids` | ✅ 已有 |
| `cordis.yml` 的 `insert:` 声明插件树 | `capabilities.yml`（唯一真相）+ `gate-layers.yml` / `not-applicable.yml`（判据元信息同源可校验） | ✅ 已有 |
| 权限 / 副作用标签（市场目录由静态扫描得出） | **无** | ❌ 未做，见 §未做 |

也就是说：**插件化真正可迁移的部分，agent 已经用「声明 + 双向校验」拿到了**；
缺的那一项（副作用标签）**不靠猜**——它需要静态扫描，而猜出来的标签比没有标签更坏。

### 3. 将来要长驻时的顺序：先抽包，再装载

若 `agent` 真需要常驻宿主（见 §触发条件），**优先**把 `allin/vendor/cordis` 抽成
独立可分发包（PyPI 或私有索引），让家族各处依赖**同一个包**；**不要**再 vendor 一份，
也**不要**在此时改用 `learn-cordis4py`（它的运行时面比 `vendor/cordis` 更窄，是降级）。

## Alternatives considered

| 方案 | 为什么没选 |
| --- | --- |
| 引入 `learn-cordis4py` 作为 agent 的插件宿主 | 运行时面**比已有的更窄**（9 模块 vs 16，无 loader / hmr / timer / include）；引入即第二份实现；且要 PyYAML 破零依赖。它的价值在**教材与参考实现**，不在运行时——那部分已记账借用（见 §借鉴记账） |
| 在 agent 里 vendor 一份 `vendor/cordis` | 家族变三份 Python Cordis（allin vendor + agent vendor + 未来 N）。要复用的正解是抽包，不是复制 |
| 现在就把 agent 的全部子命令改写成插件（`apply(ctx)` + fiber） | 一次性 CLI 无「卸载」语义，改造只得到间接层；且会动 16 条已注册能力与 C3/C4 锁，风险与收益不对称 |
| 现在就给每条能力补「权限 / 副作用标签」 | 标签必须能**被验证**（DSH 市场是靠静态扫描得出）。手写一轮大概率猜错几条，而错标签会让人在错误的场景放行——比没有更坏，故列为未做 |

## 触发条件（何时重开本决策）

满足任一条即重开，**且按 §Decision.3 的顺序执行**：

1. `agent` 需要**常驻**：对外提供 MCP / HTTP 服务面，或需要长驻 watcher；
2. 需要**运行时**增删能力（不停机换判据 / 换工具）；
3. 同一能力要**跨仓复用**（同一插件在 agent 与 allin 都要跑）。

## 借鉴记账（SPEC-003 §创新三原则 1）

| 项 | 内容 |
| --- | --- |
| **来源** | ① DSH 插件文档（`deepseek-harness.github.io` 的 develop/basic：`apply(ctx)` / `inject` / `ctx.effect` / `cordis.yml` 的 `insert:` / 三种插件形态）；② Cordis 论文 *A Programming Paradigm for Spatiotemporal Composability*（`github.com/cordiverse/paper`，arXiv:2608.25512）；③ `learn-cordis4py`（`github.com/Asukayanamii/learn-cordis4py`）；④ DSH 插件市场目录（`dshmarket.com` 的 `format 1` 索引与权限标签口径） |
| **许可证** | ①② 为文档/论文，**引用概念不受限**，不复制正文；③ 仓内未见 LICENSE 文件，**未核实**——因此本决策**不复制其任何代码**，只借设计术语（`inject` / `effect` / 插件树）；④ 市场目录 MIT，仅借鉴「机器可读索引 + 权限标签」这一形态。仓整体 MIT-0 不受影响 |
| **借用范围** | 只借三条：**依赖必须显式声明且由检查强制**、**装配用声明式清单（而非散落的 if/elif）**、**副作用要有归属**。不引入 Cordis 运行时、不引入 `cordis.yml` 语法、不引入任何 npm/PyPI 依赖 |
| **我们改了什么** | ① DSH 的 `inject` 是「服务名」，四仓改成「能力 id + 仓名」并落到 `capabilities.yml`（因为能力 id **跨组不唯一**，见 §未做-2）；② DSH 的 `ctx.effect` 回收改成「门禁的三层归属 + 生成物新鲜度校验」；③ 市场目录的「下载量排序」不借——四仓的能力集合是封闭的，排序无意义 |

## Consequences

- **正**：`agent` 保持零依赖、单一职责、启动快；不为「架构优雅」赌运行时可用性（承 ADR-0001）。
- **正（新增资产）**：`kernel/tests/test_vendor_cordis_contract.py` 把 `vendor/cordis` 的**行为**契约
  也钉住了（原来只锁「来源 + commit」）。「来源对得上、行为变了」是最难查的一类漂移，
  现在它会让 3 条测试变红。
- **负**：放弃运行时热插拔与副作用的自动回收；`agent` 的插件性停留在「声明 + 校验」，不是「装载」。
- **负**：`learn-cordis4py` 的教程价值暂时无人消费——想读的人得自己去读，仓里只留本文的指向。

## 未做（不猜、不假装）

1. **能力级「权限 / 副作用标签」**：需要静态扫描（读文件 / 联网 / 执行命令），
   DSH 市场就是这么做出来的。手写会猜错，故未做。
2. **能力 id 跨组不唯一**：实测 `status`（agent / allin 两组都有）、`ledger`（agent / governance 两组都有）。
   今天不影响任何检查；但**若将来按 id 做注入**，必须先改成 `组/id` 限定名。
   这条是 §Decision.3 的前置条件，写在这里免得将来踩。
