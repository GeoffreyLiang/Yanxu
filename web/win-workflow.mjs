// Only a generated review in an isolated loopback T3, never the daily environment.
import { chromium } from 'playwright-core'
import fs from 'node:fs'
import assert from 'node:assert/strict'
const { entry, port, title, dailyPort } = JSON.parse(fs.readFileSync(0,'utf8'))
const url = new URL(entry)
assert.equal(url.hostname, '127.0.0.1')
assert.equal(Number(url.port),port)
assert.notEqual(port,dailyPort)
assert.ok(title.startsWith('YXWIN_'))
const browser=await chromium.launch({headless:true})
try {
  const page=await browser.newPage()
  page.setDefaultTimeout(14000)
  await page.goto(entry)
  await page.getByText('Needs you',{exact:true}).first().waitFor()
  const button=page.locator('button,[role=option],[role=listitem]').filter({hasText:title})
  await page.getByText(title,{exact:false}).first().waitFor()
  if(await button.count()) await button.first().click()
  else await page.getByText(title,{exact:false}).first().click()
  const approve=page.getByText('批准',{exact:true}).first()
  await approve.click()
  await page.waitForTimeout(1200)
  console.log('synthetic review clicked on isolated T3')
} finally { await browser.close() }
