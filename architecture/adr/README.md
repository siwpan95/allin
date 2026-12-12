# ADR —— 架构决策记录（现行）

> 与 `docs/记录/决策/` 的分工：**那里是冻结的迁移件，这里是现行的活决策**。
> 2026-10-26 三仓整合时，原 `allin-platform` 的 ADR 作为「当时怎么定的」证据迁入 `docs/记录/决策/`，
> 永不为现行权威。本目录放的是**现在仍然生效**的决策，会随事实变化被 `superseded`。

## 位置为什么在这里

`docs/规范/SPEC-204-系统架构.md` 是**权威架构叙事**（2026-11-04 由 ADR-0007 自本目录
的正文迁入：进 INDEX 登记、受 D3 头部契约 / D9 章节锚点 / g19 文档即测试判据约束——
「权威叙事必须可机检」，数字漂移不再能静默存活）。
ADR 仍留在 `docs/` 之外：ADR 属工程视图，不属四分类文档体系，进 `docs/` 就必须过
`docs_index` 的 D1/D8 登记税；它与架构图（二进制资产，同在判据之外）放在一起。
可发现性由 `docs/INDEX.md` §6「外部事实源」表登记本目录来保证。

## 编号与状态

- 编号：`ADR-0001` 起，**只增不复用**。作废不删号，改状态为 `superseded` 并在正文写明被谁取代。
- 状态闭集：`proposed`（已提出未落地）/ `accepted`（已落地）/ `superseded`（已被取代）。
  闭集是为了能排序、能统计；自由填写的状态等于没有状态。
- 体例：`Problem` / `Decision` / `Alternatives considered` / `Consequences` 四段，与冻结件同源。

## 索引

| 编号 | 文件 | 状态 | 时点 | 一句话 |
| --- | --- | --- | --- | --- |
| ADR-0001 | [治理内核留在 Python，不迁 Node Cordis](ADR-0001-治理内核留在Python不迁NodeCordis.md) | accepted | 2026-10-28 | Cordis 4.x 只借鉴其插件化理念，执行面不换栈 |
| ADR-0002 | [SBOM 只存证，不进阻断链](ADR-0002-SBOM只存证不进阻断链.md) | accepted | 2026-10-28 | 供应链清单是证据，不是门禁 |
| ADR-0003 | [MCP 工具默认只读，写入必须显式确认](ADR-0003-MCP默认只读写入需显式确认.md) | accepted | 2026-10-28 | 治理工具给 AI 用时，写权限是例外而非默认 |
| ADR-0004 | [文档即测试的判定口径](ADR-0004-文档即测试的判定口径.md) | accepted | 2026-10-28 | 规范判「现在为真」，记录判「当时如此」 |
| ADR-0005 | [已废弃规范退出文档即测试](ADR-0005-已废弃规范退出文档即测试.md) | accepted | 2026-10-28 | 废弃不删除（SPEC-005 §121），门禁就不该逼人毁证 |
| ADR-0006 | [支柱清单以 yml 为唯一数据源推导](ADR-0006-支柱清单以yml为唯一数据源推导.md) | accepted | 2026-11-04 | `WANT_ALL` 从 yml entry id 推导 + 导入期 fail-loud 校验；`registry.py` 仍是唯一代码边界 |
| ADR-0007 | [架构叙事迁入 SPEC-204](ADR-0007-架构叙事迁入SPEC-204.md) | accepted | 2026-11-04 | 叙事正文受文档契约与 g19 管辖，`architecture/` 只留图源与 ADR |
| ADR-0008 | [包映射 sha256 对账门禁](ADR-0008-包映射sha256对账门禁.md) | accepted | 2026-11-04 | 「一份源码两处消费」从口头纪律变退出码（**对账脚本按 §222.1 于 2026-11-25 退役**，无对账对象；现行判据为 CI 的 init 端到端） |
| ADR-0009 | [架构资产对账门禁固化](ADR-0009-架构资产对账门禁固化.md) | accepted | 2026-11-04 | SVG/adr/ 免检资产的「声明↔真身」六项对账变退出码（`tools/gate/check_arch_assets.py`） |
| ADR-0010 | [三面贯通与编排纪律工程化](ADR-0010-三面贯通与编排纪律工程化.md) | accepted | 2026-11-05 | 三面 BFF 贯通 + `tools/orchestration/routes.yaml` + g21 三方对账门禁 + `smoke:e2e` 北极星 + Task Scheduler 守护面 |
| ADR-0011 | [计数与基线从手写/隐式改为可判](ADR-0011-计数与基线从手写改为可判.md) | accepted | 2026-11-25 | 基线双侧棘轮（数量键 + 过期即红）+ 计数由台账/目录派生 + `scanned==0` 判盲门；g19 试点、余 19 道 2.4.x 同批 |
| ADR-0012 | [机器归属与月账取证](ADR-0012-机器归属与月账取证.md) | accepted | 2026-11-26 | 归属分 A/B/C/E/D 五级（禁止 C 冒充 A、E 冲平 D）+ `Machine:` trailer 只判 2026-12-01 之后 + 异机月账代整理须带来源与待复核 + 「承载≠产出」明令 + PROTOTYPE-01 归档机（承接 `<2026-10-30`）+ 月账口径（author date · +08:00 · 三数恒等式） |
| ADR-0013 | [判据读数契约（语言无关）](ADR-0013-判据读数契约.md) | accepted | 2026-11-26 | 三类判据一套契约：成功时输出可解析读数 / 登记无扫描语义及理由 / 二者皆无元判据判红；扫描单位判据自定义、元判据不探针自己（`self` 单列）、读数与判定分离（`scanned 0`+exit 0 仍红、`ext-env` 不判红也绝不是通过） |
| ADR-0014 | [四仓对标 PDE 而非 MVVM](ADR-0014-四仓对标PDE而非MVVM.md) | proposed | 2026-12-01 | 四仓的真实结构是 XACML 的四角色分离（govrule=PDP 决策 / allin-governance=PEP 执行 / facts=PIP 信息 / agent=PAP 管理）；MVVM 的 View 在四仓无对应物故不成立；只借「四角色分离」一条概念并循环记账；推出两条约束（判据决策不许写进 PEP、PIP 缺数据不许默认放行） |
| ADR-0015 | [agent 不引入 Cordis 运行时](ADR-0015-agent不引入Cordis运行时.md) | proposed | 2026-12-01 | agent 是一次性 CLI 而非长驻宿主，Cordis 的 fiber/effect/热重载无可兑现收益；家族只留一份 Python Cordis（`vendor/cordis` 4.0.0）；只借「依赖显式声明 + 声明式装配 + 副作用有归属」三条契约；将来要长驻先抽包再装载，不再 vendor、不换 `learn-cordis4py`（其运行时面更窄） |
| ADR-0016 | [CHANGELOG 不作版本源](ADR-0016-CHANGELOG不作版本源.md) | accepted | 2026-12-01 | 版本真值只有 pyproject/`__init__`/VERSION（硬相等）+ README 展示值；CHANGELOG 是叙事，允许落后，唯一的错是「记未来」；历史由 tag 承担，不回填（回填＝事后重构叙事，形似史实） |
| ADR-0017 | [门禁即插件](ADR-0017-门禁即插件.md) | proposed | 2026-12-01 | `registry.json` 即插件清单（不再造第二份）；副作用默认「只读+离线」，例外在 `gate-effects.yml` 声明，扫描⊆声明 + net 不得进 pre-commit（C5/C6）；位置一律走 `carriers.yml`；流程化剩两步＝统一 `scan()` 契约、从清单生成编排。薄弱项 W1–W5：契约不齐 13/20、同一判据多处描述、编排 887 行 shell、元治理无主 |
| ADR-0018 | [报告升为文档契约第五类](ADR-0018-报告升为文档契约第五类.md) | accepted | 2026-12-11 | 一次性交付物（对拍 / 审计 / 评估报告）此前只能塞 `记录/审计/`、`REP-` 前缀无上位条款 ⇒ 报告成第五类（`报告/` 真身 + `reports/` 别名，D6 4→5、D8 四段→五段，门禁数不变）；**不纳入字节承诺**；只增不改，但生成物型报告按重生成口径（SPEC-005 §3.11 第 5 条，重生成前临时路径 diff）。变难点已如实登记：分类点位同步面扩大、生成物靠 diff 纪律、`报告/` 的 D4 命名仍无机器判据 |

## 何时必须写 ADR

改动满足任一条件即需留下记录：换栈或换执行面、新增/取消一条门禁、放宽一项既有约束、
引入会长期存在的例外、以及任何「半年后有人问为什么」的取舍。
一次性调研不写 ADR，写 `docs/记录/审计/` 的一次性记录。
| ADR-0019 | [基线到期状态机](ADR-0019-基线到期状态机.md) | proposed | 2026-12-11 | 10 份基线/豁免文件仅 exceptions.yml 带 expires+status，其余一次性冻结无限期存活 ⇒ 六态状态机（proposed/accepted/expiring/expired/renewed/closed，到期 fail-closed）+ 文件级注册表 baseline_registry.yml + 条目级 CSV 加列（status/expires/approver）+ g24-baseline-expiry 门禁 + 月度四指标；续期显式昂贵（≥2 次升级批准，≥3 次转架构改造）；迁移分两期，一期存量按 2027-01-31 统一登记 |
