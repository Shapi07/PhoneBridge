const SHELL='phonebridge-shell-1.2.1-r3', FILES='phonebridge-pins-v1'
const assets=['/','/web/style.css','/web/logo.svg','/web/icon192.png','/web/icon512.png',
 '/web/manifest.webmanifest','/web/language.js','/web/sha256.min.js','/web/app.js','/web/offline.js']
self.addEventListener('install',e=>e.waitUntil((async()=>{
 const shell=await caches.open(SHELL)
 await shell.addAll(assets)
 await self.skipWaiting()
})()))
self.addEventListener('activate',e=>e.waitUntil((async()=>{
 for(const key of await caches.keys()){
   if(key.startsWith('phonebridge-shell-')&&key!==SHELL)await caches.delete(key)
 }
 await self.clients.claim()
})()))

async function localFile(id,request,download){
 const cache=await caches.open(FILES)
 const meta=await cache.match('/_meta/'+id)
 if(!meta)return new Response('Missing',{status:404})
 const {size,name,version,chunkSize}=await meta.json()
 const types={jpg:'image/jpeg',jpeg:'image/jpeg',png:'image/png',webp:'image/webp',heic:'image/heic',
   gif:'image/gif',mp4:'video/mp4',mov:'video/quicktime',webm:'video/webm',m4v:'video/mp4',
   mp3:'audio/mpeg',m4a:'audio/mp4',pdf:'application/pdf',txt:'text/plain;charset=utf-8'}
 const ext=name.split('.').pop().toLowerCase()
 const type=Object.hasOwnProperty.call(types,ext)?types[ext]:null
 const headers={'Content-Type':type||'application/octet-stream','X-Content-Type-Options':'nosniff',
   'Cache-Control':'no-store','Accept-Ranges':'bytes',
   'Content-Disposition':(download||!type?'attachment':'inline')+"; filename*=UTF-8''"+encodeURIComponent(name)}
 const range=request.headers.get('Range')
 let start=0,end=size-1
 if(range){
   const m=/^bytes=(\d*)-(\d*)$/.exec(range)
   const invalid=()=>new Response(null,{status:416,headers:{'Content-Range':'bytes */'+size}})
   if(!m||(!m[1]&&!m[2]))return invalid()
   if(!m[1])start=Math.max(0,size-Number(m[2]))
   else{start=Number(m[1]);if(m[2])end=Math.min(end,Number(m[2]))}
   if(start>end)return invalid()
   headers['Content-Range']='bytes '+start+'-'+end+'/'+size
 }
 headers['Content-Length']=String(end-start+1)
 const stream=new ReadableStream({
   async pull(controller){
     if(start>end){controller.close();return}
     const index=Math.floor(start/chunkSize)
     const part=await cache.match('/_parts/'+version+'/'+index)
     if(!part)throw Error('Missing offline chunk')
     const data=new Uint8Array(await part.arrayBuffer())
     const piece=data.subarray(start%chunkSize,Math.min(data.length,end-index*chunkSize+1))
     if(!piece.length)throw Error('Invalid offline chunk')
     start+=piece.length
     controller.enqueue(piece)
   }
 })
 return new Response(request.method==='HEAD'?null:stream,{status:range?206:200,headers})
}
self.addEventListener('fetch',event=>{
 const r=event.request,url=new URL(r.url)
 if(url.origin!==location.origin||!['GET','HEAD'].includes(r.method))return
 const file=/^\/offline\/([a-f0-9]{32})$/.exec(url.pathname)
 if(file){event.respondWith(localFile(file[1],r,url.searchParams.has('download')));return}
 if(r.method==='GET'&&assets.includes(url.pathname)){
   event.respondWith(caches.open(SHELL).then(async cache=>(await cache.match(url.pathname))||fetch(r)))
 }
})
