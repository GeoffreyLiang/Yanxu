function Graph() {
  const { s, open, focus } = ui(),
    [which, set] = state(focus || s.idea[0]?.id || ''),
    [q, query] = state(''),
    [dir, group] = state('')
  effect(() => {
    if (focus) set(focus)
  }, [focus])
  const list = s.idea.filter(
    (i) =>
      (!dir || i.direction === dir) &&
      ('I' + i.number + ' ' + i.id + ' ' + i.name + ' ' + i.goal)
        .toLowerCase()
        .includes(q.trim().toLowerCase())
  )
  const current = named(list, which) || list[0]
  return (
    <>
      <Head title="想法演化" sub="管理状态、执行进度与科研结论分别记录。">
        <B icon="graph" onClick={() => open(<IdeaForm derive />)} disabled={!s.idea.length}>
          多父派生
        </B>
        <B tone="primary" icon="plus" onClick={() => open(<IdeaForm />)}>
          新建想法
        </B>
      </Head>
      <div className="columns split">
        <Panel
          title="项目关系图"
          action={
            <div className="row">
              <input
                className="narrow"
                value={q}
                placeholder="搜索编号或关键词"
                onChange={(e) => query(e.target.value)}
              />
              <Select
                value={dir}
                set={group}
                options={[['', '全部方向'], ...Array.from(new Set(s.idea.map((x) => x.direction)))]}
              />
            </div>
          }
        >
          {current ? (
            <Tree ideas={list} selected={current.id} select={set} />
          ) : (
            <Empty title={q ? '没有匹配的想法' : '从你的研究问题开始'} icon="graph">
              <B tone="primary" onClick={() => open(<IdeaForm />)}>
                提出想法
              </B>
            </Empty>
          )}
        </Panel>
        <div className="stack">
          {current ? (
            <IdeaDetail key={current.id} i={current} />
          ) : (
            <Panel title="研究节点">
              <Empty title="请选择或创建想法" icon="bulb" />
            </Panel>
          )}
        </div>
      </div>
    </>
  )
}
function IdeaForm({ derive = false, promote = null, initial = null }: any) {
  const { s, act, go, call, run } = ui()
  const [f, set, bind] = useForm({
    name: promote?.name || '',
    goal: '',
    direction: initial?.direction || '',
    paragraphs: '',
    guidance: '',
    constraints: '',
    acceptance: '',
  })
  const [selected, setParents] = state(initial ? { [initial.id]: '' } : {})
  const [versions, setVersions] = state({})
  const [pinned, setPinned] = state({})
  const chooseSource = (idea, id) => {
    setParents((prev) => ({ ...prev, [idea]: id }))
    if (!id) return
    setPinned((prev) => ({ ...prev, [id]: named(s.variant, id).commit }))
    run(async () => {
      const meta = await call('variant.diff', { id })
      setVersions((prev) => ({ ...prev, [id]: meta.versions }))
    })
  }
  const save = async () => {
    const parents = Object.keys(selected).map((id) => {
      const v = named(s.variant, selected[id])
      return { idea: id, variant: v?.id, commit: v ? pinned[v.id] || v.commit : undefined }
    })
    const a = { ...f, paragraphs: f.paragraphs.split(/\n\s*\n/).filter((x) => x.trim()), parents }
    if (promote)
      await act(
        'variant.promote',
        {
          name: f.name,
          goal: f.goal,
          paragraphs: a.paragraphs,
          id: promote.id,
          revision: promote.revision,
        },
        '已提交提升提案',
        () => go('inbox')
      )
    else
      await act('idea.propose', a, parents.length ? '继承提案待审批' : '已保存研究原文', (x) =>
        go(parents.length ? 'inbox' : 'graph', x.id)
      )
  }
  return (
    <Dialog
      title={promote ? '提升方案为子想法' : derive ? '提交继承提案' : '提出研究想法'}
      wide
      actions={
        <Submit
          onClick={save}
          disabled={
            !f.name.trim() ||
            !f.goal.trim() ||
            (!promote && !f.paragraphs.trim()) ||
            (derive && Object.keys(selected).length === 0)
          }
        >
          {derive || promote ? '提交审批' : '创建并激活'}
        </Submit>
      }
    >
      <div className="form2">
        <FieldInput title="想法标题" {...bind('name')} maxLength={100} />
        {!promote && <FieldInput title="研究方向" {...bind('direction')} placeholder="例如，几何处理" />}
      </div>
      <FieldInput title="研究目标" {...bind('goal')} placeholder="要验证的假设与预期变化" />
      <FieldInput
        title="原文"
        {...bind('paragraphs')}
        area={4}
        placeholder="按原意输入，可用空行分段。"
        hint={promote ? '留空时将保存提升来源。' : '保留输入文本，可在后续追加。'}
      />
      {!promote && (
        <>
          <div className="form2">
            <FieldInput
              title="引导与偏好"
              {...bind('guidance')}
              area={2}
              placeholder="优先考虑曲率，可另找方法"
            />
            <FieldInput
              title="硬约束"
              {...bind('constraints')}
              area={2}
              placeholder="禁止改变数据划分"
            />
          </div>
          <FieldInput
            title="验收条件"
            {...bind('acceptance')}
            placeholder="评价范围、对照条件与判断标准"
          />
        </>
      )}
      {derive && (
        <>
          <Note>先选来源快照，继承内容将在审批时逐项确认。审批前不创建融合目录。</Note>
          {s.idea
            .filter((i) => i.status !== 'pending')
            .map((i) => (
              <div className="between" key={i.id}>
                <Check
                  value={i.id in selected}
                  set={(v) => {
                    const z = { ...selected }
                    if (v) z[i.id] = ''
                    else delete z[i.id]
                    setParents(z)
                  }}
                >
                  I{i.number} · {i.name}
                </Check>
                {i.id in selected && (
                  <Select
                    value={selected[i.id]}
                    set={(v) => chooseSource(i.id, v)}
                    options={[
                      ['', '仅资料快照'],
                      ...s.variant
                        .filter((v) => v.idea === i.id)
                        .map((v) => [v.id, v.name + ' · ' + short(v.commit)]),
                    ]}
                  />
                )}
                {selected[i.id] && versions[selected[i.id]] && (
                  <Select
                    title="冻结版本"
                    value={pinned[selected[i.id]]}
                    set={(commit) => setPinned((prev) => ({ ...prev, [selected[i.id]]: commit }))}
                    options={versions[selected[i.id]].map((commit) => [
                      commit,
                      short(commit) +
                        (named(s.variant, selected[i.id]).commit === commit ? ' · 当前' : ' · 历史'),
                    ])}
                  />
                )}
              </div>
            ))}
        </>
      )}
      {promote && (
        <Note>
          将冻结 {promote.name} 的提交 {short(promote.commit)}，原方案及历史实验继续保留。
        </Note>
      )}
    </Dialog>
  )
}
function IdeaDetail({ i }: any) {
  const { s, p, open, go, act, call, run } = ui()
  const [sel, pick] = state(''),
    vars = s.variant.filter((v) => v.idea === i.id),
    v = named(vars, sel) || vars[0]
  const binding = s.binding.find((x) => x.idea === i.id && x.active)
  const disabled = i.status !== 'active'
  return (
    <>
      <Panel
        title={
          <>
            <code>I{i.number}</code> {i.name}
          </>
        }
        action={
          <Tool
            icon="edit"
            title="补充原文与管理状态"
            disabled={i.status === 'pending'}
            onClick={() => open(<EditIdea i={i} />)}
          />
        }
      >
        <div className="padded detailStack">
          <div className="tags">
            <Tag s={i.status} />
            <Tag tone="blue">
              {Object.entries(i.execution)
                .map(([k, n]) => n + ' ' + k)
                .join(' · ')}
            </Tag>
            <Tag>{i.conclusion}</Tag>
          </div>
          <p className="prominent">{i.goal}</p>
          {s.t3.desktop && (
            <div className="actions">
              <DesktopLink idea={i} />
              {i.status === 'draft' &&
                (s.decision.some(
                  (d) =>
                    d.type === 'activation' &&
                    d.idea === i.id &&
                    d.subject_rev === i.revision &&
                    pending(d)
                ) ? (
                  <B icon="inbox" onClick={() => go('inbox')}>
                    激活申请待审
                  </B>
                ) : (
                  <B
                    icon="inbox"
                    onClick={() =>
                      act(
                        'review.request',
                        { kind: 'activation', params: { id: i.id, revision: i.revision } },
                        '激活申请已发至 T3，批准后可创建方案'
                      )
                    }
                  >
                    申请激活草稿
                  </B>
                ))}
            </div>
          )}
          <details open>
            <summary>原文与边界 · {i.paragraphs.length} 段</summary>
            <div className="paragraphs">
              {i.paragraphs.map((x, j) => (
                <p key={j}>{x.text}</p>
              ))}
            </div>
            <Pair k="偏好" v={i.guidance || '未指定'} />
            <Pair k="硬约束" v={i.constraints || '未指定'} />
            <Pair k="验收" v={i.acceptance || '未指定'} />
          </details>
          {s.edges
            .filter((x) => x.child === i.id)
            .map((e) => (
              <Pair key={e.id} k={'来自 ' + lookup(s.idea, e.parent)} v={e.take.map(label).join('、')} />
            ))}
          {s.edges.some((e) => e.child === i.id) && (
            <B
              icon="link"
              onClick={() =>
                run(async () =>
                  open(
                    <Detail title="已批准的继承材料" data={await call('inherited', { idea: i.id })} />
                  )
                )
              }
            >
              核对继承材料
            </B>
          )}
          {i.status === 'pending' ? (
            <B tone="primary" onClick={() => go('inbox')}>
              查看待审进度
            </B>
          ) : (
            <div className="actions">
              <B icon="graph" onClick={() => open(<IdeaForm derive initial={i} />)}>
                派生
              </B>
              <B icon="edit" onClick={() => open(<Conclusion i={i} />)}>
                记录结论
              </B>
            </div>
          )}
        </div>
      </Panel>
      <Panel
        title={'独立方案 · ' + vars.length}
        action={
          <B icon="plus" disabled={disabled} onClick={() => open(<VariantForm i={i} />)}>
            新方案
          </B>
        }
      >
        {v ? (
          <div className="padded detailStack">
            <Select
              options={vars.map((x) => [x.id, x.name + ' · ' + short(x.commit)])}
              value={v.id}
              set={pick}
            />
            <Pair k="提交" v={<Stamp commit={v.commit} />} />
            <Pair k="工作区" v={<code>{v.path}</code>} />
            {v.conflicts?.length > 0 && <Note tone="warn">{v.conflicts.join('；')}</Note>}
            <div className="actions">
              <B icon="edit" onClick={() => open(<EditCode v={v} />)}>
                代码与版本
              </B>
              <B disabled={disabled} onClick={() => open(<IdeaForm promote={v} />)}>
                提升方案
              </B>
              <B
                tone="primary"
                icon="plus"
                disabled={disabled || v.status === 'conflict'}
                onClick={() => open(<RoundForm v={v} />)}
              >
                实验轮次
              </B>
            </div>
          </div>
        ) : (
          <Empty
            icon="layers"
            title="暂无独立方案"
            sub={disabled ? '激活后可派生工作区' : '从原版或自建起点独立检出。'}
          />
        )}
      </Panel>
      <Panel
        title="T3 主会话"
        action={
          <B icon="link" onClick={() => open(<Connect i={i} v={v} />)}>
            {binding ? '管理关联' : '关联 T3'}
          </B>
        }
      >
        <div className="padded detailStack">
          <p>
            {binding
              ? (binding.mode === 't3' ? 'T3 已关联 · ' : '旧版关联 · ') + short(binding.thread)
              : s.t3.desktop
                ? '首次创建会自动关联。换绑或恢复需你确认。'
                : '在主会话中通过研序 MCP 申请关联。'}
          </p>
          <div className="actions">
            <B
              onClick={() =>
                run(async () =>
                  open(
                    <Detail
                      title="按需上下文"
                      data={await call('context.get', { idea: i.id, variant: v?.id })}
                    />
                  )
                )
              }
            >
              查看上下文
            </B>
            <a className="button" href={exportLink(p.id, i.id)}>
              <Icon name="download" />
              交接包
            </a>
            <B onClick={() => open(<Memo i={i} />)}>研究记忆</B>
          </div>
        </div>
      </Panel>
    </>
  )
}
function EditIdea({ i }: any) {
  const { act } = ui(),
    [f, set, b] = useForm({
      status: i.status,
      guidance: i.guidance,
      constraints: i.constraints,
      acceptance: i.acceptance,
      direction: i.direction,
    }),
    [text, change] = state('')
  return (
    <Dialog
      title="补充原文与管理状态"
      actions={
        <Submit
          onClick={() =>
            f.status === 'active' && i.status !== 'active'
              ? act(
                  'review.request',
                  { kind: 'activation', params: { id: i.id, revision: i.revision } },
                  '已提交恢复申请'
                )
              : act('idea.extend', {
                  ...f,
                  status: f.status === i.status ? undefined : f.status,
                  id: i.id,
                  revision: i.revision,
                  ...(text.trim() ? { paragraphs: [text] } : {}),
                })
          }
        >
          保存
        </Submit>
      }
    >
      <Select title="管理状态" {...b('status')} options={['active', 'draft', 'shelved', 'archived']} />
      {f.status === 'active' && i.status !== 'active' && (
        <Note>本次只提交恢复申请，其他修改请在恢复后另行保存。</Note>
      )}
      <FieldInput title="方向" {...b('direction')} />
      <FieldInput title="追加原文" area={3} value={text} set={change} hint="原有记录保持不变。" />
      <FieldInput title="偏好" {...b('guidance')} />
      <FieldInput title="硬约束" {...b('constraints')} />
      <FieldInput title="验收条件" {...b('acceptance')} />
    </Dialog>
  )
}
function Conclusion({ i }: any) {
  const { s, act } = ui(),
    [f, set, b] = useForm({ conclusion: '结论不确定', scope: '', evidence: [] })
  const options = [...s.task, ...s.memory]
    .filter((x) => x.idea === i.id)
    .map((x) => [x.id, (x.name || x.text.slice(0, 34)) + ' · ' + short(x.id)])
  return (
    <Dialog
      title="登记科研结论"
      actions={
        <Submit
          disabled={!f.evidence.length || !f.scope}
          onClick={() => act('idea.extend', { ...f, id: i.id, revision: i.revision })}
        >
          保存结论
        </Submit>
      }
    >
      <Select
        title="结论"
        {...b('conclusion')}
        options={['尚未验证', '初步有效', '部分有效', '已验证有效', '当前证据不支持', '结论不确定']}
      />
      <FieldInput title="适用数据范围与依据" area={3} {...b('scope')} />
      <h3>选择证据</h3>
      <Groups items={options} values={f.evidence} set={(v) => set('evidence', v)} />
      {!options.length && <Note>请先完成实验，或追加有来源的研究记忆。</Note>}
    </Dialog>
  )
}
function Memo({ i }: any) {
  const { s, act } = ui(),
    [f, set, b] = useForm({ category: 'hypothesis', text: '', sources: [] })
  const entries = s.memory.filter((m) => m.idea === i.id)
  const opts = [...entries, ...s.task.filter((x) => x.idea === i.id)].map((x) => [
    x.id,
    (x.text || x.name).slice(0, 50) + ' · ' + short(x.id),
  ])
  return (
    <Dialog
      title="研究记忆"
      sub={'事件截至 #' + s.cursor + ' · 更正会追加新记录'}
      actions={
        <Submit disabled={!f.text} onClick={() => act('memory.add', { ...f, idea: i.id })}>
          追加记忆
        </Submit>
      }
    >
      {entries.map((m) => (
        <Data key={m.id} title={m.category + ' · ' + m.text.slice(0, 46)} data={m} />
      ))}
      <Select
        title="类型"
        {...b('category')}
        options={[
          ['hypothesis', '假设'],
          ['summary', '摘要'],
          ['failure', '失败经验'],
          ['correction', '更正'],
          ['review', '评审意见'],
        ]}
      />
      <FieldInput title="内容" area={3} {...b('text')} />
      <Groups items={[[i.id, '想法原文'], ...opts]} values={f.sources} set={(v) => set('sources', v)} />
    </Dialog>
  )
}
function VariantForm({ i }: any) {
  const { s, act } = ui(),
    [name, set] = state(''),
    [src, choose] = state('')
  const options = s.variant.filter((x) => x.idea === i.id)
  return (
    <Dialog
      title="派生独立方案"
      actions={
        <Submit
          disabled={!name}
          onClick={() =>
            act(
              'variant.create',
              {
                idea: i.id,
                revision: i.revision,
                name,
                from_variant: src,
                commit: named(options, src)?.commit,
              },
              '已创建独立工作区'
            )
          }
        >
          创建方案
        </Submit>
      }
    >
      <FieldInput title="方案名" value={name} set={set} />
      <Select
        title="来源"
        value={src}
        set={choose}
        options={[
          ['', '当前想法的起点'],
          ...options.map((x) => [x.id, x.name + ' · ' + short(x.commit)]),
        ]}
      />
      <Note>每位写入者使用独立方案。合并前不会更改其他方案的文件。</Note>
    </Dialog>
  )
}
function EditCode({ v }: any) {
  const { call, act, run } = ui(),
    [meta, info] = state(null),
    [file, path] = state(''),
    [body, code] = state(''),
    [why, reason] = state(''),
    [readOnly, lock] = state(false)
  effect(() => {
    run(async () => info(await call('variant.diff', { id: v.id })))
  }, [])
  const load = async (name) => {
    path(name)
    if (!name) {
      code('')
      lock(false)
      return
    }
    const z = await call('variant.diff', { id: v.id, file: name })
    code(z.content)
    lock(z.remaining > 0)
  }
  return (
    <Dialog
      wide
      title={v.name + ' · 代码与版本'}
      sub={'当前提交 ' + v.commit}
      actions={
        <>
          <Submit
            tone=""
            disabled={!why}
            onClick={() =>
              act(
                'variant.save',
                { id: v.id, revision: v.revision, reason: why },
                '已核对工作区并保存变更'
              )
            }
          >
            登记本地改动
          </Submit>
          <Submit
            disabled={!why || !file || readOnly || !body}
            onClick={() =>
              act(
                'variant.save',
                { id: v.id, revision: v.revision, reason: why, changes: { [file]: body } },
                '检查点已保存'
              )
            }
          >
            提交此文件
          </Submit>
        </>
      }
    >
      {meta && (
        <>
          <Data
            title={'相对起点的变更 · ' + meta.files.length + ' 个文件'}
            data={{ files: meta.files, versions: meta.versions }}
          />
          <div className="form2">
            <Select
              title="现有文件"
              options={[['', '新建文件'], ...meta.all]}
              value={meta.all.includes(file) ? file : ''}
              set={(v) => run(() => load(v))}
            />
            <FieldInput
              title="项目内文件名"
              value={file}
              set={path}
              disabled={readOnly}
              placeholder="main.py"
            />
          </div>
          <FieldInput
            title="UTF-8 文件内容"
            area={12}
            className="editor"
            value={body}
            set={code}
            disabled={readOnly}
          />
          {readOnly && (
            <Note tone="warn">该文件超过 16,000 字符，仅展示开头。请在独立目录完成修改后登记。</Note>
          )}
          <FieldInput
            title="修改原因"
            value={why}
            set={reason}
            hint="登记本地改动会核对当前方案内所有文件，包含被 Git 忽略的配置。"
          />
        </>
      )}
    </Dialog>
  )
}
