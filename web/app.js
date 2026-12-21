const $=s=>document.querySelector(s), enc=encodeURIComponent
let paused=false;$('#pause').onclick=()=>{paused=!paused;$('#pause').textContent=t(paused?'Resume':'Pause')}
let key='',folder='',page=0,socket,job,stop=false,last={},busy=false
const el=(tag,t='')=>Object.assign(document.createElement(tag),{textContent:t})
function log(t){$('#log').prepend(el('p',t))}
async function post(url,body){
 const r=await fetch('/'+url,{method:'POST',headers:{'X-Key':key},body})
 if(!r.ok)throw Error(r.status+' '+(await r.text()).slice(0,180))
 return r.json()
}
window.onunhandledrejection=e=>alert(e.reason)
let retry
async function pair(code=''){
 clearTimeout(retry)
 key=code
 $('#pair').hidden=true
 try{key=await post('pair')}catch(e){
   key=''
   $('#pair').hidden=false
   if(e instanceof TypeError){
     $('#status').textContent=t('PC offline')
     $('#pair').hidden=true
     retry=setTimeout(()=>pair(code),7000)
     return
   }
   if(code)$('#status').textContent=t('Check PIN or retry later')
   return
 }
 $('#pair').hidden=true
 $('#status').textContent=t('Waiting for PC approval…')
 connect()
}
function connect(){
 const ws=socket=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+'/live')
 ws.onopen=()=>ws.send(key)
 ws.onclose=e=>{
 if(ws!==socket)return
 pins.disconnected()
 $('main').hidden=true
 $('#status').textContent=t('Disconnected')
 if(e.code===4002){signedOut();return}
 if(e.code===4001||!key){location.reload();return}
 setTimeout(connect,2000)
 }
 let ready
 ws.onmessage=async e=>{
 const d=JSON.parse(e.data)
 if(d.pending)return
 await (ready || (ready=post('download-session')))
 $('main').hidden=false
 $('#status').textContent='● '+d.pc
 $('#live').textContent=d.progress.join(' · ')
 $('#library').hidden=!d.storage
 function changed(k){return JSON.stringify(last[k])!==JSON.stringify(d[k])}
 if(changed('albums')){
 $('#tags').replaceChildren(new Option(t('All'),''),new Option(t('★ Favorites'),'★'),...d.albums.map(x=>new Option(x,x)))
 }
 if(changed('messages')){
 $('#messages').replaceChildren(...d.messages.slice().reverse().map(x=>{
 let t=el('textarea');t.readOnly=true;t.value=x;t.onclick=()=>t.select();return t}))
 }
 if(changed('files')){
 $('#shared').replaceChildren(...Object.entries(d.files).map(([id,name])=>{
 const a=el('a','↓ '+name)
 a.href='/get/'+enc(id)+'/'+enc(name);a.download=name
 a.onclick=()=>log('↓ '+name+t(' · requested'));const row=el('div');row.append(a,pins.button({share:id,name}));return row}))
 }
 last=d
 pins.connected(d.storage)
 }
}
$('#pair').onsubmit=e=>{e.preventDefault();pair($('#pin').value)}
function signedOut(){
 location.replace('/?signed-out')
}
$('#bye').onclick=async()=>{
 const old=socket
 socket=null
 old.close()
 try{await post('bye')}finally{signedOut()}
}
$('#send').onclick=async()=>{await post('text',$('#text').value);$('#text').value=''}
$('#cancel').onclick=()=>{stop=true;job?.abort()}
async function upload(files){
 const uploadFolder=folder
 if(busy)return
 paused=false;$('#pause').hidden=false;$('#pause').textContent=t('Pause');busy=true;stop=false;$('#cancel').hidden=false
 try{
 for(const f of files){
 if(stop)break
 const hash=sha256.create()
 for(let offset=0;offset<f.size;offset+=1048576){
   if(stop)throw Error(t('Cancelled'))
   $('#rate').textContent='SHA-256 · '+f.name
   $('progress').value=offset/f.size
   const slice=f.slice(offset,offset+1048576)
   const chunk=await new Promise((resolve,reject)=>{
     const reader=new FileReader()
     reader.onload=()=>resolve(reader.result)
     reader.onerror=()=>reject(reader.error)
     reader.readAsArrayBuffer(slice)
   })
   hash.update(new Uint8Array(chunk))
 }
 if(stop)throw Error(t('Cancelled'))
 const destination=uploadFolder
 const checksum=hash.hex(), id=Array.from(crypto.getRandomValues(new Uint32Array(4))).join('-')
 const params=new URLSearchParams({name:f.name,folder:destination,size:f.size})
 const path=f.size?'/resume?'+params:'/upload?'+params
 const part=offset=>new Promise((ok,fail)=>{
   const x=job=new XMLHttpRequest()
   x.open('POST',path+(offset>=0?'&offset='+offset:''))
   x.setRequestHeader('X-Key',key)
   x.setRequestHeader('X-SHA256',checksum)
   x.setRequestHeader('X-Transfer',id)
   const start=performance.now()
   x.upload.onprogress=e=>{
     let v=e.loaded*1000/Math.max(1,performance.now()-start)
     $('progress').value=(offset+e.loaded)/Math.max(1,f.size)
     $('#rate').textContent=f.name+' · '+(v/1e6).toFixed(2)+' MB/s · '+Math.ceil((f.size-offset-e.loaded)/Math.max(1,v))+t(' s')
   }
   x.onload=()=>x.status===200?ok(JSON.parse(x.responseText)):fail(Error(t('Transfer error')+' '+x.status))
   x.onerror=()=>fail(Error(t('Connection lost')))
   x.onabort=()=>fail(Error(t(t('Cancelled'))))
   x.send(offset<0?null:f.slice(offset,offset+4194304))
 })
 try{
   if(!f.size)await part(0)
   else{
     let pos=await part(-1), retries=0
     while(pos<f.size){
       while(paused&&!stop)await new Promise(done=>setTimeout(done,250))
       if(stop)throw Error(t(t('Cancelled')))
       try{pos=await part(pos);retries=0}
       catch(err){
         if(stop||++retries>3||err.message!==t('Connection lost'))throw err
         await new Promise(done=>setTimeout(done,1500*retries))
         pos=await part(-1)
       }
     }
   }
 }catch(err){
   if(stop&&f.size)await fetch(path+'&discard=true',{method:'POST',headers:{'X-Key':key,'X-SHA256':checksum}}).catch(()=>{})
   throw err
 }
 $('progress').value=1

 log('✓ '+f.name);$('#rate').textContent='✓ '+f.name
 }
 if($('#library').open)await list()
 }catch(e){$('#rate').textContent=e.message;log(e.message)}
 finally{$('#pause').hidden=true;busy=false;$('#cancel').hidden=true;$('#files').value=''}
}
$('#files').onchange=e=>upload([...e.target.files])
document.ondragover=e=>e.preventDefault()
document.ondrop=e=>{e.preventDefault();upload([...e.dataTransfer.files])}
let seq=0
async function list(n=0){
 const id=++seq
 page=n
 const rows=await post('list?'+new URLSearchParams({path:folder,search:$('#search').value,tag:$('#tags').value,page}))
 if(id!==seq)return
 $('#path').textContent='/'+folder
 $('#prev').disabled=!page;$('#next').disabled=rows.length<40
 $('#grid').replaceChildren(...rows.map(([path,type])=>{
 let tile=el('div'),name=path.split('/').pop(),url='/media?path='+enc(path)
 if(type==='Folders'){
 let btn=el('button','📁 '+name);btn.onclick=()=>{folder=path;list()};tile.append(btn)
 }else{
 if(['Photos','Videos'].includes(type)){
 let btn=el('button',type==='Videos'?'▶ ':t('View'))
 let img=el('img');img.loading='lazy';img.src=url+'&thumb=true';img.alt=name;btn.prepend(img)
 btn.onclick=()=>{
 let v=el(type==='Videos'?'video':'img');v.controls=true;v.playsInline=true;v.src=type==='Photos'?url+'&preview=true':url
 v.onerror=()=>$('#viewer').replaceChildren(el('p',t('Unsupported format. Download original.')))
 $('#viewer').replaceChildren(v);$('dialog').showModal?$('dialog').showModal():$('dialog').setAttribute('open','')
 };tile.append(btn)
 }
 let a=el('a','↓ '+name);a.href=url+'&save=true';tile.append(a,pins.button({path,name}))
 }
 return tile
 }))
}
$('dialog').onclose=()=>$('#viewer').replaceChildren()
$('#close').onclick=()=>{if($('dialog').close)$('dialog').close();else{$('dialog').removeAttribute('open');$('#viewer').replaceChildren()}}
$('#library').ontoggle=()=>{if($('#library').open)list()}
$('#up').onclick=()=>{folder=folder.split('/').slice(0,-1).join('/');list()}
$('#prev').onclick=()=>list(page-1);$('#next').onclick=()=>list(page+1)
$('#new').onclick=async()=>{let n=prompt(t('Folder name'));if(n){await post('mkdir?path='+enc(folder?folder+'/'+n:n));list()}}
$('#search').oninput=$('#tags').onchange=()=>list()
pins.init()
const code=location.search==='?signed-out'?'signed-out':location.hash.slice(1)
history.replaceState(null,'','/')
if(code==='signed-out')$('#pair').hidden=false;else pair(code)
