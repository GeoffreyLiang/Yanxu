function RoundForm({ v, retry = null, prior = null, evaluationFiles = [] }: any) {
  const { p, s, act, go } = ui(),
    demo = p.fixture
  const [f, set, b] = useForm({
    name: v.name + ' · 对照实验',
    device: 'cpu',
    purpose: prior?.purpose || 'validation',
    split_role: prior?.split_role || 'validation',
    stage: prior?.stage || '方法验证',
    method: demo ? '固定样例上比较处理强度' : '',
    protocol: demo ? 'z_mae 与 rgb_mae，均越低越好' : '',
    split: demo ? '固定 15 点，全量评价，无训练集' : '',
    dataset: demo ? 'sample.json' : '',
    weights: 'none',
    environment: 'Python 3.12 · 标准库',
    command: '["main.py"]',
    seed: 42,
    seed_flag: demo ? '--seed' : '',
    space: demo ? '{"strength":[1,0.6]}' : '{}',
    max_count: demo ? 2 : 1,
    retries: 0,
    timeout: demo ? 5 : s.autonomous ? 7200 : 30,
    seconds_budget: demo ? 10 : s.autonomous ? 7200 : 30,
    stop_rule: '完成候选、命中阈值或预算用完即停',
    metric: '',
    op: '<=',
    value: 0,
    repair_files: '',
    evaluation_files: (prior?.evaluation_files || evaluationFiles).join('\n'),
    output_files: (prior?.output_files || []).join('\n'),
    assets: [],
    gpu: s.validation_policy?.gpu_name || '',
    checkpoint_mib: 128,
    memory_mib: prior?.memory_mib || 4096,
    hours: null,
    gpu_budget: null,
    basis: '',
    paper_metrics: '{}',
    comparable: false,
    protocol_gap: '',
    ...(retry
      ? {
          name: (prior.name + ' · 修复重跑').slice(0, 120),
          device: prior.device,
          dataset: prior.dataset,
          method: prior.method,
          protocol: prior.protocol,
          split: prior.split,
          weights: prior.weights,
          environment: prior.environment,
          command: JSON.stringify(prior.command),
          seed: prior.seed,
          seed_flag: prior.seed_flag,
          space: JSON.stringify(
            Object.fromEntries(Object.entries(retry.config).map(([k, x]) => [k, [x]]))
          ),
          max_count: 1,
          timeout: prior.timeout,
          seconds_budget: prior.timeout,
          stop_rule: prior.stop_rule,
          assets: prior.assets.map((x) => x.id),
          parent_round: prior.id,
          retry_of: retry.id,
        }
      : {}),
  })
  const save = async () => {
    const a = {
      ...f,
      command: JSON.parse(f.command),
      space: JSON.parse(f.space),
      paper_metrics: JSON.parse(f.paper_metrics),
      target: f.metric ? { metric: f.metric, op: f.op, value: f.value } : null,
      output_files:
        f.device === 'cpu'
          ? f.output_files
              .split('\n')
              .map((x) => x.trim())
              .filter(Boolean)
          : [],
      evaluation_files:
        f.device === 'cpu'
          ? f.evaluation_files
              .split('\n')
              .map((x) => x.trim())
              .filter(Boolean)
          : [],
      repair_files: f.repair_files
        .split('\n')
        .map((x) => x.trim())
        .filter(Boolean),
    }
    await act(
      'round.propose',
      { ...a, variant: v.id, revision: v.revision, commit: v.commit },
      s.autonomous ? '已核对方案，请查看任务状态' : '已提交，请核对授权边界',
      () => go(s.autonomous ? 'run' : 'inbox')
    )
  }
  return (
    <Dialog
      title={retry ? '重新评估并重跑' : '提出实验轮次'}
      wide
      sub={v.name + ' · ' + short(v.commit) + (s.autonomous ? ' · 方向内自主验证' : ' · 提交后需要单独批准')}
      actions={
        <Submit disabled={!f.name || !f.method || !f.protocol || !f.split || !f.dataset} onClick={save}>
          {s.autonomous ? f.device==="gpu" && !s.validation_policy?.gpu_live ? "核对设备与预算" : "提交并排队" : "提交审批"}
        </Submit>
      }
    >
      <div className="form2">
        {s.autonomous && <>
          <FieldInput title="验证阶段" {...b('stage')} />
          <Select title="用途" {...b('purpose')} options={[["validation","验证"],["check","环境核验"],["baseline","固定对照"],["optimization","调参"],["training","训练"],["finetune","微调"],["inference","推理"],["evaluation","评估"]]} />
          <Select title="划分角色" {...b('split_role')} options={[["validation","验证"],["training","训练"],["test","正式测试"]]} />
        </>}
        <FieldInput title="轮次名" {...b('name')} />
        <Select
          title="申请设备"
          {...b('device')}
          options={[
            ['cpu', 'CPU · 本机隔离'],
            ['gpu', s.validation_policy?.gpu_live ? 'GPU · 自动训练与推理' : s.autonomous ? 'GPU · 仅评估与外机准备' : 'GPU · 仅提交待审草案'],
          ]}
        />
      </div>
      <FieldInput title="方法边界" {...b('method')} />
      {v.reproduction && (
        <div className="source">
          <h3>原版复现对照</h3>
          <FieldInput title="论文报告值（JSON，可留空对象）" {...b('paper_metrics')} />
          <FieldInput title="评价口径、差异与不可比项" {...b('protocol_gap')} area={2} />
          <Check {...b('comparable')}>已核对数据范围、评价协议与单位，仅比较同名指标</Check>
        </div>
      )}
      <div className="form2">
        <FieldInput title="评价协议" {...b('protocol')} />
        <FieldInput title="数据与划分" {...b('split')} />
        {['dataset', 'weights'].map((kind) => {
          const choices = (s.local_references || []).filter((x) => x.idea === v.idea && x.mode === kind)
          const data = kind === 'dataset'
          const selected = f[kind].startsWith('ref:')
          return (
            <div key={kind}>
              {!!choices.length && (
                <Select
                  title={data ? '数据集来源' : '权重来源'}
                  value={selected ? f[kind] : ''}
                  set={(value) => set(kind, value || (data ? '' : 'none'))}
                  options={[
                    ['', data ? '代码版本中的文件' : '无权重或代码版本中的文件'],
                    ...choices.map((x) => [
                      'ref:' + x.id,
                      '只读 · ' + x.label + ' · ' + x.version.slice(0, 8),
                    ]),
                  ]}
                />
              )}
              {(!selected || !choices.length) && (
                <FieldInput
                  title={data ? '冻结的数据文件' : '权重文件，无权重填 none'}
                  {...b(kind)}
                  placeholder={data ? '如 data/sample.json' : 'none'}
                />
              )}
              {selected && <small>脚本读取 {data ? 'YANXU_DATASET' : 'YANXU_WEIGHTS'} 环境变量</small>}
            </div>
          )
        })}
      </div>
      <FieldInput
        title="环境与依赖"
        {...b('environment')}
        hint={s.autonomous ? (s.platform==='windows'?'Windows 原生科研环境 · 输入只读，每次实验独立运行。':'CPU 使用 Ubuntu 科研环境，保留原件只读、文件和 GPU 隔离。') : "仅挂载本轮指定的只读文件。"}
      />
      <FieldInput
        title="入口与固定参数 · JSON 数组"
        {...b('command')}
        hint="首项为提交内的 Python 脚本；脚本向标准输出写入包含 metrics 的 JSON 对象。"
      />
      {f.device === 'cpu' && !f.evaluation_files && (
        <FieldInput
          title="独立实验输出（可选，每行一个文件名）"
          {...b('output_files')}
          area={2}
          placeholder="metrics.csv"
          hint="写入 YANXU_OUTPUT_DIR 中列出的文件，每次运行独立保存。自主 CPU 单文件最高 10 GiB，受剩余磁盘空间限制。与重建评价文件二选一。"
        />
      )}
      {f.device === 'cpu' && s.reconstruction && !f.output_files && (
        <FieldInput
          title="重建评价文件（可选，每行一个文件名）"
          {...b('evaluation_files')}
          area={2}
          placeholder={'scene.ply\ndepth.png'}
          hint="只填写本轮生成的点云、网格或图片。入口写入 YANXU_OUTPUT_DIR 下列出的文件。自主 CPU 单文件最高 10 GiB。"
        />
      )}
      <FieldInput
        title="允许的参数集合 · JSON 对象"
        {...b('space')}
        area={2}
        hint="参数自动追加为 --名称 和值。没有可变参数时填写空对象。"
      />
      <div className="form3">
        <Num title="组合上限" {...b('max_count')} min={1} max={100} />
        <Note>{s.autonomous ? '关联原失败记录，复核后自动排队。' : '修复后的重跑须重新审批。'}</Note>
        <Num title="随机种子" {...b('seed')} max={4294967295} />
        <Num title="单次秒数" {...b('timeout')} min={1} max={f.device === 'gpu' ? 604800 : s.autonomous ? 7200 : 1800} />
        <Num
          title="累计秒数"
          {...b('seconds_budget')}
          min={1}
          max={f.device === 'gpu' ? 2592000 : 86400}
        />
        <FieldInput title="种子参数（可选）" {...b('seed_flag')} placeholder="--seed" />
      </div>
      {f.retries > 0 && <FieldInput title="允许修复的文件，每行一个" area={2} {...b('repair_files')} />}
      <FieldInput title="停止规则" {...b('stop_rule')} />
      <div className="form3">
        <FieldInput title="达标指标（可选）" {...b('metric')} placeholder="例如 z_mae" />
        <Select title="比较" {...b('op')} options={['<=', '>=']} />
        <Num title="停止阈值" {...b('value')} min={-1e8} max={1e8} step="any" />
      </div>
      {f.device === 'gpu' && (
        <>
          {s.validation_policy?.gpu_live ? <Note>单卡受管 GPU。提交后自动排队，脚本须使用 CUDA。检查点请主动保存到 YANXU_CHECKPOINT。</Note> : <Note tone="warn">未核实设备和运行环境，仅生成预算记录。</Note>}
          {s.validation_policy?.gpu_sharing && <Note>
            {['inference','evaluation'].includes(f.purpose) && f.memory_mib > 0 && f.memory_mib <= s.validation_policy.gpu_sharing.max_mib
              ? '可共享显卡，最多 '+s.validation_policy.gpu_sharing.max_jobs+' 项并发。显存不足或独占任务在前时排队。'
              : '此任务独占显卡。只有申报显存不超过 '+s.validation_policy.gpu_sharing.max_mib+' MiB 的推理或评估可共享。'}
          </Note>}
          <div className="form2">
            <Pair k="指定设备" v={s.validation_policy?.gpu_name || "未准入"} />
            <Num title="检查点上限 MiB" {...b("checkpoint_mib")} min={1} max={4096} />
            <Num title="显存需求 MiB" {...b('memory_mib')} />
            <Num title="预计单项用量（GPU 小时）" {...b('hours')} step="any" />
            <Num title="总预算（GPU 小时）" {...b('gpu_budget')} step="any" />
          </div>
          <FieldInput title="估算依据" {...b('basis')} />
        </>
      )}
      {s.asset.length > 0 && (
        <>
          <h3>引用本项目资产</h3>
          <Groups
            items={s.asset.map((x) => [x.id, x.name + ' v' + x.version])}
            values={f.assets}
            set={(v) => set('assets', v)}
          />
        </>
      )}
    </Dialog>
  )
}
function PickVariant({ next }: any) {
  const { s, open } = ui()
  return (
    <Dialog title="选择来源方案">
      <div className="list">
        {s.variant.map((v) => (
          <button key={v.id} onClick={() => open(next(v))}>
            <Icon name="layers" />
            <div className="grow">
              <b>{v.name}</b>
              <p>{lookup(s.idea, v.idea)}</p>
            </div>
            <Stamp commit={v.commit} />
          </button>
        ))}
      </div>
      {!s.variant.length && <Empty title="请先在演化图中创建方案" />}
    </Dialog>
  )
}
function Runs() {
  const { s, open, p, act, go, confirm } = ui(),
    [tab, set] = state('round')
  const occupied = s.task.filter(active).length
  const header = (
    <>
      <Head
        title="任务与实验"
        sub={
          tab === 'outputs'
            ? '查看每次重建的输出，确认新版可用后再清理旧结果。'
            : occupied +
              ' 个执行或待核实 · ' +
              s.task.filter((t) => t.status === 'queued').length +
              ' 个排队 · ' +
              s.run.length +
              ' 条 Agent 记录'
        }
      >
        {tab !== 'outputs' && <Control />}
      </Head>
      <div className="between">
        <Switch
          value={tab}
          set={set}
          items={[
            ['round', '实验轮次'],
            ...(s.reconstruction ? [['outputs', '重建结果']] : []),
            ['compare', '指标对比'],
            ['jobs', '全部尝试 ' + s.task.length],
            ['agents', 'Agent 树'],
          ]}
        />
        {tab === 'outputs' ? (
          <B icon="plus" tone="primary" onClick={() => open(<NewReconstruction />)}>
            新建重建组
          </B>
        ) : (
          <B
            icon="plus"
            tone="primary"
            onClick={() => open(<PickVariant next={(v) => <RoundForm v={v} />} />)}
          >
            新建轮次
          </B>
        )}
      </div>
    </>
  )
  if (tab === 'outputs')
    return (
      <>
        {header}
        <ReconstructionResults />
      </>
    )
  return (
    <>
      {header}
      {!s.autonomous && !s.batch.some((b) => b.status === 'active') && s.control_until <= s.now && (
        <Note>交互授权未开启。候选可以登记，执行器会等待你开启交互或明确批准合成样例批次。</Note>
      )}
      <div className="columns">
        <div className="stack">
          {tab === 'compare' && <Comparison />}
          {tab === 'round' &&
            s.round
              .slice()
              .reverse()
              .map((r) => {
                const jobs = s.task.filter((j) => j.round === r.id),
                  used = jobs.filter((t) => !t.previous).length,
                  seconds = jobs.reduce((n, t) => n + (t.seconds || 0), 0)
                const d = s.decision.find((x) => x.subject === r.id)
                return (
                  <Panel
                    key={r.id}
                    title={
                      <span className="row">
                        {r.name}
                        <Tag s={r.status} />
                      </span>
                    }
                    sub={lookup(s.idea, r.idea) + ' / ' + lookup(s.variant, r.variant)}
                    action={<Stamp commit={r.commit} />}
                  >
                    <div className="padded detailStack">
                      <div className="summaryStrip">
                        <div>
                          <small>设备</small>
                          <b>{r.device.toUpperCase()}</b>
                        </div>
                        <div>
                          <small>组合</small>
                          <b>
                            {used} / {r.selected?.length || r.max_count}
                          </b>
                        </div>
                        <div>
                          <small>{r.autonomous ? '计划候选' : '已批准'}</small>
                          <b>
                            {r.selected?.length || 0} / {r.candidates?.length || r.max_count}
                          </b>
                        </div>
                        <div>
                          <small>剩余时长</small>
                          <b>{Math.max(0, r.seconds_budget - seconds).toFixed(1)} s</b>
                        </div>
                      </div>
                      <p>
                        {r.protocol} · {r.split}
                      </p>
                      <Data
                        title="查看搜索空间和停止条件"
                        data={{
                          space: r.space,
                          target: r.target,
                          stop: r.stop_rule,
                          command: r.command,
                          environment: r.environment,
                          assets: r.assets,
                          input_refs: r.input_refs,
                          output_files: r.output_files,
                          evaluation_files: r.evaluation_files,
                        }}
                      />
                      {r.device === 'gpu' && !s.validation_policy?.gpu_live && (
                        <Note tone="warn">
                          GPU 任务受阻，尚未验证设备准入。
                          {!r.hours || !r.memory_mib ? '成本信息尚不齐全。' : ''}
                        </Note>
                      )}
                      {r.reason && <Note>{r.reason}</Note>}
                      {jobs.length > 0 && <Tasks rows={jobs} />}
                      <div className="actions">
                        {r.status === 'pending' && d && (
                          <B onClick={() => open(<Decide d={d} />)}>查看待审边界</B>
                        )}
                        {r.status === 'approved' && (
                          <>
                            <B
                              tone="primary"
                              icon="plus"
                              disabled={
                                !r.selected?.length ||
                                used >= r.selected.length ||
                                jobs.some((t) => t.goal_hit)
                              }
                              onClick={() =>
                                confirm(
                                  '登记剩余候选',
                                  <>
                                    <p>仅将研究者逐项批准的配置加入队列。在交互授权内会立即尝试执行。</p>
                                    <Code data={r.space} />
                                  </>,
                                  () =>
                                    act(
                                      'experiment.enqueue',
                                      { round: r.id, revision: r.revision, all: true },
                                      '已登记候选，启动前会再次核验'
                                    ),
                                  '加入队列'
                                )
                              }
                            >
                              加入队列
                            </B>
                            <B
                              tone="dangerSoft"
                              onClick={() =>
                                confirm(
                                  '撤销实验轮次',
                                  '已排队和运行中的尝试将停止，保留诊断。',
                                  () =>
                                    act(
                                      'round.revoke',
                                      { id: r.id, revision: r.revision },
                                      '已撤销轮次'
                                    ),
                                  '撤销',
                                  true
                                )
                              }
                            >
                              撤销
                            </B>
                          </>
                        )}
                        <B
                          onClick={() =>
                            open(
                              <RoundForm
                                v={named(s.variant, r.variant)}
                                evaluationFiles={r.evaluation_files}
                              />
                            )
                          }
                        >
                          提出下一轮
                        </B>
                      </div>
                    </div>
                  </Panel>
                )
              })}
          {tab === 'round' && !s.round.length && (
            <Panel>
              <Empty
                title="还没有实验轮次"
                icon="run"
                sub="先选定方案，再登记方法、输入、预算和允许的变化项。"
              />
            </Panel>
          )}
          {tab === 'jobs' && (
            <Panel title="尝试记录">
              <Tasks rows={s.task.slice().reverse()} />
              {!s.task.length && <Empty title="尚无尝试" />}
            </Panel>
          )}
          {tab === 'agents' && (
            <Panel title="Agent 与执行身份">
              <div className="padded detailStack">
                <Note>桌面自动派发未验证。逻辑主身份和执行中的 Agent 分别计数。</Note>
                {s.idea.map((i) => (
                  <div className="source" key={i.id}>
                    <div className="between">
                      <b>
                        I{i.number} · {i.name}
                      </b>
                      <Tag>
                        {s.binding.some((b) => b.active && b.idea === i.id) ? '已关联' : '待关联'}
                      </Tag>
                    </div>
                    {s.variant
                      .filter((v) => v.idea === i.id)
                      .map((v) => (
                        <Pair key={v.id} k={v.name} v={<code>{v.path}</code>} />
                      ))}
                    {s.run
                      .filter((r) => r.idea === i.id)
                      .map((r) => (
                        <div key={r.id} style={{ paddingLeft: r.depth * 24 }}>
                          {label(r.role)} · {r.model} · {r.effort}
                          <Tag s={r.status} />
                        </div>
                      ))}
                    <B onClick={() => go('graph', i.id)}>管理方案</B>
                  </div>
                ))}
              </div>
            </Panel>
          )}
        </div>
        <div className="stack">
          <InfoGPU />
          <Panel title="授权状态">
            <div className="padded detailStack">
              {s.autonomous ? <Pair k="执行模式" v="方向内自主调度" /> : <Pair k="交互宽限" v={s.policy.effective.grace + ' 秒'} />}
              <Pair k="CPU 并行" v={s.autonomous ? "不设任务数上限 · CPU 达到 80% 排队" : s.policy.effective.cpu} />
              <Pair k="活跃 Agent" v={s.run.filter(active).length} />
              <Pair k="受管 GPU 作业" v={s.task.filter((t) => t.device === 'gpu' && active(t)).length} />
              <B onClick={() => go('tune')} icon="tune">
                调整运行参数
              </B>
            </div>
          </Panel>
        </div>
      </div>
    </>
  )
}
function Tasks({ rows }: any) {
  const { open } = ui()
  return (
    <div className="list">
      {rows.map((t) => (
        <button key={t.id} onClick={() => open(<Log t={t} />)}>
          <div className="grow">
            <div className="row">
              <code>#{t.attempt}</code>
              <b>{t.name}</b>
              <Tag s={t.status} />
            </div>
            <p>
              {t.reason} · {JSON.stringify(t.config)}
            </p>
            {t.metrics && (
              <div className="tags">
                {Object.entries(t.metrics).map(([k, n]) => (
                  <code key={k}>
                    {k} {String(n)}
                  </code>
                ))}
              </div>
            )}
          </div>
          <small>{t.seconds != null ? t.seconds + ' s' : date(t.created)}</small>
          <Icon name="right" />
        </button>
      ))}
    </div>
  )
}
function Log({ t }: any) {
  const { s, call, act, run, confirm, open } = ui(),
    job = named(s.task, t.id) || t,
    r = named(s.round, t.round),
    v = named(s.variant, t.variant)
  const [out, display] = state(null),
    [stream, channel] = state('stdout')
  const load = async (n) => display(await call('log.get', { task: t.id, stream, offset: n }))
  return (
    <Dialog
      title={job.name + ' · 尝试 ' + job.attempt}
      sub={job.reason}
      wide
      actions={
        <>
          {!['succeeded', 'cancelled', 'failed'].includes(job.status) && (
            <B
              tone="dangerSoft"
              onClick={() =>
                confirm(
                  '取消任务树',
                  '将停止此任务和依赖它的任务，保留已有诊断。',
                  () =>
                    act(
                      'run.stop',
                      { scope: 'task', id: job.id, revision: job.revision },
                      '已登记取消，等待进程退出'
                    ),
                  '确定取消',
                  true
                )
              }
            >
              取消任务树
            </B>
          )}
          {job.status === 'failed' && r && (
            <B tone="primary" onClick={() => open(<RoundForm v={v} prior={r} retry={job} />)}>
              重新估算并重跑
            </B>
          )}
        </>
      }
    >
      <div className="form2">
        <Pair k="运行状态" v={<Tag s={job.status} />} />
        <Pair k="提交" v={<Stamp commit={job.commit} />} />
        <Pair k="种子" v={job.seed} />
        <Pair k="峰值内存" v={job.peak_kib ? job.peak_kib + ' KiB' : '未知'} />
      </div>
      <Pair k="命令" v={<code>{job.command.join(' ')}</code>} />
      <Pair k="产物" v={job.path || '等待启动'} />
      {job.metrics && <Code data={job.metrics} />}
      <Data title="配置、证据与退出原因" data={job} />
      <div className="row">
        <Select
          value={stream}
          set={(x) => {
            channel(x)
            display(null)
          }}
          options={[
            ['stdout', '输出'],
            ['stderr', '报错'],
          ]}
        />
        <B onClick={() => run(() => load(0))}>读取日志片段</B>
        {out?.remaining > 0 && (
          <B onClick={() => run(() => load(out.next))}>下一段 · 余 {out.remaining} 字</B>
        )}
      </div>
      {out && <Code data={out.content || '暂无内容'} />}
    </Dialog>
  )
}
