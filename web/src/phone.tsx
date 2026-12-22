type PhoneStatus = {
  available: boolean
  enabled: boolean
  paired: boolean
  connected: boolean
  connect_enabled: boolean
  needs_pair: boolean
  device?: string
  device_hint?: string
  last_sync?: string
  reason?: string
  thread_ready: boolean
  pending?: number
  last_result?: string
}

function PhoneIcon({ size = 17 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      aria-hidden="true"
    >
      <rect x="5.5" y="2" width="13" height="20" rx="3" />
      <path d="M10 5h4M11 19h2" />
    </svg>
  )
}

function PhoneApproval() {
  const { s, busy, run, refresh } = ui()
  const [device, setDevice] = state<PhoneStatus>(s.mobile)
  const [check, setCheck] = state(false)
  const [feedback, setFeedback] = state('')
  const [loading, setLoading] = state(true)
  const [issue, setIssue] = state('')
  const approved = device.enabled && device.paired && !device.needs_pair
  const label = (device.device || 'Android') + (device.device_hint ? ' · ' + device.device_hint : '')
  const status = !device.available ? '暂不可用' : approved ? '审批已授权' : '未授权'
  const disabled = busy || loading
  const canPair = device.available && device.connected && device.device_hint?.length === 8

  // 读取连接状态不会配对、触发通知或刷新手机会话。
  effect(() => {
    let current = true
    request('/api/mobile', { action: 'status' })
      .then(({ mobile }) => {
        if (current) setDevice(mobile)
      })
      .catch(() => {
        if (current) setIssue('未能核对设备状态。请检查本机 T3 连接，再重新检查。')
      })
      .finally(() => {
        if (current) setLoading(false)
      })
    return () => {
      current = false
    }
  }, [])

  function perform(action: 'status' | 'refresh' | 'pair' | 'revoke') {
    return run(async () => {
      setCheck(false)
      setFeedback('')
      setIssue('')
      try {
        const result = await request(
          '/api/mobile',
          action === 'pair' ? { action, device_hint: device.device_hint } : { action }
        )
        setDevice(result.mobile)
        if (action === 'pair') setFeedback('授权结果已更新，请核对设备和状态。')
        if (action === 'refresh') setFeedback('已请求更新科研中心。请在手机会话中核对最新摘要。')
        if (action === 'revoke') setFeedback('已撤销手机审批授权。T3 网页仍可处理待审事项。')
        refresh().catch(() => {})
      } catch (err) {
        setIssue('操作结果尚未核实，请重新检查设备状态。')
        throw err
      }
    })
  }
  return (
    <Dialog title="手机审批" sub="在 Android 版 T3 Code 查看进度、处理科研申请">
      <div className="yxPhone">
        <div className="yxPhoneDevice">
          <span>
            <PhoneIcon size={25} />
          </span>
          <div>
            <strong>{label}</strong>
            <small>
              {loading
                ? '正在检查设备…'
                : issue
                  ? '状态待核实'
                  : device.connected
                    ? '手机在线'
                    : '手机未连接'}
            </small>
          </div>
          <Tag tone={approved && !issue ? 'green' : 'amber'}>{issue ? '待核对' : status}</Tag>
        </div>
        <div className="yxPhoneGrid">
          <div>
            <small>科研中心</small>
            <b>{device.thread_ready ? '会话已就绪' : '等待同步'}</b>
          </div>
          <div>
            <small>待审事项</small>
            <b>{Number.isInteger(device.pending) ? device.pending + ' 项' : '待同步'}</b>
          </div>
          <div>
            <small>最近同步</small>
            <b>{device.last_sync ? date(device.last_sync) : '暂无记录'}</b>
          </div>
        </div>
        {issue && <Note tone="warn">{issue}</Note>}
        {device.reason && <p>{device.reason}</p>}
        {typeof device.last_result === 'string' &&
          device.last_result &&
          device.last_result !== device.reason && <p>上次结果 · {device.last_result}</p>}
        <ol className="yxPhoneGuide">
          <li>
            在 T3 手机 App 中选择这台 Windows 电脑，打开项目 <b>研序 · 科研中心</b>。
          </li>
          <li>
            进入 <b>科研待审与进度</b>
            ，点击摘要里的申请链接，核对候选、版本和预算后再决定。发送「刷新」可查看最新进度。
          </li>
        </ol>
        {!device.connect_enabled && (
          <Note tone="warn">T3 Connect 当前未启用，关屏后不保证收到推送。可主动打开 App 查看。</Note>
        )}
        {!approved && !canPair && !loading && !issue && (
          <p>请只保留一台需要授权的 Android 手机连接并打开 T3 App，然后重新检查。</p>
        )}
        {feedback && (
          <p className="yxPhoneFeedback" role="status">
            {feedback}
          </p>
        )}
        {check ? (
          <section className="yxPhoneCheck">
            <b>确认允许 {label} 审批科研申请？</b>
            <p>请核实当前仅这台手机在线。授权后，手机端的决定会和网页版共用同一份审批记录。</p>
            <div className="actions">
              <B disabled={disabled} onClick={() => setCheck(false)}>
                返回
              </B>
              <B
                tone="primary"
                disabled={disabled || !canPair || !!issue}
                onClick={() => perform('pair')}
              >
                确认授权
              </B>
            </div>
          </section>
        ) : (
          <div className="actions">
            <B icon="reload" disabled={disabled} onClick={() => perform('status')}>
              重新检查
            </B>
            {approved ? (
              <B tone="primary" disabled={disabled || !!issue} onClick={() => perform('refresh')}>
                更新科研中心
              </B>
            ) : (
              <B
                tone="primary"
                disabled={disabled || !canPair || !!issue}
                onClick={() => {
                  setCheck(true)
                  setFeedback('')
                }}
              >
                授权此手机
              </B>
            )}
            {(device.paired || device.enabled) && (
              <B tone="dangerSoft" disabled={disabled} onClick={() => perform('revoke')}>
                撤销手机授权
              </B>
            )}
          </div>
        )}
      </div>
    </Dialog>
  )
}
