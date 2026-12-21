const {chromium}=require('../.tools/node_modules/playwright-core')
const assert=require('node:assert')
;(async()=>{

 const browser=process.env.WEBKIT?await require('../.tools/node_modules/playwright-core').webkit.launch({headless:true}):await chromium.launch({channel:'msedge',headless:true})
 try{
 // Route interception must bypass the service worker. tests/pwa.cjs covers the installed worker.
 const p=await browser.newPage({serviceWorkers:'block',viewport:{width:390,height:844},locale:'en-US',isMobile:true,hasTouch:true})
 p.setDefaultTimeout(8000)
 p.on('pageerror',e=>console.error(e.message))
 p.on('console',m=>{if(m.type()==='error')console.error(m.text())})
 p.on('dialog',d=>d.accept('Travel'))
 // A temporary network failure must not discard the QR credential.
 await p.route('**/pair',route=>route.abort('failed'),{times:1})
 await p.goto(process.argv[2])
 await p.waitForSelector('main',{timeout:16000})
 await p.setInputFiles('#files',{name:'phone.txt',mimeType:'text/plain',buffer:Buffer.from('mobile')})
 await p.waitForSelector('#log p',{state:'attached'})
 await p.selectOption('#language','ru')
 assert.equal(await p.textContent('#bye'),'Отключиться')
 await p.selectOption('#language','kk')
 assert.equal(await p.textContent('#bye'),'Ажырату')
 await p.selectOption('#language','en')
 let interrupted=false,resumed=false
 await p.route('**/resume?**',async route=>{
   const offset=new URL(route.request().url()).searchParams.get('offset')
   if(offset==='4194304'){
     if(!interrupted){interrupted=true;await route.abort();return}
     resumed=true
   }
   await route.continue()
 })
 await p.setInputFiles('#files',{name:'retry.bin',mimeType:'application/octet-stream',buffer:Buffer.alloc(4500000,42)})
 await p.waitForFunction(()=>document.querySelector('#log').textContent.includes('✓ retry.bin'),null,{timeout:30000})
 assert(interrupted && resumed)
 await p.click('#library summary')
 await p.waitForSelector('#grid a')
 await p.click('#new')
 await p.waitForSelector('#grid button')
 const promise=p.waitForEvent('download')
 await p.click('#shared a')
 const download=await promise
 assert.equal(download.suggestedFilename(),'desk.txt')
 assert.equal(require('fs').readFileSync(await download.path(),'utf8'),'pc')
 await p.click('text=Send Text');await p.fill('#text','Hello');await p.click('#send')
 await p.waitForSelector('#messages textarea')
 await p.click('#bye')
 await p.waitForSelector('#pin')
 assert.equal(new URL(p.url()).search,'')
 await p.reload()
 await p.waitForSelector('main')
 await p.waitForSelector('#library')
 await p.click('#bye')
 await p.waitForSelector('#pin')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
