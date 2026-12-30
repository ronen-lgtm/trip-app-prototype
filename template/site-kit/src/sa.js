/* Standalone layer: emulates the Claude artifact runtime (db, assets, downloads) on Supabase.
   __CFG__ is filled by build.py. One Supabase project can serve several trips: every trip has its own secret "space",
   sent as the x-space header, and the server returns and changes only the rows and files of that space (setup.sql). */
(function(){
const CFG=__CFG__;
const SB_URL=CFG.url,SB_KEY=CFG.key,SPACE=CFG.space,FOLD=CFG.fold;
const BUCKET='assets';
window.__SA=true;
window.__BLOB=SB_URL+'/storage/v1/object/public/'+BUCKET+'/'+FOLD+'/';
let sb=null;try{sb=window.supabase.createClient(SB_URL,SB_KEY,{auth:{persistSession:false,autoRefreshToken:false},global:{headers:{'x-space':SPACE}}})}catch(e){console.error('supabase init',e)}
const cache=new Map();          // col -> Map(id -> data)
const colSubs=new Map();        // col -> Set(cb)
const docSubs=new Map();        // col/id -> Set(cb)
const loaded=new Map();         // col -> Promise
const frz=o=>Object.freeze(JSON.parse(JSON.stringify(o)));
const dsnap=(id,v)=>({id,exists:v!==undefined,data:()=>v===undefined?undefined:frz(v)});
const csnap=c=>{const m=cache.get(c)||new Map();return {docs:[...m.entries()].map(([id,v])=>dsnap(id,v)),size:m.size,empty:!m.size,metadata:{fromCache:false}}};
function emit(c,id){(colSubs.get(c)||[]).forEach(cb=>{try{cb(csnap(c))}catch(e){console.error(e)}});(docSubs.get(c+'/'+id)||[]).forEach(cb=>{try{cb(dsnap(id,(cache.get(c)||new Map()).get(id)))}catch(e){console.error(e)}})}
function emitAll(c){(colSubs.get(c)||[]).forEach(cb=>{try{cb(csnap(c))}catch(e){}});const m=cache.get(c)||new Map();docSubs.forEach((set,k)=>{if(k.startsWith(c+'/')){const id=k.slice(c.length+1);set.forEach(cb=>{try{cb(dsnap(id,m.get(id)))}catch(e){}})}})}
const LSK=c=>'sa-'+FOLD+'-'+c;
const SC=c=>SPACE+'/'+c;      // collection name inside this trip's space
function load(c){if(loaded.has(c))return loaded.get(c);const p=(async()=>{try{const m=new Map();let from=0;for(;;){const {data,error}=await sb.from('docs').select('id,data').eq('col',SC(c)).order('id').range(from,from+999);if(error)throw error;data.forEach(r=>m.set(r.id,r.data));if(data.length<1000)break;from+=1000}cache.set(c,m);try{localStorage.setItem(LSK(c),JSON.stringify([...m]))}catch(e){}emitAll(c)}
 catch(err){loaded.delete(c);let saved=null;try{saved=JSON.parse(localStorage.getItem(LSK(c))||'null')}catch(e){}if(saved&&!cache.has(c)){cache.set(c,new Map(saved));emitAll(c);return}if(cache.has(c))return;throw err}})();loaded.set(c,p);return p}
addEventListener('online',()=>{[...cache.keys()].forEach(c=>{loaded.delete(c);load(c).catch(()=>{})})});
/* live updates: whoever saves tells the other open phones which row changed, and each of them reads that row again */
let chan=null,joined=false;const refresh=()=>[...cache.keys()].forEach(c=>{loaded.delete(c);load(c).catch(()=>{})});
async function pull(c,id){if(!cache.has(c))return;try{const {data,error}=await sb.from('docs').select('data').eq('col',SC(c)).eq('id',id).maybeSingle();if(error)return;if(data)cache.get(c).set(id,data.data);else cache.get(c).delete(id);emit(c,id)}catch(e){}}
function live(){if(chan||!sb)return;chan=sb.channel('trip-'+SPACE,{config:{broadcast:{self:false}}}).on('broadcast',{event:'ch'},m=>{const p=m&&m.payload;if(p&&p.c&&p.id)pull(String(p.c),String(p.id))}).subscribe(st=>{joined=st==='SUBSCRIBED';if(joined)refresh()})}
function tell(c,id){try{if(chan&&joined)chan.send({type:'broadcast',event:'ch',payload:{c,id}})}catch(e){}}
/* safety net when a live update was missed */
let lastRef=Date.now();const catchUp=()=>{if(document.visibilityState==='visible'&&navigator.onLine&&Date.now()-lastRef>30000){lastRef=Date.now();refresh()}};
document.addEventListener('visibilitychange',catchUp);setInterval(()=>{if(Date.now()-lastRef>180000)catchUp()},30000);
async function metaTok(){try{return window.__metaToken?await window.__metaToken():''}catch(e){return ''}}
async function put(c,id,v){v=JSON.parse(JSON.stringify(v));if(c==='meta'){const {error}=await sb.rpc('put_meta',{p_id:id,p_data:v,p_tok:await metaTok()});if(error)throw {code:'permission-denied',message:error.message}}else{const {error}=await sb.from('docs').upsert({col:SC(c),id,data:v,at:new Date().toISOString()});if(error)throw {code:'permission-denied',message:error.message}}
 if(!cache.has(c))cache.set(c,new Map());cache.get(c).set(id,v);try{localStorage.setItem(LSK(c),JSON.stringify([...cache.get(c)]))}catch(e){}emit(c,id);tell(c,id)}
async function del(c,id){if(c==='meta'){const {error}=await sb.rpc('del_meta',{p_id:id,p_tok:await metaTok()});if(error)throw {code:'permission-denied',message:error.message}}else{const {error}=await sb.from('docs').delete().eq('col',SC(c)).eq('id',id);if(error)throw {code:'permission-denied',message:error.message}}
 if(cache.has(c))cache.get(c).delete(id);emit(c,id);tell(c,id)}
function docRef(c,id){return Object.freeze({id,
 set:v=>put(c,id,v),
 update:async v=>{await load(c);const cur=(cache.get(c)||new Map()).get(id)||{};return put(c,id,{...cur,...v})},
 delete:()=>del(c,id),
 get:async()=>{await load(c);return dsnap(id,cache.get(c).get(id))},
 onSnapshot:(cb,err)=>{const k=c+'/'+id;if(!docSubs.has(k))docSubs.set(k,new Set());docSubs.get(k).add(cb);live();load(c).then(()=>cb(dsnap(id,cache.get(c).get(id))),e=>err&&err(e));return ()=>docSubs.get(k).delete(cb)}})}
function colRef(c){return Object.freeze({id:c,
 doc:id=>docRef(c,id||Math.random().toString(36).slice(2,12)),
 get:async()=>{await load(c);return csnap(c)},
 onSnapshot:(cb,err)=>{if(!colSubs.has(c))colSubs.set(c,new Set());colSubs.get(c).add(cb);live();load(c).then(()=>cb(csnap(c)),e=>err&&err(e));return ()=>colSubs.get(c).delete(cb)}})}
const db=sb?Object.freeze({collection:c=>colRef(c),doc:p=>{const [c,id]=p.split('/');return docRef(c,id)}}):null;
/* assets */
const rid=()=>Array.from(crypto.getRandomValues(new Uint8Array(12)),b=>'abcdefghijklmnopqrstuvwxyz0123456789'[b%36]).join('');
const MAXB=1024*1048576;
const assets=sb?Object.freeze({
 upload:async(blob,opt)=>{const type=(opt&&opt.type)||blob.type||'application/octet-stream';if(blob.size>50*1048576)throw {code:'too_large'};const id=rid();const {error}=await sb.storage.from(BUCKET).upload(FOLD+'/'+id,blob,{contentType:type,upsert:false,cacheControl:'31536000'});if(error)throw {code:'upload_failed',message:error.message};return {id,size:blob.size,type}},
 delete:async id=>{const {error}=await sb.storage.from(BUCKET).remove([FOLD+'/'+id]);if(error)throw {code:'delete_failed',message:error.message};return true},
 list:async()=>{let files=0,bytes=0,off=0;try{for(;;){const {data,error}=await sb.storage.from(BUCKET).list(FOLD,{limit:1000,offset:off});if(error||!data)break;data.forEach(f=>{if(f.id){files++;bytes+=(f.metadata&&f.metadata.size)||0}});if(data.length<1000)break;off+=1000}}catch(e){}return {items:[],usage:{files,bytes,maxFiles:100000,maxBytes:MAXB}}}
}):null;
/* downloads: share sheet on phones, normal download elsewhere */
const downloads=Object.freeze({save:async({filename,data})=>{const f=data instanceof File?data:new File([data],filename,{type:data.type||'application/octet-stream'});
 try{if(navigator.canShare&&navigator.canShare({files:[f]})&&/Android|iPhone|iPad|iPod/i.test(navigator.userAgent)){await navigator.share({files:[f],title:filename});return {ok:true}}}catch(e){if(e&&e.name==='AbortError')throw {code:'declined'}}
 const u=URL.createObjectURL(f);const a=document.createElement('a');a.href=u;a.download=filename;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(u);a.remove()},4000);return {ok:true}}});
const caps={db,assets,downloads};
if('serviceWorker' in navigator&&(location.protocol==='https:'||location.hostname==='localhost'))addEventListener('load',()=>{
 /* a new version reaches open phones by itself: check on open and whenever the app comes back to the screen, then reload once (waits while a form is open) */
 const had=!!navigator.serviceWorker.controller;let pend=false;const busy=()=>{const o=document.getElementById('ov');return o&&o.classList.contains('on')||!!document.getElementById('pfov')};
 const go=()=>{if(busy()){pend=true;return}location.reload()};
 navigator.serviceWorker.addEventListener('controllerchange',()=>{if(had)go()});
 navigator.serviceWorker.register('sw.js',{updateViaCache:'none'}).then(reg=>{const chk=()=>reg.update().catch(()=>{});document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible'){if(pend&&!busy())location.reload();else chk()}});setInterval(()=>{chk();if(pend&&!busy())location.reload()},60000)}).catch(()=>{})});
window.claude=Object.freeze({use:async name=>caps[name]||null});
})();
