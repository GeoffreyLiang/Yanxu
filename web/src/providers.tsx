type ProviderRow = { id: string; name: string; url: string; model: string; hasHeaders: boolean }
type ProviderList = { active: string | null; revision: string; items: ProviderRow[] }

function ProviderPresets() {
  const { busy, run } = ui()
  const [data, setData] = state<ProviderList>(null)
  const [form, setForm] = state(null)
  const [issue, setIssue] = state('')
  const [message, setMessage] = state('')
  const [remove, setRemove] = state('')
  const api = '/api/t3/presets'
  effect(() => {
    let current = true
    request(api, { action: 'list' })
      .then((value) => {
        if (current) setData(value)
      })
      .catch((e) => {
        if (current) setIssue(e.message)
      })
    return () => {
      current = false
    }
  }, [])
  const original = data?.items.find((x) => x.id === form?.id)
  const changed = original && original.url !== form.url.trim().replace(/\/+$/, '')
  const editingActive = !!original && data.active === form.id
  function edit(row?: ProviderRow) {
    setForm({ id: '', name: '', url: '', model: '', ...row, key: '' })
    setRemove('')
    setIssue('')
    setMessage('')
  }
  function commit(action: string, id: string, activate = false) {
    return run(async () => {
      setIssue('')
      setMessage(activate ? '正在切换，等待 Linux T3 重新连接…' : '')
      try {
        const updated = await request(api, {
          ...(action === 'save' ? form : {}),
          action,
          id,
          activate,
          revision: data.revision,
        })
        setData(updated)
        setForm(null)
        setRemove('')
        setMessage(
          activate
            ? '已切换，Linux T3 已重新连接。'
            : action === 'delete'
              ? '预设已删除。'
              : '预设已保存。'
        )
      } catch (e) {
        setMessage('')
        setIssue(e.message)
      }
    })
  }
  const valid =
    form &&
    form.name.trim() &&
    form.model.trim() &&
    form.url.trim() &&
    (form.key.trim() || (original && !changed))
  return (
    <Dialog title="供应商预设" sub="研序科研 · Linux T3 · Codex" wide>
      <div className="yxPresets">
        {issue && (
          <div role="alert">
            <Note tone="warn">{issue}</Note>
          </div>
        )}
        {message && (
          <div role="status" className="yxPresetMessage">
            {message}
          </div>
        )}
        {!data && !issue && <p>正在读取预设…</p>}
        {data && !form && (
          <>
            <div className="yxPresetBar">
              <strong>已保存的连接 · {data.items.length}</strong>
              <B tone="primary" icon="plus" disabled={busy} onClick={() => edit()}>
                新增预设
              </B>
            </div>
            {data.items.length === 0 && <p>添加第一个支持 Responses API 的供应商。</p>}
            {data.items.map((x) => {
              const active = x.id === data.active
              return (
                <div key={x.id} className={'yxPresetRow' + (active ? ' isActive' : '')}>
                  <div>
                    <strong>{x.name}</strong>
                    {active && <span className="yxPresetBadge">使用中</span>}
                    <p>{x.model}</p>
                    <small>{x.url}</small>
                  </div>
                  <div className="yxPresetActions">
                    {remove === x.id ? (
                      <>
                        <B disabled={busy} onClick={() => setRemove('')}>
                          取消
                        </B>
                        <B disabled={busy} tone="danger" onClick={() => commit('delete', x.id)}>
                          确认删除
                        </B>
                      </>
                    ) : (
                      <>
                        {!active && (
                          <B disabled={busy} tone="primary" onClick={() => commit('use', x.id, true)}>
                            切换
                          </B>
                        )}
                        <B disabled={busy} onClick={() => edit(x)}>
                          编辑
                        </B>
                        {!active && (
                          <B disabled={busy} tone="dangerSoft" onClick={() => setRemove(x.id)}>
                            删除
                          </B>
                        )}
                      </>
                    )}
                  </div>
                </div>
              )
            })}
            <p className="yxPresetHint">
              切换会短暂重启 Linux T3，影响此环境的全部项目。已有会话可能保留原模型，请在 T3
              核对。后续消息和上下文将发送给选中的供应商。
            </p>
          </>
        )}
        {form && (
          <>
            <div className="yxPresetBar">
              <strong>{original ? '编辑预设' : '新增预设'}</strong>
              <B
                disabled={busy}
                icon="back"
                onClick={() => {
                  setForm(null)
                  setIssue('')
                }}
              >
                返回列表
              </B>
            </div>
            <FieldInput
              title="预设名称"
              maxLength={60}
              placeholder="例如 实验室网关"
              disabled={busy}
              value={form.name}
              set={(name) => setForm({ ...form, name })}
            />
            <FieldInput
              title="接口地址 · Base URL"
              autoComplete="off"
              placeholder="https://api.openai.com/v1"
              hint="使用兼容 Responses API 的基础地址。远程使用 HTTPS，本机可用 HTTP。"
              disabled={busy}
              value={form.url}
              set={(url) => setForm({ ...form, url })}
            />
            <FieldInput
              title="默认模型 ID"
              autoComplete="off"
              placeholder="填写供应商提供的模型 ID"
              disabled={busy}
              value={form.model}
              set={(model) => setForm({ ...form, model })}
            />
            <FieldInput
              title="API Key"
              autoComplete="new-password"
              type="password"
              spellCheck={false}
              placeholder={original && !changed ? '已保存，留空沿用现有密钥' : '输入 API Key'}
              hint="密钥保存在 WSL 当前用户的私有文件中，网页不回显已保存的密钥。"
              disabled={busy}
              value={form.key}
              set={(key) => setForm({ ...form, key })}
            />
            {changed && <Note tone="warn">更换地址须重新输入密钥，原地址的附加请求头不会带过去。</Note>}
            {editingActive && <Note tone="warn">保存将更新当前连接并短暂重启 Linux T3。</Note>}
            <div className="yxPresetActions">
              {!editingActive && (
                <B disabled={busy || !valid} onClick={() => commit('save', form.id)}>
                  仅保存
                </B>
              )}
              <B tone="primary" disabled={busy || !valid} onClick={() => commit('save', form.id, true)}>
                {editingActive ? '保存并应用' : '保存并切换'}
              </B>
            </div>
          </>
        )}
      </div>
    </Dialog>
  )
}
