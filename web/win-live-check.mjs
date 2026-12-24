// Read-only acceptance check of Yanxu. Never starts a conversation or approves a workflow.
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import fs from 'node:fs'
const browser=await chromium.launch({headless:true})
const problems=[]
const checked=[]
try{
  const page=await browser.newPage({viewport:{width:1440,height:1024},locale:'zh-CN'})
  page.on('pageerror',e=>problems.push(e.message.slice(0,100)))
  const cfg=JSON.parse(fs.readFileSync(new URL('../local.json',import.meta.url),'utf8').replace(/^\uFEFF/,''))
  assert.equal(cfg.platform,'windows')
  await page.goto('http://localhost:'+Number(cfg.port)+'/',{waitUntil:'domcontentloaded'})
  await page.locator('.shell').first().waitFor({timeout:14000})
  const state=async(id)=>page.evaluate(async i=>await (await fetch('/api/state'+(i?'?project='+i:''))).json(),id)
  const first=await state(null)
  assert.equal(first.platform,'windows')
  for(const p of first.projects.filter(p=>!p.fixture)){
    const snap=await state(p.id)
    const bindings=snap.binding.filter(b=>b.active)
    assert.ok(snap.t3.online && !snap.t3.desktop.error)
    assert.equal(snap.t3.desktop.missing.length,0)
    assert.equal(bindings.length,snap.idea.length+1)
    assert.ok(snap.validation_policy.gpu_live&&snap.validation_policy.cpu_concurrency==='load')
    assert.equal(snap.validation_policy.load.scopes[0].scope,'Windows')
    assert.equal(snap.notice,'')
    if(p.id!==first.project.id){
      await page.getByRole('button',{name:'我的项目',exact:true}).click()
      await page.locator('dialog[open]').getByText(p.name,{exact:true}).first().click()
    }
    await page.getByText(snap.t3.desktop.workspace,{exact:true}).first().waitFor({timeout:12000})
    for(const b of bindings){
      assert.equal(await page.locator('a[href="t3code://threads/'+snap.t3.desktop.environment+'/'+b.thread+'"]').count(),1)
    }
    const body=await page.locator('body').innerText()
    assert.ok(!body.includes('WSL ·') && !body.includes('Ubuntu ·') && body.includes('Windows 项目工作区'))
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth),false)
    checked.push({bindings:bindings.length,ideas:snap.idea.length,online:snap.t3.online,desktop:snap.t3.desktop.paired,
      mobilePaired:snap.mobile.paired,center:snap.mobile.thread_ready,phoneOnline:snap.mobile.connected,
      records:snap.gpu_job.length,paused:snap.project.paused})
  }
  assert.deepEqual(problems,[])
  const proof={at:new Date().toISOString(),platform:first.platform,version:first.version,checked,problems}
  console.log(proof)
  fs.writeFileSync(new URL('../outputs/win-native/web.json',import.meta.url),JSON.stringify(proof,null,2))
}finally{await browser.close()}
