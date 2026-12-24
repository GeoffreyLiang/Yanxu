const roleKeys = ['main', 'child', 'grandchild', 'manager', 'memory', 'review']
function Settings() {
  const { s, call, act, run, open, refresh, confirm } = ui()
  const [scope, change] = state('global'),
    [task, select] = state(s.task[0]?.id || ''),
    [curr, load] = state(null),
    [edit, set] = state(null),
    [preview, show] = state(null),
    [dirty, mark] = state([]),
    [advanced, more] = state(false)
  const get = async () => {
    const c = await call('policy.get', { scope, task: scope === 'task' ? task : null })
    load(c)
    set(structuredClone(c.effective))
    show(null)
    mark([])
  }
  effect(() => {
    if (scope !== 'task' || task) run(get)
  }, [scope, task])
  if (!curr || !edit) return <p>正在回读运行参数…</p>
  const patch = (k, v) => {
    set({ ...edit, [k]: v })
    mark([...dirty, k])
    show(null)
  }
  const role = (k, part) => {
    set({ ...edit, roles: { ...edit.roles, [k]: { ...edit.roles[k], ...part } } })
    mark([...dirty, ...Object.keys(part).map((t) => 'roles.' + k + '.' + t)])
    show(null)
  }
  const payload = (reset = false) => {
    const changes: any = {}
    if (!reset)
      for (const k of dirty) {
        if (k.startsWith('roles.')) {
          let [_, r, prop] = k.split('.')
          changes.roles = changes.roles || {}
          changes.roles[r] = { ...changes.roles[r], [prop]: edit.roles[r][prop] }
        } else changes[k] = edit[k]
      }
    return {
      scope,
      task: scope === 'task' ? task : null,
      revision: curr.revision,
      changes,
      replace: reset,
    }
  }
  const inspect = async (reset = false) => {
    const body = payload(reset)
    const out = await call('policy.preview', body)
    show({ body, out })
  }
  const apply = async () => {
    await act(
      'review.request',
      { kind: 'policy', params: { ...preview.body, signature: preview.out.signature } },
      '策略已提交至 T3，批准后生效'
    )
    await get()
  }
  const inherited = (k, role = null) =>
    curr.layers
      .slice()
      .reverse()
      .find((x) => (role ? Object.hasOwn(x.saved.roles || {}, role) : Object.hasOwn(x.saved, k)))
      ?.scope || '内置'
  const fresh = curr.scope === scope && (scope !== 'task' || !!task)
  return (
    <>
      <Head title="运行参数" sub="先预览影响，再保存策略。已运行的任务不会因调低上限而强制退出。">
        <B icon="reload" onClick={() => run(get)}>
          重新载入
        </B>
        <Submit disabled={!fresh || !dirty.length} onClick={() => inspect()}>
          预览变更
        </Submit>
      </Head>
      <div className="between">
        <Switch
          value={scope}
          set={(k) => {
            if (k !== 'task' || task) change(k)
          }}
          items={[
            ['global', '全局'],
            ['project', '当前项目'],
            ...(s.task.length ? [['task', '指定任务']] : []),
          ]}
        />
        {scope === 'task' && (
          <Select
            value={task}
            set={select}
            options={s.task.map((t) => [t.id, t.name + ' #' + t.attempt])}
          />
        )}
        <Tag>已保存 · r{curr.revision}</Tag>
      </div>
      <div className="columns">
        <div className="stack">
          <Panel
            title="模型与派生"
            sub="每层指定唯一模型与思考强度。空值代表未设置。"
            action={
              <B tone="link" onClick={() => more(!advanced)}>
                {advanced ? '仅看三级' : '辅助角色'}
              </B>
            }
          >
            <div className="padded detailStack">
              <Note tone="warn">{curr.model_status}。未验证模型保持停用，不会自动改用其他模型。</Note>
              {roleKeys.slice(0, advanced ? 6 : 3).map((k, n) => {
                const x = edit.roles[k],
                  z = curr.effective.roles[k],
                  offers = curr.available[x.model] || ['minimal', 'low', 'medium', 'high', 'xhigh']
                return (
                  <div className="role" key={k}>
                    <div className="between">
                      <h3>{label(k)}</h3>
                      {n <= 1 ? (
                        <Check value={x.spawn} set={(spawn) => role(k, { spawn })}>
                          允许派生
                        </Check>
                      ) : (
                        <Tag>不可派生</Tag>
                      )}
                    </div>
                    <div className="roleGrid">
                      <FieldInput
                        title="唯一模型"
                        list="models"
                        placeholder="未配置"
                        value={x.model}
                        set={(model) => role(k, { model })}
                      />
                      <Select
                        title="思考强度"
                        value={x.effort}
                        set={(effort) => role(k, { effort })}
                        options={[['', '未设置'], ...offers]}
                      />
                      {n <= 1 ? (
                        <Num
                          title="直属并发"
                          max={200}
                          value={x.direct}
                          set={(direct) => role(k, { direct })}
                        />
                      ) : (
                        <Pair k="直属上限" v={0} />
                      )}
                    </div>
                    <small>
                      生效值　{z.model || '未设置'} / {z.effort || '未设置'} ·{' '}
                      {z.spawn ? '直属 ' + z.direct : '不可派生'} · 来源 {label(inherited('roles', k))}
                    </small>
                  </div>
                )
              })}
              <datalist id="models">
                {Object.keys(curr.available).map((m) => (
                  <option key={m} value={m} />
                ))}
              </datalist>
            </div>
          </Panel>
          {s.autonomous && <Note>CPU 使用{ s.platform==='windows'?' Windows ':' Ubuntu ' }全部可用核心。按主机负载调度，达到 80% 后新任务排队，不设项目或 Idea 槽位。</Note>}
          <Panel title="资源与授权边界" sub="子孙总量不含主 Agent。下级设置不能放宽上一级的约束。">
            <div className="padded detailStack">
              <div className="form3">
                {[
                  ['descendants', '子孙并发总上限', 0, 200],
                  ...(!s.autonomous ? [['cpu', 'CPU 并行任务', 1, 8]] : []),
                  ['grace', '交互宽限（秒）', 10, 3600],
                ].map(([k, title, min, max]) => (
                  <Num
                    key={k}
                    title={title}
                    value={edit[k]}
                    set={(v) => patch(k, v)}
                    min={min}
                    max={max}
                    hint={'生效 ' + curr.effective[k] + ' · ' + label(inherited(k))}
                  />
                ))}
              </div>
              <div className="row wrap">
                <Check value={edit.competitive} set={(v) => patch('competitive', v)}>
                  允许竞争探索
                </Check>
                <Check value={edit.backfill} set={(v) => patch('backfill', v)}>
                  请求 GPU 补位
                </Check>
              </div>
              <div className="form2">
                <Num
                  title="单项训练阈值（GPU 小时）"
                  step="any"
                  value={edit.max_gpu_hours}
                  set={(v) => patch('max_gpu_hours', v)}
                  hint="空值按成本未知处理。Idea 测算额度在「算力与调度」调整"
                />
                <Num
                  title="显存阈值（MiB）"
                  value={edit.max_memory_mib}
                  set={(v) => patch('max_memory_mib', v)}
                  hint="不替代轮次与设备授权"
                />
              </div>
              <Note>
                当前只执行授权的 CPU 作业。GPU
                预算可以预先登记，设备准入与共享额度验证通过前不会开启自动训练。
              </Note>
              <div className="actions">
                <Submit disabled={!fresh || !dirty.length} onClick={() => inspect()}>
                  预览变更
                </Submit>
                <Submit tone="" onClick={() => inspect(true)}>
                  预览恢复继承
                </Submit>
              </div>
            </div>
          </Panel>
        </div>
        <div className="stack">
          <Panel title="变更影响">
            <div className="padded detailStack">
              {preview ? (
                <>
                  <Pair k="影响任务" v={preview.out.affected.length + ' 个'} />
                  <Data title="任务列表" data={preview.out.affected} />
                  {Object.keys(preview.out.after)
                    .filter((k) => fmt(preview.out.before[k]) !== fmt(preview.out.after[k]))
                    .map((k) => (
                      <Data
                        key={k}
                        title={k}
                        open
                        data={{ 原值: preview.out.before[k], 新值: preview.out.after[k] }}
                      />
                    ))}
                  {preview.out.blocked.map((t) => (
                    <Note key={t} tone="warn">
                      {t}
                    </Note>
                  ))}
                  <Data title="将保存的值" data={preview.out.saved} />
                  <Submit onClick={apply}>提交 T3 审批 · r{curr.revision + 1}</Submit>
                </>
              ) : (
                <p>编辑后点击预览，核对旧值、新值、上限和受影响的任务。</p>
              )}
              <p>{curr.boundary}</p>
            </div>
          </Panel>
          <Panel title="服务端回读">
            <div className="padded detailStack">
              <Pair k="配置层级" v={label(curr.scope)} />
              <Pair k="硬请求上限" v="15 路" />
              <Pair k="共享范围" v="仅本系统可观测" />
              <Data title="已保存的覆盖值" data={curr.saved} />
              <Data title="当前层生效值" data={curr.effective} />
              <Data title="继承链" data={curr.layers} />
            </div>
          </Panel>
        </div>
      </div>
    </>
  )
}
function Reports() {
  const { s, p, open, run, call, act, confirm } = ui(),
    [page, set] = state('reports')
  return (
    <>
      <Head title="批次与报告" sub="按事件序号生成事实清单。未测量的资源值保留为未知。">
        <B icon="moon" onClick={() => open(<Batch />)}>
          授权样例批次
        </B>
        <Submit
          icon="report"
          onClick={() => act('report.save', {}, '已保存阶段报告', (r) => open(<ReportView r={r} />))}
        >
          生成报告
        </Submit>
      </Head>
      <Switch
        items={[
          ['reports', '批次与报告'],
          ['trace', '执行轨迹'],
          ['manager', '科研总管'],
        ]}
        value={page}
        set={set}
      />
      {page === 'reports' ? (
        <div className="columns">
          <div className="stack">
            <Panel title="已授权批次">
              {s.batch
                .slice()
                .reverse()
                .map((b) => (
                  <div className="padded detailStack separated" key={b.id}>
                    <div className="between">
                      <h3>
                        {date(b.created, true)} · {b.tasks.length} 个任务
                      </h3>
                      <Tag s={b.status} />
                    </div>
                    <p>
                      至 {date(b.expires, true)} · {b.seconds_budget} 秒 · {b.timezone}
                    </p>
                    <p>{b.reason || '按限定范围运行中'}</p>
                    <Tasks rows={s.task.filter((t) => b.tasks.includes(t.id))} />
                    {b.status === 'active' && (
                      <div className="actions">
                        <Submit
                          onClick={() =>
                            act('report.save', { batch: b.id }, '阶段报告已保存', (r) =>
                              open(<ReportView r={r} />)
                            )
                          }
                        >
                          保存阶段报告
                        </Submit>
                        <B
                          tone="dangerSoft"
                          onClick={() =>
                            confirm(
                              '撤销批次',
                              '禁止派发并停止批次中的受管任务，当前现场将保留。',
                              () => act('batch.revoke', { id: b.id, revision: b.revision }),
                              '撤销批次',
                              true
                            )
                          }
                        >
                          撤销
                        </B>
                      </div>
                    )}
                  </div>
                ))}
              {!s.batch.length && (
                <Empty
                  icon="moon"
                  title="尚无授权批次"
                  sub="夜间模式默认关闭。只有已选择的合成 CPU 候选可参与隔离演练。"
                />
              )}
            </Panel>
            <Panel title="报告归档">
              <div className="list">
                {s.report
                  .slice()
                  .reverse()
                  .map((r) => (
                    <button
                      key={r.id}
                      onClick={() =>
                        run(async () => open(<ReportView r={await call('report.get', { id: r.id })} />))
                      }
                    >
                      <Icon name="report" />
                      <div className="grow">
                        <b>
                          {r.final ? '批次结报' : '阶段报告'} · 截至 #{r.cutoff}
                        </b>
                        <p>{date(r.created, true)}</p>
                      </div>
                      <Icon name="right" />
                    </button>
                  ))}
              </div>
              {!s.report.length && <Empty title="尚未生成报告" icon="report" />}
            </Panel>
          </div>
          <Panel title="研究交接包" sub="包含原文、约束、提交、证据与待处理事项。">
            <div className="list">
              {s.idea.map((i) => (
                <a href={exportLink(p.id, i.id)} key={i.id}>
                  <code>I{i.number}</code>
                  <span className="grow">{i.name}</span>
                  <Icon name="download" />
                </a>
              ))}
            </div>
          </Panel>
        </div>
      ) : page === 'trace' ? (
        <Trace />
      ) : (
        <Manager />
      )}
    </>
  )
}
function Manager() {
  const { s, open, choose, run } = ui()
  return (
    <Panel title="科研总管 · 项目概况" sub="本地事实汇总。模型未接通时不能自动对话或替你做决定。">
      <div className="list">
        {s.projects.map((x) => (
          <button key={x.id} onClick={() => run(() => choose(x.id))}>
            <Icon name="folder" />
            <div className="grow">
              <b>{x.name}</b>
              <p>{x.goal}</p>
            </div>
            <span>
              {x.ideas} 项想法 · {x.pending} 项待审 · {x.works} 份可运行工程
            </span>
            <Icon name="right" />
          </button>
        ))}
      </div>
    </Panel>
  )
}
function ReportView({ r }: any) {
  const { p } = ui(),
    f = r.facts
  return (
    <Dialog
      wide
      title={f.title + ' · ' + (f.final ? '批次结报' : '阶段报告')}
      sub={
        '截至事件 #' +
        f.cutoff +
        ' · ' +
        new Date(f.generated).toLocaleString('zh-CN', { timeZone: f.timezone || 'UTC', hour12: false }) +
        ' ' +
        (f.timezone || 'UTC')
      }
      actions={
        r.id && (
          <a className="button primary" href={exportLink(p.id, r.id)}>
            <Icon name="download" />
            下载 Markdown
          </a>
        )
      }
    >
      <Note>
        {f.demo ? '合成样例 · ' : ''}
        {f.reason}。{f.notes}
      </Note>
      <div className="form2">
        <Pair k="峰值内存" v={f.peak_kib ? f.peak_kib + ' KiB' : '未知'} />
        <Pair k="GPU 峰值" v={f.gpu_peak_mib || '未知'} />
        <Pair k="累计作业耗时" v={f.elapsed_sum != null ? f.elapsed_sum + ' 秒' : '未知'} />
        <Pair k="修复重试" v={f.retries ?? '未知'} />
      </div>
      <div className="tags">
        {Object.entries(f.counts || {}).map(([key, n]) => (
          <Tag key={key} s={key}>
            {label(key)} {String(n)}
          </Tag>
        ))}
      </div>
      <h3>运行事实 · {f.facts.length}</h3>
      {f.facts.map((x) => (
        <div className="source" key={x.id}>
          <div className="between">
            <b>
              {x.name} · #{x.attempt}
            </b>
            <Tag s={x.status} />
          </div>
          <p>{x.reason}</p>
          <Pair k="结果" v={<code>{JSON.stringify(x.metrics || {})}</code>} />
          {x.comparison && (
            <Pair
              k={'相对同轮尝试 #' + x.comparison.attempt + ' 的差值'}
              v={<code>{JSON.stringify(x.comparison.difference)}</code>}
            />
          )}
          <Data title={'证据 · ' + short(x.commit)} data={x} />
        </div>
      ))}
      <Data title={'待审与待问 · ' + f.pending.length} data={f.pending} />
      <Data title="成果回执" data={f.works} />
      <Data title="研究结论与依据" data={f.conclusions} />
    </Dialog>
  )
}
function Batch() {
  const { s, p, act, call } = ui(),
    [f, set, b] = useForm({
      tasks: [],
      seconds_budget: null,
      deadline: '',
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
      on_stop: 'save_cancel',
      retries: 0,
    }),
    [preview, show] = state(null)
  const jobs = s.task.filter((t) => t.status === 'queued' && t.device === 'cpu')
  const params = () => ({
    tasks: f.tasks,
    expires: new Date(f.deadline).getTime() / 1000,
    timezone: f.timezone,
    retries: 0,
    on_stop: f.on_stop,
    seconds_budget: f.seconds_budget,
  })
  return (
    <Dialog
      title="授权限定批次"
      sub="只运行已批准且被明确选中的合成 CPU 任务。"
      actions={
        !preview ? (
          <Submit
            disabled={!p.fixture || !f.tasks.length || !f.deadline || !f.seconds_budget}
            onClick={async () => show(await call('batch.preview', params()))}
          >
            预览范围
          </Submit>
        ) : (
          <>
            <B onClick={() => show(null)}>返回修改</B>
            <Submit
              onClick={() =>
                act(
                  'review.request',
                  { kind: 'batch', params: { ...params(), signature: preview.signature } },
                  '已向 T3 提交限定批次'
                )
              }
            >
              提交 T3 审批
            </Submit>
          </>
        )
      }
    >
      <Note tone="warn">
        真实无人值守任务、GPU 与模型调用保持关闭。批准后关闭浏览器也会继续运行。请保持服务和 WSL 在线。
      </Note>
      {!preview ? (
        <>
          <Groups
            items={jobs.map((t) => [
              t.id,
              t.name + ' #' + t.attempt + ' · ' + t.timeout + ' 秒 · ' + JSON.stringify(t.config),
            ])}
            values={f.tasks}
            set={(v) => set('tasks', v)}
          />
          {!jobs.length && <p>当前没有排队任务。可在未开启交互授权时，将已批准的轮次加入队列。</p>}
          <FieldInput title="截止时间（本机时间）" type="datetime-local" {...b('deadline')} />
          <FieldInput title="报告时区" {...b('timezone')} />
          <Num title="总时长预算（秒）" min={1} max={43200} {...b('seconds_budget')} />
          <Pair k="到期或撤销" v="立即禁止新工作，保存诊断并停止" />
          <Pair k="重试" v="0 次，不追加轮次" />
        </>
      ) : (
        <>
          <Pair k="任务数" v={preview.max_jobs} />
          <Pair k="截止" v={date(preview.expires, true)} />
          <Pair k="预算" v={preview.seconds_budget + ' 秒'} />
          <Data title="完整授权清单" data={preview} open />
        </>
      )}
    </Dialog>
  )
}
function Trace() {
  const { call, run, open, s } = ui(),
    [f, set, b] = useForm({ q: '', target: '', topic: '', since: '', until: '' }),
    [result, show] = state(null)
  const load = async (cursor = 0) => {
    const data = await call('trace.search', {
      ...f,
      since: f.since ? new Date(f.since).toISOString() : '',
      until: f.until ? new Date(f.until).toISOString() : '',
      cursor,
      limit: 24,
    })
    show(data)
  }
  effect(() => {
    run(() => load())
  }, [])
  return (
    <Panel title="检索可见轨迹" sub="默认按片段读取，不采集隐藏思考过程。">
      <div className="padded detailStack">
        <div className="form3">
          <FieldInput title="关键词" {...b('q')} />
          <FieldInput title="对象 ID" {...b('target')} />
          <FieldInput title="事件类型" {...b('topic')} placeholder="experiment.finished" />
        </div>
        <div className="form2">
          <FieldInput title="开始" type="datetime-local" {...b('since')} />
          <FieldInput title="截止" type="datetime-local" {...b('until')} />
        </div>
        <div className="row">
          <Submit icon="search" onClick={() => load()}>
            检索
          </Submit>
          {result && (
            <small>
              截至 #{result.cutoff} · 剩余 {result.remaining} 条
            </small>
          )}
        </div>
        {result && (
          <div className="list">
            {result.items.map((x) => (
              <button key={x.seq} onClick={() => open(<Detail title={'事件 #' + x.seq} data={x} />)}>
                <code>#{x.seq}</code>
                <div className="grow">
                  <b>{label(x.topic)}</b>
                  <p>{x.title || x.name || x.reason || x.target}</p>
                </div>
                <time>{date(x.created, true)}</time>
                <Icon name="right" />
              </button>
            ))}
          </div>
        )}
        {result?.remaining > 0 && (
          <Submit tone="" onClick={() => load(result.next)}>
            读取下一页
          </Submit>
        )}
      </div>
    </Panel>
  )
}
ReactDOM.createRoot(document.getElementById('root')).render(<App />)
