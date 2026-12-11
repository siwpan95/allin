# `.codebuddy/` —— 编辑器侧的项目级配置（opt-in）


## 实测状态（2026-12-11）

**本钩子当前不可依赖**：控制实验里，真实 `Edit` 覆盖根内文件后，`facts/fact-tokens.log.jsonl`
没有新增行、清单 mtime 未变；直接喂 payload 给 `facts_autolog.py` 却能正常工作
（自检 11/11）。也就是说问题不在脚本，在宿主是否执行 `PostToolUse`。
在 teammate 子会话里放一份等价配置也未触发——需要在以 allin 为 workspace 的新主会话复验。

**当前权威做法**：改完 `docs/事实源|规范|记录` 后手工执行
`python tools/fact_tokens.py --write --by <谁> --reason <为什么>`。
若忘记，`python tools/fact_tokens.py --check` 会红——这是已经实测过的兜底，不是理论上的。
待决项 `facts-autolog-hook` 已登记在 `ops/pending.json`。

这里只有一件事：**改到事实面文件时，宿主替你把「谁改的、为什么」写进留痕日志**。
下面是这个过程实际怎么发生，不是「最佳实践介绍」。

## 1. 什么时候触发

`settings.json` 里声明了 `PostToolUse` 的 `Write|Edit`（超时 30s）。每一次工具写入**之后**
（不是之前 —— 已经落盘，回滚不了任何东西），宿主起一个进程跑：

```
python "$CODEBUDDY_PROJECT_DIR"/.codebuddy/hooks/facts_autolog.py   # stdin = 宿主给的 JSON
```

钩子从 `tool_input.file_path` 取路径，归一成仓内相对路径，**只**命中下面三棵根才记账
（三棵根从 `tools/fact_tokens.py` 里 import，不在这里抄一份）：

- `docs/事实源/`
- `docs/规范/`
- `docs/记录/`

不命中就地 exit 0，**不打印任何东西** —— 钩子不是日志收集器，无关编辑不该在界面上留痕。
`机器/` 这类排除目录同样不记账（与 `--check` 的 `SKIP` 同口径；「`机器/` 为何不进字节承诺」
的理由写在 `docs/规范/SPEC-005-文档枢纽契约.md`，这里不另抄一份）。

## 2. 写了什么

跑 `tools/fact_tokens.py --write`，身份**只走环境变量**（刻意不传 `--by/--reason` ——
自动记账靠的就是环境回退这条路，钩子不该比人更特殊）：

| 字段 | 值 | 说明 |
|---|---|---|
| `TNT_ACTOR` | `session:<会话 id>` | 不是人名：人名由生成器的回退链（`git config user.name`）补 |
| `TNT_REASON` | `auto: <工具> <仓内路径>` | 读日志时一眼知道「是编辑器改的哪一份」 |

于是 `facts/fact-tokens.log.jsonl` **追加一行**（append-only，绝不重写），里面有
`by=session:<id>`、`reason=auto: Write docs/规范/x.md`、本次清单的 `manifest_sha256`、
以及链上前一条的 `entry_sha256`。清单本身（`facts/fact-tokens.jsonl` 与
`verify/fact-tokens.tnt`）只在**字节真的不同**时才落盘：无变化的一次运行连 mtime 都不碰，
所以「跑两遍之后 `git status` 空 + mtime 不变」是可以直接观测到的。

## 3. 什么时候**不**写（以及界面上你能看到什么）

失败永不阻塞编辑（钩子恒 exit 0），但**跳过必须留痕**。每一种跳过的可观测量：

| 情形 | 行为 | 界面（stderr） |
|---|---|---|
| 路径不在三棵覆盖根 / 在 `机器/` / 在仓外 | 静默跳过（不是错误） | 无输出 |
| 宿主 payload 不是合法 JSON | 跳过 | `[facts_autolog] stdin 不是合法 JSON（…）—— 本次不记账` |
| 锁被别的进程占着，`WAIT_MS` 内没等到 | 跳过 | `[facts_autolog] skipped: lock held by pid=<pid> since <n>s（等待 2000ms 仍占着）—— 本次不记账，下一次 --check 会对账` |
| 锁文件读不懂（半截 JSON）且未过 TTL | 跳过（不当成「没人持锁」去抢） | 同上，`pid=-1` 且注明「锁文件读不懂」 |
| `FACTS_AUTOLOG_IN_PROGRESS=1`（自己人调自己） | 直接返回 | 无输出（递归守卫；那不是错误，打印会让 stderr 变噪音） |
| 生成器非 0（如无变化以外却缺身份） | 跳过 | `[facts_autolog] 自动记账未成功（rc=2）：…` + 「兜底是下一次 --check 会红」 |
| 生成器超时（>25s） | 跳过 | `rc=-9`，同上格式 |

**跳过 ≠ 漏账**：真正丢的只是「晚一步记账」。清单与磁盘不一致、或日志末条 manifest 对不上，
下一次 `--check` 就会红 —— 红是兜底，不是靠这行 stderr 保证正确性。

## 4. 怎么核对

```bash
.venv\Scripts\python.exe tools/fact_tokens.py --check          # 权威复核：清单/磁盘/日志三方
.venv\Scripts\python.exe tools/fact_tokens.py --check --json   # 机读
tail -1 facts/fact-tokens.log.jsonl                            # 看末条：谁、为什么、哪个 manifest
.venv\Scripts\python.exe .codebuddy/hooks/facts_autolog.py --selfcheck   # 11 例（含 4 例并发/递归）
```

`--check` 通过时会把三棵根的文件数逐棵列出来（某棵树扫漏了不能伪装成「一致」），
并把被排除的路径逐条 `SKIP` 出来。

## 5. 并发：为什么需要一把锁，常量为什么是这两个数

钩子是**每个编辑动作各起一个进程**，所以「两个进程同时到」不是极端情况而是常态。
两个 `--write` 交错会各自读旧日志再各自追加 ⇒ 日志里出现两条 `prev` 指向同一前驱的分叉，
`--check` 立刻报「日志断链」；也可能两个都读到「无变化」而各自写一遍清单。锁让这种交错
**不可能发生**，而不是「发生了再说」。

实现上的三个不可退让点（每条都对应一个自检用例）：

- **原子获取** `os.open(..., O_CREAT|O_EXCL|O_WRONLY)`：不是 `exists()` 再写。后者两步之间
  任何进程都能插进来，等于没锁（check-then-act 不是锁）。
- **身份是 token（uuid4），不是 PID**：PID 会被复用，「pid 相同」既不能证明还是它，也不能
  证明没人接管过。PID 只出现在给人看的报错里。
- **只有 token 一致才 unlink**：超时醒来的旧持有者若删掉别人刚建的锁，互斥就退化成
  「有时互斥」—— 而行数、退出码全都看起来正常，这种失效最难发现。

常量取值是**从症状反推的，不是抄来的**：

| 常量 | 值 | 为什么是这个数 | 出现什么症状时该调 |
|---|---|---|---|
| `LOCK_TTL_SEC` | 120s | 生成器钩子侧超时是 25s，正常持锁不可能超过它；120s ≈ 4.8×，给磁盘慢/Python 冷启动留够余量，同时让「上一个进程被杀」留下的锁在两分钟内自愈，不至于永久停摆 | stderr 反复出现 `skipped: lock held by pid=… since …` 而**确实没有**编辑在进行 ⇒ 有进程被杀在临界区里，可下调；反过来若见到 `stale-lock-takeover` 式的两进程同时进临界区（日志出现分叉），说明 TTL 定得太短，要上调 |
| `WAIT_MS` | 2000ms | 并发窗口只有「另一个进程跑完一次 `--write`」那么长。本仓实测（169 个事实文件，`--check` 含全量扫描 + 日志复核）单次 0.28–0.31s，`--write` 再加两份产物写盘；2000ms ≈ 6× 余量，又不至于让人在编辑器里等 | 批量改文件时 stderr 的 skipped 变多但 `--check` 仍绿 ⇒ 只是跳过（后一个进程的记账被前一个覆盖成「无变化」），不用动；若 `--check` 开始报断链，说明等待不够，上调（上限受 `settings.json` 的 30s 约束） |

锁文件是 `facts/.autolog.lock`，**不入库**（`.gitignore`）：它是运行态，入库会让两个克隆
抢同一把锁，还会把 PID 带进历史。想确认它被忽略：`git check-ignore -v facts/.autolog.lock`。

## 6. 关掉与自检

删掉 `settings.json` 里那段 `PostToolUse` JSON 即完全失效，判据一行不受影响
（此后重生成仍需手工 `python tools/fact_tokens.py --write --by <你> --reason <为什么>`）。

`--selfcheck` 用假 payload 断言上述每一条路径，不依赖编辑器、不写仓（锁相关用例一律跑在
`tempfile` 夹具目录里，一次都不碰仓里的 `facts/`）：11 例 = 原 7 例 + `lock-held-skip` /
`stale-lock-takeover` / `recursion-guard` / `owner-only-release`。
