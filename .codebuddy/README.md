# `.codebuddy/` —— 编辑器侧的项目级配置（opt-in）

- `settings.json` 里这一段 `PostToolUse`（`Write|Edit`）是**自动记账**：改到 `docs/事实源`、
  `docs/规范`、`docs/记录` 里的文件后，宿主自动以 `session:<会话>` 身份调
  `tools/fact_tokens.py --write`，人不用再手打 `--by/--reason`。
- **失败不阻塞**：钩子在写入之后才跑，回滚不了任何东西，所以任何异常只写 stderr 并 exit 0；
  真正的兜底是下一次 `python tools/fact_tokens.py --check` 会红（缺账）。
- **关掉就删**：删掉 `settings.json` 里那段 `PostToolUse` JSON 即完全失效，判据一行不受影响
  （此后重生成仍需手工 `--write --by <你> --reason <为什么>`）。自检：`python .codebuddy/hooks/facts_autolog.py --selfcheck`。
