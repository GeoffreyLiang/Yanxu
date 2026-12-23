import ts from 'typescript'
import { readFileSync, writeFileSync, mkdirSync, copyFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { createRequire } from 'node:module'
import path from 'node:path'
const require = createRequire(import.meta.url)
const web = path.dirname(fileURLToPath(import.meta.url))
const modules = [
  'base',
  'research',
  'phone',
  'providers',
  'compare',
  'main',
  'home',
  'ideas',
  'inbox',
  'reconstructions',
  'runs',
  'works',
  'settings',
]
const source = modules
  .map((name) => readFileSync(path.join(web, 'src', name + '.tsx'), 'utf8'))
  .join('\n')
const result = ts.transpileModule(source, {
  fileName: 'app.tsx',
  reportDiagnostics: true,
  compilerOptions: { target: ts.ScriptTarget.ES2021, jsx: ts.JsxEmit.React, removeComments: true },
})
if (result.diagnostics.length)
  throw Error(
    result.diagnostics.map((d) => ts.flattenDiagnosticMessageText(d.messageText, '\n')).join('\n')
  )
const notices = []
const vendor = ['react', 'react-dom'].map((id) => {
  const root = path.dirname(require.resolve(id + '/package.json'))
  notices.push(id + '\n\n' + readFileSync(path.join(root, 'LICENSE'), 'utf8'))
  return readFileSync(path.join(root, 'umd', id + '.production.min.js'), 'utf8')
})
const js = vendor.join('\n;') + '\n;(function(){\n"use strict";\n' + result.outputText + '\n})();\n'
const target = path.join(web, 'v3')
mkdirSync(target, { recursive: true })
writeFileSync(path.join(target, 'app.js'), js)
writeFileSync(path.join(target, 'NOTICE.txt'), notices.join('\n\n'))
writeFileSync(
  path.join(target, 'app.css'),
  ['app', 'research', 'phone', 'providers']
    .map((x) => readFileSync(path.join(web, 'src', x + '.css'), 'utf8'))
    .join('\n')
)
for (const file of ['index.html', 'mark.svg'])
  copyFileSync(path.join(web, 'src', file), path.join(target, file))
console.log('本地 Web 构建完成，共 ' + Buffer.byteLength(js) + ' 字节')
