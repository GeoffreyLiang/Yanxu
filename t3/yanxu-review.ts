// T3 Code 0.1.17 Workflows (Labs). No tools, credentials, shell or model calls.
// The bridge checks the actual ask step and registered browser, never a chat message.
const { workflow, title, tags, ask } = T3
const Choice = Schema.Struct({
  value: Schema.String,
  description: Schema.String,
  requireReason: Schema.Boolean,
})
export default workflow(
  "yanxu-review",
  {
    version: 1,
    payload: Schema.Struct({
      key: Schema.String,
      title: Schema.String,
      question: Schema.String,
      choices: Schema.Array(Choice),
    }),
    asks: { research: "研序 · 科研审批" },
  },
  Effect.fn(function* (p) {
    yield* title(p.title)
    yield* tags(["yanxu", p.key])
    const answer = yield* ask("review", {
      title: p.question,
      kind: "research",
      choices: p.choices,
    })
    if (Option.isNone(answer)) return { key: p.key, withdrawn: true }
    return { key: p.key, answer: answer.value }
  }),
)
