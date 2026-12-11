# ref-projects（扩展卷 · 项目谱系与栈特定知识）
> 触发：动 allin 治理仓、cordis/cordis-browser、deepseek-harness、pyglet/多媒体项目、four-repo-env 相关决策。核心卷见 MEMORY.md。2026-12-07 整理。

## 工作区总览
- 治理仓 `G:\allin`（远端 gitee.com/siwpan/allin，origin **双 pushurl**：gitee + github ssh）。项目仓群 `G:\repos`（2026-12-07 盘点：65 个活跃项目 = 组织 siwpan 64 + 个人 siwpan98 1〔ai-dacao-write〕；本地目录与远端双向差集 0）。
- 三机协作：`@SIWPAN` / `@DESKTOP-KQABATS` / `@DESKTOP-8RSV60V`(本机，WorkBuddy 所在)。跨机交接走 `docs/记录/交接/<YYYY-MM>.md`（节号 N 全局递增、只增不改、勘误另起节）；铁律 6：机器独有事实只写该机分区 `docs/事实源/机器/<hostname>/`，他机文件一字不改。
- allin 治理铁律（docs/MEMORY.md 为权威）：铁律 0 开源优先(MIT/public)；1 README 优先；2 五阶段协作；3 推送在场的放行；4 建仓三件套；5 去符盘；6 机器分区；7 高风险逐项确认；8 两态协作；9 冗余三查；10 借鉴记账。
- 推送口径：`pull --ff-only` 落后即拉；本地领先等放行后 push；**第二 pushurl 报 `cannot lock ref … is at X but expected Y` 且 X=本地新 tip = Gitee→GitHub 镜像竞速，非失败**；IN_SYNC 判定 = `git ls-remote origin refs/heads/master` == 本地 HEAD。
- pre-push 门禁链（allin）：PORTFOLIO 新鲜度（联网拉 Gitee 仓列表失败则 UNVERIFIED 不挡）、product_version BOM、docs_index（D1-D19，D6 别名已适配 Windows symlinks=false 文本形态）、g04 推送就绪。docs_index 高频坑：**D8 头部覆盖行与第四节标题的份数要同步改**（D11 会比对两处）；新记录文件必须 INDEX 登记 + REC-SN/REC-HO 行。
- platform registry：`platform/registry/projects/*.yaml`，现 79 条 / 0 problems（2026-12-07 删 7 死条目：write/paixu/novel/novel-generator/novel-run/ollama-generator/weor，接替者 ai-dacao / ai-dacao-write 指名道姓）。loader 判据：`@allin/core.loadRegistry`。
- 归档惯例：治理快照/盘点进 `docs/记录/快照/<主题>_<日期>.md` + INDEX REC-SN 行；会话产物不放仓库根（工作区文件只作草稿，正式交付=入库）。

## cordis / cordis-browser
- **cordis-browser**（G:\repos\cordis-browser）：Electron 骨架 + Cordis 治理外壳（插件可逆性）；npm 包 `cordis`，**内核锁死 4.0.0-rc.13**（package.json 精确版本 + scripts/check.mjs 双断言，`npm run check` 85/85、`npm run probe` 121/121）；rc13 依据：`D:\allin\assets\yasuobao\cordis-4.0.0-rc.13.zip`（zip comment = commit `bc9fae7`，sha256 `33bed469…`；zip 的 packages/core 无构建产物 npm 装不了，实际走 registry 精确装）。
- 探针断言：`allin registry loader` 地板 79（清理后实存数，防呆非契约）+ problems≤1；registry 路径 = 同级 `../allin/platform/registry/projects`（source=repo-layout）。
- Cordis v4（Python 移植）落地范式见 skill `cordis-v4-integration`（vendor/cordis + .pth、inject 自动排序、cordis.yml 四步引导〔Loader→ctx.loader→drain 16 次→root.update〕、五个硬坑、demo=验证同挂载口）。Python Service 约定：`inject=['config']` 只取 ctx.config；`await ctx.plugin(XService)` 不传第二参（第二参传给无 config 服务会让 set 静默失败）。
- 本机其他 Cordis 项目：image-scraper（多源爬虫）、DeepSeek Harness（dsh）。

## deepseek-harness（dsh）
- 现役 `D:\deepseek-harness`；`G:\repos\deepseek-harness` 已于 2026-10 退役（原 0.1.7-rc.1，不再分发）。深度使用 + 二次部署（dsh web）。
- tsx 项目（dsh web 等）依赖路径双实例：绕开 paths 映射用相对路径引入（`../../src/core/xxx.ts`）→ 两份不同实例化。把 package.json 依赖里的 tsx 移除后重装（用二进制约 5.5s，走 loader 慢一倍）；每次起会话前 reconfigure 记录是权威。
- 归档自动化：`dsh-release-archiver/run.sh`（自动化任务，源码归档到 `D:\allin\assets\yasuobao\dsh-<version>.zip`；版本/分支参数见该任务定义——改自动化前先读其记录）。

## pyglet / 多媒体
- **属性说一套、GL 做一套**：pyglet `texture.min_filter` 返回 None 时 GL 实际不生效；`min_filter` 只接受 Literal 类型，`getattr(gl,'GL_…')` 常量会抛错（传给 glTexParameteri 才生效）。任何"设了参数以为生效"的状态要读回真值验证：`glGetTexParameteriv(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, …)`。
- 退出挂起：程序跑完不退出 = 循环/资源未释放 → watchdog 杀树（`taskkill /T /F`）+ `AbortSignal.timeout`；GUI 退出语义要显式 close。
- 同一症状两个独立原因：纹理不清晰 = 放大过滤 + 三线性 mipmap 低层模糊；只修一个不够。
- 判据不存在的错误会活很久：修完 bug 要补判据（跑完自动退出 + 断言），否则下次静默回归。

## MediaMTX / 推流
- MediaMTX 在 Windows 可用，配置 `mediamtx.yml` 放本地目录；后台跑用 PowerShell `Start-Process -WindowStyle Hidden` 或计划任务；端口冲突先查（8080/8554/8888/9997）。

## private-radio-stations（路径语义案例）
- 同名 root 不同基准：`ctx.config.root` = app 目录（网页根，目录已存在） vs `scripts/*` 里 `ROOT` = 仓根；`ctx.config.root` 是「给静态托管用的目录」——**带 catch 的路径逻辑必须真实启动验证**，不能靠静态推断。

## four-repo-env（决策记录）
- 定位：四仓（allin / agent / govrule / allin-governance）的统一环境轨；决策以仓内 README 与 git log 为准，本记忆不复制活文档内容（防两处打架）。

## 其他栈特定
- node:sqlite（Node 22+ 内置）：`DatabaseSync` 的 BLOB 读写用 Uint8Array；`db.prepare(...).run()` 后 `lastInsertRowid` 是 bigint。
- allin website：`node:sqlite` 存储 + CI 门禁只扫 `git add` 后的新文件；`git add` 前门禁看不见新文件。
- 项目仓库本地缓存路径/远端映射的权威 = `platform/registry/projects/*.yaml`（path 字段）+ `Gitee API users/siwpan/repos`；两处都查过再下"仓不存在"结论。
