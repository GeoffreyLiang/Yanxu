const takeNames = {
  idea: '思路',
  code: '代码',
  failures: '失败经验',
  references: '文献与笔记',
  theory: '理论',
  summary: '对话摘要',
  environment: '环境',
  experiment: '实验',
  weights: '权重',
}
function Ask() {
  const { s, act } = ui(),
    [f, set, b] = useForm({ idea: '', title: '', context: '', options: '', recommendation: '' })
  return (
    <Dialog
      title="记录待讨论问题"
      actions={
        <Submit disabled={!f.title || !f.context} onClick={() => act('question.ask', f)}>
          保存问题
        </Submit>
      }
    >
      <Select
        title="相关想法"
        {...b('idea')}
        options={[['', '项目整体'], ...s.idea.map((i) => [i.id, i.name])]}
      />
      <FieldInput title="问题" {...b('title')} />
      <FieldInput title="背景与影响" {...b('context')} area={3} />
      <FieldInput title="选项" {...b('options')} />
      <FieldInput title="建议与理由" {...b('recommendation')} />
    </Dialog>
  )
}
