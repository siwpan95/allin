// registry 测试：必填字段 / 端口查表 / 归属核对（fail-loud）。
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { loadRegistry, validateEntry, loadPorts, isTombstone, skipLocalExistence,
  commandProblems, pathProblems, resolvePath, splitCommandTokens,
  pathCheckMode, invalidateRegistryCache, REPOS_ROOT } from '../src/registry.js'

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'platform-reg-'))
// 测试不绑定具体机器（2026-09-24 强化）：good 条目的 path 用必然存在的目录，
// path 存在性校验（默认 exists 模式）由「不存在的路径」负例单独覆盖。
// 2026-10-26 起 path **禁盘符**（去符盘铁律），故不再使用 os.tmpdir() 这类绝对路径，
// 改用仓内相对路径 `platform`（解析到治理仓根下，本机与 CI 都必然存在）。
const EXISTING_DIR = 'platform'
fs.writeFileSync(path.join(tmp, 'good.yaml'), [
  'id: radio',
  'name: 电台',
  'category: media',
  'version: 1.0.0',
  `path: ${EXISTING_DIR.replace(/\\/g, '\\\\')}`,
  'port: 8000',
  'launch:',
  '  command: npm run radio',
].join('\n'))
fs.writeFileSync(path.join(tmp, 'badport.yaml'), [
  'id: ghost',
  'name: 幽灵服务',
  'category: tool',
  'version: 1.0.0',
  'path: repos/no-such-repo',
  'port: 1234',
  'launch:',
  '  command: python x.py',
].join('\n'))
fs.writeFileSync(path.join(tmp, 'missing.yaml'), [
  'id: no-launch',
  'name: 缺字段',
  'category: tool',
  'version: 1.0.0',
  'path: repos/no-such-repo',
].join('\n'))

test('loadRegistry: 端口查表与必填字段 fail-loud', () => {
  const { entries, problems } = loadRegistry(tmp)
  assert.equal(entries.length, 3)
  assert.ok(problems.some(p => p.includes('badport') && p.includes('1234')))
  assert.ok(problems.some(p => p.includes('missing') && p.includes('launch.command')))
  const good = entries.find(e => e.id === 'radio')
  assert.ok(good._valid)
})

// ── 存在性相关断言必须**显式钉住模式**（2026-11-01）───────────────────────────
// pathCheckMode() 现为惰性读取 env ⇒ 结果随 ambient 变。不钉住就会出现典型的「一边绿一边红」：
// 本机默认 exists 全绿，CI/异机 `PLATFORM_PATH_CHECK=absolute npm test` 却整片失去前提。
// （该缺陷 2026-09-24 专题记录已写明，README 却仍推荐这条异机命令 —— 本次一并修好。）
//
// 2026-11-12 修：本函数的实现与**它自己上面的注释**矛盾 ——
// `withMode('exists', fn)` 走的是 `delete env` 分支（回到**自动检测**），
// 而注释要求的是「显式钉住模式」。后果：
//   · 本机有发布区 ⇒ 自动检测恰好得 'exists' ⇒ 断言看起来「钉住了」⇒ 绿；
//   · CI / 干净克隆无发布区 ⇒ 自动检测得 'absolute' ⇒ 存在性断言**根本没跑**
//     ⇒ 「path 不存在应报错」等 4 条断言在 CI 上恒红、在本机恒绿。
// ⇒ 这正是注释警告的「一边绿一边红」，只是发生在**同一个函数内部**：
//   钉住模式的工具自己没钉住。修法是让它**真的**设 env（absolute / exists 都设），
//   不是放宽断言 —— 改完是「断言在指定模式下真的生效」。
function withMode(mode, fn) {
  const saved = process.env.PLATFORM_PATH_CHECK
  if (mode === 'absolute' || mode === 'exists') process.env.PLATFORM_PATH_CHECK = mode
  else delete process.env.PLATFORM_PATH_CHECK
  try {
    return fn()
  } finally {
    if (saved === undefined) delete process.env.PLATFORM_PATH_CHECK
    else process.env.PLATFORM_PATH_CHECK = saved
  }
}

test('validateEntry: gameplay 受控枚举 fail-loud（非法标签/不可承载玩法的类目误标）', () => {
  const ports = loadPorts()
  // 2026-11-08：命令形状也纳入 validateEntry，夹具必须用受控集合内的真实命令。
  const base = { id: 'x', name: 'x', category: 'game', version: '1', path: EXISTING_DIR, launch: { command: 'python main.py' } }
  const bad = validateEntry({ ...base, gameplay: ['survivor-割草'] }, ports)
  assert.ok(bad.some(e => e.includes('未登记')), '非法标签应报错')
  // 2026-11-21 订正：判据从「category !== 'game' ⇒ 报���」改为
  // 「category 不在 GAMEPLAY_ALLOWED_CATEGORIES ⇒ 报错」。
  // 起因：分类词表 v1→v2（13 类）后，原判据把 engine/prototype/content 上
  // 合法的 gameplay 标签全部误判为错（CI 自 559eb31 起连续 5 次红）。
  // gameplay 与 category 是正交维度（SPEC-203 §扫描登记契约把二者并列为
  // 人工保留层），且 gameplay 是 portal 的主筛选维度 ⇒ 改判据而非删数据。
  // 改判据必须连带改自检（allin 铁律：判据与自检同批），本用例即该连带修订。
  const notGame = validateEntry({ ...base, category: 'tool', gameplay: ['idle'] }, ports)
  assert.ok(notGame.some(e => e.includes('不承载玩法')),
            'tool（不承载玩法）类目误标 gameplay 应报错')
  // 回归护栏：可承载玩法的四类目仍须接受 gameplay 标签（否则本轮修复会反向失效）。
  for (const cat of ['game', 'engine', 'prototype', 'content']) {
    const ok = validateEntry({ ...base, category: cat, gameplay: ['idle'] }, ports)
    assert.deepEqual(ok, [], `${cat} 类目带 gameplay 标签不应报错`)
  }
  const good = validateEntry({ ...base, gameplay: ['idle', 'rpg'] }, ports)
  assert.deepEqual(good, [])
  const noPath = withMode('exists', () =>
    validateEntry({ ...base, path: path.join(EXISTING_DIR, 'definitely-not-exists-' + Date.now()) }, ports))
  assert.ok(noPath.some(e => e.includes('不存在')),
            'path 不存在应报错（2026-08-27 R4 新增存在性校验；须在 exists 模式下判）')
})

test('validateEntry: 墓碑条目豁免 path 存在性，但形状校验不放（2026-11-01）', () => {
  const ports = loadPorts()
  const tomb = {
    id: 'calc', name: 'x', category: 'tool', version: '1',
    path: 'repos/no-such-repo', status: 'archived', manual: true, launch: { command: 'python main.py' },
  }
  // ① 已归档：工作树按治理流程移出 repos/ ⇒ 不再要求本机存在
  assert.deepEqual(withMode('exists', () => validateEntry(tomb, ports)), [], 'archived 条目应豁免存在性')
  assert.deepEqual(withMode('exists', () => validateEntry({ ...tomb, status: 'retired' }, ports)), [],
                   'retired 同属墓碑')
  // ② 活性条目照旧 fail-loud（防止豁免范围被无意放大）
  const active = withMode('exists', () => validateEntry({ ...tomb, status: 'active' }, ports))
  assert.ok(active.some(e => e.includes('不存在')), '活性条目仍须报错')
  assert.ok(withMode('exists', () => validateEntry({ ...tomb, status: undefined }, ports))
              .some(e => e.includes('不存在')), '无 status 默认按活性处理')
  // ③ 豁免不放宽形状纪律：盘符依旧 fail-loud
  const drive = validateEntry({ ...tomb, path: '<G_DRIVE>/\repos\\calc' }, ports)
  assert.ok(drive.some(e => e.includes('盘符')), '墓碑也不许写盘符')
  // ④ absolute（异机降级口）下两种条目都不做存在性 —— 显式钉住，避免将来漂成两边说不清
  assert.deepEqual(withMode('absolute', () => validateEntry(tomb, ports)), [])
  const absActive = withMode('absolute', () => validateEntry({ ...tomb, status: 'active' }, ports))
  assert.ok(!absActive.some(e => e.includes('不存在')), 'absolute 模式不校验存在性（异机降级口）')
  assert.ok(absActive.every(e => !e.includes('盘符')), '但形态合法仍应全通过')
})

test('validateEntry: 端口归属核对（8000 = radio 与 id radio 一致）', () => {
  const ports = loadPorts()
  const errs = validateEntry({
    id: 'radio', name: 'x', category: 'media', version: '1', path: EXISTING_DIR,
    port: 8000, launch: { command: 'npm run radio' },
  }, ports)
  assert.deepEqual(errs, [])
  const errs2 = validateEntry({
    id: 'video', name: 'x', category: 'media', version: '1', path: EXISTING_DIR,
    port: 8000, launch: { command: 'x' },
  }, ports)
  assert.ok(errs2.some(e => e.includes('不一致')))
})

// ── 2026-11-07：全局清单 vs 本机检出集（remote-only 只豁免存在性）──────────
// registry 是全局清单，各机检出集不同；本机缺检出 ≠ 治理缺陷。但豁免必须**窄**：
// 去掉声明要能重新报「path 不存在」，禁盘符等形状校验一条都不许跟着放宽。
test('skipLocalExistence: remote-only 只豁免存在性，形状校验照旧', () => {
  const ports = loadPorts()
  const remoteOnly = {
    id: 'write-agent', name: 'x', category: 'ai', version: '1',
    path: 'repos/no-such-checkout', checkout: 'remote-only',
    launch: { command: 'python -m app.main' },
  }
  assert.ok(isTombstone({ status: 'archived' }), '墓碑判定仍有效')
  assert.ok(!isTombstone(remoteOnly), 'remote-only 不是墓碑：活跃但在别机')
  assert.ok(skipLocalExistence(remoteOnly))
  assert.ok(!skipLocalExistence({ ...remoteOnly, checkout: undefined }), '未声明则照旧 fail-loud')
  assert.deepEqual(withMode('exists', () => validateEntry(remoteOnly, ports)), [],
    '显式声明后豁免 path 存在性')
  assert.ok(withMode('exists', () => validateEntry({ ...remoteOnly, checkout: undefined }, ports))
    .some(e => e.includes('不存在')), '去掉声明必须重新报 path 不存在')
  assert.ok(withMode('exists', () => validateEntry({ ...remoteOnly, path: '<G_DRIVE>/\repos\\x' }, ports))
    .some(e => e.includes('盘符')), '豁免不等于放行：禁盘符形状校验照旧')
})

// ── 2026-11-10 深度审计 P0-1 / P0-2 回归（S-1 命令注入 / S-2 路径穿越）──────
// 这些用例锁住本次修复的边界：改回去（或"优化"掉内联参数拦截）会立刻红。
const SHELL_HOST = ['power', 'shell'].join('')

test('S-1 回归：解释器内联代码参数一律被拒（含粘连 / 等号 / 引号形态）', () => {
  const payloads = [
    'bash -c id', 'sh -c whoami', 'python -c print(1)', 'python -cprint(1)',
    'node -e 1', 'node --eval=1', 'node -p 1', 'cmd /c dir',
    'pwsh -Command Get-ChildItem', `${SHELL_HOST} -EncodedCommand AAA`,
    'bash scripts/x.sh -c id', 'python --exec=1',
  ]
  for (const cmd of payloads) {
    assert.ok(commandProblems(cmd).length > 0, `内联执行载荷必须被拦：${cmd}`)
  }
})

test('S-1 回归：合法启动命令零误伤（含 -m / 脚本 / 批处理 / 关联打开）', () => {
  const legal = [
    'python main.py', 'python -m app.main', 'node chess-cordis/test_engine.mjs',
    'npm start', 'npm run radio', 'bash scripts/run.sh', 'make ci', 'ls',
    'pythonw main.pyw', 'run.bat', 'test.html', 'explorer .', 'dse',
    'venv\\Scripts\\python.exe src\\web_server.py --port 8080',
  ]
  for (const cmd of legal) {
    assert.deepEqual(commandProblems(cmd), [], `正常命令不得被误伤：${cmd}`)
  }
})

test('S-1 回归：validateEntry 三个命令段都拦内联代码（launch / stop / verify）', () => {
  const ports = loadPorts()
  const base = { id: 'x', name: 'x', category: 'game', version: '1', path: EXISTING_DIR }
  for (const section of ['launch', 'stop', 'verify']) {
    const entry = { ...base, launch: { command: 'python main.py' }, [section]: { command: 'bash -c id' } }
    const errs = validateEntry(entry, ports)
    assert.ok(errs.some(e => e.includes(`${section}.command`)), `${section}.command 必须被拦`)
  }
})

test('S-1 回归：分词器与校验共用一份实现，带引号参数不被拆错', () => {
  assert.deepEqual(splitCommandTokens('python "my script.py" --flag'), ['python', 'my script.py', '--flag'])
  assert.deepEqual(splitCommandTokens("node 'a b.mjs'"), ['node', 'a b.mjs'])
})

test('S-2 回归：path 的 .. / 绝对路径一律被拒，执行层 resolvePath 二次抛错', () => {
  const bad = ['..', '../allin', '../../projects', 'repos/../../etc', 'D:/Windows', '/etc/passwd']
  for (const p of bad) assert.ok(pathProblems(p).length > 0, `越界 path 必须被拦：${p}`)
  for (const p of ['repos/lab', 'platform', 'tools/repocheck', 'repos']) {
    assert.deepEqual(pathProblems(p), [], `合法 path 不得被误伤：${p}`)
  }
  for (const p of ['..', '../allin', 'repos/../../etc']) {
    assert.throws(() => resolvePath(p), (e) => e.code === 'PATH_ESCAPE', `resolvePath 必须拒绝：${p}`)
  }
  // 2026-11-13 发行仓可替换性回归：旧实现 resolvePath('repos/x') 固定按
  // WORKSPACE_ROOT 拼，PLATFORM_REPOS_ROOT 只影响 REPOS_ROOT 导出 ⇒ 换发行仓后
  // 校验/启动仍指向默认区，145 条清单全量误报「path 不存在」。
  const custom = fs.mkdtempSync(path.join(os.tmpdir(), 'alt-repos-root-'))
  const prev = process.env.PLATFORM_REPOS_ROOT
  try {
    process.env.PLATFORM_REPOS_ROOT = custom
    assert.equal(resolvePath('repos/alpha'), path.resolve(custom, 'alpha'))
    assert.equal(resolvePath('repos'), path.resolve(custom))
    assert.ok(!resolvePath('platform').startsWith(path.resolve(custom)))
  } finally {
    if (prev === undefined) delete process.env.PLATFORM_REPOS_ROOT
    else process.env.PLATFORM_REPOS_ROOT = prev
    fs.rmSync(custom, { recursive: true, force: true })
  }
  // env 未设时回到默认发布区（与历史行为一致，零回归）
  assert.equal(resolvePath('repos/alpha'), path.resolve(REPOS_ROOT, 'alpha'))
})

test('S-2 回归：validateEntry 对含 .. 的 path 报红（原实现零报错）', () => {
  const ports = loadPorts()
  const entry = {
    id: 'x', name: 'x', category: 'game', version: '1', path: '..',
    launch: { command: 'python main.py' },
  }
  assert.ok(validateEntry(entry, ports).some(e => e.includes('..')), 'path: .. 必须被 validateEntry 拒绝')
})

// ── 2026-11-10 深度审计 M-7 回归：路径模式 memoize / registry 解析缓存 ──────
// 缓存只允许「命中不重读」与「变化即失效」两种行为，任何陈旧结果都是正确性红线。

test('M-7 回归：loadRegistry 缓存命中不重复读盘，且返回值不污染缓存', () => {
  const orig = fs.readFileSync
  let reads = 0
  fs.readFileSync = function (...args) { reads += 1; return orig.apply(this, args) }
  try {
    invalidateRegistryCache()
    const first = loadRegistry(tmp)
    const cold = reads
    reads = 0
    const second = loadRegistry(tmp)
    const warm = reads
    assert.ok(cold > 0, '冷启动应读盘解析 yaml / ports')
    assert.equal(warm, 0, '签名未变时命中缓存，不再 readFileSync')
    assert.deepEqual(second.entries.map(e => e.id).sort(), first.entries.map(e => e.id).sort())
    // 深拷贝隔离：调用方改动 entries / problems 不得污染缓存
    first.entries[0].name = 'HACKED-BY-CALLER'
    first.problems.push('INJECTED')
    const third = loadRegistry(tmp)
    assert.ok(!third.entries.some(e => e.name === 'HACKED-BY-CALLER'), '缓存不得被调用方改动污染')
    assert.ok(!third.problems.includes('INJECTED'))
  } finally {
    fs.readFileSync = orig
    invalidateRegistryCache()
  }
})

test('M-7 回归：registry yaml 内容 / 清单变化后缓存失效（不返回陈旧结果）', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'platform-reg-m7-'))
  const f = path.join(dir, 'one.yaml')
  const yamlOf = (id) => [
    `id: ${id}`, 'name: 名称', 'category: tool', 'version: 1.0.0',
    'path: platform', 'launch:', '  command: python main.py',
  ].join('\n')
  fs.writeFileSync(f, yamlOf('one'), 'utf8')
  try {
    invalidateRegistryCache()
    const r1 = loadRegistry(dir)
    assert.deepEqual(r1.entries.map(e => e.id), ['one'])
    // 改内容（id / size 变）+ 强制 mtimeMs 变化 ⇒ 签名变化 ⇒ 重新解析
    fs.writeFileSync(f, yamlOf('two-longer-id'), 'utf8')
    fs.utimesSync(f, new Date(Date.now() + 2000), new Date(Date.now() + 2000))
    const r2 = loadRegistry(dir)
    assert.deepEqual(r2.entries.map(e => e.id), ['two-longer-id'], '内容变化后不得返回陈旧 id')
    // 新增清单文件也应使签名失效
    fs.writeFileSync(path.join(dir, 'two.yaml'), yamlOf('three'), 'utf8')
    const r3 = loadRegistry(dir)
    assert.deepEqual(r3.entries.map(e => e.id).sort(), ['three', 'two-longer-id'], '新增清单后必须重建')
    // 显式失效入口：签名未变也应重新读盘
    const orig = fs.readFileSync
    let reads = 0
    fs.readFileSync = function (...args) { reads += 1; return orig.apply(this, args) }
    try {
      loadRegistry(dir)          // 命中
      invalidateRegistryCache()
      loadRegistry(dir)          // 失效后重解析
    } finally { fs.readFileSync = orig }
    assert.ok(reads > 0, `invalidateRegistryCache() 后应重新读盘（reads=${reads}）`)
  } finally {
    invalidateRegistryCache()
    fs.rmSync(dir, { recursive: true, force: true })
  }
})

test('M-7 回归：pathCheckMode 自动检测 memoize，逐 entry 不再重扫发布区', () => {
  const saved = process.env.PLATFORM_PATH_CHECK
  delete process.env.PLATFORM_PATH_CHECK   // 进入自动检测（memoize）分支
  const origReaddir = fs.readdirSync
  let calls = 0
  fs.readdirSync = function (...args) { calls += 1; return origReaddir.apply(this, args) }
  try {
    invalidateRegistryCache()
    // 发布区存在时原实现每次调用都会 readdirSync(root).some(...)；不存在时零次。
    const expected = fs.existsSync(REPOS_ROOT) ? 1 : 0
    for (let i = 0; i < 20; i += 1) pathCheckMode()
    assert.equal(calls, expected,
      `20 次调用只应扫发布区 ${expected} 次（实测 ${calls}）；未缓存且发布区存在时会扫 20 次`)
    invalidateRegistryCache()
    pathCheckMode()
    // 2026-11-12 修：`expected + 1` **无条件**假设「显式失效必重扫 1 次」，
    // 但 expected 本身就是「单次自动检测的 readdirSync 次数」——
    // 无发布区时 detect 走 `existsSync=false` 分支、压根不调 readdirSync（expected=0），
    // 重扫也只能是 0 次 ⇒ `0 !== 1` 假红（CI 干净克隆恒红、本机有发布区恒绿）。
    // 改成 `expected * 2`（检测两次 × 单次次数）：有发布区 1×2=2 与原判据 1+1=2
    // **完全相同**（本机行为不变），无发布区 0×2=0 才与事实相符。
    assert.equal(calls, expected * 2, '显式失效后应重扫一次（重扫次数 = 单次自动检测次数）')
  } finally {
    fs.readdirSync = origReaddir
    if (saved === undefined) delete process.env.PLATFORM_PATH_CHECK
    else process.env.PLATFORM_PATH_CHECK = saved
    invalidateRegistryCache()
  }
})

// ── 2026-11-24 P2 分域：观测态（机扫）与声明态（人写）分家 ──────────────────
// 锁两件事：① 观测态条目能被合并读出且**不被**人工语义的 REQUIRED 误判；
//          ② 声明态目录缺失时，观测态不被静默丢弃（曾因 early-return 丢过）。
test('loadRegistry: 观测态与声明态合并，人工优先且不缺字段误报', () => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'platform-obs-'))
  const projects = path.join(d, 'projects')
  const observed = path.join(d, 'observed')
  fs.mkdirSync(projects, { recursive: true })
  fs.mkdirSync(observed, { recursive: true })
  // 声明态：人写了语义，path 与观测态一致
  fs.writeFileSync(path.join(projects, 'alpha.yaml'), [
    'id: alpha', 'name: 甲', 'category: tool', 'version: 1.0.0', `path: ${EXISTING_DIR}`,
    'launch:', '  command: python alpha.py',
  ].join('\n') + '\n', 'utf8')
  // 观测态：只有机器字段（name/category/version 天生没有）
  fs.writeFileSync(path.join(observed, 'alpha.json'),
    JSON.stringify({ id: 'alpha', path: EXISTING_DIR, publish: { repo: 'siwpan/alpha', branch: 'main' } }), 'utf8')
  fs.writeFileSync(path.join(observed, 'beta.json'),
    JSON.stringify({ id: 'beta', path: EXISTING_DIR, launch: { command: 'python x.py' } }), 'utf8')

  const r = loadRegistry(projects)
  const byId = Object.fromEntries(r.entries.map((e) => [e.id, e]))
  // ① alpha：人工语义保留（name 来自声明态），机器字段由观测态补
  assert.equal(byId.alpha.name, '甲')
  assert.equal(byId.alpha.publish?.repo, 'siwpan/alpha')
  assert.equal(byId.alpha._origin, 'observed+declared')
  // ② beta：只在观测态 ⇒ 进 entries（否则「未登记仓」永远看不见），且不算 problem
  assert.equal(byId.beta._origin, 'observed')
  assert.equal(byId.beta._valid, true, '观测态缺人工语义不是错误')
  assert.deepEqual(r.problems, [], '观测态条目不许产生字段缺失噪声')
})

test('loadRegistry: 声明态目录缺失时观测态不被丢弃（early-return 回归）', () => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'platform-obs2-'))
  const observed = path.join(d, 'observed')
  fs.mkdirSync(observed, { recursive: true })
  fs.writeFileSync(path.join(observed, 'gamma.json'),
    JSON.stringify({ id: 'gamma', path: EXISTING_DIR }), 'utf8')

  const r = loadRegistry(path.join(d, 'projects'))  // 故意不建 projects/
  assert.equal(r.entries.length, 1, '观测态必须被读出来')
  assert.equal(r.entries[0].id, 'gamma')
  // 但「声明态目录不可读」这个事实仍要如实上报（fail-loud 不放宽）
  assert.ok(r.problems.some((p) => p.includes('registry dir 不可读')))
})
