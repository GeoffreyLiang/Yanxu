// 由 t3-e2e 的 --reconstruction 模式调用，仅能写本次隔离样本。
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'

export async function checkReconstruction({ root, p, until, nav, click, choose, cmd, screen, opts }) {
  const dialog = p.locator('dialog')
  const pathOf = (row, name) => path.join(row.local.windows, name)
  const model = [
    'import base64,sys,os',
    'from pathlib import Path',
    'target=Path(sys.argv[1])',
    'assert str(target)==os.environ["YANXU_OUTPUT_DIR"]',
    'target.joinpath("sample.ply").write_text("ply\\nformat ascii 1.0\\nelement vertex 1\\nproperty float x\\nproperty float y\\nproperty float z\\nend_header\\n1 2 3\\n")',
    'target.joinpath("depth.png").write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="))',
    'target.joinpath("model.pth").write_bytes(b"keep")',
    'target.joinpath("metrics.csv").write_text("mae,0.1")',
  ].join('\n')
  const write = (v) => {
    assert.match(
      v.local.windows,
      /\\research-hub-tests\\v02-e2e-[0-9a-f]{10}\\projects\\project_\w+\\reconstructions\\recon_\w+\\output$/
    )
    assert.equal(path.resolve(v.local.windows_helper), path.join(root, 'reconstruct.py'))
    execFileSync(
      'python.exe',
      [
        '-B',
        v.local.windows_helper,
        '--output',
        v.local.windows,
        '--',
        'python.exe',
        '-I',
        '-B',
        '-c',
        model,
        '{output}',
      ],
      { ...opts, timeout: 20000 }
    )
  }
  async function allocate(number) {
    if (number === 1) {
      await click(p, '新建重建组')
      await dialog.getByLabel('模型组').fill('几何重建')
      await dialog.getByLabel('数据集').fill('合成点云')
      await dialog.getByLabel('评价划分').fill('固定视角')
    } else await click(p, '分配下一版')
    await click(dialog, '分配输出目录')
    await dialog.getByText('本版专用目录').waitFor()
    const rows = (await until((s) => s.reconstruction.length === number, '分配独立目录 V' + number))
      .reconstruction
    const v = rows.at(-1)
    assert.equal(v.version, 'V' + number)
    assert.equal(rows[0].series, v.series)
    assert((await dialog.innerText()).includes(v.local.windows))
    await dialog.getByRole('button', { name: '关闭', exact: true }).last().click()
    return v
  }
  async function delivered(vid) {
    const s = await until((s) => {
      const d = s.decision.filter((x) => x.subject === vid && x.status === 'pending').at(-1)
      return d && s.delivery.some((x) => x.decision === d.id && x.status === 'sent')
    }, '重建验收已投递给 T3')
    return s.decision.filter((x) => x.subject === vid && x.status === 'pending').at(-1)
  }
  await nav('任务与实验')
  await click(p, '重建结果')
  const first = await allocate(1)
  write(first)
  const d1 = await delivered(first.id)
  assert.equal(d1.details.keep.count, 2)
  assert.equal(d1.details.count, 0)
  await choose('确认重建可用 · V1', '确认本版可用')
  await until((s) => s.reconstruction[0].status === 'current', 'V1 确认可用，无旧版清理')
  const next = await allocate(2)
  write(next)
  const d2 = await delivered(next.id)
  assert.deepEqual(
    d2.details.older.map((x) => x.id),
    [first.id]
  )
  assert.equal(d2.details.count, 2)
  assert.equal(
    (
      await cmd('decision.apply', {
        id: d2.id,
        revision: d2.revision,
        signature: d2.signature,
        decision: 'approve',
        usable: next.id,
      })
    ).error,
    'NEEDS_APPROVAL'
  )
  fs.writeFileSync(pathOf(first, 'extra.ply'), 'keep')
  assert(fs.existsSync(pathOf(first, 'depth.png')))
  await click(p, '查看文件')
  await click(dialog, '预览')
  await p.waitForFunction(() => document.querySelector('dialog img')?.naturalWidth === 1)
  await dialog.getByRole('button', { name: '关闭', exact: true }).last().click()
  await click(p, '核对验收范围')
  assert((await dialog.innerText()).includes('本次清理范围'))
  await screen(p, 'scope')
  await dialog.getByRole('button', { name: '取消', exact: true }).click()
  await choose('确认重建可用 · V2', '暂不采用，保留结果')
  await until(
    (s) => s.decision.some((x) => x.id === d2.id && x.status === 'rejected'),
    '暂不采用 V2，保留两个版本'
  )
  assert(fs.existsSync(pathOf(first, 'sample.ply')))
  await click(p, '重新提交验收')
  await delivered(next.id)
  await choose('确认重建可用 · V2', '确认可用并清理旧结果')
  const done = await until(
    (s) => s.reconstruction[1].status === 'current',
    '本人确认 V2 后，只清理 V1 登记的结果'
  )
  assert.equal(done.reconstruction[0].status, 'cleaned')
  assert.equal(done.reconstruction[1].removed, d2.details.bytes)
  for (const name of ['sample.ply', 'depth.png']) {
    assert(!fs.existsSync(pathOf(first, name)))
    assert(fs.existsSync(pathOf(next, name)))
  }
  for (const name of ['model.pth', 'metrics.csv', 'extra.ply'])
    assert(fs.existsSync(pathOf(first, name)))
  assert.equal(done.task.length, 0)
  await p.getByText('旧结果已清理', { exact: true }).waitFor()
  await screen(p, 'results')
  await p.setViewportSize({ width: 390, height: 844 })
  assert(await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth))
  await screen(p, 'mobile')
}
