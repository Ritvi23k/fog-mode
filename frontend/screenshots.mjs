import { chromium } from 'playwright'
import { readFileSync, mkdirSync } from 'node:fs'
import assert from 'node:assert/strict'

const cases = JSON.parse(readFileSync('src/examples.json'))
const url = process.env.FOG_URL || 'http://127.0.0.1:8765/'
const out = process.env.FOG_SCREENSHOTS || '../docs/screenshots'
mkdirSync(out, {recursive:true})
const browser = await chromium.launch()
try {
  const page = await browser.newPage({viewport:{width:1200,height:820},locale:'en-GB',timezoneId:'Asia/Kolkata'})
  const button = name => page.getByRole('button',{name,exact:true}).click()
  const open = async () => {
    await page.goto(url)
    await page.getByRole('heading',{name:'Add journey'}).waitFor()
    assert.equal(await page.getByRole('dialog').count(),0)
  }
  const shot = async name => {
    await page.evaluate(()=>document.fonts.ready)
    await page.mouse.move(0,0)
    await page.screenshot({path:out+'/'+name+'.png',fullPage:true,animations:'disabled'})
    console.log(name)
  }
  await open()
  await shot('planner')
  for(const {name,input,expected,walks} of cases.connections){
    for(const [minutes,prob] of [[input.minutes,expected.missProbability],...Object.entries(walks||{})]){
      await open()
      if(input.via===input.board) await button(name)
      else {
        for (const [i,number] of input.numbers.entries()){
          await page.getByLabel('Train '+(i+1)+' number').fill(number)
          await page.getByLabel('Origin date').nth(i).fill(input.dates[i])
        }
        for (const [label,value] of [['Start at',input.origin],['Change at',input.via],['Board at',input.board],['Destination',input.to]])
          await page.getByLabel(label,{exact:true}).fill(value)
        await page.getByLabel(/travel \(min\)/i).fill(String(input.travel))
      }
      await page.getByLabel('Transfer minutes').fill(String(minutes))
      await button('Check connection')
      const risk=await page.locator('.riskNumber').innerText()
      assert.equal(risk,prob<0.01?'<1%':Math.round(prob*100)+'%')
      await shot(name.toLowerCase()+'-'+minutes)
    }
  }
  await open()
  await button('Single train')
  await button('Predict delay')
  await page.getByText('07:34',{exact:false}).first().waitFor()
  await shot('single')
  await page.setViewportSize({width:390,height:844})
  await open()
  await button('Mathura')
  await button('Check connection')
  await page.locator('.riskNumber').waitFor()
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await shot('mobile')
} finally { await browser.close() }
