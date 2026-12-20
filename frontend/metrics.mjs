import { chromium } from 'playwright'
import { readFileSync } from 'node:fs'
const load = name => JSON.parse(readFileSync('../results/'+name+'.json'))
const [a,b,c,d,e] = ['v1','v2','v3','v4-v5','results'].map(load)
const num = x => x.toLocaleString('en-US')
const f = x => x.toFixed(2)
function table(title,head,rows){
  return '<section><h2>'+title+'</h2><table><thead><tr>'+head.map(v=>'<th>'+v+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></section>'
}
const names = {arrival:'Arrival', departure:'Departure',origin:'Origin departure',overall:'All events'}
const report = [
  table('V1 · Next stop',['Target','Events','Carry forward','Model MAE'],['arrival','departure'].map(k=>[names[k],num(a[k].winter_test_rows),f(a[k].carry_mae),f(a[k].pre_dec_model_mae)])),
  table('V2 · Stops ahead',['Horizon and target','Events','Recursive V1','Direct V2'],b.winter_sample_mae.map(r=>[r.halts+' · '+names[r.target],num(r.rows),f(r.recursive_v1),f(r.direct_v2)])),
  table('V3 · Starting the route',['Target','Events','Historical median','Model MAE'],[['Origin departure',num(c.test_rows),f(c.prior_median_mae),f(c.origin_mae)]]),
  table('V4 · Before departure',['Target','Events','On time','Model MAE'],['arrival','departure','origin'].map(k=>[names[k],num(d.v4[k].rows),f(d.v4[k].on_time_mae),f(d.v4[k].mae)])),
  table('V5 · Four delay ranges',['Target','Events','Log loss','Exact band'],Object.entries(d.v5.by_target).map(([k,v])=>[names[k],num(v.rows),v.log_loss.toFixed(3),f(100*v.accuracy)+'%'])),
  table('Transfer backtest',['Sample','Pairs','Mean forecast','Observed misses'],['all','same station','same schedule'].map(k=>[k[0].toUpperCase()+k.slice(1),e[k].n,f(e[k].pred_pct)+'%',e[k].misses+' / '+e[k].n]))
].join('')
const browser=await chromium.launch()
try {
  const page=await browser.newPage({viewport:{width:1000,height:800}})
  await page.setContent(`<style>
  *{box-sizing:border-box}body{margin:0;background:#eff5f7;color:#122f46;font:18px Arial,sans-serif}
  header{padding:32px 46px;background:linear-gradient(110deg,#102340,#075859);color:#fff}
  h1{font-size:36px;letter-spacing:-1px;margin:0 0 10px}header div{color:#b1f0dd}
  section{background:white;margin:20px 36px;border-radius:15px;padding:22px 26px}
  h2{font-size:22px;margin:0 0 10px}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
  td,th{text-align:right;padding:8px;border-bottom:1px solid #dfebef;width:23%}
  td:first-child,th:first-child{width:31%;text-align:left}th{font-size:15px;color:#526879}
  td:last-child{color:#006b59;font-weight:bold}footer{padding:0 46px 26px;font-size:16px;line-height:1.5}
  </style><header><h1>Fog Mode · Model results</h1><div>Winter evaluations and transfer backtest  /  Generated from saved metrics</div></header>${report}
  <footer>V1–V4 show mean absolute error in minutes. Lower is better. The evaluation samples and inputs vary by version. V5 exact-band accuracy measures train events. Transfer outcomes use recorded times and assumed walking times.</footer>`)
  await page.screenshot({path:'../docs/screenshots/results.png',fullPage:true})
} finally {await browser.close()}
