// React 与 ReactDOM 在构建时一并打包，不从网络加载。
const {
  useState: state,
  useEffect: effect,
  useMemo: memo,
  useRef: ref,
  useContext,
  createContext,
} = React
const Context = createContext(null)
const ui = () => useContext(Context)
const symbols = {
  chat: 'M5 4h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 3v-4a2 2 0 0 1-1-2V6a2 2 0 0 1 2-2z M8 9h8M8 13h5',
  openThread: 'M6 18 18 6M7 6h11v11',
  home: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  graph:
    'M5 9v6a4 4 0 0 0 4 4h6M9 5h6M5 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6M18 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6 M18 22a3 3 0 1 0 0-6 3 3 0 0 0 0 6',
  run: 'M2 12h5l3-9 4 18 3-9h5',
  clock: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',
  inbox: 'M3 13l4-9h10l4 9v7H3zM3 13h5l2 3h4l2-3h5',
  work: 'M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5',
  asset: 'M3 6c0-5 18-5 18 0s-18 5-18 0v12c0 5 18 5 18 0V6M3 12c0 5 18 5 18 0',
  report: 'M5 3h10l4 4v14H5zM14 3v5h5M9 16h6m-6-4h4',
  tune: 'M3 5h5m4 0h9M3 12h12m4 0h2M3 19h2m4 0h12M8 3h4v4H8zm7 7h4v4h-4zM5 17h4v4H5z',
  plus: 'M12 4v16M4 12h16',
  down: 'M6 9l6 6 6-6',
  right: 'M9 6l6 6-6 6',
  up: 'M6 15l6-6 6 6',
  arrow: 'M4 12h16m-6-6 6 6-6 6',
  back: 'M20 12H4m6-6-6 6 6 6',
  search: 'M17.5 10.5a7 7 0 1 1-14 0 7 7 0 1 1 14 0M16 16l5 5',
  close: 'M6 6l12 12M6 18L18 6',
  check: 'M4 12l5 5L20 6',
  pause: 'M7 5v14m10-14v14',
  stop: 'M6 6h12v12H6z',
  play: 'M6 4v16l14-8z',
  copy: 'M9 9h12v12H9zM5 15H3V3h12v2',
  download: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  info: 'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5m0-9v.3',
  folder: 'M3 6h7l2 3h9v11H3zM3 6V4h7l2 2h7v3',
  link: 'M10 13a5 5 0 0 0 7 .5l3-3a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7-.5l-3 3a5 5 0 0 0 7 7l2-2',
  terminal: 'M3 4h18v16H3zM7 9l3 3-3 3m6 0h4',
  moon: 'M21 14a9 9 0 1 1-11-11 8 8 0 0 0 11 11',
  chip: 'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3M9 19v3m6-3v3',
  layers: 'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
  menu: 'M4 6h16M4 12h16M4 18h16',
  edit: 'M3 21l1-5L17 3l4 4L8 20zM14 6l4 4',
  reload: 'M20 9a8 8 0 1 0 0 6M21 4v6h-6',
  dot: 'M12 12h.01',
  bulb: 'M9 17c0-3-4-4-4-8a7 7 0 0 1 14 0c0 4-4 5-4 8ZM10 21h4',
  bars: 'M4 20V9m6 11V4m6 16v-6m5 6H2',
  shield: 'M12 2l8 3v6c0 5-3 8-8 11-5-3-8-6-8-11V5zM8 11l3 3 5-5',
}
function Icon({ name, size = 17 }: any) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={symbols[name] || symbols.info} />
    </svg>
  )
}
function Logo() {
  return (
    <svg viewBox="0 0 40 40" width="34" height="34" aria-hidden="true">
      <rect x="1" y="1" width="38" height="38" rx="11" fill="#087465" />
      <path
        d="M10 26 21 9m-7 22 11-17m-3 16 8-12"
        stroke="#c1f6dc"
        strokeWidth="3.5"
        strokeLinecap="round"
      />
      <circle cx="29" cy="29" r="2.5" fill="white" />
    </svg>
  )
}
const words = {
  reconstruction: '重建验收',
  'reconstruction.prepared': '分配重建输出目录',
  'reconstruction.ready': '重建结果已核验',
  'reconstruction.failed': '重建或文件登记失败',
  'reconstruction.approved': '本人确认重建可用',
  'reconstruction.completed': '重建验收完成',
  'reconstruction.blocked': '清理已停止',
  'reconstruction.preserved': '保留异常版本',
  notify: '唤起主会话',
  sent: '已送达',
  closed: '已结束',
  credit: '追加额度',
  probe_limit: '调整测算额度',
  'probe.limit_changed': '测算额度已调整',
  link: '关联主会话',
  batch: '限定批次',
  control: '交互运行',
  policy: '资源策略',
  activation: '恢复想法',
  local_import: '本地文件导入',
  'local.imported': '本地快照已就绪',
  'local.import_failed': '快照导入失败',
  't3.queued': '登记 T3 待审',
  't3.delivery': '同步 T3 待审',
  't3.refused': '拒绝不匹配的回复',
  't3.wake.queued': '登记唤起事件',
  't3.wake.receipt': '主会话回执',
  't3.wake.blocked': '模型派发受限',
  'probe.reserved': '预占测算额度',
  'probe.closed': '结算测算额度',
  'decision.expired': '申请到期',

  draft: '草稿',
  active: '已激活',
  shelved: '已搁置',
  archived: '已归档',
  pending: '待审批',
  authorized: '自主验证',
  continuation: '有限续训',
  direction: '方向变更',
  space_wait: '等待空间',
  approved: '已批准',
  rejected: '已驳回',
  answered: '已回答',
  queued: '等待资源',
  leased: '准备启动',
  running: '运行中',
  succeeded: '运行成功',
  failed: '失败',
  cancelled: '已取消',
  unknown: '待核实',
  waiting: '等待决策',
  revoked: '已撤销',
  stopping: '停止中',
  ended: '已结束',
  planned: '待集成',
  conflict: '存在冲突',
  runnable: '可运行',
  unverified: '未验证',
  verified: '已验证',
  stable: '稳定',
  deprecated: '已弃用',
  none: '无原版',
  not_started: '未开始',
  skipped: '已跳过',
  prepared: '已准备',
  completed: '已完成',
  blocked: '受阻',
  idea: '新想法',
  inherit: '继承审批',
  scope: '范围变更',
  round: '实验轮次',
  next_round: '下一轮实验',
  high_gpu: '高消耗训练',
  question: '研究问题',
  code: '代码',
  theory: '理论',
  experiment: '实验',
  failures: '失败经验',
  summary: '对话摘要',
  references: '文献与笔记',
  weights: '权重',
  environment: '环境',
  split: '数据划分',
  algorithm: '算法',
  parameters: '参数',
  evaluation: '评价',
  plot: '绘图脚本',
  data: '数据',
  other: '其他',
  global: '全局',
  project: '项目',
  task: '任务',
  main: '主 Agent',
  child: '子 Agent',
  grandchild: '孙 Agent',
  manager: '科研总管',
  memory: '记忆管理员',
  review: '独立评审',
  edge: '边缘保留曲率',
  curve: '离散曲率',
  spike: '尖峰校正',
  chroma: '纹理去噪',
  balance: '色偏校正',
  joint: '深度引导平滑',
  'demo.evidence': '引用合成回归证据',
  'project.created': '建立项目',
  'idea.proposed': '登记研究想法',
  'idea.updated': '更新想法',
  'variant.created': '派生独立方案',
  'decision.opened': '新增待处理事项',
  'decision.closed': '完成审批',
  'question.answered': '答复问题',
  'experiment.finished': '实验结束',
  'experiment.enqueued': '加入实验队列',
  'experiment.started': '开始实验',
  'work.verified': '工程验证结束',
  'work.planned': '保存组合清单',
  'checkpoint.change': '保存代码版本',
  'checkpoint.pre_run': '锁定实验输入',
  'checkpoint.finish': '归档运行现场',
  'checkpoint.pre_merge': '冻结集成清单',
  'checkpoint.post_merge': '保存集成版本',
  'demo.prepared': '样例就绪',
  'report.created': '生成事实报告',
  'round.proposed': '提交实验轮次',
  'policy.changed': '更新运行参数',
  'session.linked': '关联主会话',
  'desktop.reserved': '准备 T3 会话',
  'batch.started': '启动授权批次',
  'batch.finished': '批次结束',
  'task.waiting': '等待资源',
  'control.granted': '开启交互授权',
  'control.ended': '结束交互授权',
  'memory.appended': '追加研究记忆',
  'control.pause': '暂停派发',
  'control.resume': '恢复项目',
  'control.project': '停止项目',
  'grant.issued': '签发会话授权',
  'asset.created': '登记资产',
  'worker.spawned': '执行器已登记',
  'experiment.leased': '分配执行器',
  'session.message': '新增交接消息',
}
const label = (s) => words[s] || s
const short = (s) => (s ? (s.includes('_') ? s.slice(-9) : s.slice(0, 9)) : '—')
const date = (d, full = false) =>
  d
    ? new Date(typeof d === 'number' ? d * 1000 : d).toLocaleString('zh-CN', {
        ...(full ? { year: 'numeric' } : {}),
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
      })
    : '—'
const fmt = (data) => JSON.stringify(data, null, 2)
const active = (t) => ['running', 'leased', 'unknown'].includes(t.status)
const pending = (d) => d.status === 'pending'
const named = (arr, id) => arr?.find((x) => x.id === id)
function lookup(arr, id) {
  return named(arr, id)?.name || short(id)
}
function Tag({ s, children, tone = '' }: any) {
  let cls =
    tone ||
    (['succeeded', 'runnable', 'verified', 'active', 'approved', 'completed', 'stable'].includes(s)
      ? 'green'
      : ['pending', 'waiting', 'unknown', 'stopping', 'queued', 'blocked', 'conflict'].includes(s)
        ? 'amber'
        : ['failed', 'rejected', 'revoked'].includes(s)
          ? 'red'
          : ['running', 'leased'].includes(s)
            ? 'blue'
            : 'slate')
  return <span className={'tag ' + cls}>{children || label(s)}</span>
}
function B({ icon, children, tone = '', type = 'button', ...props }: any) {
  return (
    <button className={'button ' + tone} type={type} {...props}>
      {icon && <Icon name={icon} size={16} />}
      {children}
    </button>
  )
}
function Tool({ icon, title, onClick, disabled = false }: any) {
  return (
    <button
      type="button"
      className="tool"
      aria-label={title}
      title={title}
      onClick={onClick}
      disabled={disabled}
    >
      <Icon name={icon} />
    </button>
  )
}
function Head({ title, sub, children }: any) {
  return (
    <div className="pagehead">
      <div>
        <h1>{title}</h1>
        {sub && <p>{sub}</p>}
      </div>
      <div className="actions">{children}</div>
    </div>
  )
}
function Panel({ title, children, action, sub, kind = '' }: any) {
  return (
    <section className={'panel ' + kind}>
      {title && (
        <div className="panelhead">
          <div>
            <h2>{title}</h2>
            {sub && <p>{sub}</p>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  )
}
function Empty({ icon = 'folder', title, sub, children }: any) {
  return (
    <div className="empty">
      <span>
        <Icon name={icon} size={23} />
      </span>
      <h3>{title}</h3>
      {sub && <p>{sub}</p>}
      {children}
    </div>
  )
}
function Note({ tone = '', children }: any) {
  return (
    <div className={'note ' + tone}>
      <Icon name="info" />
      <div>{children}</div>
    </div>
  )
}
function Field({ title, hint, children }: any) {
  return (
    <label className="field">
      <span>{title}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  )
}
function FieldInput({ title, value, set, area = 0, hint, required = false, ...rest }: any) {
  const T = area ? 'textarea' : 'input'
  return (
    <Field title={title} hint={hint}>
      <T
        value={value ?? ''}
        rows={area || undefined}
        onChange={(e) => set(e.target.value)}
        required={required}
        {...rest}
      />
    </Field>
  )
}
function Num({ title, value, set, hint, min = 0, max = 100000, step = 1 }: any) {
  return (
    <FieldInput
      title={title}
      type="number"
      value={value}
      set={(v) => set(v === '' ? null : +v)}
      min={min}
      max={max}
      step={step}
      hint={hint}
    />
  )
}
function Select({ title, value, set, options, hint, disabled = false }: any) {
  const control = (
    <select
      disabled={disabled}
      value={value || ''}
      onChange={(e) => set(e.target.value)}
      aria-label={title || '选择'}
    >
      {options.map((o) =>
        Array.isArray(o) ? (
          <option value={o[0]} key={o[0]}>
            {o[1]}
          </option>
        ) : (
          <option value={o} key={o}>
            {label(o)}
          </option>
        )
      )}
    </select>
  )
  return title ? (
    <Field title={title} hint={hint}>
      {control}
    </Field>
  ) : (
    control
  )
}
function Check({ value, set, children, disabled = false }: any) {
  return (
    <label className="check">
      <input
        type="checkbox"
        checked={!!value}
        disabled={disabled}
        onChange={(e) => set(e.target.checked)}
      />
      {children}
    </label>
  )
}
function useForm(initial) {
  const [form, set] = state(initial)
  return [
    form,
    (key, v) => set((old) => ({ ...old, [key]: v })),
    (key) => ({ value: form[key], set: (v) => set((old) => ({ ...old, [key]: v })) }),
  ] as const
}
function Code({ data, rows = false }: any) {
  return <pre className={rows ? 'compact' : ''}>{typeof data === 'string' ? data : fmt(data)}</pre>
}
function Pair({ k, v }: any) {
  return (
    <div className="pair">
      <span>{k}</span>
      <div>{v ?? '未知'}</div>
    </div>
  )
}
function Section({ children }: any) {
  return <div className="section">{children}</div>
}
function Data({ title = '详细信息', data, open = false }: any) {
  return (
    <details open={open}>
      <summary>{title}</summary>
      <Code data={data} />
    </details>
  )
}
function Switch({ value, set, items }: any) {
  return (
    <div className="switch">
      {items.map(([id, title]) => (
        <button
          type="button"
          key={id}
          onClick={() => set(id)}
          className={value === id ? 'selected' : ''}
        >
          {title}
        </button>
      ))}
    </div>
  )
}
function Dialog({ title, sub, wide = false, children, actions }: any) {
  const { close, busy, error } = ui(),
    node = ref(null)
  effect(() => {
    const el = node.current
    el.showModal()
    return () => el.close()
  }, [])
  return (
    <dialog
      ref={node}
      className={wide ? 'wide' : ''}
      onCancel={(e) => {
        e.preventDefault()
        if (!busy) close()
      }}
      onClick={(e) => {
        if (e.target === node.current && !busy) {
          let b = node.current.getBoundingClientRect()
          if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom)
            close()
        }
      }}
    >
      <div className="dhead">
        <div>
          <h2>{title}</h2>
          {sub && <p>{sub}</p>}
        </div>
        <Tool icon="close" title="关闭" onClick={close} disabled={busy} />
      </div>
      <div className="dbody">{children}</div>
      {error && (
        <div className="derror" role="alert">
          {error}
        </div>
      )}
      <div className="dfoot">
        <B onClick={close} disabled={busy}>
          {actions ? '取消' : '关闭'}
        </B>
        {actions}
      </div>
    </dialog>
  )
}
function Submit({ children, disabled = false, onClick, tone = 'primary', icon }: any) {
  const { busy, run } = ui()
  return (
    <B icon={icon} tone={tone} disabled={busy || disabled} onClick={() => run(onClick)}>
      {busy ? '处理中…' : children}
    </B>
  )
}
function Copy({ text }: any) {
  const { notify } = ui()
  return (
    <B
      icon="copy"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text)
          notify('已复制到剪贴板')
        } catch {
          notify('请选中文字复制')
        }
      }}
    >
      复制
    </B>
  )
}
function Confirm({ title, sub, action, button = '确认', danger = false }: any) {
  return (
    <Dialog
      title={title}
      actions={
        <Submit tone={danger ? 'danger' : 'primary'} onClick={action}>
          {button}
        </Submit>
      }
    >
      <div className="prose">{sub}</div>
    </Dialog>
  )
}
function Detail({ title, data }: any) {
  return (
    <Dialog title={title} wide actions={<Copy text={typeof data === 'string' ? data : fmt(data)} />}>
      <Code data={data} />
    </Dialog>
  )
}
function exportLink(pid, id) {
  return '/api/export?project=' + encodeURIComponent(pid) + '&id=' + encodeURIComponent(id)
}
async function request(path, body = null) {
  const res = await fetch(
    path,
    body
      ? {
          method: 'POST',
          headers: { 'X-RH-Local': '1', 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        }
      : { cache: 'no-store' }
  )
  const payload = await res.json()
  if (!res.ok) {
    const e: any = new Error(payload.message || '操作异常')
    e.info = payload
    e.status = res.status
    throw e
  }
  return payload
}
const send = async (action, args = {}, project = null, request_id = crypto.randomUUID()) =>
  (await request('/api/command', { action, args, project, request_id })).data
const nav = [
  ['home', '项目总览'],
  ['graph', '演化图与想法'],
  ['run', '任务与实验'],
  ['inbox', '决策记录'],
  ['chip', '算力与调度'],
  ['work', '成果工程'],
  ['asset', '科研资产'],
  ['report', '批次与报告'],
  ['tune', '运行参数'],
]
function StatusLine({ value, label: txt, good }: any) {
  return (
    <div className="statusLine">
      <i className={'led ' + (good ? 'ok' : '')} />
      {txt}
      <strong>{value}</strong>
    </div>
  )
}
function Stamp({ commit }: any) {
  return <code title={commit}>{short(commit)}</code>
}
function Groups({ items, set, values }: any) {
  return (
    <div className="checks">
      {items.map(([id, name, disabled]) => (
        <Check
          value={values.includes(id)}
          disabled={!!disabled}
          key={id}
          set={(t) => set(t ? [...values, id] : values.filter((x) => x !== id))}
        >
          {name}
        </Check>
      ))}
    </div>
  )
}
function DotCloud() {
  const lines = memo(
    () =>
      Array.from({ length: 24 }, (_, j) =>
        Array.from({ length: 38 }, (_, i) => {
          const u = i / 37 - 0.5,
            v = j / 23 - 0.5,
            h =
              45 * Math.exp(-9 * ((u - 0.09) ** 2 + (v + 0.07) ** 2)) +
              17 * Math.sin(i / 6 + v * 5) -
              10 * Math.cos(6 * u)
          return [(u - v) * 196 + 220, (u + v) * 88 + 146 - h, h]
        })
      ),
    []
  )
  return (
    <svg className="dotcloud" viewBox="0 0 440 250" role="img" aria-label="几何与颜色样例示意">
      <path
        fill="none"
        stroke="#98b9af"
        strokeDasharray="4 4"
        d="M24 150 220 55 416 150 220 245Z M220 245V142 M24 150V70M416 150V74"
      />
      {lines.map((row, j) => (
        <g key={j}>
          {row.map(([x, y, z], i) => (
            <circle
              key={i}
              cx={x}
              cy={y}
              r={1.75 + (j + 1) * 0.023}
              fill={z > 37 ? '#e4a452' : z > 20 ? '#308d79' : z > 5 ? '#579f99' : '#236f69'}
              opacity={0.4 + (0.6 * j) / 23}
            />
          ))}
        </g>
      ))}
    </svg>
  )
}
