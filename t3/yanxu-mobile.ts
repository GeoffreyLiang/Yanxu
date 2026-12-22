// 由官方 T3 客户端填入答复会话 ID。聊天文本和客户端声明不能替代审批身份。
const { workflow, title, tags, ask } = T3
const Choice = Schema.Struct({
  value: Schema.String,
  description: Schema.String,
  requireReason: Schema.Boolean,
})
export default workflow(
  "yanxu-mobile",
  {
    version: 1,
    payload: Schema.Struct({
      key: Schema.String, title: Schema.String,
      question: Schema.String, choices: Schema.Array(Choice),
    }),
    asks: { research: "研序 · 手机待审" },
  },
  Effect.fn(function* (p) {
    yield* title(p.title)
    yield* tags(["yanxu-mobile", p.key])
    const answer = yield* ask("review", {
      title: p.question, kind: "research", choices: p.choices,
    })
    if (Option.isNone(answer)) return { key: p.key, withdrawn: true }
    return { key: p.key, answer: answer.value }
  }),
)
