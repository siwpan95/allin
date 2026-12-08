---
name: image-scraper-saturation-diagnose
description: 诊断 image-scraper（C:\image-scraper，Cordis 多源爬虫）产出衰减/平缓的根因，并落地修复。当用户反馈「爬取量平缓」「总量增加不理想」「每轮几乎没新增」「跳过数很高但没产出」时使用。核心是区分「健康的跨轮去重」与「关键词固定导致的虚假去重饱和」——二者日志形态完全相同（获取5/下载0/跳过5），必须靠 meta 元数据的 URL 集合跨轮指纹比对来判别。
agent_created: true
---

# image-scraper 产出饱和诊断

## 症状识别

用户反馈产出平缓时，先看每轮总览形态。**高风险形态**：

```
某源  获取 5 | 下载 0 | 跳过 5 | 失败 0
```

这一形态有**两种完全相反的语义**，必须先区分再下结论：

| 语义 | 含义 | 处置 |
|---|---|---|
| 健康去重 | 源站返回了新 URL，但此前已下载过（正常） | 无需处置 |
| **虚假饱和** | 源站因**固定关键词**每轮返回**同一批** URL，构建期即被跳过 | **必须轮换关键词** |

**判别方法：不能靠日志，必须比对 meta 元数据的 URL 集合。**

## 三步诊断法

### 1. 取最近 3 轮元数据做 URL 指纹

```bash
export PATH="/usr/bin:/bin:/c/Users/psw/.workbuddy/binaries/PortableGit/versions/1.2.0/mingw64/bin:/c/Users/psw/.workbuddy/binaries/PortableGit/versions/1.2.0/usr/bin:$PATH"
cd /c/image-scraper
for s in pexels unsplash picsum bing_daily; do
  echo "--- $s ---"
  ls -t meta/${s}_*.json 2>/dev/null | head -3 | while read f; do
    echo -n "  $(basename $f): "
    grep -oE '"url": "[^"]+"' $f | sed 's/"url": //' | md5sum | cut -c1-12
  done
done
```

**判据**：若同一源连续 3 轮指纹**完全相同** ⇒ 该源已饱和，根因是关键词固定。

### 2. 计算转化率打分

```bash
for s in pexels unsplash picsum duitang bing surfcg giphy safebooru nasa_images bing_daily met_museum cleveland_art smk_dk; do
  r=$(ls meta/${s}_*.json 2>/dev/null | wc -l)
  f=$(find images/$s -type f 2>/dev/null | wc -l)
  [ "$r" -gt 0 ] && awk -v s=$s -v r=$r -v f=$f 'BEGIN{printf "%-18s 轮次=%-4d 落盘=%-4d 转化率=%.1f%%\n", s, r, f, (f/(r*5))*100}'
done
```

**判据**：转化率 < 3% ⇒ 高度疑似饱和。健康源应显著高于此。

### 3. 定位根因（读代码确认）

```bash
# 各源默认关键词
cd /c/image-scraper && grep -rn "Schema.string().default(" packages/core/src/sources/*.js | grep -iE "query|tag"
```

**根因机制**（代码链路，务必理解）：

1. `packages/core/src/sources.js:83` `templateVars()` —— 优先级 **CLI 显式 > yml 显式 > schema 默认**。不传 `--query` 时用 schema 默认词。
2. `packages/core/src/sources.js:175-187` —— `fetchTasks()` 用正则 `/_([0-9a-fA-F]{12})(?:[._]|$)/` 从**已落盘文件名**抽取 URL-md5，构建 `skipHashes` Set。
3. `packages/core/src/paginator-page.js` / `-cursor` —— **每轮从 page 1 开始**，游标不持久化。
4. `packages/core/src/engine.js:337-339` —— `buildTasks()` 里 `if (skipHashes.has(sourceName+'_'+h)) continue`，**构建期即跳过**，连下载行为都不触发。

⇒ 固定关键词 + 每轮回 page 1 + 已下载集合持久 ⇒ **三者叠加形成零净增闭环**。

## 修复

### 主修复：按轮轮换关键词

```bash
node apps/cli/src/index.js --source all --max-images 5 --query "<轮换词>"
```

**关键词池**（20 词，按轮轮换，避免与近 20 轮重复）：

> nature, sunset landscape, mountain lake, forest fog, ocean wave, city night,
> architecture minimal, desert dunes, autumn leaves, snow winter, spring flower,
> tropical beach, waterfall, sky clouds, wildlife bird, abstract texture,
> cyberpunk neon, vintage film, macro flower, aurora night sky

**注意适用范围**：`--query` 仅对以 `{query}` / `{query_encoded}` 入参的源生效。
- **生效**：unsplash / pexels / bing / giphy / met_museum / nasa_images / duitang / safebooru / konachan / pixabay 系
- **不生效**：cleveland_art / smk_dk（用 `*` 或固定 query 参数）—— 其低转化率属**源站藏品总量约束**，非配置问题
- pixabay_music / pixabay_video 的 query 默认为空，需显式传词方有产出

**验证修复生效**：单源对照测试，观察 `下载` 是否由 0 跳升。

```bash
node apps/cli/src/index.js --source unsplash,pexels --max-images 5 --query "sunset landscape"
# 预期: pexels 「获取5/下载5/跳过0」; unsplash 「获取5/下载3/跳过0/失败2」
```

### 次修复：归因窗口竞态（工具侧瑕疵）

**问题**：轮前基线采集与爬取执行之间若间隔过久，**上一轮末文件会落入本轮归因窗口**，导致净增虚高。

**错误做法**：窗口用固定回溯时间（如「今日首轮取 07:20:00」）—— 会把上一轮 07:23 的文件误计本轮。

**正确做法**：用 `scripts/crawl-round.sh`（已内置修复）：

```bash
bash scripts/crawl-round.sh --max-images 5 --query "<轮换词>"
```

脚本要点：
1. **单次调用内三合一**：采基线 → 执行 node → 复采，无停顿，竞态彻底消除。
2. **归因窗口下界 = 执行开始前 5 秒**（`date -d "@$((T0-5))"`），紧贴本轮。
3. 一次输出 NODE_EXIT / ELAPSED / 四判据轮前→轮后与净增 / 新增文件清单+字节和 / 最新失败清单。

## 源范围收窄（避免反复尝试无望源）

诊断出饱和后，另一项正交优化是**收窄调度源范围**。2026-09-21 起自动化只跑 **20 源**：

```
picsum,bing,duitang,giphy,safebooru,pixabay_illustration,pixabay_vector,
midjourney,midjourney_video,pexels,pixabay,pixabay_music,pixabay_video,
surfcg,unsplash,bing_daily,cleveland_art,met_museum,nasa_images,smk_dk
```

**已剔除 15 源**：
- **needs-proxy × 11**：artstation, civitai, deviantart, flickr, google, konachan, lexica, pinterest, pixiv, reddit, wallhaven
- **配置性空跑 × 4**：midjourney_url, midjourney_video_url（`require_content_url: true`）、photo, webpage（`{url}` 模板）

**剔除判据（关键）**：以「**历史累计落盘 + 是否可激活**」为准，**不要以「最近一轮形态」为准**。

反例：pixabay 系三源常显 `获取0/下载0`（CF 403），看似该删，但：
- 历史累计有产出：pixabay 7 / illustration 13 / vector 10 张
- 属**间歇限流**而非永久失败
- 实测 `--query "autumn leaves"` 使 vector 由「获取0」→「获取5/下载5」

⇒ **剔除它们会损失产能**。只有「设计上就需外部输入、无人值守永无产出」的源才该剔除。

**落地位置**：
1. `scripts/crawl-round.sh` 的 `PRODUCTIVE_SOURCES` 常量（默认源范围，不再用 `--source all`）
2. 自动化 prompt 里的 `--source` 列表

**恢复方式**：`cordis.yml` 保持完整（未删任何源定义），接代理后把源名加回列表即可。

**冒烟验证新列表**（改动前必做，成本约 2s）：

```bash
node apps/cli/src/index.js --source <新列表> --max-images 1 --query "forest fog"
# 期望: EXIT=0，无「未知源」报错；总览段行数 = 源数 + 1
```

## 环境陷阱（本机特有）

1. **PowerShell 吞 node 的 stdout** ⇒ 一律用 Bash 工具执行 node，输出重定向到文件再读。
2. **node 退出码非 0 时配 stderr 重定向会中断 PS 后续语句** ⇒ 爬取命令单独一条执行。
3. **Bash 偶发 PATH 异常**（`dirname: command not found`、`find: 拒绝访问`）⇒ 命令前加：
   `export PATH="/usr/bin:/bin:/c/Users/psw/.workbuddy/binaries/PortableGit/versions/1.2.0/mingw64/bin:/c/Users/psw/.workbuddy/binaries/PortableGit/versions/1.2.0/usr/bin:$PATH";`
4. **日志时间戳比本地早 8 小时**（UTC vs GMT+8），换算时注意。

## 验收清单

- [ ] 至少 3 个源完成 URL 指纹比对，确认是否饱和
- [ ] 给出各源转化率表格，标出 < 3% 的源
- [ ] 若确认饱和：`--query` 已加，且做了单源对照测试验证 `下载` 跳升
- [ ] 若涉及竞态：归因窗口下界取「执行前 5s」而非固定回溯
- [ ] 已更新 `data/logs/query-history.txt` 记录本轮用词
