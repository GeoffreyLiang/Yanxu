function outputSize(n) {
  const units = ['B', 'KiB', 'MiB', 'GiB', 'TiB']
  let unit = 0
  while (n >= 1024 && unit < units.length - 1) {
    n /= 1024
    unit++
  }
  return n.toLocaleString('zh-CN', { maximumFractionDigits: 2 }) + ' ' + units[unit]
}
function NewReconstruction({ group = null }: any) {
  const { s, act, open, go } = ui()
  const choices = s.idea.filter((i) => i.status === 'active')
  const [form, , bind] = useForm({
    idea: group?.idea || choices[0]?.id || '',
    model: '',
    dataset: '',
    split: '',
    version: '',
  })
  const allowed = choices.some((i) => i.id === form.idea)
  const create = () =>
    act(
      'reconstruction.prepare',
      group ? { idea: group.idea, series: group.series, version: form.version } : form,
      '已分配独立空目录',
      (item) => open(<OutputLocation item={item} />)
    )
  return (
    <Dialog
      title={group ? '分配下一版目录' : '新建重建组'}
      sub="每个版本单独写入。同一组的各版结果才会互相替换。"
      actions={
        allowed ? (
          <Submit
            disabled={!group && !(form.model.trim() && form.dataset.trim() && form.split.trim())}
            onClick={create}
          >
            分配输出目录
          </Submit>
        ) : (
          <B onClick={() => go('graph')}>查看想法</B>
        )
      }
    >
      {!allowed ? (
        <Note>请先在演化图中创建或激活对应的 Idea。</Note>
      ) : (
        <>
          {group ? (
            <div className="source">
              <Pair k="Idea" v={lookup(s.idea, group.idea)} />
              <Pair k="模型组" v={group.model} />
              <Pair k="数据集与划分" v={group.dataset + ' · ' + group.split} />
            </div>
          ) : (
            <>
              <Select title="所属 Idea" {...bind('idea')} options={choices.map((i) => [i.id, i.name])} />
              <FieldInput
                title="模型组"
                {...bind('model')}
                maxLength={96}
                placeholder="例如 室内点云补全"
              />
              <div className="form2">
                <FieldInput
                  title="数据集"
                  {...bind('dataset')}
                  maxLength={96}
                  placeholder="例如 S3DIS"
                />
                <FieldInput
                  title="评价划分"
                  {...bind('split')}
                  maxLength={96}
                  placeholder="例如 Area 5"
                />
              </div>
            </>
          )}
          <FieldInput
            title="版本名（可选）"
            {...bind('version')}
            maxLength={96}
            placeholder="默认按分配顺序命名为 V1、V2…"
          />
          <Note>这里只创建空目录，不会运行模型。确认新版可用前会同时保存两版结果，请预留足够空间。</Note>
        </>
      )}
    </Dialog>
  )
}

function OutputLocation({ item }: any) {
  const { s } = ui()
  const v = named(s.reconstruction, item.id) || item
  const [os, setOS] = state(v.local.windows ? 'win' : 'linux')
  const win = os === 'win'
  const path = win ? v.local.windows : v.local.output
  const helper = win ? v.local.windows_helper : v.local.helper
  const quote = (x) => "'" + x.replaceAll("'", win ? "''" : "'\\''") + "'"
  const python = win ? 'python.exe' : 'python3'
  const command =
    python +
    ' ' +
    quote(helper) +
    ' --output ' +
    quote(path) +
    ' -- ' +
    python +
    " infer.py --output '{output}'"
  return (
    <Dialog title={v.version + ' · 输出目录'} sub={v.model + ' / ' + v.dataset + ' / ' + v.split} wide>
      {v.local.windows && s.platform!=='windows' && (
        <Switch
          value={os}
          set={setOS}
          items={[
            ['win', 'Windows'],
            ['linux', 'WSL'],
          ]}
        />
      )}
      <div className="between">
        <h3>本版专用目录</h3>
        <Copy text={path} />
      </div>
      <Code data={path} />
      <p>
        {win
          ? '复制路径到资源管理器的地址栏，或在本机点云查看器中打开。'
          : '在 WSL 中可直接使用此目录。'}
      </p>
      {v.status === 'waiting' && !v.task && (
        <>
          <div className="between">
            <h3>{win ? 'PowerShell' : 'WSL'} 命令示例</h3>
            <Copy text={command} />
          </div>
          <Code data={command} />
          <p>
            在模型环境中把第二个 Python 命令换成你的推理命令。保留 {'{output}'}{' '}
            作为输出参数，或在脚本中读取环境变量 YANXU_OUTPUT_DIR。
          </p>
          <Note>
            只向空目录写入这次用于看效果的结果。运行成功后自动核验文件并发起 T3
            验收。直接复制文件不会触发清理。
          </Note>
          {item.remaining != null && <Pair k="分配时预算剩余" v={outputSize(item.remaining)} />}
        </>
      )}
    </Dialog>
  )
}

function OutputFiles({ item }: any) {
  const { s, call, open, p, run } = ui()
  const v = named(s.reconstruction, item.id) || item
  const [page, change] = state({ items: [], total: 0, offset: 0 })
  const [selected, select] = state(null)
  const [imageError, fail] = state(false)
  const available = ['current', 'ready', 'blocked'].includes(v.status)
  const load = async (offset) => {
    const result = await call('reconstruction.files', { id: item.id, offset })
    change({ ...result, offset })
    select(null)
    fail(false)
  }
  effect(() => {
    load(0).catch(() => fail(true))
  }, [item.id])
  const imgURL =
    '/api/reconstruction/image?' +
    new URLSearchParams({
      project: p.id,
      id: v.id,
      index: String(selected),
    })
  return (
    <Dialog
      title={v.version + ' · ' + v.count + ' 个文件'}
      sub={v.model + ' · ' + outputSize(v.bytes)}
      wide
    >
      {available ? (
        <div className="between">
          <p>可预览 16 MiB 以内的 PNG、JPEG、WebP。点云请用本机查看器打开。</p>
          <B onClick={() => open(<OutputLocation item={v} />)}>打开方式</B>
        </div>
      ) : (
        <Note>这里保留登记时的文件清单和摘要。</Note>
      )}
      {imageError && <Note tone="warn">无法读取或文件已变化，请核对本版目录。</Note>}
      {available && selected !== null && !imageError && (
        <figure className="yxOutputPreview">
          <img
            key={imgURL}
            src={imgURL}
            alt={page.items[selected - page.offset]?.path}
            onError={() => fail(true)}
          />
          <figcaption>{page.items[selected - page.offset]?.path}</figcaption>
        </figure>
      )}
      <div className="list">
        {page.items.map((file, index) => (
          <div key={file.path}>
            <div className="grow">
              <b>{file.path}</b>
              <p>
                {outputSize(file.bytes)} · SHA-256 {file.sha256.slice(0, 12)}…
              </p>
            </div>
            {available && file.bytes <= 16 * 1024 * 1024 && /\.(png|jpe?g|webp)$/i.test(file.path) && (
              <B
                onClick={() => {
                  select(page.offset + index)
                  fail(false)
                }}
              >
                预览
              </B>
            )}
            {available && (
              <Copy
                text={
                  v.local.windows
                    ? v.local.windows + '\\' + file.path.replaceAll('/', '\\')
                    : v.local.output + '/' + file.path
                }
              />
            )}
          </div>
        ))}
      </div>
      {page.total > 100 && (
        <div className="between">
          <B disabled={!page.offset} onClick={() => run(() => load(page.offset - 100))}>
            上一页
          </B>
          <small>
            {page.offset + 1} – {page.offset + page.items.length} / {page.total}
          </small>
          <B
            disabled={page.offset + 100 >= page.total}
            onClick={() => run(() => load(page.offset + 100))}
          >
            下一页
          </B>
        </div>
      )}
    </Dialog>
  )
}

function ReconstructionScope({ request }: any) {
  const { s, open } = ui()
  const { keep, older, count, bytes, model, dataset, split } = request.details
  const live = named(s.reconstruction, keep.id)
  return (
    <div className="source">
      <h3>
        {model} · {dataset} · {split}
      </h3>
      <Pair k="保留新版" v={keep.version + ' · ' + keep.count + ' 个文件 · ' + outputSize(keep.bytes)} />
      {live && <B onClick={() => open(<OutputFiles item={live} />)}>查看新版文件</B>}
      {older.length ? (
        <>
          <h3>
            本次清理范围 · {count} 个文件 · {outputSize(bytes)}
          </h3>
          {older.map((o) => (
            <div key={o.id} className="between">
              <span>
                {o.version} · {o.count} 个文件 · {outputSize(o.bytes)}
              </span>
              <B onClick={() => open(<OutputFiles item={named(s.reconstruction, o.id)} />)}>
                查看旧版清单
              </B>
            </div>
          ))}
          <Note tone="warn">
            确认后只清理上述旧版已登记的重建和可视化结果，删除后需重新推理才能生成。模型权重、数据集、日志和配置保留。
          </Note>
        </>
      ) : (
        <p>这次没有要清理的旧结果。</p>
      )}
    </div>
  )
}

function ReconstructionResults() {
  const { s, open, act } = ui()
  const groups = s.reconstruction.filter((v) => v.id === v.series).reverse()
  const states = {
    waiting: '等待模型写入',
    ready: '已核验',
    current: '已确认可用',
    failed: '未通过核验',
    cleaning: '正在复核清单',
    blocked: '清理已停止',
    cleaned: '旧结果已清理',
    preserved: '保留，不清理',
  }
  return (
    <div className="columns">
      <div className="stack">
        {!groups.length && (
          <Panel>
            <Empty
              icon="layers"
              title="还没有重建结果"
              sub="为同一模型和评价数据创建一组，每个版本都会分到独立的空目录。"
            />
          </Panel>
        )}
        {groups.map((g) => {
          const versions = s.reconstruction.filter((v) => v.series === g.id).reverse()
          return (
            <Panel
              key={g.id}
              title={g.model}
              sub={lookup(s.idea, g.idea) + ' · ' + g.dataset + ' / ' + g.split}
              action={
                g.task ? (
                  <Tag>隔离 CPU 实验</Tag>
                ) : (
                  <B icon="plus" onClick={() => open(<NewReconstruction group={g} />)}>
                    分配下一版
                  </B>
                )
              }
            >
              {versions.map((v) => {
                const d = s.decision
                  .filter((x) => x.type === 'reconstruction' && x.subject === v.id)
                  .at(-1)
                const review = d && pending(d) && d.expires > s.now
                const outdated = versions.some((x) => x.number > v.number && x.approval)
                return (
                  <div className="padded detailStack yxOutput" key={v.id}>
                    <div className="between">
                      <div className="row">
                        <b>{v.version}</b>
                        <Tag
                          tone={
                            review
                              ? 'amber'
                              : v.status === 'current'
                                ? 'green'
                                : v.status === 'failed'
                                  ? 'red'
                                  : 'slate'
                          }
                        >
                          {review ? '待本人确认' : states[v.status]}
                        </Tag>
                      </div>
                      <small>{date(v.created)}</small>
                    </div>
                    {v.count > 0 && (
                      <p>
                        登记 {v.count} 个文件 · {outputSize(v.bytes)}
                        {v.removed > 0 && '　已清理旧版 ' + outputSize(v.removed)}
                        {v.replaced_by && '　由 ' + named(versions, v.replaced_by)?.version + ' 替换'}
                      </p>
                    )}
                    {v.task && (
                      <p>
                        任务 {short(v.task)} · 代码 {short(v.commit)} · 参数{' '}
                        {JSON.stringify(named(s.task, v.task)?.config)}
                      </p>
                    )}
                    {v.reason && <Note tone="warn">{v.reason}</Note>}
                    {review && d.details.count > 0 && (
                      <p>
                        采用后清理 {d.details.older.map((o) => o.version).join('、')} 的{' '}
                        {d.details.count} 个文件，共 {outputSize(d.details.bytes)}。
                      </p>
                    )}
                    {d?.status === 'rejected' && v.status === 'ready' && <p>暂不采用，已保留结果。</p>}
                    <div className="actions">
                      {v.status !== 'cleaned' && (
                        <B icon="folder" onClick={() => open(<OutputLocation item={v} />)}>
                          {v.status === 'waiting' && !v.task ? '目录与命令' : '输出目录'}
                        </B>
                      )}
                      {v.count > 0 && (
                        <B onClick={() => open(<OutputFiles item={v} />)}>
                          {v.status === 'cleaned' ? '历史清单' : '查看文件'}
                        </B>
                      )}
                      {review && (
                        <B tone="primary" onClick={() => open(<Decide d={d} />)}>
                          核对验收范围
                        </B>
                      )}
                      {!review &&
                        !outdated &&
                        !v.protected &&
                        ['ready', 'blocked'].includes(v.status) && (
                          <Submit
                            tone="soft"
                            onClick={() =>
                              act(
                                'reconstruction.review',
                                { id: v.id, revision: v.revision, request_cleanup: true },
                                '已重新提交到 T3'
                              )
                            }
                          >
                            {s.autonomous ? '单独申请清理旧版' : '重新提交验收'}
                          </Submit>
                        )}
                    </div>
                  </div>
                )
              })}
            </Panel>
          )
        })}
      </div>
      <Panel title="何时清理旧结果">
        <div className="padded detailStack">
          <p>1. 分配目录，在原模型环境中按示例运行重建。受管 CPU 实验可在提案中指定结果文件。</p>
          <p>2. 运行成功后查看新版文件，核对效果和旧版清单。</p>
          <p>3. 自主验证交付不删除历史成果。只有另行发起清理并在 T3 确认删除范围后，才会清理旧文件。</p>
          <Note>
            失败、暂不采用或未确认时保留旧结果。模型权重、配置、日志、指标、数据集和已有目录不参与清理。
          </Note>
          <Pair
            k="累计清理文件大小"
            v={outputSize(s.reconstruction.reduce((n, v) => n + (v.removed || 0), 0))}
          />
        </div>
      </Panel>
    </div>
  )
}
