function Control() {
  const { p, s, act, confirm } = ui(),
    on = s.my_control > s.now,
    batch = s.batch.some((b) => b.status === 'active')
  const ask = (scope) =>
    confirm(
      scope === 'pause' ? '暂停新派发' : scope === 'resume' ? '恢复项目' : '停止当前项目',
      scope === 'pause'
        ? s.autonomous ? '暂停派发、受管 CPU 执行与新模型唤起。' : '已运行任务继续，暂停接收新的执行任务。'
        : scope === 'resume'
          ? '允许项目重新排队。已取消的任务不会重启。'
          : '停止派发，撤销访问授权并通知本项目的受管进程退出。',
      () => act('run.stop', { scope, revision: p.revision }, '已更新项目控制状态'),
      scope === 'pause' ? '暂停派发' : scope === 'resume' ? '恢复' : '停止',
      scope === 'project'
    )
  return (
    <div className="actions">
      <B icon={p.paused ? 'play' : 'pause'} onClick={() => ask(p.paused ? 'resume' : 'pause')}>
        {p.paused ? '恢复项目' : '暂停派发'}
      </B>
      {!p.stopped && <Tool icon="stop" title="停止项目" onClick={() => ask('project')} />}
      {!s.autonomous && !p.stopped && !batch && (
        <Submit
          tone={on ? 'soft' : 'primary'}
          icon={on ? 'check' : 'play'}
          onClick={() =>
            on
              ? act('control.end', {}, '已结束当前交互授权')
              : act('review.request', { kind: 'control' }, '已提交至 T3，请确认授权范围')
          }
        >
          {on ? '结束交互' : '申请交互运行'}
        </Submit>
      )}
    </div>
  )
}
function Metric({ icon, title, value, unit, desc, tone = '', onClick }: any) {
  return (
    <button className={'metric ' + tone} onClick={onClick}>
      <div>
        <Icon name={icon} />
        {title}
      </div>
      <strong>
        {value}
        {unit && <small>{unit}</small>}
      </strong>
      <p>{desc}</p>
    </button>
  )
}
function InfoGPU() {
  const { s, open } = ui(),
    gpu = s.health.gpu,
    stale = !s.health.updated || Date.now() / 1000 - s.health.updated > 45
  return (
    <Panel
      title="计算资源"
      action={<Tool icon="info" title="能力说明" onClick={() => open(<SystemHealth />)} />}
    >
      <div className="res">
        <div className="row">
          <Icon name="chip" />
          <b>{gpu?.name || '暂无设备读数'}</b>
        </div>
        {gpu && (
          <>
            <div className="progress">
              <i style={{ width: (100 * (gpu.total - gpu.free)) / gpu.total + '%' }} />
            </div>
            <div className="between caption">
              <span>{stale ? '读数可能已过期' : '全设备显存占用'}</span>
              <span>
                {((gpu.total - gpu.free) / 1024).toFixed(1)} / {(gpu.total / 1024).toFixed(1)} GiB
              </span>
            </div>
          </>
        )}
        <div className="resourceLine">
          <StatusLine value={s.resources.active + ' / 15'} label="受控 API 在途" good={false} />
          <p>局部计数，全局未知</p>
        </div>
        <StatusLine value={s.validation_policy?.gpu_live ? "已启用" : "关闭"} label="GPU 自动训练" good={s.validation_policy?.gpu_live} />
        <p>{s.validation_policy?.gpu_live ? (s.validation_policy.gpu_sharing ? "轻量推理和评估可共享，训练独占" : "单卡排队") : "未核实受管设备或运行环境"}</p>
      </div>
    </Panel>
  )
}
function Home() {
  const { s, p, open, go, act, confirm, run, call } = ui(),
    running = s.task.filter(active),
    waiting = s.decision.filter(pending),
    batch = s.batch.find((b) => b.status === 'active')
  const c = s.idea.filter((i) => i.status === 'active').length
  return (
    <>
      <div className="overline">
        <span className={'led ' + (!p.paused && (s.autonomous || batch || s.control_until > s.now) ? 'ok' : '')} />
        {p.stopped
          ? '项目已停止'
          : p.paused
            ? '已暂停派发'
            : batch
              ? '已授权批次'
              : s.control_until > s.now
                ? '交互授权中'
                : s.autonomous ? '方向内自主验证' : '交互模式 · 等待授权'}
        {p.fixture && <Tag tone="amber">合成样例</Tag>}
      </div>
      <Head title={p.name} sub={p.goal}>
        <Control />
      </Head>
      <div className="metrics">
        <Metric
          icon="bulb"
          title="研究想法"
          value={s.idea.length}
          desc={c + ' 个已激活 · ' + s.variant.length + ' 种方案'}
          onClick={() => go('graph')}
        />
        <Metric
          icon="run"
          title="执行中"
          value={running.length}
          desc={
            s.task.filter((t) => t.status === 'queued').length +
            ' 个排队 · ' +
            s.task.filter((t) => t.status === 'succeeded').length +
            ' 个已完成'
          }
          onClick={() => go('run')}
        />
        <Metric
          icon="inbox"
          tone="orange"
          title="等待决策"
          value={waiting.length}
          desc={
            waiting.filter((x) => x.type !== 'question').length +
            ' 项审批 · ' +
            waiting.filter((x) => x.type === 'question').length +
            ' 个问题'
          }
          onClick={() => go('inbox')}
        />
        <Metric
          icon="work"
          title="可运行工程"
          value={s.work.filter((w) => w.status === 'runnable').length}
          unit={'/ ' + s.work.length}
          desc={s.work.filter((w) => w.status === 'planned').length + ' 份计划待集成'}
          onClick={() => go('work')}
        />
      </div>
      {s.autonomous && <Panel title="自主验证" sub="方向和硬性要求由你决定。阶段、核验、重选和修复重跑自动调度。"
        action={<B onClick={()=>act('run.stop',{scope:'pause_all'},'已暂停所有项目')}>全局暂停</B>}>
        <div className="padded detailStack">
          {(s.validation_policy.load?.scopes || []).map(x=><Pair key={x.scope} k={x.scope} v={'CPU '+x.cpu+'%　内存 '+x.memory+'%　·　各限 80%'} />)}
          {!s.validation_policy.load && <Note>正在等待主机负载采样，暂停新派发</Note>}
          <Pair k="CPU 并发" v={(s.platform==="windows"?"Windows · ":"Ubuntu · ") + (s.validation_policy.cpu_runtime || "系统环境") + " · 全部可用核心，达到 80% 后新任务排队"} />
          <Pair k="资源规则" v="CPU 单次最长 2 小时 · 每 Idea 共 8 GPU 小时 · API 费用不限额" />
          <Pair k="显卡执行" v={s.validation_policy.gpu_live ? s.validation_policy.gpu_name+" · 训练、微调和续训独占" : s.validation_policy.gpu_missing.join("、")} />
          {s.validation_policy.gpu_sharing && <Pair k="推理与评估" v={'每项 ≤ '+s.validation_policy.gpu_sharing.max_mib/1024+' GiB，最多 '+s.validation_policy.gpu_sharing.max_jobs+' 项并发 · 同一 Idea 重叠时间只扣一次'} />}
          {s.gpu_job.filter(j=>!j.simulated && j.status!=="closed").map(j=>
            <Pair key={j.id} k={lookup(s.idea,j.idea)} v={(j.mode==="shared"?"共享":"独占")+(j.memory_mib?" · 申报 "+j.memory_mib+" MiB":"")+" · "+(j.status==="releasing"?"正在核实显卡释放":"运行 "+j.charged+" 秒 · "+(j.deadline?"最晚 "+date(j.deadline):"准备启动"))} />)}
          {!!s.notifications.length && <h3>通知 · 无需审批</h3>}
          {[...s.notifications].sort((a,b)=>b.at.localeCompare(a.at)).slice(0,6).map(n=><Pair key={n.id} k={lookup(s.idea,n.idea)||'项目'} v={n.message} />)}
          <Data title="阶段记录、预算变更与交付" data={[...s.validation,...s.allocation,...s.notifications]} />
        </div>
      </Panel>}
      <ResearchBar />
      <DesktopConversations />
      <div className="columns">
        <div className="stack">
          <Panel
            title="想法演化"
            sub={s.idea.length ? '按方向查看分支与继承关系' : '建立第一个可追溯的研究节点'}
            action={
              <div className="row">
                <B icon="plus" onClick={() => open(<IdeaForm />)}>
                  新想法
                </B>
                <Tool title="查看全部演化" icon="arrow" onClick={() => go('graph')} />
              </div>
            }
          >
            {s.idea.length ? (
              <Tree compact ideas={s.idea} />
            ) : (
              <Empty title="还没有研究想法" sub="记录多段原文、偏好与不可变更的条件。" icon="graph">
                <B tone="primary" icon="plus" onClick={() => open(<IdeaForm />)}>
                  提出想法
                </B>
              </Empty>
            )}
          </Panel>
          <Panel
            title="最近动态"
            action={
              <B tone="link" onClick={() => go('report')}>
                检索轨迹 <Icon name="right" size={14} />
              </B>
            }
          >
            <div className="timeline">
              {s.events.slice(0, 6).map((ev) => (
                <button
                  key={ev.seq}
                  onClick={() => open(<Detail title={'事件 #' + ev.seq} data={ev} />)}
                >
                  <i />
                  <strong>{label(ev.topic)}</strong>
                  <span>
                    {ev.name ||
                      ev.title ||
                      ev.reason ||
                      (ev.status && label(ev.status)) ||
                      short(ev.commit || ev.target)}
                  </span>
                  <time>{date(ev.created)}</time>
                </button>
              ))}
            </div>
          </Panel>
        </div>
        <div className="stack">
          <Panel
            title="待审进度"
            action={
              <B tone="link" onClick={() => go('inbox')}>
                查看全部 <Icon name="right" size={14} />
              </B>
            }
          >
            {waiting.length ? (
              <div className="todos">
                {waiting.slice(0, 4).map((d) => (
                  <button key={d.id} onClick={() => open(<Decide d={d} />)}>
                    <div className="between">
                      <Tag tone="amber">{label(d.type)}</Tag>
                      <Icon name="right" size={15} />
                    </div>
                    <b>{d.title}</b>
                    <small>
                      {d.type === 'inherit'
                        ? d.details.parents.length + ' 个来源需确认范围'
                        : d.details.device
                          ? d.details.device.toUpperCase() + ' · 最多 ' + d.details.max_count + ' 组参数'
                          : date(d.created)}
                    </small>
                  </button>
                ))}
              </div>
            ) : (
              <Empty icon="check" title="没有待处理事项" />
            )}
          </Panel>
          <Panel
            title="研究起点"
            action={
              <B
                tone="link"
                onClick={() =>
                  run(async () =>
                    open(<Detail title="原版完整性与来源清单" data={await call('project.origin')} />)
                  )
                }
              >
                核对来源
              </B>
            }
          >
            <div className="padded">
              <Pair k="原版 O" v={p.original ? <Stamp commit={p.original} /> : '未设置'} />
              <Pair k="复现" v={<Tag s={p.reproduction} />} />
              {p.paper && <p className="blockText">{p.paper}</p>}
              {p.original && ['skipped', 'not_started', 'blocked'].includes(p.reproduction) && (
                <div className="actions">
                  <B
                    onClick={() =>
                      confirm(
                        '准备复现分支',
                        '从只读原版另建方案。完成准备后按当前规则调度实验。',
                        () =>
                          act(
                            'reproduction.set',
                            { revision: p.revision, status: 'prepare' },
                            '已有独立复现分支',
                            () => go('graph')
                          )
                      )
                    }
                  >
                    准备复现
                  </B>
                  {p.reproduction !== 'skipped' && (
                    <Submit
                      tone="link"
                      onClick={() =>
                        act('reproduction.set', { revision: p.revision, status: 'skipped' })
                      }
                    >
                      跳过
                    </Submit>
                  )}
                </div>
              )}
              {p.replication_result && <Data title="复现回执" data={p.replication_result} />}
            </div>
          </Panel>
          <InfoGPU />
        </div>
      </div>
    </>
  )
}
function Tree({ ideas, compact = false, select = null, selected = '' }: any) {
  const { s, p, go } = ui()
  const [collapsed, collapse] = state([])
  const directions = Array.from(new Set<string>(ideas.map((i) => i.direction)))
  const n = compact ? 232 : 235,
    step = compact ? 74 : 88
  const locations = new Map()
  const heads = [],
    shown = []
  let y = 24
  const level = new Map<string, number>(s.idea.map((x) => [x.id, 0]))
  const edges = [...s.edges]
  s.decision
    .filter((d) => d.type === 'inherit' && pending(d))
    .forEach((d) =>
      d.details.parents.forEach((a) => edges.push({ parent: a.idea, child: d.subject, pending: true }))
    )
  // 按完整继承关系计算层级。筛选与折叠仅影响显示，不改变父项。
  const parents = new Map<string, typeof edges>()
  const descendants = new Map<string, string[]>()
  const degree = new Map(level)
  for (const edge of edges) {
    if (!level.has(edge.parent) || !level.has(edge.child)) continue
    if (!parents.has(edge.child)) parents.set(edge.child, [])
    parents.get(edge.child).push(edge)
    if (!descendants.has(edge.parent)) descendants.set(edge.parent, [])
    descendants.get(edge.parent).push(edge.child)
    degree.set(edge.child, degree.get(edge.child) + 1)
  }
  const roots = Array.from(level.keys()).filter((key) => degree.get(key) === 0)
  for (let head = 0; head < roots.length; head++) {
    const key = roots[head]
    for (const child of descendants.get(key) || []) {
      level.set(child, Math.max(level.get(child), level.get(key) + 1))
      degree.set(child, degree.get(child) - 1)
      if (degree.get(child) === 0) roots.push(child)
    }
  }
  const max = Math.max(0, ...ideas.map((x) => level.get(x.id)))
  const start = compact ? 124 : 136
  for (const dir of directions) {
    const list = ideas.filter((i) => i.direction === dir),
      hide = collapsed.includes(dir)
    heads.push({ dir, y, hide, len: list.length })
    y += 27
    if (!hide) {
      const used = new Map()
      for (const i of list) {
        let l = level.get(i.id),
          offset = used.get(l) || 0
        used.set(l, offset + 1)
        locations.set(i.id, { x: start + l * n, y: y + step * offset })
        shown.push(i)
      }
      y += Math.max(1, ...Array.from(used.values())) * step
    }
    y += 8
  }
  const total = y + 10,
    width = start + n * (max + 1) + 6
  const startY = total / 2
  const join = (x1, y1, x2, y2) => {
    let c = (x1 + x2) / 2
    return 'M' + x1 + ' ' + y1 + ' C ' + c + ' ' + y1 + ' ' + c + ' ' + y2 + ' ' + x2 + ' ' + y2
  }
  const goTo = (i) => (select ? select(i.id) : go('graph', i.id))
  return (
    <>
      <div className={'treeView ' + (compact ? 'compact' : '')}>
        <div className="treeInner" style={{ height: total, minWidth: width }}>
          <svg width={width} height={total} className="links">
            {shown.map((i) => {
              const b = locations.get(i.id)
              const allParents = parents.get(i.id) || []
              const from = allParents.filter((e) => locations.has(e.parent))
              if (!allParents.length)
                return <path key={'o' + i.id} d={join(start - 49, startY, b.x, b.y + 29)} />
              return from.map((e) => {
                let a = locations.get(e.parent)
                return (
                  <path
                    key={i.id + e.parent}
                    d={join(a.x + n - 32, a.y + 29, b.x, b.y + 29)}
                    className={e.pending ? 'pending' : e.take.includes('code') ? 'code' : 'insight'}
                  />
                )
              })
            })}
          </svg>
          <div className="rootNode" style={{ top: startY - 27, left: 14, width: start - 58 }}>
            <Icon name="layers" />
            <b>{p.original ? '原版 O' : '起点'}</b>
          </div>
          {heads.map((h) => (
            <button
              key={h.dir}
              className="dir"
              style={{ left: start, top: h.y }}
              onClick={() =>
                collapse(h.hide ? collapsed.filter((x) => x !== h.dir) : [...collapsed, h.dir])
              }
            >
              <Icon name={h.hide ? 'right' : 'down'} size={12} />
              {h.dir} <small>{h.len}</small>
            </button>
          ))}
          {shown.map((i) => {
            let loc = locations.get(i.id),
              v = s.variant.filter((x) => x.idea === i.id).length
            return (
              <button
                key={i.id}
                title={i.name}
                style={{ left: loc.x, top: loc.y, width: n - 32 }}
                className={
                  'node ' +
                  (i.status === 'pending' ? 'waiting ' : '') +
                  (selected === i.id ? 'picked' : '')
                }
                onClick={() => goTo(i)}
              >
                <span>
                  <code>I{i.number}</code>
                  <strong>{i.name}</strong>
                </span>
                <small>
                  <i
                    className={
                      'led ' + (i.status === 'active' ? 'ok' : i.status === 'pending' ? 'warn' : '')
                    }
                  />
                  {label(i.status)}
                  {v ? ' · ' + v + ' 个方案' : ''}
                </small>
              </button>
            )
          })}
        </div>
      </div>
      <div className="legend">
        <span>
          <i />
          派生
        </span>
        <span>
          <i className="dash" />
          待审批
        </span>
        <span>
          <i className="greenLine" />
          继承代码
        </span>
        <span>
          <i className="blueLine" />
          继承资料
        </span>
      </div>
    </>
  )
}
