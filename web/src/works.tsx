function Works() {
  const { s, p, open, act, confirm } = ui()
  return (
    <>
      <Head title="成果工程" sub="按独立提交组合方案，保留源节点与实验历史。">
        <B tone="primary" icon="plus" onClick={() => open(<Plan />)}>
          新建组合
        </B>
      </Head>
      <div className="cards">
        {s.work.map((w) => (
          <Panel key={w.id} title={w.name} sub={w.goal} action={<Tag s={w.status} />}>
            <div className="padded detailStack">
              <div className="workPath">
                {w.plan.items.map((x, i) => (
                  <div key={x.name}>
                    <span>
                      <Icon name="layers" size={15} />
                    </span>
                    <div className="grow">
                      <b>{label(x.name)}</b>
                      <p>{lookup(s.idea, x.idea)}</p>
                    </div>
                    <Stamp commit={x.commit} />
                  </div>
                ))}
              </div>
              <Pair k="环境" v={w.plan.dependencies} />
              <Pair k="数据" v={w.plan.data} />
              {w.conflicts.length > 0 && <Note tone="warn">{w.conflicts.join('；')}</Note>}
              {w.receipt?.status === 'runnable' && (
                <>
                  <h3>独立作用核验</h3>
                  <div className="effects">
                    {Object.entries(w.receipt.ablation_changed_rows).map(([m, n]) => (
                      <div key={m}>
                        <span>{label(m)}</span>
                        <div className="progress">
                          <i
                            style={{
                              width:
                                Math.min(
                                  100,
                                  (100 * Number(n)) / Math.max(1, w.receipt.metrics.points || Number(n))
                                ) + '%',
                            }}
                          />
                        </div>
                        <small>{String(n)} 行变化</small>
                      </div>
                    ))}
                  </div>
                  <div className="tags">
                    {Object.entries(w.receipt.metrics).map(([k, x]) => (
                      <code key={k}>
                        {k} {String(x)}
                      </code>
                    ))}
                  </div>
                </>
              )}
              {w.path && <Pair k="位置" v={<code>{w.path}</code>} />}
              <Data title="冻结的来源与选择" data={w.plan} />
              {w.receipt && <Data title="实际运行回执" data={w.receipt} />}
              <div className="actions">
                {w.status === 'planned' && (
                  <B
                    tone="primary"
                    icon="play"
                    onClick={() =>
                      confirm(
                        '集成并核验 ' + w.name,
                        <>
                          <p>
                            将独立检出固定版本，按选项适配入口，并在干净目录使用隔离 CPU
                            做一次小样验证。核验限时 24 秒，无 GPU、无外部网络。
                          </p>
                          <Code data={w.plan.order} />
                        </>,
                        async () => {
                          const out = await act(
                            'work.integrate',
                            { id: w.id, revision: w.revision, signature: w.signature, verify: true },
                            '集成检查已结束'
                          )
                          if (out.status !== 'runnable')
                            open(<Detail title="未通过复跑核验" data={out.receipt || out.conflicts} />)
                        },
                        '批准并核验'
                      )
                    }
                  >
                    集成并核验
                  </B>
                )}
                {w.status === 'runnable' && (
                  <a className="button primary" href={exportLink(p.id, w.id)}>
                    <Icon name="download" />
                    下载独立工程
                  </a>
                )}
                <B icon="copy" onClick={() => open(<Plan previous={w} />)}>
                  另存组合
                </B>
              </div>
            </div>
          </Panel>
        ))}
      </div>
      {!s.work.length && (
        <Panel>
          <Empty
            title="还没有成果工程"
            sub="先在方案中保存改动，再按文件选择来自不同想法的版本。"
            icon="work"
          >
            <B onClick={() => open(<Plan />)}>选择来源</B>
          </Empty>
        </Panel>
      )}
    </>
  )
}
function Plan({ previous = null }: any) {
  const { p, s, call, run, act } = ui(),
    [f, set, b] = useForm({
      name: previous ? previous.name + ' · 副本' : '',
      goal: previous?.goal || '',
      custom: !p.fixture || (previous && !previous.plan.fixture),
      command: '["main.py"]',
      dependencies: 'Python 3.12，标准库',
      data: '',
      expected: '',
    })
  const [picked, choose] = state({})
  const load = async (v, commit = null, old = null) => {
    const meta = await call('variant.diff', { id: v.id, commit: commit || v.commit })
    const item = {
      idea: v.idea,
      variant: v.id,
      name: v.module || v.name,
      files: [],
      commit: meta.commit,
      note: '',
      ...old,
    }
    const contract = {
      requires: item.requires || [],
      interfaces: item.interfaces || {},
      config: item.config || {},
      weights: item.weights || {},
      environment: item.environment || {},
      unit: item.unit || ['test.py'],
      ablation: item.ablation || ['main.py', '--skip', item.name],
    }
    choose((prev) => ({ ...prev, [v.id]: { meta, item, contract: fmt(contract) } }))
  }
  effect(() => {
    if (previous)
      run(async () => {
        for (const item of previous.plan.items)
          await load(named(s.variant, item.variant), item.commit, item)
      })
  }, [])
  const selected = Object.values(picked) as any[]
  const edit = (id, k, value) =>
    choose((prev) => ({ ...prev, [id]: { ...prev[id], item: { ...prev[id].item, [k]: value } } }))
  const save = async () => {
    const items = selected.map((z) =>
      f.custom
        ? {
            ...z.item,
            ...JSON.parse(z.contract),
            idea: z.item.idea,
            variant: z.item.variant,
            commit: z.item.commit,
            files: z.item.files,
            name: z.item.name,
          }
        : z.item
    )
    const a = { name: f.name, goal: f.goal, custom: !!f.custom, items }
    await act(
      'work.plan',
      f.custom
        ? {
            ...a,
            command: JSON.parse(f.command),
            expected: JSON.parse(f.expected),
            data: f.data,
            dependencies: f.dependencies,
          }
        : a,
      '组合已冻结，请核对依赖与冲突'
    )
  }
  return (
    <Dialog
      title="保存独立组合"
      wide
      sub="每一项都选择具体版本与文件，未选改动不会自动合入。"
      actions={
        <Submit
          onClick={save}
          disabled={!f.name || !f.goal || !selected.length || selected.some((x) => !x.item.files.length)}
        >
          冻结清单并检查
        </Submit>
      }
    >
      <div className="form2">
        <FieldInput title="工程名称" {...b('name')} />
        <FieldInput title="研究目标" {...b('goal')} />
      </div>
      {p.fixture && <Check {...b('custom')}>使用自定义验证契约</Check>}
      {!f.custom && (
        <Note>样例组合每项需要同时选择入口 main.py 和模块实现。检查会按依赖顺序适配共同入口。</Note>
      )}
      {s.variant.map((v) => {
        const x = picked[v.id]
        return (
          <div className="source" key={v.id}>
            <div className="between">
              <Check
                value={!!x}
                set={(on) => {
                  if (on) run(() => load(v))
                  else {
                    const q = { ...picked }
                    delete q[v.id]
                    choose(q)
                  }
                }}
              >
                {lookup(s.idea, v.idea)} / {v.name}
              </Check>
              <Stamp commit={v.commit} />
            </div>
            {x && (
              <>
                <Select
                  title="固定提交"
                  options={x.meta.versions.map((z) => [z, z])}
                  value={x.meta.commit}
                  set={(z) => run(() => load(v, z))}
                />
                {x.meta.files.length ? (
                  <Groups
                    items={x.meta.files.map((z) => [z, z])}
                    values={x.item.files}
                    set={(z) => edit(v.id, 'files', z)}
                  />
                ) : (
                  <p>该提交相对项目起点没有改动。</p>
                )}
                {f.custom && (
                  <>
                    <FieldInput title="模块名" value={x.item.name} set={(z) => edit(v.id, 'name', z)} />
                    <FieldInput
                      title="依赖、接口、配置、环境、权重、单测及消融命令"
                      area={7}
                      value={x.contract}
                      set={(z) => choose({ ...picked, [v.id]: { ...x, contract: z } })}
                    />
                  </>
                )}
                <FieldInput title="取舍说明" value={x.item.note} set={(z) => edit(v.id, 'note', z)} />
              </>
            )}
          </div>
        )
      })}
      {f.custom && (
        <>
          <FieldInput title="入口命令数组" {...b('command')} />
          <FieldInput title="依赖清单" {...b('dependencies')} />
          <FieldInput title="数据清单及准备方法" {...b('data')} />
          <FieldInput
            title="冻结的完整期望 JSON"
            area={6}
            hint="含数值 metrics、实际调用的 modules 列表和可比较的 points 或 result 数组。模块单测应返回 ok 为 true 的 JSON。"
            {...b('expected')}
          />
        </>
      )}
    </Dialog>
  )
}
function Assets() {
  const { p, s, open, run, call, act } = ui(),
    [tab, set] = state('assets')
  return (
    <>
      <Head title="科研资产" sub="本项目独立登记。外部知识仅保存带版本号的引用。">
        <B icon="link" onClick={() => open(<Knowledge />)}>
          引用知识库
        </B>
        <B tone="primary" icon="plus" onClick={() => open(<AssetForm />)}>
          登记资产
        </B>
      </Head>
      <Switch
        value={tab}
        set={set}
        items={[
          ['assets', '项目资产 ' + s.asset.length],
          ['refs', '知识引用 ' + s.reference.length],
        ]}
      />
      {tab === 'assets' ? (
        <Panel title="资产版本" sub={'只读文件目录 · projects/' + p.id + '/assets'}>
          <div className="list">
            {s.asset
              .slice()
              .reverse()
              .map((x) => (
                <button
                  key={x.id}
                  onClick={() =>
                    run(async () =>
                      open(<AssetInfo x={x} checked={await call('asset.check', { id: x.id })} />)
                    )
                  }
                >
                  <span className="softIcon">
                    <Icon name="asset" />
                  </span>
                  <div className="grow">
                    <b>
                      {x.name} · v{x.version}
                    </b>
                    <p>
                      {label(x.type)} / {x.location}
                    </p>
                  </div>
                  <Tag s={x.status} />
                  <Icon name="right" />
                </button>
              ))}
          </div>
          {!s.asset.length && (
            <Empty
              title="未登记项目资产"
              icon="asset"
              sub="从方案提交中定位源码，或登记本项目内的只读数据和权重。"
            />
          )}
        </Panel>
      ) : (
        <Panel title="按需查询引用" sub={s.health.knowledge?.state}>
          <div className="list">
            {s.reference.map((r) => (
              <button
                key={r.id}
                onClick={() =>
                  run(async () =>
                    open(<Detail title="引用回查" data={await call('reference.read', { id: r.id })} />)
                  )
                }
              >
                <Icon name="report" />
                <div className="grow">
                  <b>{r.title}</b>
                  <p>
                    {r.source} · 第 {r.start}–{r.end} 行 · {short(r.checksum)}
                  </p>
                </div>
                <small>{date(r.checked)}</small>
                <Icon name="right" />
              </button>
            ))}
          </div>
          {!s.reference.length && (
            <Empty icon="link" title="还没有引用" sub="检索共享文献、笔记或模板并选择片段。" />
          )}
        </Panel>
      )}
    </>
  )
}
function AssetForm({ prior = null }: any) {
  const { s, act, call, run } = ui(),
    [files, paths] = state([]),
    [f, set, b] = useForm({
      type: prior?.type || 'algorithm',
      name: prior?.name || '',
      variant: '',
      location: '',
      environment: '',
      description: '',
      idea: '',
    }),
    v = named(s.variant, f.variant)
  const load = async (id) => {
    set('variant', id)
    set('location', '')
    if (id) paths((await call('variant.diff', { id })).all)
  }
  return (
    <Dialog
      title={prior ? '另存资产版本' : '登记资产'}
      actions={
        <Submit
          disabled={!f.name || !f.location}
          onClick={() =>
            act('asset.register', {
              ...f,
              previous: prior?.id,
              commit: v?.commit,
              idea: v?.idea || f.idea,
            })
          }
        >
          登记
        </Submit>
      }
    >
      <FieldInput title="名称" {...b('name')} disabled={!!prior} />
      <Select
        title="类型"
        {...b('type')}
        disabled={!!prior}
        options={[
          'algorithm',
          'code',
          'split',
          'weights',
          'environment',
          'parameters',
          'evaluation',
          'plot',
          'data',
          'other',
        ]}
      />
      <Select
        title="引用来源"
        options={[
          ['', '本项目 assets 目录'],
          ...s.variant.map((v) => [v.id, v.name + ' · ' + short(v.commit)]),
        ]}
        value={f.variant}
        set={(id) => run(() => load(id))}
      />
      {v ? (
        <Select title="选择文件" {...b('location')} options={[['', '请选择文件'], ...files]} />
      ) : (
        <>
          <FieldInput
            title="相对位置"
            {...b('location')}
            hint="仅读取和校验该文件。版本更新请使用新的文件名。"
          />
          <Select
            title="关联想法"
            {...b('idea')}
            options={[['', '项目级'], ...s.idea.map((i) => [i.id, i.name])]}
          />
        </>
      )}
      <FieldInput title="环境" {...b('environment')} />
      <FieldInput title="用途与说明" {...b('description')} area={2} />
    </Dialog>
  )
}
function AssetInfo({ x, checked }: any) {
  const { act, s, open } = ui(),
    [status, set] = state(x.status),
    [evidence, choose] = state('')
  return (
    <Dialog
      title={x.name + ' v' + x.version}
      actions={
        <>
          <B onClick={() => open(<AssetForm prior={x} />)}>另存版本</B>
          <Submit
            onClick={() => act('asset.status', { id: x.id, revision: x.revision, status, evidence })}
          >
            更新状态
          </Submit>
        </>
      }
    >
      <Tag tone={checked.intact ? 'green' : 'red'}>
        {checked.intact ? '完整性验证通过' : '内容变动或文件缺失'}
      </Tag>
      <Pair k="所在位置" v={x.location} />
      <Pair k="版本摘要" v={<code>{x.digest}</code>} />
      <Data title={'被引用 ' + checked.used_by.length + ' 次'} data={checked.used_by} />
      <Select
        title="验证状态"
        options={['unverified', 'runnable', 'verified', 'stable', 'deprecated']}
        value={status}
        set={set}
      />
      <Select
        title="运行依据"
        value={evidence}
        set={choose}
        options={[
          ['', '选择对应的运行证据'],
          ...[...s.task, ...s.work]
            .filter((y) => ['succeeded', 'runnable'].includes(y.status))
            .map((y) => [y.id, y.name + ' · ' + short(y.id)]),
        ]}
      />
    </Dialog>
  )
}
function Knowledge() {
  const { s, call, act, run } = ui(),
    [q, query] = state(''),
    [path, scope] = state('01_Global'),
    [hits, found] = state(null),
    [note, show] = state(null),
    [idea, pick] = state(s.idea[0]?.id || '')
  const read = async (source, line = 1) => show(await call('knowledge.read', { source, line }))
  return (
    <Dialog
      title="检索共享知识"
      sub="每次读取会先检查主机和权限。仅保存来源、版本与行号，不复制知识库。"
      wide
      actions={
        <Submit
          disabled={!note || !idea}
          onClick={() =>
            act(
              'reference.add',
              { idea, source: note.file_path, line: note.start_line, checksum: note.checksum },
              '已记录可回查引用'
            )
          }
        >
          保存引用
        </Submit>
      }
    >
      <div className="row">
        <Select
          value={path}
          set={scope}
          options={[
            ['01_Global', '共享知识'],
            ['07_System/Templates', '公开模板'],
          ]}
        />
        <input placeholder="关键词" value={q} onChange={(e) => query(e.target.value)} />
        <Submit
          icon="search"
          disabled={!q}
          onClick={async () => {
            found((await call('knowledge.search', { q, path })).items)
            show(null)
          }}
        >
          检索
        </Submit>
      </div>
      {hits && (
        <div className="list">
          {hits.map((x) => (
            <button key={x.id} onClick={() => run(() => read(x.source))}>
              <Icon name="report" />
              {x.label}
              <Icon name="right" />
            </button>
          ))}
          {!hits.length && <p>未检索到匹配项。</p>}
        </div>
      )}
      {note && (
        <>
          <Pair k="来源" v={note.file_path} />
          <p className="prose">{note.content}</p>
          <div className="between">
            <small>
              第 {note.start_line}–{note.end_line} 行 · {short(note.checksum)}
            </small>
            {note.has_more && (
              <B onClick={() => run(() => read(note.file_path, note.next_start_line))}>下一片段</B>
            )}
          </div>
          <Select title="关联想法" value={idea} set={pick} options={s.idea.map((i) => [i.id, i.name])} />
        </>
      )}
    </Dialog>
  )
}
