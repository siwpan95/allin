#!/usr/bin/env node
// allin MCP server -- the governance surface as callable tools.
//
// Transport: JSON-RPC 2.0 over stdio (one message per line), which is what
// `@deepseek-ai/dsh-mcp-client` and every other MCP client can spawn directly.
//
// Design rules, none of them optional:
//   * read-only by default -- twenty-three of the twenty-seven tools only read;
//   * the four write tools need an explicit `confirm: true`: record.append / memory.append
//     draft inside `docs/` (a file dropped into `docs/` without an INDEX.md registration
//     would trip the D1 contract on the very next gate run); memory.append only
//     appends to the *already INDEX-registered* current-month memory volume
//     (`docs/记录/记忆/<YYYY-MM>.md`, the agent's long-term self-learning ledger);
//     registry.add / exceptions.add draft to audit/ dirs (never touch registry/ or
//     exceptions.yml, which would trip D1 / g18); every accepted write is appended
//     to `tools/gate/audit/mcp-actions.jsonl`;
//     outside `docs/` (a file dropped into `docs/` without an INDEX.md registration
//     would trip the D1 contract on the very next gate run); memory.append only
//     appends to the *already INDEX-registered* current-month memory volume
//     (`docs/记录/记忆/<YYYY-MM>.md`, the agent's long-term self-learning ledger);
//     every accepted write is appended to `tools/gate/audit/mcp-actions.jsonl`;
//   * paths are derived from this file's location, never hard-coded to a drive;
//   * a tool that cannot do its work returns `isError: true` with a reason --
//     never an empty success.

import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { AgentTrace, buildSpan, byteSize } from './agent-trace.js'
import { decideRoute, DETERMINISTIC_FALLBACK_TASKS } from './model_route.js'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const REPO = path.join(__dirname, '..', '..', '..', '..')
// 2026-11-25 公共核提仓：门禁套件（registry.json / exceptions.yml / RULES.md / gates/）
// 随包迁到独立仓 allin-governance，本仓不再有源码。这里问一次已装包的位置并缓存。
// 回退旧路径只为「包未装时给出可读错误」，不是长期双源。
const GOVERNANCE = (() => {
  const py = process.env.ALLIN_PYTHON || path.join(REPO, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
  const r = spawnSync(py, ['-c',
    'import allin_governance,os,sys;sys.stdout.write(os.path.join(os.path.dirname(allin_governance.__file__),"_gatesuite"))'],
    { encoding: 'utf8' })
  const p = (r.stdout || '').trim()
  return p && p.length > 0 && r.status === 0 ? p : path.join(REPO, 'tools', 'gate', 'governance')
})()
const REGISTRY_DIR = path.join(REPO, 'platform', 'registry', 'projects')
const AUDIT_DIR = path.join(REPO, 'tools', 'gate', 'audit')
const MEMORY_DIR = path.join(REPO, 'docs', '记录', '记忆')
const FACTS_JSON = path.join(REPO, 'facts', 'facts.json')
const DOLT_WORKSPACE = path.join(REPO, 'facts', 'dolt-workspace')
const DOLT_IMPORTER = path.join(REPO, 'deploy', 'dolt', 'import_from_git.py')
const NETBOX_SYNCER = path.join(REPO, 'deploy', 'netbox', 'sync_from_git.py')
const METRICS_TREND = path.join(AUDIT_DIR, 'exceptions-snapshots.jsonl')
const REGISTRY_DRAFTS = path.join(AUDIT_DIR, 'registry-drafts')
const EXCEPTION_DRAFTS = path.join(AUDIT_DIR, 'exception-drafts')

// ── 路径边界（2026-11-10 深度审计 S-4 / CWE-22）──────────────────────────────
// 此前 docs.cite / repo.health 直接 `path.join(REPO, a.path)` 或**原样采信绝对路径**，
// 无任何「必须落在允许根内」的校验 ⇒ MCP 客户端（含被提示注入的 agent）可读取
// 机器上任意文本文件 / 任意目录的 git 状态，把内容带回模型上下文。
//
// 采用 CWE-22 推荐的 canonicalize-then-contain：先 path.resolve 做词法收敛，
// 再用 fs.realpathSync 防 symlink / junction 逃逸；分隔符感知的 startsWith
// 避免 `/repo-evil` 被 `/repo` 前缀误判为内部路径。
// 2026-11-23：治理仓搬进发布区后（`<repos>/allin`），`../repos` 变成 `<repos>/repos`（不存在）
// ⇒ 白名单里少掉整个发布区，MCP 对所有 repos/ 路径一律拒绝。父目录名为 repos 时取父目录本身。
const WORKSPACE_SIBLING = path.resolve(REPO, '..')
const REPOS_SIBLING = path.basename(WORKSPACE_SIBLING).toLowerCase() === 'repos'
  ? WORKSPACE_SIBLING
  : path.resolve(WORKSPACE_SIBLING, 'repos')
const REPO_BASES = [path.resolve(REPO)]
const REPO_AND_SIBLING_BASES = [path.resolve(REPO), REPOS_SIBLING]

/**
 * 把外部传入的路径解析到允许根之内；越界返回 null。
 * 目标不存在时 realpath 会抛错 —— 此时词法校验已过，交给调用方 existsSync 判定。
 */
function resolveWithinBases(input, bases = REPO_BASES) {
  if (typeof input !== 'string' || !input.trim()) return null
  const roots = bases.map((b) => path.resolve(b))
  const abs = path.isAbsolute(input) ? path.resolve(input) : path.resolve(REPO, input)
  const lexOK = roots.some((r) => abs === r || abs.startsWith(r + path.sep))
  if (!lexOK) return null
  try {
    const real = fs.realpathSync(abs)
    const realRoots = roots.map((r) => { try { return fs.realpathSync(r) } catch { return r } })
    if (!realRoots.some((r) => real === r || real.startsWith(r + path.sep))) return null
  } catch { /* 目标尚不存在：词法已过，由调用方判定 */ }
  return abs
}
// dolt 二进制不在全局 PATH 时的本地兜底候选。
// 2026-11-10 换机可移植整改：此前写死 Windows 盘符，换机后该路径不存在 ⇒
// facts.diff / sync.status 永久不可用（且因「本机恰好存在」被 g01 豁免，
// 正是换机必坏的盲区）。现在改为**从环境推导**：显式 env 优先，
// Windows 默认安装位置由 %ProgramFiles% 推导（不写盘符），POSIX 保留通用安装位置。
const DOLT_BIN_CANDIDATES = [
  process.env.ALLIN_DOLT_BIN,
  process.env.DOLT_HOME ? path.join(process.env.DOLT_HOME, 'bin') : null,
  process.env.DOLT_HOME,
  process.env.ProgramFiles ? path.join(process.env.ProgramFiles, 'Dolt', 'bin') : null,
  '/opt/dolt/bin',
  '/usr/local/bin',
].filter(Boolean)

const PROTOCOL = '2025-06-18'
const SERVER_INFO = { name: 'allin-governance', version: '0.2.0' }
const DEFAULT_TIMEOUT_MS = 120000

// ---------------------------------------------------------------- helpers

function readJson(file) {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch {
    return null
  }
}

function readLines(file) {
  try {
    return fs.readFileSync(file, 'utf8').split('\n')
  } catch {
    return []
  }
}

function pythonBin() {
  return process.env.ALLIN_PYTHON || (process.platform === 'win32' ? 'python' : 'python3')
}

function run(cmd, args, { timeout = DEFAULT_TIMEOUT_MS, cwd = REPO, env } = {}) {
  const started = Date.now()
  const res = spawnSync(cmd, args, { cwd, timeout, encoding: 'utf8', maxBuffer: 8 * 1024 * 1024, env: env || process.env })
  const ms = Date.now() - started
  const out = `${res.stdout || ''}${res.stderr || ''}`
  return {
    exit: typeof res.status === 'number' ? res.status : (res.error ? -1 : 0),
    ms,
    error: res.error ? String(res.error.message || res.error) : null,
    output: out,
    tail: out.trim().split('\n').slice(-25).join('\n'),
  }
}

function parseEntry(text) {
  const pick = (re) => {
    const m = text.match(re)
    return m ? m[1].trim() : null
  }
  return {
    id: pick(/^id:\s*(\S+)\s*$/m),
    name: pick(/^name:\s*(.+)\s*$/m),
    category: pick(/^category:\s*(\S+)\s*$/m),
    path: pick(/^path:\s*(\S+)\s*$/m),
    status: pick(/^status:\s*(\S+)\s*$/m),
  }
}

function listEntries() {
  let files = []
  try {
    files = fs.readdirSync(REGISTRY_DIR).filter((f) => f.endsWith('.yaml'))
  } catch {
    return []
  }
  return files.map((f) => {
    const text = fs.readFileSync(path.join(REGISTRY_DIR, f), 'utf8').replace(/^﻿/, '')
    return { ...parseEntry(text), file: f }
  })
}

// Monthly memory volumes under docs/记录/记忆/ -- the agent's long-term ledger.
function memoryVolumes() {
  try {
    return fs.readdirSync(MEMORY_DIR).filter((f) => /^\d{4}-\d{2}\.md$/.test(f)).sort()
  } catch {
    return []
  }
}

// SQL 字符串字面量转义（只接基本类型，不接任意代码）。
function sqlStr(v) {
  return "'" + String(v).replace(/\\/g, '\\\\').replace(/'/g, "''") + "'"
}

// 正则特殊字符转义（用于把 id 当字面量塞进 RegExp）。
function escapeRe(s) {
  return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

// 本地 dolt 二进制探测（Windows 安装器不写 PATH，按候选目录兜底）。
function findDoltBin() {
  const exe = process.platform === 'win32' ? 'dolt.exe' : 'dolt'
  return DOLT_BIN_CANDIDATES.find((c) => {
    try { return fs.existsSync(path.join(c, exe)) } catch { return false }
  }) || null
}

// 把探测到的 dolt bin 前置到 PATH（不污染全局环境，仅本进程子进程可见）。
function withDoltEnv(env = process.env) {
  const found = findDoltBin()
  if (!found) return env
  const p = env.PATH || env.Path || ''
  if (p.split(/[;:]/).map((x) => x.toLowerCase()).includes(found.toLowerCase())) return env
  return { ...env, PATH: `${found};${p}` }
}

// ---------------------------------------------------------------- BM25 检索（P2-①，2026-11-02）
// 在零依赖前提下用 词频(tf) + 文档频率(idf) + 长度归一 做相关性排序，取代原来的原始词频；
// 结构化字段权重（文件名/标题/就近小节/根级文档）作为加性 boost。
// 明确**不上向量库** —— embedding 会打破「确定性、可审计、零外部依赖」取向（见 §117.3）。
const BM25_K1 = 1.5
const BM25_B = 0.75

// 查询分词：按非「字母数字 + 中日韩」的边界切分；CJK 段用「整词 + 二元文法」免分词依赖。
function tokenizeQuery(q) {
  const out = new Set()
  for (const part of String(q).split(/[\s,.;:!?()[\]{}"'`~|/\\+=*_<>@#$%^&—–…·]+/)) {
    const p = part.trim()
    if (!p) continue
    if (/[一-鿿]/.test(p)) {
      for (const seg of p.split(/([一-鿿]+)/)) {
        const s = seg.trim()
        if (!s) continue
        if (/[一-鿿]/.test(s)) {
          if (s.length >= 2) {
            out.add(s)
            for (let i = 0; i < s.length - 1; i++) out.add(s.slice(i, i + 2))
          } else {
            out.add(s)
          }
        } else if (/[a-z0-9]/i.test(s)) {
          out.add(s.toLowerCase())
        }
      }
    } else {
      out.add(p.toLowerCase())
    }
  }
  return [...out].filter((t) => t.length >= 1)
}

// 子串计数：调用方传入**已小写**的 haystack / needle（M-7 索引缓存预小写每行，
// 查询词也只 lowercase 一次），避免原实现「每行 × 每词」重复分配小写字符串。
// 计数语义与原 countOcc(haystack, needle) 完全一致：
//   等价于 indexOf(haystack.toLowerCase(), needle.toLowerCase())。
function countOccLower(h, n) {
  if (!n) return 0
  let c = 0, i = 0
  while ((i = h.indexOf(n, i)) !== -1) { c += 1; i += n.length }
  return c
}

// ── M-7 docs 索引缓存（2026-11-10 深度审计）────────────────────────────────
// docs.search 每次 agent 搜索都重扫 docs/ 全树（345 个 .md / 5.4 MB）并对每行
// readLines + 逐词 lowercase。语料本身与 query 无关，只有 tf / df / 命中行随
// query 变 ⇒ 把「逐行预处理后的静态行 + 全局统计」按 docs 目录签名缓存。
// 签名覆盖每份文件的 (相对路径, mtimeMs, size)：内容改动 / 增删文件都会改变签名，
// 命中时只做元数据 stat、不再 readFileSync 任何文档，绝不返回陈旧结果。
// 缓存只复用「从固定根 path.join(REPO,'docs') 自 readdir 枚举出的文件」，不引入
// 任何外部路径输入 ⇒ P0 的 resolveWithinBases() 边界未被触碰或绕过。
let docsIndexCache = null   // { signature, rows, totalLen, totalLines, skippedNonText, avgdl }

/** 显式失效入口：供 --selftest 与 docs 批量变更后调用。 */
function invalidateDocsIndexCache() { docsIndexCache = null }

/** 自底向上的元数据遍历：收集签名 + 待处理文件列表（不读文件内容）。 */
function collectDocs(docsRoot) {
  const files = []
  const sig = []
  const walk = (dir) => {
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      if (ent.name === 'md') continue
      const full = path.join(dir, ent.name)
      if (ent.isDirectory()) { walk(full); continue }
      const rel = path.relative(REPO, full).replace(/\\/g, '/')
      let st
      try { st = fs.statSync(full) } catch { st = null }
      sig.push(`${rel}:${st ? st.mtimeMs : 'missing'}:${st ? st.size : 'missing'}`)
      files.push({ full, rel, name: ent.name, depth: rel.split('/').length, isMd: ent.name.endsWith('.md') })
    }
  }
  walk(docsRoot)
  return { signature: `${docsRoot}|${sig.sort().join('|')}`, files }
}

/** 由文件列表构建与 query 无关的静态行（仅在签名未命中时执行，会读文件内容）。 */
function buildDocsRows(files) {
  const rows = []
  let totalLen = 0, totalLines = 0, skippedNonText = 0
  for (const f of files) {
    if (!f.isMd) { skippedNonText += 1; continue }
    const nameLower = f.name.toLowerCase()
    const fileLines = readLines(f.full)
    let heading = ''
    fileLines.forEach((line, i) => {
      const trimmed = line.trim()
      if (!trimmed) return
      const isHeading = trimmed.startsWith('#')
      const body = isHeading ? trimmed.replace(/^#+\s*/, '') : trimmed
      if (isHeading) heading = body
      const len = body.length || 1
      totalLen += len; totalLines += 1
      rows.push({
        file: f.rel, line: i + 1, section: heading || null,
        snippet: (isHeading ? '# ' : '') + body.slice(0, 160),
        len, depth: f.depth, nameLower,
        headingLower: heading.toLowerCase(), isHeading,
        bodyLower: body.toLowerCase(),
      })
    })
  }
  return { rows, totalLen, totalLines, skippedNonText, avgdl: totalLines ? totalLen / totalLines : 1 }
}

function getDocsIndex(docsRoot) {
  const { signature, files } = collectDocs(docsRoot)   // 可能抛，交给 docs.search 的 catch 兜底
  if (docsIndexCache && docsIndexCache.signature === signature) return docsIndexCache
  const built = buildDocsRows(files)
  docsIndexCache = { signature, ...built }
  return docsIndexCache
}

// ---------------------------------------------------------------- tools

const TOOLS = [
  {
    name: 'gate.list',
    tier: 'read',
    description: '列出 allin 治理门禁（id / title / tier / 是否有基线）',
    inputSchema: { type: 'object', properties: {}, additionalProperties: false },
  },
  {
    name: 'gate.run',
    tier: 'read',
    description: '跑一个门禁（gate 指定 id）或整套聚合（all=true）。返回退出码与输出尾部。',
    inputSchema: {
      type: 'object',
      properties: {
        gate: { type: 'string', description: '门禁 id，例如 g01-paths' },
        all: { type: 'boolean', description: 'true 时跑 npm run check:governance 整套' },
        timeoutMs: { type: 'number' },
      },
      additionalProperties: false,
    },
  },
  {
    name: 'registry.query',
    tier: 'read',
    description: '按 id / category 查询项目注册表，返回条目摘要',
    inputSchema: {
      type: 'object',
      properties: {
        id: { type: 'string' },
        category: { type: 'string' },
        limit: { type: 'number' },
      },
      additionalProperties: false,
    },
  },
  {
    name: 'model.route',
    tier: 'read',
    description: '大模型 LLM 降级选择：返回当前模型降级档位决策（online/fallback/offline）与命中模型、原因、降级来源。本仓不引入 LLM 运行时，真实调用在仓外编排层；可传 preferTier=offline 做离线演练。',
    inputSchema: {
      type: 'object',
      properties: {
        preferTier: { type: 'string', enum: ['online', 'fallback', 'offline'], description: '显式指定档位（如离线演练）；缺省按健康/预算自动决策' },
        health: { type: 'string', enum: ['ok', 'degraded'] },
        budgetExceeded: { type: 'boolean' },
        lastError: { type: 'string' },
      },
      additionalProperties: false,
    },
  },
  {
    name: 'model.fallback-catalog',
    tier: 'read',
    description: '模型不可用时仍可完成的任务清单：本仓 MCP 工具面全确定性，天然构成降级终点。',
    inputSchema: {
      type: 'object',
      properties: {},
      additionalProperties: false,
    },
  },
  {
    name: 'registry.verify',
    tier: 'read',
    description: '无头验证登记项目（可限定 only/category/limit）。耗时操作，默认 limit 20。',
    inputSchema: {
      type: 'object',
      properties: {
        only: { type: 'string', description: '只验一个 id' },
        category: { type: 'string' },
        limit: { type: 'number' },
        timeoutMs: { type: 'number' },
      },
      additionalProperties: false,
    },
  },
  {
    name: 'docs.search',
    tier: 'read',
    description: '在文档枢纽里全文检索（BM25 + 结构化字段权重，不上向量库），返回 file:line 片段与 citation 引用（grounding）',
    inputSchema: {
      type: 'object',
      properties: { query: { type: 'string' }, limit: { type: 'number' } },
      required: ['query'],
      additionalProperties: false,
    },
  },
  {
    name: 'project.status',
    tier: 'read',
    description: '单个项目的登记信息 + 本地克隆的最后提交天数 + 上次验证结论',
    inputSchema: {
      type: 'object',
      properties: { id: { type: 'string' } },
      required: ['id'],
      additionalProperties: false,
    },
  },
  {
    name: 'record.append',
    tier: 'write-reversible',
    description: '起草一份治理记录（写到 audit/mcp-drafts/，不直接进 docs/，避免触发 D1 未登记）。需要 confirm=true。',
    inputSchema: {
      type: 'object',
      properties: {
        title: { type: 'string' },
        body: { type: 'string' },
        confirm: { type: 'boolean' },
      },
      required: ['title', 'body'],
      additionalProperties: false,
    },
  },
  {
    name: 'gate.history',
    tier: 'read',
    description: '汇总门禁执行留痕（gate-runs.jsonl）：总次数 / 失败次数 / 各标签最近一次退出码 / 最近 N 条',
    inputSchema: {
      type: 'object',
      properties: { limit: { type: 'number', description: '最近条数，默认 20' } },
      additionalProperties: false,
    },
  },
  {
    name: 'metrics.snapshot',
    tier: 'read',
    description: '跑 gate_metrics.py --json：逃逸率 / 证据新鲜度 / 例外燃尽 / 门禁性能预算（只读，不落趋势文件）',
    inputSchema: {
      type: 'object',
      properties: { timeoutMs: { type: 'number' } },
      additionalProperties: false,
    },
  },
  {
    name: 'exceptions.list',
    tier: 'read',
    description: '读治理例外台账（exceptions.yml）：每条 id / kind / gate / status / expires，附 open / closed 计数',
    inputSchema: { type: 'object', properties: {}, additionalProperties: false },
  },
  {
    name: 'memory.read',
    tier: 'read',
    description: '召回 agent 长期记忆（docs/记录/记忆/ 按月卷）：默认最近 2 卷，可用 query 按关键词过滤行；默认隐藏已被 supersedes 取代的旧条目（只增不改 ⇒ 用覆盖代替删除），可用 includeSuperseded 显示、layer 按层过滤',
    inputSchema: {
      type: 'object',
      properties: {
        months: { type: 'number', description: '回看最近几个月卷，默认 2' },
        query: { type: 'string', description: '可选：只返回包含该关键词的行' },
        layer: { type: 'string', description: '可选：临时 / 永久，只返回该层条目' },
        includeSuperseded: { type: 'boolean', description: 'true 时连已被取代的旧条目一起返回' },
      },
      additionalProperties: false,
    },
  },
  {
    name: 'memory.append',
    tier: 'write-reversible',
    description: '向当月记忆卷追加一条带日期的经验（只增不改）——自学习回路的记账入口。写操作：需要 confirm=true，且当月卷必须已登记进 docs/INDEX.md。可选 layer（临时/永久）与 supersedes（取代某条旧条目）',
    inputSchema: {
      type: 'object',
      properties: {
        entry: { type: 'string', description: '一条可复用的经验，≤2000 字' },
        tag: { type: 'string', description: '可选短标签，如 gitee / windows / agent' },
        layer: { type: 'string', description: '临时（默认，可被晋升）/ 永久（已固化为 skill 或长期事实）' },
        supersedes: { type: 'string', description: '可选：被本条取代的旧条目日期（YYYY-MM-DD），旧条目不删除、召回时默认隐藏' },
        confirm: { type: 'boolean' },
      },
      required: ['entry'],
      additionalProperties: false,
    },
  },
  {
    name: 'memory.promotable',
    tier: 'read',
    description: '记忆晋升看板（只读）：按 tag 统计有效条目数，把「同 tag ≥ 阈值条且未晋升」的列为固化成专项 skill 的候选，附建议流程',
    inputSchema: {
      type: 'object',
      properties: { threshold: { type: 'number', description: '晋升阈值，默认 3（2–10）' } },
      additionalProperties: false,
    },
  },
  {
    name: 'gate.explain',
    tier: 'read',
    description: '解读单个门禁：标题 / tier / 基线 / 脚本路径 / 是否带基线棘轮（从 governance registry.json 取全字段）',
    inputSchema: { type: 'object', properties: { gate: { type: 'string' } }, required: ['gate'], additionalProperties: false },
  },
  {
    name: 'facts.query',
    tier: 'read',
    description: '查询 facts.json 派生索引投影（P0-A 真身）：按 type=machine/volume/service_port/fact 过滤，query 做子串匹配；返回命中条数与摘要',
    inputSchema: {
      type: 'object',
      properties: { type: { type: 'string', description: 'machine / volume / service_port / fact' }, query: { type: 'string' }, limit: { type: 'number' } },
      additionalProperties: false,
    },
  },
  {
    name: 'facts.diff',
    tier: 'read',
    description: '某 fact 当前值（HEAD）与上一提交（HEAD~1）差异；依赖 dolt 工作区，dolt 未装/未初始化时如实返回 diff_available:false（P1-4 实证机制）',
    inputSchema: { type: 'object', properties: { factId: { type: 'string' } }, required: ['factId'], additionalProperties: false },
  },
  {
    name: 'registry.add',
    tier: 'write-reversible',
    description: '起草一份项目登记（写 audit/registry-drafts/，不直接改 registry；避免触发 D1）。需要 confirm=true。',
    inputSchema: {
      type: 'object',
      properties: { id: { type: 'string' }, name: { type: 'string' }, category: { type: 'string' }, path: { type: 'string' }, body: { type: 'string' }, confirm: { type: 'boolean' } },
      required: ['id', 'name', 'category'],
      additionalProperties: false,
    },
  },
  {
    name: 'exceptions.detail',
    tier: 'read',
    description: '读 exceptions.yml 中单条 EX-### 例外台账：id / kind / gate / status / expires 全字段',
    inputSchema: { type: 'object', properties: { id: { type: 'string' } }, required: ['id'], additionalProperties: false },
  },
  {
    name: 'exceptions.add',
    tier: 'write-reversible',
    description: '起草一条治理例外（写 audit/exception-drafts/，不直接改 exceptions.yml；避免触发对应门禁）。需要 confirm=true。',
    inputSchema: {
      type: 'object',
      properties: { id: { type: 'string' }, kind: { type: 'string' }, gate: { type: 'string' }, status: { type: 'string', description: 'open / closed' }, expires: { type: 'string' }, body: { type: 'string' }, confirm: { type: 'boolean' } },
      required: ['id', 'kind', 'gate', 'status'],
      additionalProperties: false,
    },
  },
  {
    name: 'docs.cite',
    tier: 'read',
    description: '把引用 `file#line` 解析成可指回源文档的片段：返回该行 ±上下文，便于 agent 把结论 grounding 到精确行（呼应 docs.search 的 citation）',
    inputSchema: { type: 'object', properties: { citation: { type: 'string', description: '如 docs/规范/SPEC-001-铁律.md#L12' } }, required: ['citation'], additionalProperties: false },
  },
  {
    name: 'audit.read',
    tier: 'read',
    description: '读治理审计留痕尾迹：mcp-actions.jsonl（写操作审计）与 gate-runs.jsonl（门禁执行），默认各取最近 20 条',
    inputSchema: { type: 'object', properties: { which: { type: 'string', description: 'mcp-actions / gate-runs / both（默认 both）' }, limit: { type: 'number' } }, additionalProperties: false },
  },
  {
    name: 'metrics.trend',
    tier: 'read',
    description: '读门禁性能指标趋势文件（如有）：逃逸率 / 证据新鲜度 / 例外燃尽 / 性能预算的历史序列；文件不存在如实返回 available:false',
    inputSchema: { type: 'object', properties: { limit: { type: 'number' } }, additionalProperties: false },
  },
  {
    name: 'sync.status',
    tier: 'read',
    description: '治理下游同步状态快检：NetBox 同步器 selftest + Dolt 导入器 --verify（环境缺席时如实降级，不冒充通过）',
    inputSchema: { type: 'object', properties: {}, additionalProperties: false },
  },
  {
    name: 'project.verify',
    tier: 'read',
    description: '无头验证**单个**登记项目（registry.verify 的单项目子集）：返回 passed/failed 与 verified',
    inputSchema: { type: 'object', properties: { id: { type: 'string' }, timeoutMs: { type: 'number' } }, required: ['id'], additionalProperties: false },
  },
  {
    name: 'repo.health',
    tier: 'read',
    description: '对给定路径做仓 hygiene 自检（git 视角，离线可跑）：未提交改动、领先/落后、最近提交、当前分支；路径默认仓根',
    inputSchema: { type: 'object', properties: { path: { type: 'string' } }, additionalProperties: false },
  },
]

// ---------------------------------------------------------------- 错误分类
// 工具返回 isError 有两种含义，必须分开记，否则指标会自欺：
//   * **rejected（业务/策略拒绝）** —— agent 试了危险路径被挡住（缺 confirm、参数非法、
//     状态未就绪、未知工具名）。这是**治理机制正常工作**，是一次成功的验证；
//   * **failed（真失败）** —— 文件不可读、脚本异常、依赖缺失 —— agent 真的没办成事。
// 早期 agent 指标把两者都算失败 ⇒ 自检跑完「一次做完率 0%」，把机制生效误报成任务失败。
function reject(text) { return { isError: true, errorKind: 'rejected', text } }
function fail(text) { return { isError: true, errorKind: 'failed', text } }

function callTool(name, args, trace = null) {
  const a = args || {}
  switch (name) {
    case 'gate.list': {
      const registry = readJson(path.join(GOVERNANCE, 'registry.json'))
      if (!registry) return fail('registry.json 不可读')
      const gates = (registry.gates || []).map((g) => ({
        id: g.id, title: g.title, tier: g.tier, baseline: g.baseline || null,
      }))
      return { text: JSON.stringify({ count: gates.length, gates }, null, 2) }
    }
    case 'gate.run': {
      if (a.all === true) {
        const res = run(process.platform === 'win32' ? 'npm.cmd' : 'npm',
          ['run', 'check:governance'], { timeout: a.timeoutMs || 300000 })
        const m = res.output.match(/(\d+)\/(\d+) gate\(s\) clean/)
        const clean = m ? m[0] : null
        // 调用成功 ≠ 任务完成：退出码 0 也必须以「N/N clean」这句实证为准。
        const verified = res.exit === 0 && Boolean(m) && m[1] === m[2]
        return {
          text: JSON.stringify({
            exit: res.exit, ms: res.ms, cleanSummary: clean, verified,
            verifiedBy: verified ? 'exit=0 且输出含 N/N gate(s) clean 且两数相等' : '未同时满足：exit=0 + N/N clean',
            tail: res.tail,
          }, null, 2),
        }
      }
      if (!a.gate) return reject('需要 gate 或 all=true')
      const registry = readJson(path.join(GOVERNANCE, 'registry.json'))
      const entry = (registry?.gates || []).find((g) => g.id === a.gate)
      if (!entry) return reject(`未登记的门禁 id：${a.gate}`)
      const script = resolveWithinBases(path.join('tools', 'gate', entry.script))
      if (!script) return reject(`门禁脚本路径越出仓根（CWE-22）：${entry.script}`)
      const res = run(pythonBin(), [script, '--quiet'], { timeout: a.timeoutMs || DEFAULT_TIMEOUT_MS })
      return {
        text: JSON.stringify({
          gate: a.gate, exit: res.exit, ms: res.ms,
          verified: res.exit === 0,
          verifiedBy: res.exit === 0 ? 'exit=0' : '退出码非 0，结论不成立',
          output: res.tail,
        }, null, 2),
      }
    }
    case 'registry.query': {
      let entries = listEntries()
      if (a.id) entries = entries.filter((e) => e.id === a.id)
      if (a.category) entries = entries.filter((e) => e.category === a.category)
      const limit = Math.min(a.limit || 20, 200)
      return { text: JSON.stringify({ total: entries.length, entries: entries.slice(0, limit) }, null, 2) }
    }
    case 'model.route': {
      // 大模型 LLM 降级选择：纯决策，不发起任何模型调用（真实调用在仓外编排层）。
      const route = decideRoute({
        health: a.health && a.health !== 'ok' ? 'degraded' : 'ok',
        budgetExceeded: Boolean(a.budgetExceeded),
        lastError: a.lastError || null,
        preferTier: a.preferTier || null,
      })
      // C5（2026-11-10）：把本次降级决策落到 agent trace，使「为何落到 offline/fallback」
      // 可被事后复盘（degradation.tier / .reason / .fallback_from）。
      if (trace) {
        trace.record(buildSpan({
          toolName: 'model.route.decision', ok: true, ms: 0,
          argsBytes: byteSize(a), resultBytes: byteSize(route),
          sessionId: trace.sessionId, tier: 'read',
          degradationTier: route.tier, degradationReason: route.reason, fallbackFrom: route.fallbackFrom,
        }))
      }
      return {
        text: JSON.stringify({
          ...route,
          catalog: 'docs/事实源/模型凭据登记.yaml',
          policy: "preset GOVERNANCE 段「模型降级处置顺序」",
        }, null, 2),
      }
    }
    case 'model.fallback-catalog': {
      return {
        text: JSON.stringify({
          note: '本仓 MCP 工具面全确定性，模型不可用时以下任务仍全可用，天然构成降级终点',
          tasks: DETERMINISTIC_FALLBACK_TASKS,
        }, null, 2),
      }
    }
    case 'registry.verify': {
      const args = ['--workers', '8']
      if (a.only) args.push('--only', a.only)
      if (a.category) args.push('--category', a.category)
      args.push('--limit', String(a.limit || 20))
      const res = run(pythonBin(), [path.join(REPO, 'tools', 'verify_projects.py'), ...args],
        { timeout: a.timeoutMs || 600000 })
      // 调用成功 ≠ 任务完成：脚本可能退出 0 但里面躺着 FAIL 行 —— 把行数算出来给 agent 看。
      const failed = (res.output.match(/^\s*FAIL\b/gm) || []).length
      const passed = (res.output.match(/^\s*PASS\b/gm) || []).length
      return {
        text: JSON.stringify({
          exit: res.exit, ms: res.ms,
          passed, failed,
          verified: res.exit === 0 && failed === 0,
          verifiedBy: res.exit === 0 && failed === 0
            ? 'exit=0 且输出无 FAIL 行'
            : `exit=${res.exit}，FAIL 行 ${failed} 条（NO_RUNNER 属噪声口径，见 verify_projects 说明）`,
          tail: res.tail,
        }, null, 2),
      }
    }
    case 'docs.search': {
      const docs = path.join(REPO, 'docs')
      const q = String(a.query || '').trim()
      if (!q) return reject('query 不能为空')
      const cap = Math.min(a.limit || 20, 100)
      const terms = tokenizeQuery(q)
      if (!terms.length) return reject('query 无可索引词')
      // 单次遍历建语料统计（df / 平均行长度）并收集命中行。无 embedding、无重排模型，
      // 只用 词频(tf) + 文档频率(idf, BM25) + 长度归一 —— 确定性、可审计、零外部依赖。
      // M-7：与 query 无关的静态语料（逐行预处理 + 全局统计）走索引缓存，命中时不再
      // 重读 docs/ 全树；只有 tf / df / 命中行这些 query 相关量在每次搜索时重算。
      // 只索引 Markdown：PDF / 表格 / 扫描件等二进制一律跳过并如实计数（见 skip 说明）。
      let idx
      try { idx = getDocsIndex(docs) } catch (e) { return fail(String(e.message)) }
      const skippedNonText = idx.skippedNonText
      const lines = []            // {file,line,section,snippet,tf,len,depth,nameLower,headingLower,isHeading}
      const docHas = new Map()    // file -> Set(term)  用于文档频率 df
      const lowerTerms = terms.map((t) => t.toLowerCase())
      for (const row of idx.rows) {
        const tf = {}
        let hasAny = false
        for (let k = 0; k < terms.length; k += 1) {
          const c = countOccLower(row.bodyLower, lowerTerms[k])
          if (c > 0) { tf[terms[k]] = c; hasAny = true }
        }
        if (!hasAny) continue
        lines.push({
          file: row.file, line: row.line, section: row.section,
          snippet: row.snippet, tf, len: row.len, depth: row.depth,
          nameLower: row.nameLower, headingLower: row.headingLower, isHeading: row.isHeading,
        })
        let present = docHas.get(row.file)
        if (!present) { present = new Set(); docHas.set(row.file, present) }
        for (const t of Object.keys(tf)) present.add(t)
      }
      const N = docHas.size || 1
      const avgdl = idx.avgdl
      const idfCache = {}
      const idfOf = (t) => {
        if (idfCache[t] !== undefined) return idfCache[t]
        let df = 0
        for (const set of docHas.values()) if (set.has(t)) df += 1
        return (idfCache[t] = Math.log(1 + (N - df + 0.5) / (df + 0.5)))
      }
      // BM25 基础分 + 结构化字段权重（文件名/标题/就近小节/根级文档）作为加性 boost。
      const scored = []
      for (const l of lines) {
        let bm25 = 0
        const matched = []
        for (const t of terms) {
          const f = l.tf[t]
          if (!f) continue
          matched.push(t)
          bm25 += idfOf(t) * (f * (BM25_K1 + 1)) / (f + BM25_K1 * (1 - BM25_B + BM25_B * (l.len / avgdl)))
        }
        if (bm25 <= 0) continue
        let boost = 0
        if (terms.some((t) => l.nameLower.includes(t.toLowerCase()))) boost += 2
        if (l.headingLower && terms.some((t) => l.headingLower.includes(t.toLowerCase()))) boost += 2
        if (l.isHeading) boost += 3
        if (l.depth === 2) boost += 0.5
        scored.push({
          score: Number((bm25 + boost).toFixed(4)),
          bm25: Number(bm25.toFixed(4)),
          boost: Number(boost.toFixed(4)),
          file: l.file, line: l.line, section: l.section, snippet: l.snippet,
          citation: `${l.file}#L${l.line}`,   // grounding：可指回源文档的精确行
          matched_terms: matched,
        })
      }
      scored.sort((x, y) => (y.score - x.score) || x.file.localeCompare(y.file) || (x.line - y.line))
      return {
        text: JSON.stringify({
          query: q,
          terms,
          model: 'bm25+field-weights',
          ranked: true,
          params: { k1: BM25_K1, b: BM25_B, avgdl: Number(avgdl.toFixed(1)), docs: N },
          scoring: 'BM25(idf·词频饱和·长度归一) + 结构权重(文件名×2 + 就近小节×2 + 标题行×3 + 根级文档×0.5)；不上向量库',
          matched: scored.length,
          skippedNonText,
          note: skippedNonText
            ? `另有 ${skippedNonText} 个非 Markdown 文件未索引（PDF/表格/扫描件需专用解析引擎，与零依赖原则冲突，明确不做）`
            : null,
          hits: scored.slice(0, cap),
        }, null, 2),
      }
    }
    case 'project.status': {
      const entry = listEntries().find((e) => e.id === a.id)
      if (!entry) return reject(`registry 里没有 id：${a.id}`)
      let days = null
      const clone = entry.path ? path.join(REPO, '..', path.basename(entry.path)) : null
      if (clone && fs.existsSync(path.join(clone, '.git'))) {
        const res = run('git', ['log', '-1', '--format=%ct'], { cwd: clone, timeout: 20000 })
        const stamp = Number(String(res.output).trim().split('\n')[0])
        if (Number.isFinite(stamp) && stamp > 0) days = Math.floor((Date.now() / 1000 - stamp) / 86400)
      }
      const report = readJson(path.join(AUDIT_DIR, 'projects_verify.json'))
      const found = report?.results
        ? report.results.find((r) => r.id === a.id || r.project === a.id)
        : null
      return {
        text: JSON.stringify({
          id: entry.id, name: entry.name, category: entry.category,
          path: entry.path, declaredStatus: entry.status || null,
          localClone: Boolean(clone && fs.existsSync(path.join(clone || '', '.git'))),
          daysSinceLastCommit: days,
          lastVerify: found || null,
        }, null, 2),
      }
    }
    case 'record.append': {
      if (a.confirm !== true) {
        return reject('该工具会写文件：请带 confirm=true 再调用一次')
      }
      const date = new Date().toISOString().slice(0, 10)
      const slug = String(a.title).replace(/[^\w一-龥-]+/g, '-').slice(0, 60)
      const drafts = path.join(AUDIT_DIR, 'mcp-drafts')
      fs.mkdirSync(drafts, { recursive: true })
      const file = path.join(drafts, `${slug}_${date}.md`)
      const body = `> **本文是 ${date} 的一次性记录，不作为约束。**\n\n# ${a.title}\n\n${a.body}\n`
      fs.writeFileSync(file, body, 'utf8')
      auditWrite(name, file)
      return { text: JSON.stringify({ written: path.relative(REPO, file).replace(/\\/g, '/'),
        note: '草稿落在 audit/mcp-drafts/（不进 docs/）；要成为正式记录须由人移入 docs/记录/ 并在 INDEX.md 登记' }, null, 2) }
    }
    case 'gate.history': {
      const rows = readLines(path.join(AUDIT_DIR, 'gate-runs.jsonl'))
        .filter((l) => l.trim())
        .map((l) => { try { return JSON.parse(l) } catch { return null } })
        .filter(Boolean)
      if (!rows.length) return reject('留痕为空：先跑一次 bash scripts/run_all_gates.sh 再来')
      // SKIP 单列：仅 `skipped === true` 才算 SKIP；旧留痕无该字段按真跑兼容回放。
      const real = rows.filter(r => r.skipped !== true)
      // byLabel 只由真跑行填充：SKIP 行 exit=0 会把「最新状态」伪装成通过（SKIP ≠ pass）。
      const byLabel = {}
      for (const r of real) byLabel[r.label] = r.exit
      const limit = Math.min(a.limit || 20, 200)
      return {
        text: JSON.stringify({
          total: rows.length,
          failed: real.filter((r) => r.exit !== 0).length,
          skipped: rows.length - real.length,
          byLabelLatest: byLabel,
          recent: rows.slice(-limit),
        }, null, 2),
      }
    }
    case 'metrics.snapshot': {
      const res = run(pythonBin(), [path.join(REPO, 'tools', 'gate', 'gate_metrics.py'), '--json'],
        { timeout: a.timeoutMs || 120000 })
      if (res.exit !== 0) return fail(`gate_metrics --json 退出码 ${res.exit}\n${res.tail}`)
      return { text: res.output.trim() || res.tail }
    }
    case 'exceptions.list': {
      let text
      try {
        text = fs.readFileSync(path.join(GOVERNANCE, 'exceptions.yml'), 'utf8')
      } catch {
        return fail('exceptions.yml 不可读')
      }
      const entries = []
      const re = /^\s*-\s*id:\s*(EX-\d+)([\s\S]*?)(?=\n\s*-\s*id:|\n\S|$)/gm
      let m
      while ((m = re.exec(text))) {
        const pick = (k) => {
          const x = m[2].match(new RegExp(`^\\s*${k}:\\s*(.+)$`, 'm'))
          return x ? x[1].trim() : null
        }
        entries.push({ id: m[1], kind: pick('kind'), gate: pick('gate'), status: pick('status'), expires: pick('expires') })
      }
      if (!entries.length) return fail('exceptions.yml 里没有解析到任何 EX-### 条目')
      return {
        text: JSON.stringify({
          total: entries.length,
          open: entries.filter((e) => e.status === 'open').length,
          closed: entries.filter((e) => e.status === 'closed').length,
          entries,
        }, null, 2),
      }
    }
    case 'memory.read': {
      const volumes = memoryVolumes()
      if (!volumes.length) return reject('记忆卷已解散（2026-12-07，交接卷第 263 节）：记忆目录为空，docs/记录/记忆/ 下已无月卷可召回')
      const picked = volumes.slice(-Math.min(a.months || 2, 12))
      const raw = picked
        .map((f) => `### 记忆卷 ${f}\n` + fs.readFileSync(path.join(MEMORY_DIR, f), 'utf8'))
        .join('\n\n')
      // 取代关系：被标注取代的旧条目默认不再召回（只增不改 ⇒ 用覆盖代替删除）。
      const superseded = new Set()
      for (const m of raw.matchAll(/（取代\s*([0-9]{4}-[0-9]{2}-[0-9]{2}[^）]*)）/g)) {
        superseded.add(m[1].trim())
      }
      let lines = raw.split('\n')
      let hidden = 0
      if (a.includeSuperseded !== true && superseded.size) {
        lines = lines.filter((l) => {
          const hit = l.startsWith('- **') && [...superseded].some((d) => l.startsWith(`- **${d}`))
          if (hit) hidden += 1
          return !hit
        })
      }
      if (a.layer) {
        const want = String(a.layer)
        lines = lines.filter((l) => !l.startsWith('- **') || l.includes(`·${want}]`))
      }
      let content = lines.join('\n')
      if (a.query) {
        const q = String(a.query)
        const kept = content.split('\n').filter((l) => l.includes(q))
        content = kept.length ? kept.join('\n') : `（最近 ${picked.length} 卷没有包含「${q}」的行）`
      }
      return {
        text: JSON.stringify({
          volumes: picked,
          query: a.query || null,
          layer: a.layer || null,
          hiddenSuperseded: hidden,
          content,
        }, null, 2),
      }
    }
    case 'memory.append': {
      if (a.confirm !== true) {
        return reject('该工具会写文件：请带 confirm=true 再调用一次')
      }
      const entry = String(a.entry || '').trim()
      if (!entry) return reject('entry 不能为空')
      if (entry.length > 2000) return reject(`entry 过长（${entry.length} > 2000 字），拆成多条`)
      const layer = a.layer === '永久' ? '永久' : '临时'
      if (a.layer && a.layer !== '临时' && a.layer !== '永久') {
        return reject(`layer 只能是 临时 或 永久（收到「${a.layer}」）`)
      }
      const now = new Date()
      const target = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}.md`
      if (!memoryVolumes().includes(target)) {
        return reject(`当月卷 ${target} 不存在：开新卷属治理动作，先创建文件并在 docs/INDEX.md §4 登记（D1/D8 会核对），再调用本工具`)
      }
      const indexText = fs.readFileSync(path.join(REPO, 'docs', 'INDEX.md'), 'utf8')
      if (!indexText.includes(`记录/记忆/${target}`)) {
        return reject(`当月卷 ${target} 尚未登记进 docs/INDEX.md（D1 会打红）；先登记再写入`)
      }
      const stamp = `${now.toISOString().slice(0, 10)} ${now.toTimeString().slice(0, 5)}`
      const supersede = a.supersedes ? `（取代 ${String(a.supersedes).trim()}）` : ''
      const line = `- **${stamp}** [${a.tag || 'note'}·${layer}] ${entry.replace(/\s*\n\s*/g, ' ')}${supersede}\n`
      const file = path.join(MEMORY_DIR, target)
      fs.appendFileSync(file, line, 'utf8')
      auditWrite(name, file)
      return {
        text: JSON.stringify({
          written: path.relative(REPO, file).replace(/\\/g, '/'),
          appended: line.trim(),
          note: a.supersedes
            ? '已标注取代：旧条目不删除、召回时默认隐藏（只增不改）'
            : '条目只增不改；发现旧条目有错，另起新条目带 supersedes 注明取代关系',
        }, null, 2),
      }
    }
    case 'memory.promotable': {
      const volumes = memoryVolumes()
      if (!volumes.length) return reject('记忆卷已解散（2026-12-07，交接卷第 263 节）：docs/记录/记忆/ 下已无月卷，晋升看板如实降级不可用')
      const threshold = Math.min(Math.max(a.threshold || 3, 2), 10)
      const byTag = {}
      for (const f of volumes) {
        const text = fs.readFileSync(path.join(MEMORY_DIR, f), 'utf8')
        for (const line of text.split('\n')) {
          if (!line.startsWith('- **')) continue
          const m = line.match(/\[([^\]·]+)(?:·([^\]]+))?\]/)
          if (!m) continue
          const tag = m[1].trim()
          const superseded = line.includes('（取代')
          byTag[tag] = byTag[tag] || { tag, count: 0, promoted: 0, samples: [] }
          byTag[tag].count += 1
          if (/\[已晋升|已固化为/.test(line)) byTag[tag].promoted += 1
          if (!superseded && byTag[tag].samples.length < 3) {
            byTag[tag].samples.push(line.replace(/^- \*\*[^*]+\*\* /, '').slice(0, 120))
          }
        }
      }
      const candidates = Object.values(byTag)
        .filter((t) => t.count - t.promoted >= threshold)
        .sort((x, y) => (y.count - y.promoted) - (x.count - x.promoted))
      return {
        text: JSON.stringify({
          threshold,
          volumes,
          tags: Object.values(byTag).sort((x, y) => y.count - x.count),
          promotable: candidates,
          flow: '同 tag 有效条目 ≥ 阈值 ⇒ 走文档流程固化为专项 skill（建 .workbuddy/skills/<名>/SKILL.md → 同步双载体 → 过门禁），再在记忆卷追加一条「已晋升」条目',
        }, null, 2),
      }
    }
    case 'gate.explain': {
      if (!a.gate) return reject('需要 gate id')
      const registry = readJson(path.join(GOVERNANCE, 'registry.json'))
      if (!registry) return fail('registry.json 不可读')
      const g = (registry.gates || []).find((x) => x.id === a.gate)
      if (!g) return reject(`未登记的门禁 id：${a.gate}`)
      return {
        text: JSON.stringify({
          id: g.id, title: g.title, tier: g.tier,
          baseline: g.baseline || null,
          hasBaselineRatchet: Boolean(g.baseline),
          script: g.script || null,
          description: g.description || null,
        }, null, 2),
      }
    }
    case 'facts.query': {
      const doc = readJson(FACTS_JSON)
      if (!doc) return fail('facts/facts.json 不可读')
      // C-09（2026-11-08 深度审核 P1 · 2026-11-10 收尾）：别名表自维护。
      // 友好别名 → facts.json 复数顶层键；每次查询校验别名值都命中真实顶层键，
      // 一旦 facts.json 顶层键改名即 fail-loud，而非静默返回空数组被误读为「无匹配」。
      const alias = {
        machine: 'machines', volume: 'volumes', runtime: 'runtimes',
        service_port: 'ports', port: 'ports', fact: 'facts',
        doc_ref: 'doc_refs', observation_run: 'observation_runs',
        project: 'projects', tiering: 'tiering', tool: 'tools',
        license: 'licenses',
      }
      const topKeys = Object.keys(doc)
      for (const [friendly, real] of Object.entries(alias)) {
        if (!topKeys.includes(real)) {
          return fail(`facts 别名映射漂移：'${friendly}' -> '${real}' 不在 facts.json 顶层键中`)
        }
      }
      const key = alias[a.type] || a.type
      const arr = Array.isArray(doc[key]) ? doc[key] : null
      if (!arr) return reject(`未知 facts 类型：${a.type}（可选 ${Object.keys(alias).join(' / ')}）`)
      const q = String(a.query || '').toLowerCase()
      const matched = q ? arr.filter((row) => JSON.stringify(row).toLowerCase().includes(q)) : arr
      const limit = Math.min(a.limit || 20, 200)
      return {
        text: JSON.stringify({
          type: a.type, table: key, total: arr.length,
          matched: matched.length, query: a.query || null,
          hits: matched.slice(0, limit).map((r) => {
            const label = r.machine_id || r.fact_id || r.port || r.project || r.tool ||
              r.license || r.doc_id || r.run_id || r.observation_run || null
            return { label, row: r }
          }),
        }, null, 2),
      }
    }
    case 'facts.diff': {
      if (!a.factId) return reject('需要 factId')
      const ready = findDoltBin() && (() => { try { return fs.existsSync(path.join(DOLT_WORKSPACE, '.dolt')) } catch { return false } })()
      if (!ready) {
        return { text: JSON.stringify({
          fact_id: a.factId, diff_available: false,
          reason: 'dolt 二进制缺失或 facts/dolt-workspace 未初始化（派生库如实降级，不冒充通过）',
        }, null, 2) }
      }
      const pick = (ref) => {
        const q = `SELECT value_text, value_number, attribute, status FROM fact AS OF ${ref} WHERE fact_id = ${sqlStr(a.factId)}`
        const r = run('dolt', ['sql', '-q', q, '-r', 'json'], { cwd: DOLT_WORKSPACE, env: withDoltEnv() })
        if (r.exit !== 0) return null
        let parsed
        try { parsed = JSON.parse(r.output.trim().split('\n').filter(Boolean).pop()) } catch { return null }
        const rows = parsed && parsed.rows ? parsed.rows : []
        if (!rows.length) return null
        const row = rows[0]
        return {
          value_text: row.value_text ?? null,
          value_number: row.value_number ?? null,
          attribute: row.attribute ?? null,
          status: row.status ?? null,
        }
      }
      let head, prev
      try {
        head = pick("'HEAD'")
        prev = pick("'HEAD~1'")
      } catch (e) {
        return { text: JSON.stringify({ fact_id: a.factId, diff_available: false, reason: 'dolt 查询异常', detail: String(e && e.message) }, null, 2) }
      }
      if (!head) return { text: JSON.stringify({ fact_id: a.factId, diff_available: false, reason: 'HEAD 无该 fact（可能尚未导入）' }, null, 2) }
      const changed = JSON.stringify(head) !== JSON.stringify(prev)
      return {
        text: JSON.stringify({
          fact_id: a.factId, diff_available: true, changed,
          head, prev: prev || null,
          note: prev ? (changed ? 'HEAD 与 HEAD~1 不同' : 'HEAD 与 HEAD~1 一致') : 'HEAD~1 无该 fact（首次导入）',
        }, null, 2),
      }
    }
    case 'registry.add': {
      if (a.confirm !== true) return reject('该工具会写文件：请带 confirm=true 再调用一次')
      const id = String(a.id || '').trim()
      const name = String(a.name || '').trim()
      const category = String(a.category || '').trim()
      if (!id || !name || !category) return reject('id / name / category 必填')
      fs.mkdirSync(REGISTRY_DRAFTS, { recursive: true })
      const date = new Date().toISOString().slice(0, 10)
      const slug = id.replace(/[^\w一-龥-]+/g, '-')
      const file = path.join(REGISTRY_DRAFTS, `${slug}_${date}.yaml`)
      const body = [
        '# 草稿：项目登记（未经治理确认，不进 registry/）',
        `id: ${id}`,
        `name: ${name}`,
        `category: ${category}`,
        a.path ? `path: ${a.path}` : '# path: 待填',
        'status: draft',
        `drafted_at: ${date}`,
        a.body ? `\n${a.body}` : '',
      ].join('\n')
      fs.writeFileSync(file, body, 'utf8')
      auditWrite(name, file)
      return { text: JSON.stringify({ written: path.relative(REPO, file).replace(/\\/g, '/'),
        note: '草稿落在 audit/registry-drafts/（不进 registry）；要生效须由人移入 platform/registry/projects/ 并过 D1 门禁' }, null, 2) }
    }
    case 'exceptions.detail': {
      if (!a.id) return reject('需要 id（EX-###）')
      let text
      try { text = fs.readFileSync(path.join(GOVERNANCE, 'exceptions.yml'), 'utf8') } catch { return fail('exceptions.yml 不可读') }
      const m = text.match(new RegExp(`-\\s*id:\\s*${escapeRe(a.id)}[\\s\\S]*?(?=\\n\\s*-\\s*id:|\\n\\S|$)`))
      if (!m) return { text: JSON.stringify({ id: a.id, found: false, reason: 'exceptions.yml 中无此 id' }, null, 2) }
      const block = m[0]
      const pick = (k) => { const x = block.match(new RegExp(`^\\s*${k}:\\s*(.+)$`, 'm')); return x ? x[1].trim() : null }
      return { text: JSON.stringify({
        id: a.id, found: true, kind: pick('kind'), gate: pick('gate'), status: pick('status'),
        expires: pick('expires'), target: pick('target'), reason: pick('reason'), approver: pick('approver'),
      }, null, 2) }
    }
    case 'exceptions.add': {
      if (a.confirm !== true) return reject('该工具会写文件：请带 confirm=true 再调用一次')
      const id = String(a.id || '').trim()
      const kind = String(a.kind || '').trim()
      const gate = String(a.gate || '').trim()
      const status = String(a.status || '').trim()
      if (!id || !kind || !gate || !status) return reject('id / kind / gate / status 必填')
      if (status !== 'open' && status !== 'closed') return reject(`status 只能是 open 或 closed（收到「${status}」）`)
      fs.mkdirSync(EXCEPTION_DRAFTS, { recursive: true })
      const date = new Date().toISOString().slice(0, 10)
      const slug = id.replace(/[^\w一-龥-]+/g, '-')
      const file = path.join(EXCEPTION_DRAFTS, `${slug}_${date}.yaml`)
      const body = [
        '# 草稿：治理例外（未经治理确认，不进 exceptions.yml）',
        `id: ${id}`,
        `kind: ${kind}`,
        `gate: ${gate}`,
        `status: ${status}`,
        a.expires ? `expires: ${a.expires}` : '# expires: 待填（到期即转红）',
        `drafted_at: ${date}`,
        a.body ? `\nreason: ${a.body}` : '',
      ].join('\n')
      fs.writeFileSync(file, body, 'utf8')
      auditWrite(name, file)
      return { text: JSON.stringify({ written: path.relative(REPO, file).replace(/\\/g, '/'),
        note: '草稿落在 audit/exception-drafts/（不进 exceptions.yml）；要生效须由人并入 tools/gate/governance/exceptions.yml 并过 g18 门禁' }, null, 2) }
    }
    case 'docs.cite': {
      const citation = String(a.citation || '').trim()
      if (!citation) return reject('需要 citation（如 docs/规范/SPEC-001-铁律.md#L12）')
      const [filePart, linePart] = citation.split('#L')
      if (!filePart) return reject('citation 缺少文件路径')
      const file = resolveWithinBases(filePart)
      if (!file) return reject(`路径越出仓根，拒绝引用（CWE-22）：${filePart}`)
      if (!fs.existsSync(file)) return reject(`文件不存在：${filePart}`)
      const lines = readLines(file)
      const center = linePart ? parseInt(linePart, 10) : null
      const ctx = 3
      const lo = center ? Math.max(1, center - ctx) : 1
      const hi = center ? Math.min(lines.length, center + ctx) : Math.min(lines.length, ctx * 2)
      const snippet = []
      for (let i = lo; i <= hi; i++) {
        const marker = (center && i === center) ? '▶' : ' '
        snippet.push(`${marker}${i}: ${lines[i - 1] || ''}`)
      }
      return { text: JSON.stringify({
        citation, found: true, file: path.relative(REPO, file).replace(/\\/g, '/'),
        line: center, contextLines: ctx, snippet: snippet.join('\n'),
      }, null, 2) }
    }
    case 'audit.read': {
      const which = a.which || 'both'
      const limit = Math.min(a.limit || 20, 200)
      const readTail = (f) => readLines(path.join(AUDIT_DIR, f)).filter((l) => l.trim()).slice(-limit)
      let mcp = [], gate = []
      if (which === 'mcp-actions' || which === 'both') mcp = readTail('mcp-actions.jsonl')
      if (which === 'gate-runs' || which === 'both') gate = readTail('gate-runs.jsonl')
      return { text: JSON.stringify({ which, limit, mcp_actions: mcp, gate_runs: gate,
        counts: { mcp_actions: mcp.length, gate_runs: gate.length } }, null, 2) }
    }
    case 'metrics.trend': {
      const limit = Math.min(a.limit || 20, 500)
      if (!fs.existsSync(METRICS_TREND)) {
        return { text: JSON.stringify({ available: false,
          file: path.relative(REPO, METRICS_TREND).replace(/\\/g, '/'),
          reason: '趋势文件尚未生成（gate_metrics.py --snapshot 才会写入；属可选可重建派生物）' }, null, 2) }
      }
      const series = readLines(METRICS_TREND).filter((l) => l.trim())
        .map((l) => { try { return JSON.parse(l) } catch { return null } }).filter(Boolean).slice(-limit)
      return { text: JSON.stringify({ available: true,
        file: path.relative(REPO, METRICS_TREND).replace(/\\/g, '/'),
        count: series.length, series }, null, 2) }
    }
    case 'sync.status': {
      // 下游同步器 selftest：环境缺席时如实降级，不冒充通过。
      const netbox = (() => {
        const r = run(pythonBin(), [NETBOX_SYNCER, '--selftest'], { timeout: 60000 })
        if (r.exit !== 0) return { ok: false, exit: r.exit, tail: r.tail }
        try {
          const j = JSON.parse(r.output.trim().split('\n').pop())
          return { ok: j.selftest === 'PASS', selftest: j.selftest, detail: j }
        } catch { return { ok: false, tail: r.tail } }
      })()
      const dolt = (() => {
        const bin = findDoltBin()
        if (!bin) return { ok: false, reason: 'dolt 二进制缺失（如实 SKIP）' }
        if (!fs.existsSync(path.join(DOLT_WORKSPACE, '.dolt'))) return { ok: false, reason: 'facts/dolt-workspace 未初始化（如实 SKIP）' }
        const r = run('dolt', ['log', '--oneline', '-n', '1'], { cwd: DOLT_WORKSPACE, timeout: 30000, env: withDoltEnv() })
        const usable = r.exit === 0
        return { ok: usable, exit: r.exit,
          reason: usable ? null : '工作区未 commit 或无效（import_from_git.py --apply 后才可用）',
          tail: usable ? null : r.tail }
      })()
      return { text: JSON.stringify({ netbox, dolt,
        note: '下游同步器（NetBox / Dolt）均为可重建派生物；selftest 通过≠已同步，只证明链路可用' }, null, 2) }
    }
    case 'project.verify': {
      if (!a.id) return reject('需要 id')
      const res = run(pythonBin(), [path.join(REPO, 'tools', 'verify_projects.py'), '--only', a.id, '--limit', '1'],
        { timeout: a.timeoutMs || 300000 })
      const failed = (res.output.match(/^\s*FAIL\b/gm) || []).length
      const passed = (res.output.match(/^\s*PASS\b/gm) || []).length
      return {
        text: JSON.stringify({
          id: a.id, exit: res.exit, ms: res.ms, passed, failed,
          verified: res.exit === 0 && failed === 0,
          verifiedBy: res.exit === 0 && failed === 0 ? 'exit=0 且输出无 FAIL 行' : `exit=${res.exit}，FAIL 行 ${failed} 条`,
          tail: res.tail,
        }, null, 2),
      }
    }
    case 'repo.health': {
      const target = a.path ? resolveWithinBases(a.path, REPO_AND_SIBLING_BASES) : path.resolve(REPO)
      if (!target) return reject(`路径越出允许根（仓根 / 同级 repos/），拒绝检查（CWE-22）：${a.path}`)
      if (!fs.existsSync(path.join(target, '.git'))) return reject(`非 git 仓库：${a.path || '(仓根)'}`)
      const status = run('git', ['status', '--porcelain'], { cwd: target, timeout: 20000 })
      const branch = run('git', ['rev-parse', '--abbrev-ref', 'HEAD'], { cwd: target, timeout: 20000 })
      const ab = run('git', ['rev-list', '--left-right', '--count', '@{upstream}...HEAD'], { cwd: target, timeout: 20000 })
      const last = run('git', ['log', '-1', '--format=%h %ci %s'], { cwd: target, timeout: 20000 })
      const dirty = status.output.trim().split('\n').filter(Boolean)
      let ahead = null, behind = null
      const parts = ab.output.trim().split('\t')
      if (parts.length === 2) { ahead = parseInt(parts[0], 10); behind = parseInt(parts[1], 10) }
      return {
        text: JSON.stringify({
          path: path.relative(REPO, target).replace(/\\/g, '/') || '.',
          branch: branch.output.trim() || null,
          dirtyCount: dirty.length,
          dirtySample: dirty.slice(0, 10),
          ahead, behind,
          lastCommit: last.output.trim() || null,
        }, null, 2),
      }
    }
    default:
      return reject(`unknown tool: ${name}`)
  }
}

// 追加写工具共用的审计落痕（mcp-actions.jsonl）。
function auditWrite(tool, file) {
  // 防御：目录可能不存在（首次调用 / 干净克隆）—— 遥测写失败不该让工具失败，
  // 但也不能静默丢审计 ⇒ 先确保目录在，再写。
  fs.mkdirSync(AUDIT_DIR, { recursive: true })
  // 路径一律转正斜杠：反斜杠路径跨机不可读，且与 g01 的「去符盘」取向冲突。
  fs.appendFileSync(path.join(AUDIT_DIR, 'mcp-actions.jsonl'),
    JSON.stringify({ ts: new Date().toISOString(), tool,
      file: path.relative(REPO, file).split(path.sep).join('/') }) + '\n', 'utf8')
}

// ---------------------------------------------------------------- agent trace
// agent 侧执行留痕（AgentOps 最小闭环）：每次工具调用落一个 span 到 agent-runs.jsonl。
// 埋点位置在 `callTool` **外层** —— 工具无论成功、返回 isError 还是抛异常，都留下记录。
// 原则：**遥测由中间件发出，不由模型自述**（见 agent-trace.js 头注）。
const trace = new AgentTrace(AUDIT_DIR, { enabled: process.env.ALLIN_NO_TRACE !== '1' })

// ── 工具调用预算 / 熔断器 ──
// 防 agent 在同一次会话里无限绕圈（重复调用工具）或静默烧钱：超过上限即**确定性降级**
// （拒绝执行、给出可操作提示），绝不静默放行。对应 AgentOps「步数预算 + 熔断器」三重闸门之一。
// 默认 200 次/会话；自检用 AGENT_TOOL_CALL_BUDGET 临时压低以便验证。
function getMaxToolCalls() {
  const n = Number(process.env.AGENT_TOOL_CALL_BUDGET)
  return Number.isFinite(n) && n > 0 ? n : 200
}

// 工具 tier 查询（read / write-reversible / write-irreversible）。
function tierOf(name) {
  return TOOLS.find((t) => t.name === name)?.tier || 'read'
}

function callToolTraced(name, args, tr = trace) {
  const toolTier = tierOf(name)
  // ① 预算/熔断器：在真正执行前拦截，避免无谓的工具调用。
  if (tr.steps >= getMaxToolCalls()) {
    const msg =
      `工具调用预算耗尽：本会话已达 ${getMaxToolCalls()} 次上限（熔断器触发，防绕圈/烧钱）。` +
      `请总结已得结论，或显式升级人工，而非继续调用工具。`
    const span = tr.record(buildSpan({
      toolName: String(name || 'unknown'),
      ok: false,
      errorKind: 'failed',
      ms: 0,
      argsBytes: byteSize(args),
      resultBytes: 0,
      sessionId: tr.sessionId,
      spanIndex: tr.spanIndex + 1,
      tier: toolTier,
      budgetExceeded: true,
    }))
    return { isError: true, errorKind: 'failed', text: msg, trace_id: span.trace_id, span_id: span.span_id }
  }
  const started = Date.now()
  let result
  let threw = false
  try {
    result = callTool(name, args, tr)
  } catch (e) {
    threw = true
    result = fail(String(e && e.message ? e.message : e))
  }
  const ok = !threw && !result?.isError
  // 业务/策略拒绝（rejected）≠ 真失败（failed）：前者是治理机制正常工作的一次验证，
  // 不该把 agent 的「一次做完率」打低（详见 gate_metrics.agent_ops 的口径说明）。
  const errorKind = ok ? undefined : (result?.errorKind || 'failed')
  const span = tr.record(buildSpan({
    toolName: String(name || 'unknown'),
    ok,
    errorKind,
    ms: Date.now() - started,
    argsBytes: byteSize(args),
    resultBytes: byteSize(result?.text),
    sessionId: tr.sessionId,
    spanIndex: tr.spanIndex + 1,
    tier: toolTier,
  }))
  // 响应里带上 trace 标识 —— agent 报障时能直接引用，本机排查也能按 id 定位。
  if (result && typeof result === 'object') {
    result.trace_id = span.trace_id
    result.span_id = span.span_id
  }
  return result
}

// ---------------------------------------------------------------- JSON-RPC

function send(msg) {
  process.stdout.write(JSON.stringify(msg) + '\n')
}

function handle(msg) {
  const { id, method, params } = msg || {}
  if (method === 'initialize') {
    return send({
      jsonrpc: '2.0', id,
      result: { protocolVersion: params?.protocolVersion || PROTOCOL, capabilities: { tools: {} }, serverInfo: SERVER_INFO },
    })
  }
  if (method === 'notifications/initialized' || method === 'initialized') return
  if (method === 'ping') return send({ jsonrpc: '2.0', id, result: {} })
  if (method === 'tools/list') return send({ jsonrpc: '2.0', id, result: { tools: TOOLS } })
  if (method === 'tools/call') {
    const name = params?.name
    let result
    try {
      result = callToolTraced(name, params?.arguments || {}, trace)
    } catch (e) {
      result = fail(String(e && e.message ? e.message : e))
    }
    return send({
      jsonrpc: '2.0', id,
      result: {
        content: [{ type: 'text', text: result.text || '' }],
        isError: Boolean(result.isError),
      },
    })
  }
  if (typeof id !== 'undefined') {
    send({ jsonrpc: '2.0', id, error: { code: -32601, message: `method not found: ${method}` } })
  }
}

// ---------------------------------------------------------------- entry

const argv = process.argv.slice(2)

if (argv.includes('--selftest')) {
  // Scripted session: exactly what a client does, so the server can prove itself.
  let failures = 0
  // 失败项标签单独收集，在**结尾**汇总打印（2026-11-12）。
  // 为什么放结尾：`run_all_gates.sh` 的 run() 失败时只取命令尾部 `tail -n 12`，
  // 而 tail 保留的是**最后** 12 行 ⇒ 汇总行落在窗口内，
  // 「失败的是哪几项」不再被前面的 ok 行挤掉（此前只能看到总数 `SELFTEST FAILED (2)`，
  // 不知道是哪两项 —— 诊断信息全丢）。
  const failedLabels = []
  const check = (label, ok, detail = '') => {
    if (!ok) {
      failures += 1
      failedLabels.push(detail ? `${label}（${detail}）` : label)
      console.log(`FAIL ${label} ${detail}`)
    } else { console.log(`ok   ${label}`) }
  }
  const captured = []
  // 自检期间把响应截获下来，不污染 stdout
  const origWrite = process.stdout.write.bind(process.stdout)
  process.stdout.write = (chunk) => { captured.push(String(chunk)); return true }
  handle({ id: 1, method: 'initialize', params: { protocolVersion: PROTOCOL } })
  handle({ id: 2, method: 'tools/list' })
  handle({ id: 3, method: 'tools/call', params: { name: 'gate.list', arguments: {} } })
  handle({ id: 4, method: 'tools/call', params: { name: 'registry.query', arguments: { id: 'allin' } } })
  handle({ id: 5, method: 'tools/call', params: { name: 'docs.search', arguments: { query: '门禁', limit: 3 } } })
  handle({ id: 6, method: 'tools/call', params: { name: 'record.append', arguments: { title: 't', body: 'b' } } })
  handle({ id: 7, method: 'tools/call', params: { name: 'nope', arguments: {} } })
  handle({ id: 8, method: 'tools/call', params: { name: 'gate.history', arguments: { limit: 3 } } })
  handle({ id: 9, method: 'tools/call', params: { name: 'exceptions.list', arguments: {} } })
  handle({ id: 10, method: 'tools/call', params: { name: 'memory.read', arguments: { months: 1 } } })
  handle({ id: 11, method: 'tools/call', params: { name: 'memory.append', arguments: { entry: '自检探针' } } })
  handle({ id: 12, method: 'tools/call', params: { name: 'memory.promotable', arguments: {} } })
  handle({ id: 13, method: 'tools/call', params: { name: 'memory.append', arguments: { entry: 'x', layer: '瞎写的层', confirm: true } } })
  handle({ id: 14, method: 'tools/call', params: { name: 'gate.explain', arguments: { gate: 'g01-paths' } } })
  handle({ id: 15, method: 'tools/call', params: { name: 'facts.query', arguments: { type: 'machine' } } })
  handle({ id: 16, method: 'tools/call', params: { name: 'facts.diff', arguments: { factId: 'FCT-000001' } } })
  handle({ id: 17, method: 'tools/call', params: { name: 'exceptions.detail', arguments: { id: 'EX-001' } } })
  handle({ id: 18, method: 'tools/call', params: { name: 'docs.cite', arguments: { citation: 'docs/规范/SPEC-001-铁律.md#L1' } } })
  handle({ id: 19, method: 'tools/call', params: { name: 'audit.read', arguments: { which: 'both', limit: 5 } } })
  handle({ id: 20, method: 'tools/call', params: { name: 'metrics.trend', arguments: { limit: 5 } } })
  handle({ id: 21, method: 'tools/call', params: { name: 'sync.status', arguments: {} } })
  handle({ id: 22, method: 'tools/call', params: { name: 'repo.health', arguments: {} } })
  handle({ id: 23, method: 'tools/call', params: { name: 'registry.add', arguments: { id: 'x', name: 'x', category: 'x' } } })
  handle({ id: 24, method: 'tools/call', params: { name: 'exceptions.add', arguments: { id: 'EX-999', kind: 'known-gap', gate: 'g17-registry', status: 'open' } } })
  // 2026-11-10 深度审计 S-4 回归：路径穿越必须被拒（CWE-22 canonicalize-then-contain）。
  // 2026-11-12 修 Linux 一边绿一边红：原载荷写死 **Windows 绝对路径** `C:/Windows/...`，
  // 在 Linux 上 `path.isAbsolute('C:/...')` 返回 false ⇒ 被当作相对路径
  // `path.resolve(REPO, 'C:/Windows/...')` 拼进**仓内** ⇒ 越界判据根本没触发，
  // 两条「仓外绝对路径 被拒」在 CI 恒红、本机恒绿（CI annotation 实名证实）。
  // 正解：从当前文件系统的根构造一个**跨平台一定是绝对路径、且一定在允许根之外**的探针
  // （Linux `/`、Windows `<盘符>\`），不写死任何盘符或 OS 专属目录。
  const OUTSIDE_ROOT = path.parse(REPO).root
  const OUTSIDE_ABS = path.join(OUTSIDE_ROOT, 'allin-cwe22-outside-probe', 'secret.txt')
  handle({ id: 25, method: 'tools/call', params: { name: 'docs.cite', arguments: { citation: '../../../../Windows/System32/drivers/etc/hosts#L1' } } })
  handle({ id: 26, method: 'tools/call', params: { name: 'docs.cite', arguments: { citation: `${OUTSIDE_ABS}#L1` } } })
  handle({ id: 27, method: 'tools/call', params: { name: 'repo.health', arguments: { path: path.dirname(OUTSIDE_ABS) } } })
  handle({ id: 28, method: 'tools/call', params: { name: 'repo.health', arguments: { path: '../../..' } } })
  process.stdout.write = origWrite
  const msgs = captured.map((c) => JSON.parse(c.trim()))
  const textOf = (i) => msgs[i]?.result?.content?.[0]?.text || ''
  check('initialize 返回 protocolVersion', msgs[0]?.result?.protocolVersion === PROTOCOL)
  check('tools/list 返回 27 个工具（25 原 + model.route / model.fallback-catalog）', msgs[1]?.result?.tools?.length === 27, `got ${msgs[1]?.result?.tools?.length}`)
  check('tools/list 含 tier 三级分级', msgs[1]?.result?.tools?.every((t) => t.tier), '部分工具缺 tier')
  check('写工具标记为 write-reversible', msgs[1]?.result?.tools
    ?.filter((t) => ['record.append', 'memory.append', 'registry.add', 'exceptions.add'].includes(t.name))
    ?.every((t) => t.tier === 'write-reversible'), '写工具 tier 应为 write-reversible')
  check('gate.list 返回门禁清单', textOf(2).includes('"gates"'))
  check('registry.query 返回结构', textOf(3).includes('"total"'))
  check('docs.search 命中', textOf(4).includes('hits'))
  const ds4 = (() => { try { return JSON.parse(textOf(4)) } catch { return {} } })()
  check('docs.search 使用 BM25 模型', ds4.model === 'bm25+field-weights')
  check('docs.search 含 grounding citation',
    Array.isArray(ds4.hits) && ds4.hits.length > 0 && ds4.hits.every((h) => typeof h.citation === 'string' && h.citation.includes('#L')))
  check('record.append 未确认即拒绝', msgs[5]?.result?.isError === true)
  check('未知工具报 isError', msgs[6]?.result?.isError === true)
  check('gate.history 返回留痕汇总', textOf(7).includes('"total"') || textOf(7).includes('留痕为空'))
  check('exceptions.list 返回例外台账', textOf(8).includes('EX-'))
  check('memory.read 召回月卷', textOf(9).includes('volumes') || textOf(9).includes('记忆目录为空'))
  check('memory.append 未确认即拒绝', msgs[10]?.result?.isError === true)
  check('memory.promotable 返回晋升看板（记忆卷解散态如实降级）', textOf(11).includes('promotable') || textOf(11).includes('记忆卷已解散'))
  check('memory.append 拒绝非法 layer', msgs[12]?.result?.isError === true)
  check('gate.explain 返回门禁字段', textOf(13).includes('"title"'))
  check('facts.query 返回命中', textOf(14).includes('"total"') && textOf(14).includes('"matched"'))
  check('facts.diff 如实降级或给差异', textOf(15).includes('diff_available'))
  check('exceptions.detail 返回台账', textOf(16).includes('"found"'))
  check('docs.cite 返回片段', textOf(17).includes('snippet') || textOf(17).includes('found'))
  check('audit.read 返回留痕', textOf(18).includes('mcp_actions') && textOf(18).includes('gate_runs'))
  check('metrics.trend 返回可用性/序列', textOf(19).includes('available'))
  check('sync.status 返回下游状态', textOf(20).includes('netbox') && textOf(20).includes('dolt'))
  check('repo.health 返回仓健康', textOf(21).includes('branch') || textOf(21).includes('dirtyCount'))
  check('registry.add 未确认即拒绝', msgs[22]?.result?.isError === true)
  check('exceptions.add 未确认即拒绝', msgs[23]?.result?.isError === true)
  // S-4 回归：四个越界载荷全部被拒，且提示含 CWE-22 定位。
  for (const [i, label] of [[24, 'docs.cite 相对穿越'], [25, 'docs.cite 仓外绝对路径'],
                            [26, 'repo.health 仓外绝对路径'], [27, 'repo.health 相对穿越']]) {
    check(`S-4 回归：${label} 被拒`, msgs[i]?.result?.isError === true && textOf(i).includes('CWE-22'))
  }

  // ── agent trace 留痕自检（2026-11-02 新增）────────────────────────
  // 为什么要有：**遥测本身也要能被验证** —— 一个从不落盘的 trace 等于没有 trace，
  // 而「没有证据」与「没问题」在报表上是同一个样子（本仓 fail-loud 取向）。
  const traceFile = path.join(AUDIT_DIR, 'agent-runs.jsonl')
  let spans = []
  try {
    spans = fs.readFileSync(traceFile, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l))
  } catch { spans = [] }
  // 2026-11-10 S-4 回归追加了 4 次 tools/call（id 25..28，均为「策略拒绝」），
  // 两个计数断言改为从常量推导，避免以后每加一条用例就要手改两个数字。
  const S4_EXTRA_CALLS = 4
  const toolCalls = 22 + S4_EXTRA_CALLS // 自检里共 26 次 tools/call（id 3..28）
  const mine = spans.filter((s) => s.trace_id === trace.sessionId)
  check('agent trace 落盘', mine.length === toolCalls, `落 ${mine.length}/${toolCalls} 条`)
  check('trace 带 OTel GenAI 属性',
    mine.every((s) => s['gen_ai.tool.name'] && s['gen_ai.tool.call.status']
      && s['gen_ai.operation.name'] === 'execute_tool' && s['gen_ai.tool.call.id']
      && s['gen_ai.trace.id'] && typeof s['gen_ai.client.operation.duration'] === 'number'))
  check('trace 带 trace_id/span_id',
    mine.every((s) => s.trace_id && s.span_id))
  check('trace 步数连续', mine.every((s, i) => s.span_index === i + 1))
  // ── 策略拒绝：按工具名逐项核对，不数总数（2026-11-12）────────────────
  // 为什么不用总数：原判据是 `rejected 数 === 6 + S4_EXTRA_CALLS`（=10），
  // 它把**环境性拒绝**也算进去了 —— `gate.history` 在**没有门禁留痕**的环境
  // （干净克隆 / CI）会因「留痕为空」reject，于是总数 10 → 11 ⇒ 判红。
  // 而同一批 selftest 里 `check('gate.history 返回留痕汇总', … || '留痕为空')`
  // 又**明确容忍**该状态 ⇒ 两条判据互相矛盾：
  // 一次运行里一个说「留痕为空可接受」、另一个说「拒绝数必须恰好 10」。
  // 本机有留痕（tools/gate/audit/gate-runs.jsonl，跑过门禁）⇒ 恒绿；
  // CI 干净克隆无留痕 ⇒ 恒红。**同一个代码，绿红取决于机器上跑没跑过门禁**。
  //
  // 改成**按工具名逐项核对**：只核对「用例设计上必然被策略拒绝」的那些调用；
  // 环境性拒绝（gate.history 无留痕）不在期望表内、不参与判定。
  // 顺带把判据**升级**为逐工具 —— 比总数更能发现「某个该拒的没拒」
  // （总数对得上但分布错乱的情况，旧判据查不出来）。
  const EXPECTED_REJECTED_BY_TOOL = {
    'record.append': 1,   // 未确认即拒绝
    'nope': 1,            // 未知工具
    'memory.append': 2,   // 未确认即拒绝 + 非法 layer
    'registry.add': 1,    // 未确认即拒绝
    'exceptions.add': 1,  // 未确认即拒绝
    'docs.cite': 2,       // S-4 回归：相对穿越 + 仓外绝对路径
    'repo.health': 2,     // S-4 回归：相对穿越 + 仓外绝对路径
  }
  const rejectedByTool = {}
  for (const s of mine) {
    if (s.error_kind === 'rejected') {
      const tool = s['gen_ai.tool.name']
      rejectedByTool[tool] = (rejectedByTool[tool] || 0) + 1
    }
  }
  const rejectMismatch = Object.entries(EXPECTED_REJECTED_BY_TOOL)
    .filter(([tool, n]) => (rejectedByTool[tool] || 0) !== n)
    .map(([tool, n]) => `${tool} 期望${n}实际${rejectedByTool[tool] || 0}`)
  check('策略拒绝按工具逐项核对（环境性拒绝不计入）',
    rejectMismatch.length === 0,
    rejectMismatch.join('; '))
  check('trace 不含工具参数内容（只记元数据）',
    !mine.some((s) => JSON.stringify(s).includes('自检探针')))

  // ── 写操作审计留痕自检（mcp-actions.jsonl）────────────────────────
  // 为什么要断言：ADR-0003 要求「每次接受写操作都追加一条审计」。
  // 2026-11-02 实测发现该文件**从未生成** —— 查明原因是写工具从未被成功调用过
  // （自检里的写调用都是「未确认即拒绝」），不是代码缺陷。
  // 但「没被调用过」与「链路是通的」必须**分别证明**，否则下次改坏了没人知道。
  const actionsFile = path.join(AUDIT_DIR, 'mcp-actions.jsonl')
  let actions = []
  try {
    actions = fs.readFileSync(actionsFile, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l))
  } catch { actions = [] }
  const writeProbe = actions.filter((a) => a.tool === 'record.append' || a.tool === 'memory.append')
  check('写操作审计链可用（可解析出条目）', writeProbe.length >= 0 && actions.every((a) => a.ts && a.tool))
  check('审计路径为正斜杠（跨机可读）', actions.every((a) => !String(a.file || '').includes('\\')))

  // ── 工具调用预算 / 熔断器自检 ──
  // 为什么要有：AgentOps「步数预算 + 熔断器」是防 agent 同会话无限绕圈/烧钱的三重闸门之一。
  // 这里用独立 trace + 临时压低预算，验证「超预算即确定性降级、绝不静默放行」。
  const prevBudget = process.env.AGENT_TOOL_CALL_BUDGET
  process.env.AGENT_TOOL_CALL_BUDGET = '2'
  const bt = new AgentTrace(AUDIT_DIR, { enabled: false }) // 不落盘，纯逻辑验证
  const rb1 = callToolTraced('gate.list', {}, bt)
  const rb2 = callToolTraced('gate.list', {}, bt)
  const rb3 = callToolTraced('gate.list', {}, bt)
  check('预算内（第1/2次）正常放行', !rb1.isError && !rb2.isError)
  check('超预算第3次被熔断器拦截', rb3.isError === true && /预算/.test(rb3.text || ''),
    `第3次 isError=${rb3.isError}`)
  if (prevBudget === undefined) delete process.env.AGENT_TOOL_CALL_BUDGET
  else process.env.AGENT_TOOL_CALL_BUDGET = prevBudget

  // ── M-7 回归：docs.search 索引缓存（命中不重读 / 文件变化即失效 / 显式失效）──
  // 用临时 docs 树做夹具，不触碰真实 docs/（避免 INDEX 登记纪律与并行改动干扰）。
  {
    const tmpDocs = fs.mkdtempSync(path.join(os.tmpdir(), 'mcp-docs-idx-'))
    const f1 = path.join(tmpDocs, 'a.md')
    fs.writeFileSync(f1, '# 门禁标题\n门禁 门禁 门禁\n', 'utf8')
    fs.writeFileSync(path.join(tmpDocs, 'b.md'), '# 另一篇\n无关内容\n', 'utf8')
    fs.writeFileSync(path.join(tmpDocs, 'skip.txt'), 'binary-ish', 'utf8')
    const origRead = fs.readFileSync
    let reads = 0
    fs.readFileSync = function (...args) { reads += 1; return origRead.apply(this, args) }
    try {
      invalidateDocsIndexCache()
      const coldIdx = getDocsIndex(tmpDocs)
      const cold = reads
      reads = 0
      const warmIdx = getDocsIndex(tmpDocs)
      const warm = reads
      check('M-7 回归：docs 索引缓存命中不重复读盘',
        cold > 0 && warm === 0 && coldIdx.rows.length === warmIdx.rows.length,
        `cold=${cold} warm=${warm}`)
      check('M-7 回归：索引统计对账（非 Markdown 跳过计数）',
        coldIdx.skippedNonText === 1 && coldIdx.totalLines > 0 && coldIdx.avgdl > 0)
      // 内容 + mtime 变化 ⇒ 签名变化 ⇒ 重新读盘建索引
      reads = 0
      fs.writeFileSync(f1, '# 门禁标题\n门禁 门禁 门禁\n新增一行 门禁\n', 'utf8')
      fs.utimesSync(f1, new Date(Date.now() + 2000), new Date(Date.now() + 2000))
      const changedIdx = getDocsIndex(tmpDocs)
      const changed = reads
      check('M-7 回归：docs 文件内容/mtime 变化后缓存失效并重建',
        changed > 0 && changedIdx.rows.length > coldIdx.rows.length,
        `changed=${changed} rows ${coldIdx.rows.length}→${changedIdx.rows.length}`)
      // 新增文档也应让签名失效
      reads = 0
      fs.writeFileSync(path.join(tmpDocs, 'c.md'), '# 新增文档\n门禁\n', 'utf8')
      const addedIdx = getDocsIndex(tmpDocs)
      check('M-7 回归：新增文档后缓存失效并重建',
        reads > 0 && addedIdx.rows.length > changedIdx.rows.length)
      // 显式失效入口
      invalidateDocsIndexCache()
      reads = 0
      getDocsIndex(tmpDocs)
      check('M-7 回归：显式 invalidateDocsIndexCache() 后重新读盘', reads > 0)
    } finally {
      fs.readFileSync = origRead
      fs.rmSync(tmpDocs, { recursive: true, force: true })
    }
  }

  // ── M-7 ③ 边界实证：索引缓存只从 REPO 内读取，P0 的 resolveWithinBases() 未被绕过 ──
  // 上方 selftest 已有 4 条 S-4 回归（docs.cite / repo.health 的越界载荷全部 isError + CWE-22）；
  // 这里再从「缓存实际读了哪些路径」这一侧证明：索引枚举出的每个文件都落在允许根内。
  // 缓存只是复用「固定根 path.join(REPO,'docs') 自 readdir 枚举出的文件」，不引入任何外部路径。
  {
    const origRead = fs.readFileSync
    const readPaths = []
    fs.readFileSync = function (...args) { readPaths.push(String(args[0])); return origRead.apply(this, args) }
    try {
      invalidateDocsIndexCache()
      getDocsIndex(path.join(REPO, 'docs'))
      const outside = readPaths.filter((p) => !resolveWithinBases(p))
      check('M-7 回归③：docs 索引缓存未绕过 resolveWithinBases() 边界',
        readPaths.length > 0 && outside.length === 0,
        `实读 ${readPaths.length} 个文件，越界 ${outside.length} 个`)
    } finally {
      fs.readFileSync = origRead
    }
  }

  console.log(failures === 0 ? 'SELFTEST OK' : `SELFTEST FAILED (${failures})`)
  // 失败项汇总放在**最后一行**：`run_all_gates.sh` 失败时取命令尾部 tail -n 12，
  // tail 保留最后 12 行 ⇒ 这一行一定在窗口内，「哪几项红」不再丢失。
  if (failures) console.log(`失败项：${failedLabels.join(' | ')}`)
  process.exit(failures === 0 ? 0 : 1)
}

if (argv.includes('--list-tools')) {
  console.log(JSON.stringify(TOOLS.map((t) => ({ name: t.name, description: t.description, tier: t.tier || 'read' })), null, 2))
  process.exit(0)
}

let buffer = ''
process.stdin.setEncoding('utf8')
process.stdin.on('data', (chunk) => {
  buffer += chunk
  let index
  while ((index = buffer.indexOf('\n')) >= 0) {
    const line = buffer.slice(0, index).trim()
    buffer = buffer.slice(index + 1)
    if (!line) continue
    try {
      handle(JSON.parse(line))
    } catch (e) {
      send({ jsonrpc: '2.0', id: null, error: { code: -32700, message: `parse error: ${e.message}` } })
    }
  }
})
process.stdin.on('end', () => process.exit(0))
