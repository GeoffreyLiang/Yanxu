function Comparison() {
  const { s, open } = ui()
  const all = s.task.filter((t) => t.status === 'succeeded' && t.metrics)
  const [rid, choose] = state(''),
    [metric, change] = state(''),
    [focus, pick] = state(0)
  if (!all.length)
    return (
      <Empty
        icon="bars"
        title="还没有可比较的实验"
        sub="实验结束后可在这里按冻结的数据和评价协议比较候选。"
      />
    )
  const refRound = named(s.round, rid) || named(s.round, all.at(-1).round)
  const rows = all.filter(
    (t) =>
      t.dataset_blob === refRound.dataset_blob &&
      t.split === refRound.split &&
      t.protocol === refRound.protocol &&
      t.idea === refRound.idea
  )
  const keys = Array.from(
    new Set<string>(
      rows.flatMap((t) => Object.keys(t.metrics).filter((k) => typeof t.metrics[k] === 'number'))
    )
  )
  const key = keys.includes(metric)
    ? metric
    : keys.find((k) => k.toLowerCase().includes('mae')) || keys[0]
  const tasks = rows.filter((t) => Number.isFinite(t.metrics[key]))
  const values = tasks.map((t) => t.metrics[key])
  const lo = Math.min(...values),
    hi = Math.max(...values)
  const selected = Math.min(focus, Math.max(0, tasks.length - 1))
  const ratio = (v) => (hi === lo ? 0.5 : (v - lo) / (hi - lo))
  const loc = (n) => (values.length > 1 ? 6 + (n * 88) / (values.length - 1) : 50)
  const xy = values.map((v, n) => loc(n) * 6 + ',' + (141 - ratio(v) * 115))
  return (
    <Panel
      title="候选结果对比"
      sub="只组合相同想法、数据快照、划分和评价协议的结果。横轴按登记顺序排列。"
    >
      <div className="padded detailStack">
        <Select
          title="对照轮次"
          value={refRound.id}
          set={(v) => {
            choose(v)
            pick(0)
          }}
          options={s.round
            .filter((r) => all.some((t) => t.round === r.id))
            .map((x) => [x.id, x.name + ' · ' + short(x.commit)])}
        />
        <p>
          {refRound.split} · {refRound.protocol}
        </p>
        <div className="actions">
          {keys.map((k) => (
            <B
              key={k}
              tone={k === key ? 'soft' : ''}
              onClick={() => {
                change(k)
                pick(0)
              }}
            >
              {k}
            </B>
          ))}
        </div>
        {tasks.length > 0 ? (
          <>
            <div className="yxChart">
              <div className="between">
                <small>
                  {key} · 第 {selected + 1} 次
                </small>
                <b>{values[selected]}</b>
              </div>
              <svg
                viewBox="0 0 600 156"
                role="img"
                aria-label={key + '，按登记顺序 ' + values.join('，')}
              >
                {[26, 55, 84, 113, 141].map((y) => (
                  <line x1="20" x2="580" y1={y} y2={y} key={y} stroke="#d6e7e2" strokeDasharray="5 3" />
                ))}
                <polyline
                  points={xy.join(' ')}
                  stroke="#087465"
                  fill="none"
                  strokeWidth="2.5"
                  strokeLinejoin="round"
                />
                {values.map((v, n) => (
                  <circle
                    key={n}
                    cx={loc(n) * 6}
                    cy={141 - ratio(v) * 115}
                    r={n === selected ? 7 : 4.5}
                    stroke="white"
                    strokeWidth={2}
                    fill={n === selected ? '#b06522' : '#087465'}
                    onClick={() => pick(n)}
                  >
                    <title>{v}</title>
                  </circle>
                ))}
              </svg>
              <div className="between">
                <small>最小 {lo}</small>
                <small>最大 {hi}</small>
              </div>
            </div>
            <div className="yxRows">
              {tasks.map((t, n) => (
                <button
                  key={t.id}
                  className={'yxDecision ' + (selected === n ? 'yxChosen' : '')}
                  onClick={() => pick(n)}
                >
                  <div>
                    <b>{'#' + (n + 1) + '　' + lookup(s.variant, t.variant)}</b>
                    <p>
                      {Object.entries(t.config)
                        .map(([k, v]) => k + ' = ' + v)
                        .join(' · ') || '默认配置'}{' '}
                      · {t.seconds.toFixed(2)} 秒
                    </p>
                  </div>
                  <span>{values[n]}</span>
                </button>
              ))}
            </div>
            <B icon="arrow" onClick={() => open(<Log t={tasks[selected]} />)}>
              查看选中尝试及原始指标
            </B>
          </>
        ) : (
          <Note>所选轮次没有可展示的数值指标。</Note>
        )}
      </div>
    </Panel>
  )
}
