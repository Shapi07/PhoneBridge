const {chromium,webkit}=require('../.tools/node_modules/playwright-core')
;(async()=>{
 const browser=await (process.env.WEBKIT?webkit.launch():chromium.launch({channel:'msedge'}))
 try{
 const p=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true})
 p.setDefaultTimeout(24000)
 await p.goto(process.argv[2])
 await p.waitForSelector('#shared a:has-text("first.txt")')
 require('node:fs').writeFileSync(process.argv[3],'ready')
 await p.waitForSelector('#shared a:has-text("second.txt")')
 await p.waitForSelector('#library')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
