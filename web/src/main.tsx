function App() {
  const [s, setS] = state(null),
    [page, setPage] = state('home'),
    [popup, show] = state(null),
    [busy, setBusy] = state(false),
    [error, setError] = state(''),
    [toast, setToast] = state(''),
    [offline, setOffline] = state(''),
    [login, setLogin] = state(false),
    [mobile, setMobile] = state(false),
    [focus, setFocus] = state('')
  const pid = ref(''),
    seq = ref(0),
    serial = ref(0),
    alive = ref(true),
    events = ref(null),
    retry = ref(null),
    notice = ref(null),
    control = ref(false),
    turn = ref(false)
  const direct = location.hostname === 'localhost'
  const ensureSession = async () => {
    if (direct) await request('/api/local-session', {})
  }
  const notify = (v) => {
    setToast(v)
    clearTimeout(notice.current)
    notice.current = setTimeout(() => setToast(''), 4000)
  }
  const open = (el) => {
    setError('')
    show(el)
  }
  const close = () => {
    setError('')
    show(null)
  }
  const go = (key, id = '') => {
    setPage(key)
    setMobile(false)
    setFocus(id)
    close()
    window.scrollTo(0, 0)
  }
  const refresh = async (newid = pid.current) => {
    const n = ++serial.current
    try {
      const path = '/api/state' + (newid ? '?project=' + encodeURIComponent(newid) : '')
      // 只重试读取快照，写请求和实验指令不自动重放。
      const data = await request(path).catch(async (e) => {
        if (!direct || e.status !== 401) throw e
        await ensureSession()
        return request(path)
      })
      if (n !== serial.current || !alive.current) return
      pid.current = data.project?.id || ''
      seq.current = data.cursor
      control.current = data.my_control > data.now
      setS(data)
      setOffline('')
      setLogin(false)
      return data
    } catch (e) {
      if (e.status === 401) setLogin(true)
      else setOffline(e.message || '连接中断')
      throw e
    }
  }
  const reconnect = () => {
    clearTimeout(retry.current)
    events.current?.close()
    if (!alive.current) return
    const src = new EventSource('/api/events?after=' + seq.current)
    events.current = src
    const tick = async () => {
      src.close()
      try {
        await refresh()
        if (src === events.current) reconnect()
      } catch {
        if (alive.current) retry.current = setTimeout(sync, 3200)
      }
    }
    src.onmessage = tick
    src.addEventListener('refresh', tick)
    src.onerror = () => {
      src.close()
      if (src === events.current && alive.current) {
        setOffline('事件流中断，正在重新获取状态')
        retry.current = setTimeout(sync, 2000)
      }
    }
  }
  const sync = async () => {
    try {
      await refresh()
      reconnect()
    } catch (e) {
      if (e.status !== 401 && alive.current) retry.current = setTimeout(sync, 3500)
    }
  }
  const boot = async () => {
    const ticket = new URLSearchParams(location.hash.slice(1)).get('login')
    if (direct) {
      try {
        await ensureSession()
      } catch (e) {
        if (e.status === 403) {
          setLogin(true)
          return
        }
      }
    } else if (ticket) {
      history.replaceState(null, '', location.pathname)
      try {
        await request('/api/login', { ticket })
      } catch {}
    }
    await sync()
  }
  effect(() => {
    alive.current = true
    boot()
    const pulse = setInterval(() => {
      if (pid.current && control.current)
        send('control.beat', {}, pid.current).catch(() => {
          control.current = false
          sync()
        })
    }, 4000)
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        open(<Search />)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => {
      alive.current = false
      clearInterval(pulse)
      clearTimeout(retry.current)
      events.current?.close()
      window.removeEventListener('keydown', onKey)
    }
  }, [])
  const choose = async (id) => {
    await refresh(id)
    go('home')
  }
  const call = async (action, args = {}, project = pid.current || null) => send(action, args, project)
  const run = async (fn) => {
    if (turn.current) return
    turn.current = true
    setBusy(true)
    setError('')
    try {
      return await fn()
    } catch (e) {
      let msg = e.message || '请求失败，请核对事件记录'
      if (e.info?.error === 'STALE_REVISION') msg += '。已重新载入最新状态，请关闭后重新比较。'
      setError(msg)
      notify(msg)
      if (e.status === 401) {
        if (direct) sync()
        else setLogin(true)
      }
      if (e.info?.error === 'STALE_REVISION') refresh().catch(() => {})
    } finally {
      turn.current = false
      setBusy(false)
    }
  }
  const act = async (action, args = {}, msg = '操作已保存', after = null) => {
    const result = await call(action, args)
    await refresh()
    close()
    notify(msg)
    if (after) after(result)
    return result
  }
  const confirm = (title, sub, action, button = '确认', danger = false) =>
    open(<Confirm {...{ title, sub, action, button, danger }} />)
  if (login || !s)
    return (
      <div className="gate">
        <Logo />
        <h2>
          {login
            ? direct
              ? '未能建立本机会话'
              : '请从本机启动器进入研序'
            : offline
              ? '正在重新连接'
              : '正在载入本机研究空间'}
        </h2>
        <p>
          {login
            ? direct
              ? '请在本机浏览器中打开此地址，并允许本站使用 Cookie。'
              : '当前登录链接已过期或已使用。重新打开启动器可取得一次性入口。'
            : offline || '正在核对本地服务与运行状态…'}
        </p>
        {login && (
          <B icon="reload" onClick={sync}>
            重试
          </B>
        )}
      </div>
    )
  const p = s.project,
    waiting = s.decision?.filter(pending).length || 0
  const value = {
    s,
    p,
    open,
    close,
    go,
    choose,
    notify,
    confirm,
    refresh,
    call,
    act,
    run,
    busy,
    error,
    focus,
    page,
  }
  const Page = {
    home: Home,
    graph: Graph,
    run: Runs,
    inbox: Inbox,
    chip: ResearchCompute,
    work: Works,
    asset: Assets,
    report: Reports,
    tune: Settings,
  }[page]
  return (
    <Context.Provider value={value}>
      <div className={'shell ' + (mobile ? 'mobile' : '')}>
        <div className="scrim" onClick={() => setMobile(false)} />
        <aside>
          <button className="brand" onClick={() => go('home')}>
            <Logo />
            <b>研序</b>
            <span>Research Hub</span>
          </button>
          <button className="projectPicker" onClick={() => open(<ProjectPicker />)}>
            <span className="projectIcon">
              <Icon name="folder" />
            </span>
            <span>{p?.name || '选择项目'}</span>
            <Icon name="down" size={14} />
          </button>
          <nav>
            {nav.map(([icon, name], i) => (
              <React.Fragment key={icon}>
                {[0, 5, 8].includes(i) && (
                  <div className="navCaption">
                    {i === 0 ? '研究空间' : i === 5 ? '成果与记录' : '系统管理'}
                  </div>
                )}
                <button
                  disabled={!p && i > 0}
                  onClick={() => go(icon)}
                  className={page === icon ? 'current' : ''}
                >
                  <Icon name={icon} size={18} />
                  {name}
                  {icon === 'inbox' && waiting > 0 && <span className="count">{waiting}</span>}
                </button>
              </React.Fragment>
            ))}
          </nav>
          <div className="asideBottom">
            <button onClick={() => open(<SystemHealth />)} className="worker">
              <div>
                <i className={'led ' + (!offline ? 'ok' : '')} />
                {offline ? '正在重连' : '本机服务在线'}
                <Icon name="right" size={14} />
              </div>
              <small>{s.platform==='windows'?'Windows':'WSL'} · {s.health.cpu ? 'CPU 隔离可用' : '执行能力受限'}</small>
            </button>
            <button className="asideBtn" onClick={() => open(<ProjectPicker />)}>
              <Icon name="plus" />
              新建或切换项目
            </button>
          </div>
        </aside>
        <main>
          <header className="top">
            <button className="navToggle" onClick={() => setMobile(true)} aria-label="导航">
              <Icon name="menu" />
            </button>
            <div className="trail">
              <button onClick={() => open(<ProjectPicker />)}>我的项目</button>
              <Icon name="right" size={14} />
              <strong>{nav.find((x) => x[0] === page)[1]}</strong>
            </div>
            <T3Entry compact />
            {s.t3.presets && (
              <button className="yxPresetEntry" title="Linux T3 供应商与密钥" aria-label="供应商预设"
                onClick={() => open(<ProviderPresets />)}>
                <Icon name="tune" size={16} /><span>供应商预设</span>
              </button>
            )}
            {s.mobile?.available && (
              <button
                className="yxPhoneEntry"
                aria-label="手机审批"
                title="手机审批"
                onClick={() => open(<PhoneApproval />)}
              >
                <PhoneIcon />
                <span>手机审批</span>
              </button>
            )}
            <button className="searchTop" onClick={() => open(<Search />)}>
              <Icon name="search" size={16} />
              <span>搜索项目或想法</span>
              <kbd>Ctrl K</kbd>
            </button>
            {p && (
              <button className="miniInbox" onClick={() => go('inbox')} title="待处理">
                <Icon name="inbox" size={19} />
                {waiting > 0 && <i />}
              </button>
            )}
            <button className="account" onClick={() => open(<SystemHealth />)} title="服务与访问范围">
              <Icon name="shield" size={18} />
              本地
            </button>
          </header>
          <div className="canvas">
            {offline && <Note tone="warn">{offline}。显示上次状态，重连后将以服务端快照为准。</Note>}
            {s.notice && <Note tone="warn">{s.notice}</Note>}
            {s.unresolved?.length > 0 && (
              <Note tone="warn">
                存在 {s.unresolved.length} 项文件操作需要核实，请勿重复派发。
                <Data title="查看现场" data={s.unresolved} />
              </Note>
            )}
            {p ? <Page key={p.id + page} /> : <Welcome />}
          </div>
        </main>
        {popup}
        {toast && (
          <div className="toast" role="status">
            {toast}
          </div>
        )}
      </div>
    </Context.Provider>
  )
}
function Welcome() {
  const { open } = ui()
  return (
    <>
      <Head title="我的研究空间" sub="在本机组织研究想法、实验与可复跑的工程。" />
      <section className="welcome">
        <div className="heroWords">
          <div className="kicker">研究起点</div>
          <h2>从一个问题开始</h2>
          <p>可以带着论文和源码进入，也可以先记录想法。每个方案都保留独立的代码、版本和证据。</p>
          <div className="actions">
            <B tone="primary" icon="plus" onClick={() => open(<NewProject />)}>
              新建研究项目
            </B>
            <B icon="play" onClick={() => open(<NewProject demo />)}>
              体验合成样例
            </B>
          </div>
        </div>
        <DotCloud />
      </section>
      <Panel title="研究流程" kind="flowPanel">
        <div className="steps">
          {[
            ['graph', '提出想法', '保留多段原文，区分偏好和硬约束。'],
            ['run', '对照实验', '审查实验边界，按授权执行独立方案。'],
            ['work', '交付成果', '固定来源与模块，在干净目录复跑验证。'],
          ].map(([i, t, d], n) => (
            <div key={i}>
              <span className="softIcon">
                <Icon name={i} size={20} />
              </span>
              <div>
                <h3>{t}</h3>
                <p>{d}</p>
              </div>
            </div>
          ))}
        </div>
      </Panel>
      <p className="footnote">本机隔离运行 · 默认关闭真实训练和模型自动派发</p>
    </>
  )
}
function Search() {
  const { s, go, choose, run } = ui(),
    [q, set] = state('')
  const ok = (x) => x.toLowerCase().includes(q.trim().toLowerCase())
  return (
    <Dialog title="搜索研究空间">
      <input
        autoFocus
        placeholder="项目名、想法编号或关键词"
        value={q}
        onChange={(e) => set(e.target.value)}
      />
      <div className="list">
        {s.projects
          .filter((p) => ok(p.id + p.name))
          .map((p) => (
            <button key={p.id} onClick={() => run(() => choose(p.id))}>
              <Icon name="folder" />
              {p.name}
              <Icon name="right" />
            </button>
          ))}
        {s.idea
          ?.filter((i) => ok(i.id + ' I' + i.number + ' ' + i.name + i.goal))
          .map((i) => (
            <button key={i.id} onClick={() => go('graph', i.id)}>
              <code>I{i.number}</code>
              {i.name}
              <Tag s={i.status} />
            </button>
          ))}
      </div>
    </Dialog>
  )
}
function ProjectPicker() {
  const { s, p, open, choose, run } = ui()
  return (
    <Dialog
      title="我的项目"
      sub="项目独立保存，不共享代码与科研资产。"
      actions={
        <>
          <B onClick={() => open(<NewProject demo />)}>合成样例</B>
          <B tone="primary" icon="plus" onClick={() => open(<NewProject />)}>
            新建项目
          </B>
        </>
      }
    >
      <div className="list">
        {s.projects.map((row) => (
          <button key={row.id} onClick={() => run(() => choose(row.id))}>
            <span className="softIcon">
              <Icon name="folder" />
            </span>
            <div className="grow">
              <b>{row.name}</b>
              <p>
                {row.ideas} 个想法 · {row.pending} 项待处理 · {row.works} 份可运行工程
              </p>
            </div>
            {row.id === p?.id && <Icon name="check" />}
          </button>
        ))}
      </div>
      {!s.projects.length && <Empty title="暂无项目" />}
    </Dialog>
  )
}
function NewProject({ demo = false }: any) {
  const { call, choose, notify, run } = ui(),
    [f, set, bind] = useForm({
      name: demo ? '点云几何与纹理联合优化' : '',
      goal: '',
      paper: '',
      source: demo ? '@fixture' : '',
      skip: true,
    })
  const [scan, scanned] = state(null),
    [ok, checked] = state(false)
  const inspect = async () => {
    const out = await call('import.preview', { source: f.source }, null)
    scanned(out)
    checked(false)
  }
  effect(() => {
    if (demo) run(inspect)
  }, [])
  const save = async () => {
    const p = await call(
      demo ? 'demo.prepare' : 'project.create',
      { ...f, confirmed: ok, signature: scan?.signature },
      null
    )
    await choose(p.id)
    notify(demo ? '样例已建立，尚未执行任何实验' : '项目已建立')
  }
  return (
    <Dialog
      title={demo ? '建立隔离样例' : '新建研究项目'}
      sub={
        demo
          ? '15 个合成点 · 5 个初始想法 · 一份多父提案 · 三份成果计划'
          : '有论文、无论文或空白工程均可开始。'
      }
      actions={
        <Submit
          icon="plus"
          disabled={!f.name.trim() || (!demo && !f.goal.trim()) || (!!f.source && (!scan || !ok))}
          onClick={save}
        >
          {demo ? '创建样例' : '建立项目'}
        </Submit>
      }
    >
      <FieldInput
        title="项目名称"
        {...bind('name')}
        placeholder="例如，室内点云几何优化"
        maxLength={100}
      />
      {demo ? (
        <Note>将用内置代码建立只读原版与 6 个独立方案。不会替你审批、启动实验或调用模型。</Note>
      ) : (
        <>
          <FieldInput
            title="研究目标"
            {...bind('goal')}
            area={3}
            placeholder="希望验证什么，怎样衡量？"
          />
          <FieldInput
            title="种子论文（可选）"
            {...bind('paper')}
            placeholder="论文标题、DOI 或文献编号"
          />
          <FieldInput
            title="原版源码（可选）"
            value={f.source}
            set={(v) => {
              set('source', v)
              scanned(null)
              checked(false)
            }}
            placeholder="导入目录中的子文件夹名"
            hint="将源码副本放进数据根下的 imports 子目录。留空时创建无原版工程。"
          />
          {f.source && (
            <div className="row">
              <B onClick={() => run(inspect)} icon="search">
                预览清单
              </B>
              <Check {...bind('skip')}>先跳过复现</Check>
            </div>
          )}
        </>
      )}
      {scan && (
        <>
          <h3>
            纳入 {scan.manifest.files.length} 个文件 · 排除 {scan.manifest.excluded.length} 项
          </h3>
          <p>
            {scan.manifest.git} · 修改或未跟踪 {scan.manifest.dirty.length} 项
          </p>
          <div className="manifest">
            {scan.manifest.files.map((x) => (
              <div key={x.path}>
                <Icon name="check" size={14} />
                <code>{x.path}</code>
                <span>{x.size} B</span>
              </div>
            ))}
            {scan.manifest.excluded.map((x) => (
              <div key={x.path}>
                <Icon name="close" size={14} />
                <code>{x.path}</code>
                <span>{x.reason}</span>
              </div>
            ))}
          </div>
          {scan.manifest.dirty.length > 0 && <Data title="有变动的文件" data={scan.manifest.dirty} />}
          <Check value={ok} set={checked}>
            已核对清单，确认必要文件齐备，并同意建立只读快照。
          </Check>
        </>
      )}
    </Dialog>
  )
}
function SystemHealth() {
  const { s, act, confirm, close, p } = ui(),
    h = s.health
  return (
    <Dialog
      title="本机服务与能力"
      sub="只统计本系统受控范围内的资源。"
      actions={
        p && (
          <B
            tone="danger"
            icon="stop"
            onClick={() =>
              confirm(
                '停止全部受管工作',
                '所有项目将停止派发，并要求受管执行器停止。无法核实归属的进程会保留为待核实。',
                () => act('run.stop', { scope: 'all' }, '已登记停止，请核对任务状态'),
                '停止全部',
                true
              )
            }
          >
            停止全部受管工作
          </B>
        )
      }
    >
      <Pair k="本地连接" v={location.origin} />
      <Pair k="会话" v="T3 主会话 · 通过 MCP 关联" />
      <Pair k="模型请求" v={s.resources.active + ' / 15 · 局部计数，全局未知'} />
      <Pair k="未知占用" v={s.resources.unknown + ' 路'} />
      <Pair k="CPU" v={h.cpu ? '隔离检查通过' : '不可用'} />
      <Pair k="GPU" v={h.gpu?.name || '未知'} />
      <Pair k="GPU 调度" v={s.validation_policy?.gpu_live ? (s.validation_policy.gpu_sharing ? "训练独占 · 轻量推理与评估可共享" : "单卡排队") : "关闭 · 未核实受管设备"} />
      <Pair k="个人知识库" v={h.knowledge?.state || '未刷新'} />
      <Pair k="监测于" v={date(h.updated, true)} />
      <Note>
        {s.autonomous ? '关闭浏览器不停止自主任务。暂停项目会停止当前受管 GPU 作业，保留已写入的检查点。' : '交互任务在授权宽限结束时停止。退出整个服务请使用本地停止入口。'}
      </Note>
    </Dialog>
  )
}
