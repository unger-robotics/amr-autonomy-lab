const {chromium} = require('playwright')
const assert = require('node:assert/strict')
const {pathToFileURL} = require('node:url')
const {resolve} = require('node:path')
const fs = require('node:fs')
fs.mkdirSync('protokoll',{recursive:true})
const G = JSON.parse(fs.readFileSync('ableitung/geometrie.json'))
;(async()=>{
 const browser=await chromium.launch({headless:true, executablePath:process.env.CHROMIUM, args:['--enable-unsafe-swiftshader']})
 try {
  const page=await browser.newPage({viewport:{width:1250,height:840},reducedMotion:'reduce'})
  const errors=[],network=[]
  page.on('pageerror',e=>{errors.push(e.message);console.error(String(e.message).slice(0,250))})
  await page.route(/^https?:/,r=>{network.push(r.request().url().slice(0,130));return r.abort()})
  await page.goto(pathToFileURL(resolve('simulation/AMR_Offline.html')).href)
  await page.waitForFunction(()=>window.__sim!==undefined,null,{timeout:10000})
  await page.waitForFunction(()=>document.querySelector('#bild').width>300)
  await page.evaluate(()=>window.__sim.halt())
  const cases=await page.evaluate(()=>{
    const sim=window.__sim
    return [...document.querySelectorAll('#faelle button')].map(btn=>{
      sim.neu()
      btn.click()
      let speed
      for(let j=0;j<600;j++) speed=sim.schritt(0.005)
      return {fall:btn.textContent,v:speed[0],w:speed[1],links:sim.Z.wl,rechts:sim.Z.wr,weg:sim.Z.s}
    })
  })
  const soll=[[.2,0],[.2,.6],[0,1.2],[G.masse.spur/2000,1],[-.15,.5],[0,0]]
  assert.equal(cases.length,6)
  cases.forEach((c,i)=>{assert(Math.abs(c.v-soll[i][0])<0.00051,c.fall+' v');assert(Math.abs(c.w-soll[i][1])<1e-6,c.fall+' w')})
  assert(Math.abs(cases[3].links)<1e-6)
  const stand=await page.locator('#stand').innerText()
  assert(stand.includes(G.stand))
  await page.evaluate(()=>{document.querySelector('#neu').click(); const sim=window.__sim;document.querySelector('#ch').click(); sim.lauf(false);sim.bild(100)})
  await page.screenshot({path:'protokoll/simulation.png'})
  await page.setViewportSize({width:390,height:844})
  await page.waitForTimeout(300)
  const w=await page.evaluate(()=>{window.__sim.bild(200);return document.body.scrollWidth})
  assert(w<=390,'Überbreite '+w)
  await page.setViewportSize({width:320,height:844})
  await page.waitForTimeout(300)
  const narrowWidth=await page.evaluate(()=>{window.__sim.bild(300);return document.body.scrollWidth})
  assert(narrowWidth<=320,'Überbreite '+narrowWidth)
  assert.deepEqual(network,[])
  assert.deepEqual(errors,[])
  console.log(JSON.stringify({stand,cases,errors,network,breiteMobil:w},null,2))
 } finally {await browser.close()}
})().catch(err=>{console.error(err.message.slice(0,460));process.exitCode=1})
