// 独立 WSL 合成环境，真实 T3 网页、离线 app-server 与真实 CPU 执行器。
import { chromium } from 'playwright-core'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { spawn, execFileSync } from 'node:child_process'
import { createInterface } from 'node:readline'
import { randomBytes } from 'node:crypto'
import { once } from 'node:events'

const root = fileURLToPath(new URL('..', import.meta.url))
const cfg = JSON.parse(fs.readFileSync(path.join(root, 'local.json'), 'utf8'))
assert.equal(cfg.test_root, '~/research-hub-tests')
const name = 'v02-e2e-' + randomBytes(5).toString('hex')
const base = 'http://127.0.0.1:18461',
  t3 = 'http://127.0.0.1:18462'
const reconstruction = process.argv.includes('--reconstruction')
const isolated = reconstruction || process.argv.includes('--isolated-evidence')
if (isolated) fs.mkdirSync(path.join(root, 'outputs'), { recursive: true })
const dest = isolated
  ? fs.mkdtempSync(path.join(root, 'outputs', reconstruction ? 'reconstruction-check-' : 'web-check-'))
  : path.join(root, 'evidence', process.argv.includes('--v04') ? 'v04' : 'v02')
fs.mkdirSync(dest, { recursive: true })
const scratch = fs.mkdtempSync(path.join(root, '.browser-qa-'))
process.env.TEMP = process.env.TMP = process.env.TMPDIR = scratch
const opts = { cwd: root, windowsHide: true, encoding: 'utf8' }
const args = [
  '--test-root',
  cfg.test_root,
  '--root',
  cfg.root,
  '--budget-mib',
  String(cfg.budget_mib),
  '--lab',
  name,
  '--port',
  '18461',
]
const wsl = ['-d', cfg.distro, '--exec']
const run = (...cmd) =>
  execFileSync('wsl.exe', [...wsl, ...cmd], {
    ...opts,
    timeout: 40000,
    stdio: ['ignore', 'pipe', 'pipe'],
  }).trim()
const exp = ['python3', '-E', '-s', '-B', 'experience.py']
const wait = (ms) => new Promise((r) => setTimeout(r, ms))
const report = {
  at: new Date().toISOString(),
  t3: '0.1.17',
  model: '本机固定响应，未调用付费模型',
  codex: '0.179.0',
  steps: [],
  screens: [],
  errors: [],
}
let service, browser, ctx, p, t
async function start() {
  service = spawn('wsl.exe', [...wsl, ...exp, 'serve', ...args], {
    ...opts,
    stdio: ['ignore', 'pipe', 'pipe'],
  })
  const lines = createInterface({ input: service.stdout })
  let launch
  const timer = setTimeout(() => lines.close(), 75000)
  for await (const line of lines) {
    if (line.startsWith('OPEN ')) {
      launch = line.slice(5)
      break
    }
  }
  clearTimeout(timer)
  assert(launch?.startsWith(base + '/#login='), '隔离服务未启动')
  return launch
}
async function stop() {
  if (!service) return
  if (service.exitCode === null) {
    run(...exp, 'stop', ...args)
    if (service.exitCode === null) await once(service, 'exit')
  }
  assert.equal(service.exitCode, 0, '隔离服务异常退出')
  service = null
}
async function screen(page, name) {
  await page.mouse.move(7, 7)
  await page.evaluate(() => document.fonts.ready)
  await wait(200)
  await page.screenshot({ path: path.join(dest, name + '.png'), animations: 'disabled' })
  report.screens.push(name + '.png')
}
async function login() {
  const url = await start()
  p = await ctx.newPage()
  p.on('pageerror', (e) => report.errors.push(e.name))
  await p.goto(url)
  await p.locator('.shell').waitFor()
  assert.equal(new URL(p.url()).hash, '')
}
const state = () => p.evaluate(async () => (await fetch('/api/state')).json())
async function cmd(action, args) {
  const value = await p.evaluate(
    async ({ action, args }) => {
      const snapshot = await (await fetch('/api/state')).json()
      const result = await fetch('/api/command', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-RH-Local': '1' },
        body: JSON.stringify({
          action,
          args,
          project: snapshot.project.id,
          request_id: crypto.randomUUID(),
        }),
      })
      return result.json()
    },
    { action, args }
  )
  return value
}
async function until(pred, title, ms = 32000) {
  const end = Date.now() + ms
  while (Date.now() < end) {
    const s = await state()
    if (pred(s)) {
      console.log(title)
      report.steps.push(title)
      return s
    }
    await wait(350)
  }
  const current = await state()
  console.log(
    '等待失败',
    title,
    current.t3.reason,
    current.delivery.map((x) => [x.status, x.reason]),
    current.wake.map((x) => [x.status, x.reason])
  )
  throw Error(title)
}
const click = async (pg, txt) => pg.getByText(txt, { exact: true }).first().click()
const nav = (txt) => p.locator('aside nav button').filter({ hasText: txt }).click()
async function workflows() {
  if (!t || t.isClosed()) {
    const created = ctx.waitForEvent('page')
    await click(p, 'T3 Code')
    t = await created
    t.on('pageerror', (e) => report.errors.push('T3 ' + e.name))
  } else await t.goto(t3 + '/workflows')
  await t.getByText('Needs you', { exact: true }).first().waitFor()
  await wait(510)
  assert.equal(new URL(t.url()).origin, t3)
  assert.equal(new URL(t.url()).hash, '')
}
async function choose(title, answer, reason) {
  await workflows()
  const matched = t.getByText(title, { exact: false }).filter({ visible: true })
  const labels = t.locator('button,[role=option],[role=listitem]').filter({ hasText: title })
  if (await labels.count()) await labels.first().click()
  else await matched.first().click()
  await wait(180)
  if (title === '曲率权重对照') await screen(t, 't3-approvals')
  await click(t, answer)
  if (reason) {
    const box = t.locator('textarea').filter({ visible: true }).last()
    await box.fill(reason)
    await box.press('Control+Enter')
  }
  await wait(400)
}
async function card() {
  await t.goto(t3 + '/')
  await t
    .getByText('曲率优化 · 主会话', { exact: true })
    .first()
    .evaluate((el) => el.click())
  await wait(1800)
  let frame
  for (let i = 0; i < 15; i++) {
    for (const f of t.frames().slice(1)) {
      if (await f.getByText('提交新申请', { exact: true }).count()) {
        const text = await f.locator('body').innerText()
        if (text.includes('待审批')) {
          frame = f
          break
        }
      }
    }
    if (frame) break
    await wait(400)
  }
  assert(frame, '未展示新增审批卡片')
  const cards = async () => (await Promise.all(t.frames().slice(1).map(
    (f) => f.getByText('打开待审中心 ↗').filter({ visible: true }).count()
  ))).reduce((sum, n) => sum + n, 0)
  assert.equal(await cards(), 1, '普通查询不应重复展示审批卡片')
  await frame.locator('#refresh').click()
  await frame.getByText('z_mae', { exact: true }).first().waitFor()
  assert.equal(await cards(), 1, '手动刷新应复用原卡片')
  await frame
    .getByText('提交新申请')
    .evaluate((el) => el.closest('main').scrollIntoView({ block: 'center' }))
  await screen(t, 't3-card')
  await frame.locator('input[type=checkbox]').first().check()
  await frame.getByLabel('候选 1 strength').fill('0.8')
  await frame.locator('input[type=number]').first().fill('4')
  await click(frame, '提交新申请')
  await click(t, 'Confirm')
  await frame.getByText(/已提交新申请/).waitFor()
}
try {
  assert.equal(
    run(
      'python3',
      '-I',
      '-B',
      '-c',
      'from pathlib import Path;import sys;print((Path.home()/"research-hub-tests"/sys.argv[1]).exists())',
      name
    ),
    'False'
  )
  browser = await chromium.launch({
    headless: true,
    executablePath: process.env.YX_BROWSER || 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  })
  ctx = await browser.newContext({
    viewport: { width: 1500, height: 1150 },
    locale: 'zh-CN',
    timezoneId: 'Asia/Shanghai',
  })
  ctx.setDefaultTimeout(13000)
  report.browser = browser.version()
  await login()
  const init = await until(
    (s) => s.delivery.filter((x) => x.status === 'sent').length === 3,
    '三项审批已投递到官方 T3'
  )
  assert.equal(init.task.length, 0)
  if (reconstruction) {
    const { checkReconstruction } = await import('./reconstruction-e2e.mjs')
    await checkReconstruction({ root, p, until, nav, click, choose, cmd, screen, opts })
  } else await checkLab(init)
  if (isolated) console.log('独立验收记录', dest)
  assert.deepEqual(report.errors, [])
  report.passed = true
  console.log('全部网页场景通过')
} catch (e) {
  console.log('未通过', e.name, String(e.message).split('\n')[0].split('#')[0])
  for (const page of [p, t])
    if (page && !page.isClosed()) {
      console.log((await page.locator('body').innerText()).slice(-420))
      await page.screenshot({
        path: path.join(
          isolated ? dest : path.join(root, 'outputs'),
          'debug' + (page === p ? 'board' : 'web') + '.png'
        ),
      })
    }
  process.exitCode = 1
} finally {
  await browser?.close()
  await stop()
  if (report.passed) {
    fs.writeFileSync(path.join(dest, 't3-e2e.json'), JSON.stringify(report, null, 2) + '\n')
  }
  // 临时目录由当前验收脚本随机创建，只清理对应的隔离样本。
  if (/^v02-e2e-[0-9a-f]{10}$/.test(name)) run('python3', '-I', '-B', 'tests/clean_e2e.py', name)
  if (
    path.dirname(path.resolve(scratch)) === path.resolve(root) &&
    path.basename(scratch).startsWith('.browser-qa-')
  )
    fs.rmSync(scratch, { recursive: true, force: true })
}

async function checkLab(init) {
  const d = init.decision.find((x) => x.type === 'round')
  assert.equal(
    (
      await cmd('decision.apply', {
        id: d.id,
        decision: 'approve',
        signature: d.signature,
        revision: d.revision,
      })
    ).error,
    'NEEDS_APPROVAL'
  )
  await screen(p, 'overview')
  await choose('关联主会话', '批准')
  const bound = await until(
    (s) =>
      s.binding.some((b) => b.mode === 't3' && b.active) &&
      s.wake.some((x) => x.purpose === 'handoff' && x.status === 'delivered'),
    '主会话绑定与交接回执'
  )
  const tid = bound.binding.find((b) => b.active).thread
  await choose('曲率权重对照', '批准并运行指定编号', '2')
  await t.close()
  const part = await until(
    (s) =>
      s.task.length === 1 &&
      s.task[0].status === 'succeeded' &&
      s.wake.some((x) => x.purpose === 'analyse' && x.status === 'delivered'),
    '关闭审批页后仅运行第 2 个候选，返回同一主会话'
  )
  assert.deepEqual(part.round[0].selected, [2])
  assert.equal(part.task[0].config.strength, 0.6)
  assert.equal(part.batch[0].status, 'ended')
  await choose('来源继承', '选择继承内容', '代码+目标；失败经验')
  await until(
    (s) => s.edges.length === 2 && s.edges[1].take.join() === 'failures',
    '多父继承只读取勾选资料'
  )
  await card()
  const next = await until(
    (s) =>
      s.round.length === 2 && s.round[1].status === 'pending' && s.delivery.at(-1).status === 'sent',
    '原生会话卡片调整参数，等待重新审批'
  )
  assert.equal(next.round[1].timeout, 4)
  assert.equal(next.round[1].candidates[0].strength, 0.8)
  assert.equal(next.task.length, 1)
  const before = next.delivery.at(-1).run
  await t.close()
  await p.close()
  await stop()
  await login()
  const restored = await until(
    (s) => s.binding[0].thread === tid && s.delivery.at(-1).run === before && s.task.length === 1,
    '双端重启保留绑定、原待审和原尝试'
  )
  assert.equal(restored.decision.filter((d) => d.status === 'pending').length, 1)
  await choose('重选 · 曲率权重对照', '批准并运行全部')
  const finished = await until(
    (s) =>
      s.task.length === 3 &&
      s.task.every((t) => t.status === 'succeeded') &&
      s.wake.filter((x) => x.purpose === 'analyse' && x.status === 'delivered').length === 3,
    '重启后批量批准两个候选，实验全部回读'
  )
  assert.equal(new Set(finished.task.map((t) => t.dispatch_key)).size, 3)
  report.tasks = finished.task.map((t) => ({
    status: t.status,
    config: t.config,
    seconds: t.seconds,
    metrics: t.metrics,
  }))
  report.delivered = finished.wake.map((x) => ({ purpose: x.purpose, status: x.status }))
  await nav('任务与实验')
  await click(p, '指标对比')
  await click(p, 'z_mae')
  assert.equal(await p.locator('.yxRows button').count(), 3)
  await screen(p, 'compare')
  await nav('算力与调度')
  await click(p, '合成演练')
  await click(p, '计算训练预算')
  await click(p, '更新估算')
  await p.locator('.yxResult').waitFor()
  await screen(p, 'estimate')
  await click(p, '登记测算演练')
  await until(
    (s) => s.idea[0].sim_meter.remaining === 3360 / 3600 && s.idea[0].meter.remaining === 1,
    '合成试跑只扣演练额度'
  )
  await screen(p, 'meter')
  await click(p, '调整额度')
  await screen(p, 'quota-edit')
  await p.locator('dialog input[type="number"]').fill('1.5')
  await p.locator('dialog').getByText('提交 T3 审批', { exact: true }).click()
  await until(
    (s) =>
      s.decision.some((d) => d.type === 'probe_limit' && d.status === 'pending') &&
      s.idea[0].sim_meter.total === 1 &&
      s.delivery.at(-1).status === 'sent',
    '测算新上限待审期间保留原额度'
  )
  await choose('调整测算总额度', '批准')
  await until(
    (s) =>
      s.idea[0].sim_meter.total === 1.5 &&
      s.idea[0].sim_meter.remaining === 5160 / 3600 &&
      s.idea[0].meter.total === 1,
    '批准后按 GPU 小时调整演练额度，保留已用时长'
  )
  await nav('决策记录')
  await click(p, '全部')
  await screen(p, 'reviews')
  await p.setViewportSize({ width: 390, height: 844 })
  await wait(260)
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1))
  await p.setViewportSize({ width: 1500, height: 1150 })
  await t.close()
  run('python3', '-I', '-B', 'tests/interrupt_t3.py', name)
  const question = await cmd('question.ask', {
    idea: finished.idea[0].id,
    title: '固定对照协议',
    context: '仅供隔离验收',
  })
  assert.equal(question.data.status, 'pending')
  await until(
    (s) => s.delivery.at(-1).status === 'sent' && s.t3.online,
    '中断独立 T3 后，新申请留存并自动补投',
    52000
  )
  await choose('固定对照协议', '提交答复', '保持原协议')
  const final = await until(
    (s) => s.decision.some((d) => d.id === question.data.id && d.status === 'answered'),
    '答复与实验授权独立'
  )
  assert.equal(final.task.length, 3)
  // 单独测试修复。只有这一份合成副本会发生故障，原始样例保持不变。
  const invoke = async (a, params) => {
    const value = await cmd(a, params)
    if (!value.ok) throw Error(a + ' ' + value.message)
    return value.data
  }
  const idea = final.idea[0]
  const copy = await invoke('variant.create', {
    idea: idea.id,
    revision: idea.revision,
    name: '异常与恢复',
  })
  const broken = await invoke('variant.save', {
    id: copy.id,
    revision: copy.revision,
    reason: '隔离故障样例',
    changes: { 'main.py': 'raise RuntimeError("synthetic crash")\n' },
  })
  const propose = async (v, title, failed = null) => {
    const args = {
      ...d.details,
      variant: v.id,
      revision: v.revision,
      commit: v.commit,
      space: { strength: [1] },
      max_count: 1,
      candidates: [{ strength: 1 }],
      name: title,
      timeout: 5,
      seconds_budget: 5,
      ...(failed ? { retry_of: failed } : {}),
    }
    const plan = await invoke('round.propose', args)
    await until((s) => s.delivery.at(-1).status === 'sent', title + '已送审')
    await choose(title, '批准全部')
    const result = await until(
      (s) => s.round.find((x) => x.id === plan.id)?.status === 'approved',
      title + '取得独立批准'
    )
    return result.round.find((x) => x.id === plan.id)
  }
  const bad = await propose(broken, '隔离故障测试')
  await invoke('experiment.enqueue', { round: bad.id, revision: bad.revision, all: true })
  await invoke('review.request', { kind: 'control' })
  await until((s) => s.delivery.at(-1).status === 'sent', '交互运行先报批')
  await choose('开启本机交互执行', '批准')
  const failure = await until(
    (s) =>
      s.task.at(-1).status === 'failed' &&
      s.wake.some((w) => w.purpose === 'diagnose' && w.status === 'delivered'),
    '合成作业崩溃，T3 主会话收到诊断事件'
  )
  const previous = failure.task.at(-1).id
  const fixed = await invoke('variant.save', {
    id: broken.id,
    revision: broken.revision,
    reason: '固定修复样例',
    changes: { 'main.py': 'print(\'{"metrics":{"recovery":1}}\')\n' },
  })
  const denied = await cmd('experiment.enqueue', {
    round: bad.id,
    revision: bad.revision,
    config: { strength: 1 },
    previous,
    repair: fixed.commit,
  })
  assert.equal(denied.error, 'NEEDS_APPROVAL')
  assert.equal((await state()).task.length, 4)
  const retry = await propose(fixed, '修复版本重跑', previous)
  await invoke('experiment.enqueue', { round: retry.id, revision: retry.revision, all: true })
  const after = await until(
    (s) =>
      s.task.length === 5 &&
      s.task.at(-1).metrics?.recovery === 1 &&
      s.wake.every((x) => x.status === 'delivered'),
    '旧审批重跑被拒，新版本获批后只执行一次'
  )
  report.repair = {
    previous: after.task[3].status,
    blocked: denied.error,
    repair: after.task[4].status,
    patch: '由测试脚本提交固定改动，未调用付费模型',
  }
  await invoke('control.end', {})
  report.delivered = after.wake.map((x) => ({ purpose: x.purpose, status: x.status }))
}
