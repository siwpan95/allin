# ref-gitee-pypi（扩展卷 · Gitee API 与 PyPI 发包全知识）
> 触发：涉及 Gitee API 调用、建仓/改仓/release/附件、PyPI 发包、打包发布、包名。核心卷见 MEMORY.md。2026-12-07 整理。

## Gitee API
### PATCH /repos/{owner}/{repo}（三件事字段各不同）
| 操作 | 要求 |
|---|---|
| 改可见性 | **必带 `name`**（否则 `name is missing`）；且必须 `"private":false` —— `public:true` 返回 200 但实测仍 private |
| 改 path | **只带 `name` 只改显示名 human_name，path 不动**；须 `{"name":..,"path":..}` 双字段，改完匿名 GET 复核 |
| 改 release | 走 releases 端点，PATCH 必带 `tag_name` |

- 表单字符串传布尔（`--data-urlencode "private=false"`）= 非空即真 → 仓库仍私有。必须 JSON body 布尔。
- **空仓库不能公开**（报「空仓库不支持设置为公开仓库」）→ 唯一顺序：建仓 → push → PATCH → **匿名 GET 复核 private/public**，别信创建接口返回值。
- 开过 **Gitee Go** 的仓：PATCH path 恒报「不允许修改path」，gitee_go 端点 GET/POST/PUT 405、DELETE 404 → API 关不掉，**只能删库重建**。
- 删库/删路径：旧地址**无重定向**直接 404 → 删前 `git bundle create X.bundle --all` + `bundle verify`，release 正文与附件下载留档。
- 本地 `git remote -v` 是缓存：改名后不更新，且 **push 输出仍打印旧 URL**。判定真名唯一可靠：
  `curl -s https://gitee.com/api/v5/repos/<owner>/<path>` → 看 `full_name`（旧路径重定向返回新名）。
  远端提交若已改文档里的仓链接，那条提交本身就是改名证据——别 checkout 回退；同步 README/pyproject 的 Homepage/Repository URL。

### releases 与附件
- `POST /repos/{o}/{r}/releases` 必带 `target_commitish`（tag 已在远端传其 commit SHA）。
- `PATCH /releases/{id}` 必带 `tag_name`；name/body 可一并更新。
- 附件：`POST /releases/{id}/attach_files`，multipart 字段 `file`（`.../assets` 是 404）；先 `GET /releases/tags/<tag>` 拿 id；返回 browser_download_url，复核 = assets 数 + 匿名下载校验。
- **中文 body 禁用 `--data-urlencode "body@file"`**（服务端存成满屏 U+FFFD）。正确：Python `urllib.parse.urlencode({...})` 生成纯 ASCII 表单文件 → `curl --data-binary @file -H "Content-Type: application/x-www-form-urlencoded"`；改完 GET 回来逐字节比对。
- token 获取：`TOK=$(printf 'protocol=https\nhost=gitee.com\n\n' | git credential fill | sed -n 's/^password=//p')`（username=oauth2，password=32hex 令牌），可直接调 API 建 PR（POST /repos/../pulls + head/base/title/body）与查 files。

### 分支与 PR 状态
- PR 页面抓不到（405）→ `git ls-remote origin` 看 `refs/pull/N/head`；`merge-base --is-ancestor <head> FETCH_HEAD` 判已合并；master 上「!N」前缀提交 = Gitee 合并提交。
- 删远端分支前三查：① `ls-remote` SHA 符合预期；② 是否其他分支指向同一 SHA（共享引用）；③ 内容已被 master 覆盖。PR 合并后源分支 Gitee 自动删，之后 `fetch --prune`。
- 分支归属/仓名问题直接查 API：`GET /users/siwpan/repos?access_token=$TOK&per_page=100`（给 default_branch）；注意旧文档可能用**脚本名**而非仓名（requirements.py→foolproof-operation、easy-ai→peasy-ai）。

## PyPI 发包
### 429 两型（看 HTML title，必须 `twine upload --verbose`）
- A 流量限流：普通 429，冷却即可。
- B 新项目配额：`<title>429 Too many new projects created</title>`。配额（warehouse/config.py）：PROJECT_CREATE **user 20/h、IP 40/h**；ATTEMPT **user 100/h、IP 200/h**（每次上传尝试含失败都计数）。两套独立 → 密集重试打满 attempt 更糟。滑动窗口不守 Retry-After；按小时间隔实测无效 → 拉长 6~24h 或邮件 admin@pypi.org（24h 内回）。提前发 `0.0.0a0` 占位注册名字。
- 429 会发生在**上传中途**（wheel 已传、tar.gz 被拒）→ 名字已被占用但无版本；重试前查 `/pypi/<pkg>/<ver>/json` 仍 404。
- 官方口径：名字与版本号各有限额，「首次创建项目」最卡。
- 只认中文指令的用户用中文发版说明；twine 不加 --verbose 只给通用文案，看见通用文案≠A 类。

### 发布后复核（CDN 滞后方向随机）
- `/pypi/<pkg>/json` 与 `/pypi/<pkg>/<ver>/json` **都要查**（任一都可能滞后）；`files.pythonhosted.org` 直链是「文件已在 CDN」的可靠证据；本地与 PyPI sha256 逐字节比对（比对文件本身）。
- 「Gitee release 附件 vs PyPI 产物」对齐：**归档字节 sha256 天然不同**（打包元数据），别直接比。wheel 用内容级哈希（文件名+内容顺序）；sdist 逐文件 diff 定位唯一差异（通常是 release 附件构建于某提交前，`pyproject.toml` version 静态 vs dynamic 之差）。运行时无影响 → 处置推荐 B：release 正文加注差异来源（重打附件属高风险需放行）。
- 上传时间 `upload_time` 是 **UTC**；本地 git log +8。tag 指向**内容定型**的提交（有 `release: x.y.z` 提交指它；没有才按时间定位），打完 `git rev-list -n1 <tag>` 读 pyproject version 反查，`ls-remote origin 'refs/tags/*'` 核验。

### 命名
- 404 空闲≠能发：Warehouse `ultranormalize_name`（o/O→0、l/L/i/I→1、去全部 `-_.`）折叠后与既有项目比对；另有 stdlib 冲突/管理员禁用/typosquat。TestPyPI 干跑**测不出**正式库撞名。定名三步：① `curl -o /dev/null -w %{http_code} https://pypi.org/pypi/<name>/json`；② 手工超归一化比对近名；③ 加后缀拉开。名字上传即占用，别拿正式 PyPI 当探针。
- **起名先联网调研**（全哥要求）：占用探测 + 超归一化碰撞 + 联网搜语义/生态撞名（如 PeasyAI 已是微软系品牌）。
- 通用顶层名（core/engine/web/ui…）几乎全被占用（2026-10-20 实测仅 ui 404）→ 挂命名空间包（如 `zhuangtaiji.core`）。包内用**相对导入**，整包改名零内部改动；硬编码包路径字符串（`discover("core.plugins")`）是隐形地雷 → 用 `f"{__package__}.plugins"`。

### 打包与验证
- **干净 venv 只装核心依赖，逐子包 import**；渲染器/后端改独立 try/except 可选导入，缺依赖不导出；提供 `AVAILABLE_*` 常量。Numba/Taichi 类缺依赖仍可导入（降级实现）→「可导入」≠「可运行」，用 `HAS_NUMBA` 标志位判定。
- 安装验证必须在**源码目录之外**跑 + 打印 `模块.__file__` 确认指向 site-packages（仓库根 import 命中本地源码 = 假绿）。
- sdist 源码安装：`--no-binary :all:` 会误伤依赖（numpy 源码编译极慢）→ `pip install --no-binary <pkg> --only-binary numpy <pkg>==<ver>`。
- setuptools（PEP 621）三坑：① `packages.find` 的 `namespaces` 默认开会把前端目录卷进 wheel → `namespaces=false`；② `package-data "*"` 太宽卷测试产物/lock 文件 → exclude 精确排除；③ `license="MIT"`（PEP 639）与 MIT classifier **二选一**否则 InvalidConfigError；`package-dir` 同名标量键与 dotted 键不能并存。自检：wheel `top_level.txt` 只一个顶层名 + `twine check` 过。
- 版本号防漂移：包根 `__init__.py` 的 `__version__` 唯一真源 + `[project] dynamic=["version"]` + `[tool.setuptools.dynamic] version={attr=...}`（setuptools 静态 AST 解析不导入包，隔离环境无需装依赖）。
- 构建 safe-delete 撞车：setuptools 清暂存目录触发批量删除守卫 → 源码拷 `%TEMP%` 构建，`dist/` 拷回。
- 令牌：凭据管理器三条（正式 `https://upload.pypi.org/legacy/`+`__token__`、其别名形式、TestPyPI）。工具 `C:\Users\psw\.workbuddy\scripts\pypi_creds.py`（check/set/env）；`CredReadW` 读 blob（UTF-16LE 或 UTF-8，`pypi-` 前缀）；`CredEnumerateW` 会段错误别用；令牌只注入子进程 `TWINE_PASSWORD`，不落盘不发消息。
- 区分两个 pypi 令牌：`pypi-` 后是 base64url，解出的明文带域名，**先判 test.pypi.org 再判 pypi.org**（后者是前者子串，顺序反会写错槽位）。
- 对比「分发包 vs 仓库源码」：`diff -rq --strip-trailing-cr`（sdist LF vs 工作树 CRLF，否则全假差异）。
- 「Gitee release 附件 vs PyPI 产物」sha256 天然不同（见上），别当对齐判据。

### 发包映射表（2026-10-20 核对；权威=PyPI JSON project_urls）
| 本地目录 G:\repos\ | Gitee 仓 | 默认分支 | 发行名 | 导入名 |
|---|---|---|---|---|
| an-engine | siwpan/an-engine | master | allin-engine | allin_engine |
| audio-generation | siwpan/audio-generation | master | bloodmusic | bloodmusic |
| cordis-py | siwpan/cordis-py | **p1-core-engine** | dse-core | dse_core |
| foolproof-operation | siwpan/foolproof-operation | master | foolproof-operation | foolproof_operation |
| 3dworld | siwpan/3dworld | master | 3dworld | world3d |
| zhuangtaiji | siwpan/zhuangtaiji | master | zhuangtaiji | zhuangtaiji |
- 发行名≠导入名三类坑：连字符/下划线、目录名≠包名（package-dir 映射）、数字开头（3dworld→world3d）。README 挂 shields.io 徽章不写死版本号。
- 元数据权威口径 `https://pypi.org/pypi/<pkg>/json`（/simple/ 有 CDN 延迟；用户页是 JS Challenge 抓不到）。
