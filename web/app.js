const $=s=>document.querySelector(s), enc=encodeURIComponent
let key='',folder='',page=0,socket,job,stop=false,last={},busy=false
const el=(tag,t='')=>Object.assign(document.createElement(tag),{textContent:t})
function log(t){$('#log').prepend(el('p',t))}
async function post(url,body){
 const r=await fetch('/'+url,{method:'POST',headers:{'X-Key':key},body})
 if(!r.ok)throw Error(r.status+' '+(await r.text()).slice(0,180))
 return r.json()
}
window.onunhandledrejection=e=>alert(e.reason)
async function pair(code){
 key=code
 try{key=await post('pair')}catch(e){$('#status').textContent='Check PIN or retry later';return}
 $('#pair').hidden=true
 $('#status').textContent='Waiting for PC approval…'
 connect()
}
function connect(){
 const ws=socket=new WebSocket('ws://'+location.host+'/live')
 ws.onopen=()=>ws.send(key)
 ws.onclose=e=>{
 if(ws!==socket)return
 $('main').hidden=true
 $('#status').textContent='Disconnected'
 if(e.code===4001||!key){location.reload();return}
 setTimeout(connect,2000)
 }
 ws.onmessage=e=>{
 const d=JSON.parse(e.data)
 if(d.pending)return
 $('main').hidden=false
 $('#status').textContent='● '+d.pc
 $('#live').textContent=d.progress.join(' · ')
 $('#library').hidden=!d.storage
 function changed(k){return JSON.stringify(last[k])!==JSON.stringify(d[k])}
 if(changed('albums')){
 $('#tags').replaceChildren(new Option('All',''),new Option('★ Favorites','★'),...d.albums.map(x=>new Option(x,x)))
 }
 if(changed('messages')){
 $('#messages').replaceChildren(...d.messages.slice().reverse().map(x=>{
 let t=el('textarea');t.readOnly=true;t.value=x;t.onclick=()=>t.select();return t}))
 }
 if(changed('files')){
 $('#shared').replaceChildren(...Object.entries(d.files).map(([id,name])=>{
 const f=el('form'),input=el('input')
 f.action='/get/'+id;f.method='post'
 Object.assign(input,{type:'hidden',name:'key',value:key})
 f.append(input,el('button','↓ '+name));f.onsubmit=()=>log('↓ '+name+' · requested');return f}))
 }
 last=d
 }
}
$('#pair').onsubmit=e=>{e.preventDefault();pair($('#pin').value)}
$('#bye').onclick=async()=>{await post('bye');location.reload()}
$('#send').onclick=async()=>{await post('text',$('#text').value);$('#text').value=''}
$('#cancel').onclick=()=>{stop=true;job?.abort()}
async function upload(files){
 if(busy)return
 busy=true;stop=false;$('#cancel').hidden=false
 try{
 for(const f of files){
 if(stop)break
 const hash=sha256.create()
 for(let offset=0;offset<f.size;offset+=1048576){
   if(stop)throw Error('Cancelled')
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
 if(stop)throw Error('Cancelled')
 let start=performance.now()
 $('#rate').textContent=f.name
 await new Promise((ok,fail)=>{
 const x=job=new XMLHttpRequest()
 x.open('POST','/upload?name='+enc(f.name)+'&folder='+enc(folder))
 x.setRequestHeader('X-Key',key)
 x.setRequestHeader('X-SHA256',hash.hex())
 x.upload.onprogress=e=>{
 let v=e.loaded*1000/Math.max(1,performance.now()-start)
 $('progress').value=e.loaded/Math.max(1,f.size)
 $('#rate').textContent=f.name+' · '+(v/1e6).toFixed(2)+' MB/s · '+Math.ceil((f.size-e.loaded)/Math.max(1,v))+' s'
 }
 x.onload=()=>x.status===200?ok():fail(Error(x.status+' '+x.responseText))
 x.onerror=()=>fail(Error('Connection lost'));x.onabort=()=>fail(Error('Cancelled'))
 x.send(f)
 })
 log('✓ '+f.name);$('#rate').textContent='✓ '+f.name
 }
 if($('#library').open)await list()
 }catch(e){$('#rate').textContent=e.message;log(e.message)}
 finally{busy=false;$('#cancel').hidden=true;$('#files').value=''}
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
 let btn=el('button',type==='Videos'?'▶ ':'View ')
 let img=el('img');img.loading='lazy';img.src=url+'&thumb=true';img.alt=name;btn.prepend(img)
 btn.onclick=()=>{
 let v=el(type==='Videos'?'video':'img');v.controls=true;v.playsInline=true;v.src=url
 v.onerror=()=>$('#viewer').replaceChildren(el('p','Unsupported format. Download original.'))
 $('#viewer').replaceChildren(v);$('dialog').showModal()
 };tile.append(btn)
 }
 let a=el('a','↓ '+name);a.href=url+'&save=true';tile.append(a)
 }
 return tile
 }))
}
$('dialog').onclose=()=>$('#viewer').replaceChildren()
$('#close').onclick=()=>$('dialog').close()
$('#library').ontoggle=()=>{if($('#library').open)list()}
$('#up').onclick=()=>{folder=folder.split('/').slice(0,-1).join('/');list()}
$('#prev').onclick=()=>list(page-1);$('#next').onclick=()=>list(page+1)
$('#new').onclick=async()=>{let n=prompt('Folder name');if(n){await post('mkdir?path='+enc(folder?folder+'/'+n:n));list()}}
$('#search').oninput=$('#tags').onchange=()=>list()
if(location.hash){let code=location.hash.slice(1);history.replaceState(null,'','/');pair(code)}
