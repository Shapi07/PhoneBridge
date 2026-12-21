// Store only explicit selections, never credentials or live API responses.
const pins=(()=>{
 const supported=isSecureContext&&'serviceWorker' in navigator&&'caches' in window
 const id=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('')
 const chunkSize=2*1024*1024
 let cache,rows=[],busy=false,online=false,canBrowse=false
 const notice=message=>$('#saveStatus').textContent=message
 const size=n=>n<1024?n+' B':n<1048576?Math.ceil(n/1024)+' KB':(n/1048576).toFixed(1)+' MB'
 const url=entry=>entry.path?'/media?save=true&path='+enc(entry.path):'/get/'+enc(entry.share)+'/'+enc(entry.name)
 const match=(a,b)=>a.path?a.path===b.path:a.share===b.share
 const meta=entry=>'/_meta/'+entry.id
 const part=(entry,i)=>'/_parts/'+entry.version+'/'+i
 async function removeParts(entry){
   for(let i=0;i*entry.chunkSize<entry.size;i++)await cache.delete(part(entry,i))
 }
 async function render(){
   if(!cache)return
   const keys=(await cache.keys()).filter(r=>new URL(r.url).pathname.startsWith('/_meta/'))
   rows=(await Promise.all(keys.map(async r=>(await cache.match(r))?.json()))).filter(Boolean)
   $('#pinCount').textContent=rows.length+' · '+size(rows.reduce((s,r)=>s+r.size,0))
   $('#saved').replaceChildren(...rows.map(entry=>{
     const row=el('article')
     const a=el('a',entry.path||entry.name)
     a.className='open-local'
     a.href='/offline/'+entry.id
     const download=el('a','↓')
     download.href=a.href+'?download=1';download.download=entry.name
     download.setAttribute('aria-label',entry.name)
     const remove=el('button',t('Remove copy'))
     remove.disabled=busy
     remove.onclick=async()=>{
       if(busy||!confirm(t('Remove from this phone only?')))return
       await run(async()=>{
         await cache.delete(meta(entry))
         await removeParts(entry)
         notice('')
       })
     }
     row.append(a,el('p',size(entry.size)+' · '+new Date(entry.saved).toLocaleString(lang)),download,remove)
     return row
   }))
   buttons()
 }
 function buttons(){
   $('#saveFolder').hidden=!cache
   $('#saveFolder').disabled=busy
   $('#clearCopies').hidden=!cache
   $('#clearCopies').disabled=busy
   document.querySelectorAll('.pin').forEach(b=>{
     const exists=rows.some(r=>match(r,b.entry))
     b.textContent=t(exists?'Saved on phone':'Available offline')
     b.disabled=busy||exists||!cache
   })
 }
 async function run(fn){
   if(busy)return
   busy=true;buttons()
   try{await fn()}
   catch(e){notice(t(e.name==='QuotaExceededError'?'Not enough space':'Could not save. Check connection and space.'))}
   finally{busy=false;await render()}
 }
 async function save(entry,cancelled=()=>false){
   const info=await post('offline-info?'+new URLSearchParams(entry.path?{path:entry.path}:{share:entry.share}))
   if(entry.etag===info.etag)return false
   const next={...entry,...info,id:entry.id||id(),version:id(),chunkSize,saved:Date.now()}
   let count=0
   try{
     for(let offset=0;offset<info.size;offset+=chunkSize){
       if(cancelled())throw new DOMException('Stopped','AbortError')
       const end=Math.min(offset+chunkSize,info.size)-1
       notice(entry.name+' · '+Math.floor(100*offset/info.size)+'%')
       const res=await fetch(url(entry),{headers:{'X-Key':key,Range:'bytes='+offset+'-'+end}})
       if(res.status!==206||res.headers.get('etag')!==info.etag||res.headers.get('content-range')!=='bytes '+offset+'-'+end+'/'+info.size)throw Error()
       const data=await res.arrayBuffer()
       if(data.byteLength!==end-offset+1)throw Error()
       await cache.put(part(next,count),new Response(data))
       count++
     }
     await cache.put(meta(next),new Response(JSON.stringify(next)))
   }catch(e){
     await removeParts({...next,size:count*chunkSize})
     throw e
   }
   if(entry.version)await removeParts(entry)
   return true
 }
 function button(entry){
   if(!supported){
     const a=el('a',t('Save to Files'))
     a.href=url(entry);a.download=entry.name
     return a
   }
   const b=el('button',t('Available offline'))
   b.entry=entry;b.className='pin';b.disabled=!cache
   b.onclick=()=>run(async()=>{
     if(rows.some(r=>match(r,entry)))return
     await save(entry)
     $('#offline').open=true
     notice('✓ '+entry.name)
   })
   queueMicrotask(buttons)
   return b
 }
 async function saveFolder(root){
   if(!cache||!online||!canBrowse)return
   const progress=$('#folderProgress'),stop=$('#stopFolder')
   const files=new Set(),dirs=new Set([root])
   let done=0,cancelled=false
   stop.onclick=()=>{cancelled=true}
   stop.hidden=false
   progress.textContent=t('Scanning folder…')
   try{
     for(const path of dirs){
       for(let page=0;!cancelled;page++){
         const batch=await post('list?'+new URLSearchParams({path,page}))
         for(const [child,type] of batch)(type==='Folders'?dirs:files).add(child)
         if(batch.length<40)break
       }
       if(cancelled)return
     }
     if(!files.size){progress.textContent=t('Folder is empty');return}
     if(!confirm('/'+root+' · '+files.size+'\n'+t('Include all subfolders, ignoring filters? Uses data and phone storage.'))){
       progress.textContent='';return
     }
     $('#offline').open=true
     const saved=new Map(rows.filter(r=>r.path).map(r=>[r.path,r]))
     for(const path of files){
       if(cancelled)return
       progress.textContent=(done+1)+' / '+files.size+' · '+path
       await save(saved.get(path)||{path,name:path.split('/').pop()},()=>cancelled)
       done++
     }
     notice(progress.textContent='✓ '+t('Saved on phone')+' · '+done+' / '+files.size)
   }catch(e){
     if(!cancelled)notice(progress.textContent=done+' / '+files.size+' · '+t(e.name==='QuotaExceededError'?'Not enough space':'Could not save. Check connection and space.'))
   }finally{
     stop.hidden=true
     if(cancelled)notice(progress.textContent=t('Stopped')+' · '+done+' / '+files.size)
   }
 }
 async function sync(){
   if(!online||!cache||busy||!rows.length||document.hidden)return
   await run(async()=>{
     let failed=false,updated=false
     for(const item of rows){
       if(item.path&&!canBrowse)continue
       if(!item.path&&last.files?.[item.share]!==item.name)continue
       try{updated=(await save(item))||updated}catch{failed=true}
     }
     if(failed)notice(t('Update failed. Kept local copy.'))
     else if(updated)notice('✓ '+t('Updated'))
   })
 }
 async function init(){
   $('#saveFolder').onclick=()=>run(()=>saveFolder(folder))
   $('#clearCopies').onclick=async()=>{
     if(!cache||busy||!confirm(t('Delete all offline copies in this browser?')))return
     await run(async()=>{
       await caches.delete('phonebridge-pins-v1')
       cache=await caches.open('phonebridge-pins-v1')
       notice(t('Offline copies cleared'))
     })
   }
   if(!supported){notice(t('Use HTTPS for offline mode or save to Files.'));return}
   try{
     await navigator.serviceWorker.register('/sw.js')
     await navigator.serviceWorker.ready
     cache=await caches.open('phonebridge-pins-v1')
     await render()
     if(rows.length)$('#offline').open=true
     sync()
   }catch{notice(t('Use HTTPS for offline mode or save to Files.'))}
 }
 setInterval(sync,60000)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)sync()})
 language.addEventListener('change',()=>{render();if(!supported)notice(t('Use HTTPS for offline mode or save to Files.'))})
 return {init,button,connected(storage){const changed=!online||canBrowse!==storage;online=true;canBrowse=storage;if(changed)sync()},disconnected(){online=false}}
})()
