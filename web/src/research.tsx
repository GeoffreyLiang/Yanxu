// T3 是唯一的人工决定入口。看板只跟踪申请和撤销。
function T3Entry({ compact = false, renew = false }: any) {
  const { s, notify } = ui()
  const [loading, change] = state(false)
  const visit = async () => {
    const tab = window.open('about:blank', '_blank')
    if (!tab) {
      notify('请允许本机页面打开 T3 窗口')
      return
    }
    tab.opener = null
    const url = s.t3.url
    const mark = 'research-approved-' + url
    try {
      change(true)
      if (!url) throw Error('请先启动研序专用 T3 环境')
      if (!renew && localStorage.getItem(mark)) {
        tab.location.replace(url)
        return
      }
      const result = await request('/api/t3/entry', {})
      const entry = new URL(result.entry)
      if (entry.origin !== new URL(url).origin || entry.pathname !== '/workflows')
        throw Error('配对地址与预期环境不同')
      tab.location.replace(result.entry)
      localStorage.setItem(mark, 'paired')
      notify('已打开 T3 · Needs you')
    } catch (err) {
      tab.close()
      notify(err.message)
    } finally {
      change(false)
    }
  }
  return (
    <B
      tone={compact ? '' : 'primary'}
      icon="link"
      disabled={loading}
      onClick={visit}
      title={s.t3.reason}
      className={compact ? 'button yxEntry' : 'button ' + (renew ? '' : 'primary')}
    >
      {loading ? '连接中…' : renew ? '重新配对网页' : compact ? 'T3 Code' : '打开 T3 待审'}
    </B>
  )
}
function desktopThread(s, idea) {
  const desktop = s.t3.desktop
  if (!desktop) return {}
  const history = s.binding.filter((b) => (b.idea || null) === (idea?.id || null))
  const b = history.find((b) => b.active && b.mode === 't3')
  if (!b) {
    if (history.length) return { reason: '待重新关联' }
    if (
      s.decision.some((d) => d.type === 'link' && pending(d) && (d.idea || null) === (idea?.id || null))
    )
      return { reason: '关联待确认' }
    if (idea?.status === 'pending') return { reason: '提案待审' }
    if (
      idea &&
      (['archived', 'shelved'].includes(idea.status) ||
        (idea.status === 'draft' &&
          (idea.origin !== 'human' || s.decision.some((d) => d.idea === idea.id && d.details?.new))))
    )
      return { reason: '激活后创建' }
    if (s.project.paused || s.project.stopped) return { reason: '项目已暂停' }
    return { reason: desktop.error ? '待同步' : '正在创建会话' }
  }
  if (desktop.missing.includes(b.thread) || (b.desktop && b.desktop.environment !== desktop.environment))
    return { reason: '请核对原会话' }
  const href =
    't3code://threads/' + encodeURIComponent(desktop.environment) + '/' + encodeURIComponent(b.thread)
  return { href }
}
function DesktopLink({ idea = null, label = '在桌面 T3 对话' }: any) {
  const { s } = ui()
  const { href, reason } = desktopThread(s, idea)
  if (!s.t3.desktop) return null
  return href ? (
    <a className="button soft yxOpen" href={href}>
      <Icon name="chat" size={16} />
      {label}
    </a>
  ) : (
    <small>{reason}</small>
  )
}
function DesktopConversations() {
  const { s, open } = ui()
  const desktop = s.t3.desktop
  if (!desktop) return null
  const items = s.idea.filter((i) => i.status !== 'archived')
  return (
    <Panel
      kind="yxConversations"
      title="科研对话"
      sub="在 T3 桌面端打开，创建会话不会发送消息或启动实验。"
      action={<DesktopLink label="与科研总管对话" />}
    >
      {desktop.error && <Note tone="warn">{desktop.error}</Note>}
      {desktop.workspace && <div className="padded">
        <div className="between"><b>Windows 项目工作区</b><Copy text={desktop.workspace} /></div>
        <Code data={desktop.workspace} />
        <small>总管和各 Idea 使用独立子目录。已迁移会话的文字记录在对应目录的「历史对话.md」。</small>
      </div>}
      {!desktop.paired && <Note>尚未核实桌面审批身份。可使用已配对的网页或手机审批。</Note>}
      {items.length ? (
        <div className="yxThreads">
          {items.map((i) => {
            const { href, reason } = desktopThread(s, i)
            const content = (
              <>
                <span>
                  <small>
                    Idea {String(i.number).padStart(2, '0')} · {label(i.status)}
                  </small>
                  <b>{i.name}</b>
                </span>
                <Icon name={href ? 'openThread' : 'link'} size={17} />
              </>
            )
            return href ? (
              <a
                key={i.id}
                href={href}
                title={'与主 Agent 对话 · ' + i.name}
                aria-label={'在 T3 打开 ' + i.name}
              >
                {content}
              </a>
            ) : (
              <button key={i.id} onClick={() => open(<Connect i={i} />)}>
                <span>
                  <small>{reason}</small>
                  <b>{i.name}</b>
                </span>
                <Icon name="link" size={17} />
              </button>
            )
          })}
        </div>
      ) : (
        <p className="yxStart">新建想法后，对应的主 Agent 会话将出现在这里。</p>
      )}
    </Panel>
  )
}
function ResearchBar() {
  const { s, go } = ui()
  const n = s.decision.filter(pending).length
  const queued = s.delivery.filter((x) => x.status === 'queued').length
  const sent = s.delivery.filter((x) => x.status === 'sent').length
  return (
    <section className="yxBar">
      <span className="yxIcon">
        <Icon name="layers" size={22} />
      </span>
      <div>
        <b>研序 × T3 Code</b>
        <small>
          {s.t3.online ? (s.t3.desktop?.paired ? '桌面端已配对' : '网页已连接') : s.t3.reason}
        </small>
      </div>
      <div className="yxMeta">
        <b>
          {sent} 项已送达{queued ? ' · ' + queued + ' 项等待同步' : ''}
        </b>
        <small>{n ? '待审期间不启动相关实验' : '审批与答复统一保留在决策记录'}</small>
      </div>
      <B icon="chip" onClick={() => go('chip')}>
        算力明细
      </B>
      <T3Entry />
    </section>
  )
}
const deliveryLabels = {
  queued: '等待投递',
  sent: '已送达 T3',
  closed: '已完成',
  failed: '需复查',
  expired: '已到期',
  superseded: '已重新投递',
  withdraw: '撤回中',
  blocked: '派发受限',
  unknown: '需核对',
  sending: '唤起中',
  delivered: '已回读',
  cancelled: '已取消',
}
function Inbox() {
  const { s, p, open } = ui()
  const [tab, swap] = state('pending')
  const [search, searchFor] = state('')
  const list = s.decision
    .slice()
    .reverse()
    .filter(
      (d) =>
        (tab === 'all' || (tab === 'pending') === pending(d)) &&
        [d.title, label(d.type), lookup(s.idea, d.idea), d.id].join(' ').includes(search.trim())
    )
  return (
    <>
      <Head
        title="决策记录"
        sub={
          s.mobile?.enabled
            ? '手机与电脑共用同一项决定。已在另一端处理的申请会自动撤回。'
            : '研究申请全天投递到 T3。未处理的申请会保留至到期。'
        }
      >
        <B icon="plus" onClick={() => open(<Ask />)}>
          记录问题
        </B>
        <T3Entry />
      </Head>
      <div className="yxLayout">
        <div className="stack">
          <div className="yxTabs">
            <Switch
              value={tab}
              set={swap}
              items={[
                ['pending', '待处理 ' + s.decision.filter(pending).length],
                ['closed', '已处理'],
                ['all', '全部'],
              ]}
            />
            <input
              aria-label="筛选记录"
              value={search}
              onChange={(e) => searchFor(e.target.value)}
              placeholder="查找想法或申请"
            />
          </div>
          <Panel kind="yxList">
            {list.map((d) => {
              const job = s.delivery.filter((x) => x.decision === d.id).at(-1)
              return (
                <button key={d.id} className="yxDecision" onClick={() => open(<Decide d={d} />)}>
                  <div>
                    <div className="row">
                      <Tag tone={pending(d) ? 'amber' : ''}>{label(d.type)}</Tag>
                      <small>{date(d.created)}</small>
                    </div>
                    <h3>{d.title}</h3>
                    <small>
                      {d.idea ? lookup(s.idea, d.idea) : p.name} ·{' '}
                      {pending(d) ? '截止 ' + date(d.expires) : label(d.status)}
                    </small>
                  </div>
                  <span>
                    {pending(d)
                      ? deliveryLabels[job?.status] || '等待同步'
                      : d.via === 't3-android'
                        ? 'Android · T3'
                        : d.via === 't3-desktop'
                          ? 'T3 桌面端'
                          : d.via === 't3-browser'
                            ? 'T3 网页'
                            : '本地历史'}{' '}
                    <Icon name="right" size={16} />
                  </span>
                </button>
              )
            })}
            {!list.length && (
              <Empty icon="check" title="没有匹配的记录" sub="调整筛选条件或查看全部记录。" />
            )}
          </Panel>
        </div>
        <div className="stack">
          <Panel title={s.t3.desktop ? 'T3 审批' : 'T3 网页端'}>
            <div className="padded detailStack">
              <StatusLine
                label="审批投递"
                value={s.t3.online ? '已连接' : '未连接'}
                good={s.t3.online}
              />
              <p>
                {s.t3.desktop?.paired && (s.t3.native?'在日常 Windows T3 打开「研序 · 科研中心」。':'在桌面端选择「研序科研」环境。')}
                打开 T3 的命令面板，选择 <b>Open workflows</b>，在 <b>Needs you</b> 集中处理申请。
              </p>
              <p>只批准部分候选时，选择指定编号，在理由框填入 1,3 等编号，然后按 Ctrl + Enter。</p>
              <T3Entry renew />
            </div>
          </Panel>
          <Panel
            title="项目总管"
            sub={
              s.binding.some((b) => b.role === 'manager' && b.active)
                ? '已关联 · 默认只读'
                : '汇总进度，修改想法需另行申请'
            }
          >
            <div className="padded actions">
              <DesktopLink />
              <B icon="link" onClick={() => open(<Connect />)}>
                管理总管关联
              </B>
            </div>
          </Panel>
        </div>
      </div>
    </>
  )
}
function Decide({ d }: any) {
  const { s } = ui()
  const item = named(s.decision, d.id) || d
  const candidates = item.details.candidates || []
  return (
    <Dialog
      title={item.title}
      sub={label(item.type) + ' · ' + label(item.status)}
      wide
      actions={pending(item) && <T3Entry />}
    >
      {pending(item) && <Note>在已配对的 T3 客户端核实本次范围并作出决定。普通聊天不会触发授权。</Note>}
      {item.type === 'reconstruction' && <ReconstructionScope request={item} />}
      {item.import_info && (
        <div className="source">
          <Pair k="Windows 来源" v={item.details.source} />
          <Pair
            k="导入状态"
            v={
              {
                ready: item.import_info.path?.startsWith('ref:') ? '只读引用就绪' : '快照可读',
                queued: '已批准，正在处理',
                unavailable: '恢复后需重新导入',
              }[item.import_info.status] || label(item.import_info.status)
            }
          />
          <Pair k="纳入范围" v={item.details.included + ' 个文件 · ' + item.details.bytes + ' 字节'} />
          {item.import_info.path && (
            <Pair
              k={item.import_info.path.startsWith('ref:') ? '只读引用' : '本地快照'}
              v={<code>{item.import_info.path}</code>}
            />
          )}
          {item.import_info.reason && <Note tone="warn">{item.import_info.reason}</Note>}
          {item.import_info.files.length > 0 && (
            <Data title="全部文件、校验值与排除原因" data={item.import_info.files} open />
          )}
        </div>
      )}
      {candidates.length > 0 && (
        <>
          <Pair k="冻结版本" v={item.details.commit.slice(0, 12)} />
          {item.details.input_refs && (
            <Data title="只读引用与版本" data={item.details.input_refs} open />
          )}
          {item.details.output_files && (
            <Pair k="独立输出文件" v={item.details.output_files.join('、')} />
          )}
          <Pair k="总预算" v={item.details.seconds_budget + ' 秒'} />
          {candidates.map((v, n) => (
            <div key={n} className="yxCandidate">
              <b>#{n + 1}</b>
              <code>
                {Object.entries(v)
                  .map(([k, x]) => k + ' = ' + x)
                  .join(' · ') || '默认参数'}
              </code>
              <Tag>
                {item.selected?.includes(n + 1) ? '已批准' : pending(item) ? '待确认' : '未授权'}
              </Tag>
            </div>
          ))}
        </>
      )}
      {item.note && <Note>{item.note}</Note>}
      <Data
        title="完整申请"
        data={item.details}
        open={!candidates.length && item.type !== 'reconstruction'}
      />
      <Data title="投递记录" data={s.delivery.filter((x) => x.decision === d.id)} />
    </Dialog>
  )
}
function Connect({ i = null, v = null }: any) {
  const { p, s, act } = ui()
  const [thread, writeThread] = state('')
  const [wake, setWake, field] = useForm({ turns: 3, minutes: 15 })
  const binding = s.binding.find((x) => x.active && (x.idea || null) === (i?.id || null))
  const payload = { project: p.id, ...(i ? { idea: i.id, role: 'agent' } : { role: 'manager' }) }
  const instruction =
    '请用研序 MCP 工具 yanxu_attach 申请关联当前 T3 主会话，参数 ' +
    JSON.stringify(payload) +
    '。展示核对码，等我在 Needs you 确认后调用 yanxu_summary。'
  return (
    <Dialog
      title={i ? '关联 Idea 主会话' : '关联项目总管'}
      sub={i?.name || p.name}
      actions={<T3Entry />}
    >
      <Note>
        {i
          ? '一个 Idea 只保留一个当前主会话。换绑必须先确认，旧授权随之撤销。'
          : '总管可读项目概况、比较进度，修改任何 Idea 前先提交申请。'}
      </Note>
      {binding && (
        <>
          <DesktopLink idea={i} />
          <Pair k="当前会话" v={binding.thread} />
          <Submit
            tone="danger"
            onClick={() =>
              act('session.unlink', { id: binding.id, revision: binding.revision }, '已解绑')
            }
          >
            立即解绑
          </Submit>
        </>
      )}
      {binding?.mode === 't3' && i && !s.autonomous && !s.t3.wake && (
        <>
          <h3>交互期间自动唤起</h3>
          <Note tone="warn">
            可能产生模型费用。仅在此看板的交互授权有效时唤起 T3 Supervised
            主会话。结束交互会撤销剩余唤起次数。
          </Note>
          <div className="form2">
            <Num title="最多回合" min={1} max={30} {...field('turns')} />
            <Num title="有效分钟" min={1} max={60} {...field('minutes')} />
          </div>
          {binding.interactive_wake && (
            <Pair
              k="剩余回合"
              v={binding.interactive_wake.turns + ' · 截止 ' + date(binding.interactive_wake.until)}
            />
          )}
          <Submit
            disabled={!(s.my_control > s.now)}
            onClick={() =>
              act(
                'review.request',
                { kind: 'notify', params: { id: binding.id, revision: binding.revision, ...wake } },
                '已提交唤起申请'
              )
            }
          >
            {s.my_control > s.now ? '申请自动唤起' : '请先在总览申请交互运行'}
          </Submit>
        </>
      )}
      <p>
        {s.t3.native?'需要换绑时，在 Windows 日常 T3 中打开目标会话。':s.t3.desktop
          ? '需要换绑时，在 T3 的「研序科研」环境中打开目标会话。'
          : '在专用 T3 网页新建或打开目标会话。'}
        复制以下指令，核对申请 ID 和配对码后再批准。
      </p>
      <Code data={instruction} />
      <Copy text={instruction} />
      <p>
        也可以直接粘贴科研环境中的主会话链接或 ID。提交后要在 T3 批准。接手前先核对交接包中的运行任务。
      </p>
      <FieldInput
        title="已有 T3 主会话"
        value={thread}
        set={writeThread}
        placeholder="输入会话 ID 或粘贴链接"
      />
      <Submit
        disabled={!thread.trim()}
        onClick={() =>
          act(
            'review.request',
            {
              kind: 'link',
              params: {
                ...payload,
                thread: decodeURIComponent(
                  thread.trim().split(/[?#]/)[0].split('/').filter(Boolean).at(-1)
                ),
              },
            },
            '已提交会话关联申请'
          )
        }
      >
        提交关联申请
      </Submit>
    </Dialog>
  )
}
function durationYX(n: number) {
  if (!Number.isFinite(n)) return '—'
  const h = Math.floor(n / 3600),
    m = Math.floor((n % 3600) / 60)
  return (
    (h ? h + ' 小时 ' : '') +
    (m ? m + ' 分 ' : '') +
    (n % 60 || (!h && !m) ? Math.round(n % 60) + ' 秒' : '')
  )
}
function MeasureForm({ idea, variant }: any) {
  const { p, act, call, run } = ui()
  const [f, set, b] = useForm({
    train_seconds: 240,
    steps: 100,
    steps_per_epoch: 100,
    epochs: 100,
    peak_mib: 8192,
    cards: 1,
    init_seconds: 0,
    eval_seconds: 0,
    save_seconds: 0,
  })
  const [estimate, show] = state(null)
  const same = estimate && estimate.key === JSON.stringify(f)
  return (
    <Dialog
      title="计算训练预算"
      sub={idea.name + ' · ' + variant.name}
      wide
      actions={
        <>
          <Submit
            tone="soft"
            onClick={async () => show({ key: JSON.stringify(f), ...(await call('probe.estimate', f)) })}
          >
            更新估算
          </Submit>
          {p.fixture && (
            <Submit
              disabled={!same}
              onClick={() =>
                act(
                  'probe.demo',
                  { variant: variant.id, revision: variant.revision, sample: f },
                  '已记入独立演练账户'
                )
              }
            >
              登记测算演练
            </Submit>
          )}
        </>
      }
    >
      <Note>手工输入只供预算预览。合成演练只扣演练额度，不使用 GPU，不能据此批准真实训练。</Note>
      <div className="yxGrid">
        {[
          ['cards', '显卡数量'],
          ['peak_mib', '峰值显存 · MiB'],
          ['epochs', '计划 Epoch'],
          ['train_seconds', '测得训练秒数'],
          ['steps', '测量步数'],
          ['steps_per_epoch', '每个 Epoch 的步数'],
          ['init_seconds', '预热秒数'],
          ['eval_seconds', '每轮验证秒数'],
          ['save_seconds', '最终存盘秒数'],
        ].map(([key, txt]) => (
          <Num
            key={key}
            title={txt}
            {...b(key)}
            min={key.endsWith('_seconds') && key !== 'train_seconds' ? 0 : 1}
            step={key.endsWith('_seconds') ? 0.01 : 1}
          />
        ))}
      </div>
      {same && (
        <section className="yxResult">
          <b>
            {estimate.basis}
            {!estimate.reliable ? ' · 样本不足，建议补测' : ''}
          </b>
          <Pair k="每个 Epoch" v={estimate.epoch_seconds + ' 秒'} />
          <Pair k="预计耗时" v={durationYX(estimate.wall_seconds)} />
          <Pair
            k="预计算力"
            v={gpuHours(estimate.gpu_hours ?? estimate.gpu_seconds / 3600) + ' GPU 小时'}
          />
          <Pair k="建议预留（含 15% 余量）" v={durationYX(estimate.suggested_seconds)} />
        </section>
      )}
    </Dialog>
  )
}
function gpuHours(hours: number) {
  return Number(hours.toFixed(6)).toString()
}
function ProbeLimitForm({ i, sim }: any) {
  const { act } = ui()
  const meter = sim ? i.sim_meter : i.meter
  const [hours, setHours] = state<number | null>(Number(gpuHours(meter.total)))
  const occupied = Math.round((meter.used + meter.reserved) * 3600)
  const value = hours === null ? -1 : Math.floor(hours * 3600 + 1e-9)
  const invalid =
    hours === null ||
    !Number.isFinite(hours) ||
    hours < 0 ||
    hours > 1000000 ||
    (value === 0 && hours > 0)
  const below = value < occupied
  return (
    <Dialog
      title="调整测算额度"
      sub={i.name + (sim ? ' · 演练账户' : ' · 真实账户')}
      actions={
        <Submit
          disabled={invalid || below || value === Math.round(meter.total * 3600)}
          onClick={() =>
            act(
              'review.request',
              { kind: 'probe_limit', params: { idea: i.id, simulated: sim, hours, before: meter } },
              '已提交到 T3，批准后更新总额度'
            )
          }
        >
          提交 T3 审批
        </Submit>
      }
    >
      <Pair k="当前总额度" v={gpuHours(meter.total) + ' GPU 小时'} />
      <Num
        title="新总额度（GPU 小时）"
        value={hours}
        set={setHours}
        min={0}
        max={1000000}
        step="any"
        hint="可输入小数。新总额包含此前追加的额度，已用与预占不清零。"
      />
      <div className="actions">
        {[0.5, 1, 2, 4].map((n) => (
          <B key={n} onClick={() => setHours(n)}>
            {n === 1 ? '默认 1 小时' : n + ' 小时'}
          </B>
        ))}
      </div>
      {invalid ? (
        <Note tone="warn">请输入有效的非负小时数。</Note>
      ) : below ? (
        <Note tone="warn">新总额度不能低于已用和预占合计的 {gpuHours(occupied / 3600)} GPU 小时。</Note>
      ) : (
        <Pair k="批准后可用" v={gpuHours((value - occupied) / 3600) + ' GPU 小时'} />
      )}
      <Note>仅调整所选 Idea 的测算额度，需本人批准。不会启动实验。</Note>
    </Dialog>
  )
}
function ExtendForm({ i, sim }: any) {
  const { act } = ui()
  const [f, set, b] = useForm({ hours: 0.5, reason: '' })
  return (
    <Dialog
      title="申请追加测算额度"
      sub={i.name + (sim ? ' · 演练账户' : ' · 真实账户')}
      actions={
        <Submit
          disabled={!f.reason.trim() || !(f.hours >= 1 / 3600 && f.hours <= 24)}
          onClick={() => act('probe.extend', { idea: i.id, simulated: sim, ...f }, '已提交到 T3')}
        >
          提交 T3 审批
        </Submit>
      }
    >
      <Num
        title="追加额度（GPU 小时）"
        min={0}
        max={24}
        step="any"
        hint="在当前总额上增加，单次最多追加 24 GPU 小时。"
        {...b('hours')}
      />
      <FieldInput title="测算依据和追加原因" area={3} {...b('reason')} />
    </Dialog>
  )
}
function StorageReadout({disk}: any) {
  if (!disk || disk.unavailable) return <Note>暂时无法核实磁盘容量，等待重新采样。</Note>
  const gib = (bytes) => (bytes / 1073741824).toFixed(1) + ' GiB'
  return <>
    <Pair k="每个 Idea 初始计划" v="100 GB · 按需追加" />
    <Pair k="项目和测试共用" v={disk.limit == null ? "按实际空间分配" : gib(disk.limit)} />
    {disk.windows_drive && <Pair k={disk.windows_drive+' 所在盘空闲'} v={gib(disk.windows_free)} />}
    {disk.wsl_free!=null && <Pair k="WSL 文件系统空闲" v={gib(disk.wsl_free)} />}
    <Pair k="保留空间" v={gib(disk.reserve)} />
    <Pair k="当前可新增" v={gib(disk.remaining)} />
    {disk.wsl_free!=null && <small>WSL 位于 Windows 磁盘内，两处空闲空间不能相加。</small>}
  </>
}
function ResearchCompute() {
  const { p, s, open, go } = ui()
  const [id, pick] = state(''),
    [kind, toggle] = state('real')
  const [variant, choose] = state('')
  const i = named(s.idea, id) || s.idea[0]
  if (!i)
    return (
      <Empty icon="chip" title="尚无可测算的想法" sub="选择已登记的研究方向查看用量。">
        <B onClick={() => go('graph')}>查看想法</B>
      </Empty>
    )
  const sim = p.fixture && kind === 'sim',
    meter = sim ? i.sim_meter : i.meter
  if (meter?.unit !== 'GPU 小时') return <Note>正在更新测算额度，请在服务重启后刷新看板。</Note>
  const records = s.probe.filter((x) => x.idea === i.id && x.simulated === sim).reverse()
  const jobs = s.wake.filter((x) => x.idea === i.id).reverse()
  const vars = s.variant.filter((v) => v.idea === i.id)
  const total = meter.total
  const v = named(vars, variant) || vars[0]
  const latest = records.find((r) => r.estimate)?.estimate
  const ratio = total > 0 ? Math.floor((meter.remaining / total) * 100 + 1e-9) : 0
  const change = s.decision.find(
    (d) => d.type === 'probe_limit' && d.idea === i.id && d.details.simulated === sim && pending(d)
  )
  return (
    <>
      <Head title="算力与调度" sub={s.autonomous ? "每个 Idea 共 8 GPU 小时，训练、推理和评估共用。只在任务结束并确认释放后换卡。" : "每个 Idea 默认 1 GPU 小时。所有方案共享余额，换会话不会重置。"}>
        {p.fixture && (
          <Switch
            value={kind}
            set={toggle}
            items={[
              ['real', '真实账户'],
              ['sim', '合成演练'],
            ]}
          />
        )}
      </Head>
      <div className="yxLayout">
        <div className="stack">
          <Panel
            title={s.autonomous ? "本机验证累计额度" : "想法测算额度"}
            action={!s.autonomous &&
              <div className="actions">
                <B icon="tune" tone="primary" onClick={() => open(<ProbeLimitForm i={i} sim={sim} />)}>
                  调整额度
                </B>
                <B icon="plus" onClick={() => open(<ExtendForm i={i} sim={sim} />)}>
                  申请追加
                </B>
              </div>
            }
          >
            <div className="padded detailStack">
              <Select
                title="研究想法"
                value={i.id}
                set={pick}
                options={s.idea.map((x) => [x.id, x.name])}
              />
              <div className={'yxBudget ' + (sim ? 'isDemo' : '')}>
                <div
                  className="yxRing"
                  style={{ background: 'conic-gradient(var(--accent) ' + ratio + '%,#dce9e7 0)' }}
                >
                  <b>{ratio}%</b>
                </div>
                <div>
                  <small>{sim ? '演练余额' : '可用额度'} · GPU 小时</small>
                  <h2>
                    {gpuHours(meter.remaining)} <em>/ {gpuHours(total)}</em>
                  </h2>
                  <small>
                    已用 {gpuHours(meter.used)}　预占 {gpuHours(meter.reserved)}　追加{' '}
                    {gpuHours(meter.added)}
                  </small>
                </div>
              </div>
              {change && (
                <Note>
                  调整至 {gpuHours(change.details.hours)} GPU 小时的申请待审。批准前沿用当前额度。
                </Note>
              )}
              {v && (
                <>
                  <Select
                    title="代码方案"
                    value={v.id}
                    set={choose}
                    options={vars.map((x) => [x.id, x.name])}
                  />
                  <div className="actions">
                    <B
                      tone="primary"
                      icon="chip"
                      onClick={() => open(<MeasureForm idea={i} variant={v} />)}
                    >
                      计算训练预算
                    </B>
                    <B onClick={() => open(<Connect i={i} v={v} />)}>主会话</B>
                  </div>
                </>
              )}
              {s.autonomous && <>
                <StorageReadout disk={s.validation_policy.disk} />
                <Pair k="API 费用" v="不限日额和阶段额度 · 无需自动对账" />
                <Data title="本 Idea 分阶段费用记录" data={s.validation.filter(x=>x.idea===i.id && x.category==='cost')} />
                <Pair k="续训已用 / 预占" v={gpuHours(meter.extension_used || 0)+" / "+gpuHours(meter.extension_reserved || 0)+" GPU 小时"} />
                <Pair k="GPU 等待" v={s.task.filter(t=>t.idea===i.id && t.device==="gpu" && t.status==="queued").length+" 项"} />
                <Data title="GPU 执行与等待记录" data={s.gpu_job.filter(x=>x.idea===i.id)} />
              </>}
              <Note>
                {sim
                  ? '演练使用手工测量样本，只用于核对计费和估算。'
                  : s.validation_policy?.gpu_live ? '排队不扣时。任务记录显示各自时长，同一 Idea 在同卡上的重叠时间仅扣一次。额度用尽后须核对续训证据。' : '当前环境未开通 GPU 执行。'}
              </Note>
            </div>
          </Panel>
          <Panel title="测算记录" sub={sim ? '独立演练账户' : '仅显示监护进程确认的记录'}>
            {records.length ? (
              records.map((x) => (
                <button
                  className="yxDecision"
                  key={x.id}
                  onClick={() => open(<Detail title="完整测算记录" data={x} />)}
                >
                  <div>
                    <b>{lookup(vars, x.variant)}</b>
                    <p>
                      {date(x.created)} · {x.cards} 卡 · {x.estimate?.basis || x.status}
                    </p>
                  </div>
                  <span>
                    {gpuHours(x.charged / 3600)} GPU 小时 <Icon name="right" />
                  </span>
                </button>
              ))
            ) : (
              <Empty
                icon="clock"
                title="暂无测算记录"
                sub={p.fixture && !sim ? '可切换到合成演练查看模拟测算。' : '记录将按时间倒序显示。'}
              />
            )}
          </Panel>
        </div>
        <div className="stack">
          {latest && (
            <Panel title="最近一次估算">
              <div className="padded">
                <Pair k="每轮训练" v={durationYX(latest.epoch_seconds)} />
                <Pair k="预计时长" v={durationYX(latest.wall_seconds)} />
                <Pair
                  k="预计算力"
                  v={gpuHours(latest.gpu_hours ?? latest.gpu_seconds / 3600) + ' GPU 小时'}
                />
                <Pair k="峰值显存" v={latest.peak_mib + ' MiB'} />
              </div>
            </Panel>
          )}
          <Panel title="主会话调度" sub={s.t3.provider || '尚未连接 T3'}>
            {jobs.length ? (
              jobs.map((x) => (
                <div className="yxDecision" key={x.id}>
                  <div>
                    <b>
                      {
                        {
                          diagnose: '错误诊断',
                          analyse: '分析结果',
                          decision: '决策回执',
                          handoff: '会话交接',
                        }[x.purpose]
                      }
                    </b>
                    <p>{x.reason || date(x.created)}</p>
                  </div>
                  <Tag>{deliveryLabels[x.status]}</Tag>
                </div>
              ))
            ) : (
              <Empty
                icon="terminal"
                title="暂无唤起记录"
                sub="关联主会话后，实验完成与异常会在这里留下记录。"
              />
            )}
          </Panel>
          <InfoGPU />
        </div>
      </div>
    </>
  )
}
