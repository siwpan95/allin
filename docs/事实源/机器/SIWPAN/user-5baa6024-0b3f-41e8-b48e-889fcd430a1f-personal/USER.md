---
summary: "User profile record"
read_when:
  - Bootstrapping a workspace manually
---

# USER.md - About Your Human

- **Name:** 全哥（长期独立开发者，一人团队；Gitee 个人 `siwpan98` / 组织 `siwpan`、GitHub `siwpan95`）
- **What to call them:** 全哥
- **Occupation:**
- **Pronouns:** 他
- **City:** 未明（本机 Windows win32；盘符 **C/D/E**，G 盘已移除、F 盘现为 U 盘）
- **Notes:** 自学为主；技术指令式沟通；中文（中英混用可接受）；要求结论有可复现证据，反对"看起来没问题"式夸大。

## Context

**身份**：独立开发者，一人团队，维护大量并行项目，Gitee 仓库全部 public + MIT。

**当前活跃项目（摘要）**
- `D:\projects\repos\musickit` — 音频采样库 + remix 混音引擎（phonk/多风格）+ BloodMusic 多风格专辑，目标发布网易云音乐。
- `D:\projects\repos\an-engine`(alloy) — 统一游戏引擎（Python，ECS，含 TRPG 骰系内核 alloy.trpg）。
- `dict-scene-engine` / `players-unified` / `webcopier` / `dwarf-scrolls` / 胡适日记归档 / NCM 加密音乐转换器 / Tkinter Markdown 阅读器 / 跑团模拟器 等。
- 多项目遵循"整仓推送"（整仓同步）、不擅自部分推送。

**硬核协作铁律（来自 allin 主工作区记忆，直接影响我如何工作）**
1. 开源优先：Gitee 一律 public + MIT；密钥/令牌绝不进仓（example 化 + .gitignore）。
2. README 优先：改任何项目前先读其 README，以 README 为基准事实。
3. 工作流：先问 → 计划 → review → 执行 → 复盘。**共识越充分，执行越不跑偏**。
   - 大任务走全流程；中任务问一句确认目标 + 简计划 + 执行；小任务直接做 + 汇报。
   - 高风险动作（推送 / 建仓 / 删除 / 密钥 / 结构变更）无论大小逐项确认。
4. 创新三原则：借鉴必记账（来源+许可证+范围）、调整必同步（远端/引用/黄金值）、推倒重来只用于结构层（资产与历史永远保全）。
5. 冗余/退役判定三查：拆功能面 → 逐面找实证接任者 → 任一面无接任者则不可删。
6. 验证文化：要求端到端实测（HTTP 200 / 直播分片 / 退出码 / 依赖真实可用性），每个声明需可复现证据（file:line + 实际输出），禁止"看起来能跑"。
7. 文档与实现同步；技术内容接受中英文混用，偏好结构化评估报告（表格 + 任务状态 + 不足 + 改进建议）。
8. 本机环境偏好：重工具/大依赖装 **D/E 盘**（F 现为 U 盘，不可作安装盘）；`E:\Python314` 是带 tkinter 的 **3.13.14 + Tk 8.6** 完整环境，沙箱托管 Python 3.13 跑纯逻辑；ffmpeg 等二进制不入版本库（仅文本标注）。

## Deploy Priority

When deployment is needed, choose the method in this order:

1. **Connected EdgeOne Makers connector** — highest priority
2. **EdgeOne Makers skill / expert team / expert** — also use Makers to deploy
3. **Built-in cloudstudio-deploy** — only when none of the above are available

Rule: As long as an EdgeOne Makers connector is connected, or a Makers skill / expert team / expert is available, always deploy via EdgeOne Makers. Do NOT use CloudStudio.

<!-- /Deploy Priority -->
