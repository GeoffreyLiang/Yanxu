// T3 0.1.17 orchestration v2. Only an empty top-level thread, never a model turn.
// Keep the temporary bearer on stdin and the connection on the WSL loopback.
'use strict'
const fs = require('node:fs')
const WebSocket = require('ws')
const { port, token, projectId, threadId, title, model } = JSON.parse(fs.readFileSync(0, 'utf8'))
const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/
if (!Number.isInteger(port) || port < 1024 || port > 65535 || !token ||
    !uuid.test(projectId) || !uuid.test(threadId) || !title || !model) process.exit(2)
const socket = new WebSocket('ws://127.0.0.1:' + port + '/ws?orchestrationProtocol=2', {
  headers: { Authorization: 'Bearer ' + token },
  handshakeTimeout: 3500,
  maxPayload: 1048576,
  followRedirects: false
})
const timer = setTimeout(() => finish(false), 7500)
let done = false
function finish(ok) {
  if (done) return
  done = true
  clearTimeout(timer)
  process.exitCode = ok ? 0 : 1
  socket.terminate()
}
socket.on('open', () => {
  const payload = {
    type: 'thread.create',
    commandId: 'yanxu:' + threadId,
    createdBy: 'user',
    creationSource: 'server',
    threadId, projectId, title, titleRenamed: true,
    modelSelection: { instanceId: 'codex', model },
    runtimeMode: 'approval-required',
    interactionMode: 'default',
    branch: null,
    worktreePath: null
  }
  socket.send(JSON.stringify({
    _tag: 'Request', id: '0', tag: 'orchestration.dispatchCommand', payload, headers: []
  }))
})
socket.on('message', (raw) => {
  try {
    const reply = JSON.parse(raw.toString())
    if (reply._tag === 'Exit' && reply.requestId === '0') {
      finish(reply.exit?._tag === 'Success' && Number.isInteger(reply.exit.value?.sequence))
    }
  } catch {
    finish(false)
  }
})
socket.on('error', () => finish(false))
socket.on('close', () => finish(false))
