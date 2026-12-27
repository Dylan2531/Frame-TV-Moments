// Alleen lokale afbeeldingen / Local images only
let pool=[], snapshot, plans=[], timer, lastStamp=0
const quarter=m=>Math.floor((m%12)/3)
const season=quarter(new Date().getMonth()+1)
const seasonName=['Winter','Lente','Zomer','Herfst'][season]
function render(plan,width){
 const canvas=document.createElement('canvas')
 const c=snapshot.config, gap=c.gap*width/3840
 canvas.width=width;canvas.height=width*9/16
 const ctx=canvas.getContext('2d')
 ctx.fillStyle=colors[snapshot.note]
 ctx.fillRect(0,0,width,canvas.height)
 plan.forEach(({photo,box:[x,y,r,b]})=>{
  const l=x*(width-gap)+gap, top=y*(canvas.height-gap)+gap
  const w=r*(width-gap)-l,h=b*(canvas.height-gap)-top
  const img=photo.img
  const scale=(c.fit||Math.abs(Math.log((w/h)/photo.ratio))>.48?Math.min:Math.max)(w/img.width,h/img.height)
  const dw=scale*img.width, dh=scale*img.height
  ctx.save();ctx.beginPath();ctx.rect(l,top,w,h);ctx.clip()
  ctx.drawImage(img,l+(w-dw)/2,top+(h-dh)/2,dw,dh);ctx.restore()
 })
 return canvas.toDataURL('image/jpeg',width===3840?.93:.86)
}
function generate(c){
 stopShow()
 let queue=pool.filter(p=>!c.album||p.album===c.album)
 const current=p=>quarter(p.month)===season
 for(let k=queue.length-1;k>0;k--){
  const j=Math.floor(Math.random()*(k+1));[queue[j],queue[k]]=[queue[k],queue[j]]
 }
 if(c.seasonal)queue.sort((a,b)=>Number(current(b))-Number(current(a)))
 plans=[]
 snapshot={config:c,slides:[],total:queue.length,albums:[...new Set(pool.map(p=>p.album))],
  used:0,inSeason:0,seasonName,busy:false,tvBusy:false,jobs:[],tvJobs:[],waiting:[],outcome:{},clouds:[],bad:0,message:'',
  note:c.season?['Mist','Salie','Linnen','Klei'][season]:c.style,
  stamp:lastStamp=Math.max(Date.now()/1000,lastStamp+.001)}
 while(queue.length&&plans.length<c.amount){
  const limit=Math.max(...c.counts),top=Math.min(limit,queue.length)
  const last=plans.at(-1)?.length,rest=size=>queue.length-size
  const prefer=(list,test)=>list.some(test)?list.filter(test):list
  const sizes=[]
  for(let size=limit<=2||top===1?1:Math.min(3,top);size<=top;size++)sizes.push(size)
  let choices
  if(limit<=2||top<=2)choices=prefer(prefer(sizes,size=>size!==last),size=>rest(size)!==1)
  else{
   // Collages met twee foto's zijn zeldzaam, net als in gallery.py. / Pairs are rare, as in gallery.py.
   choices=sizes.filter(size=>rest(size)!==1)
   if(!choices.length)choices=[2]
   choices=prefer(prefer(choices,size=>rest(size)!==2),size=>size!==last)
   if(last&&last!==2&&queue.length>4&&Math.random()<.07)choices=[2]
  }
  const n=plans.length?choices[Math.floor(Math.random()*choices.length)]:Math.max(...choices)
  const group=queue.splice(0,n).sort((a,b)=>a.ratio-b.ratio)
  const aspect=([l,t,r,b])=>(r-l)*16/9/(b-t)
  let best=Infinity,boxes
  for(const layout of layouts[n]){
   const sorted=[...layout].sort((a,b)=>aspect(a)-aspect(b))
   const cost=sorted.reduce((v,b,k)=>v+Math.abs(Math.log(aspect(b)/group[k].ratio)),Math.random()*.15)
   if(cost<best){best=cost;boxes=sorted}
  }
  const plan=group.map((photo,k)=>({photo,box:boxes[k]}))
  plans.push(plan)
  snapshot.slides.push({file:render(plan,1104),n})
  snapshot.used+=n;snapshot.inSeason+=group.filter(current).length
 }
}
async function offlineRequest(path,opts){
 if(path==='/make'){
  const c=JSON.parse(opts.body)
  generate(c)
  try{localStorage.setItem('moments.demo',JSON.stringify({...c,album:custom?'':c.album}))}catch{}
 }
 return {ok:true,json:async()=>snapshot}
}
let custom=false
function stopShow(){
 clearInterval(timer);timer=null
 el('play').textContent=en?'Slideshow':'Diashow'
}
el('play').onclick=()=>{
 if(!snapshot)return
 if(timer)return stopShow()
 el('play').textContent=en?'Pause':'Pauze'
 show(i+1);timer=setInterval(()=>show(i+1),4000)
}
el('lang').addEventListener('change',stopShow)
el('export').onclick=()=>{
 if(!plans[i])return
 const a=document.createElement('a')
 a.download='FrameTV-'+(i+1)+'.jpg';a.href=render(plans[i],3840);a.click()
}
el('reset').onclick=()=>{
 try{localStorage.removeItem('moments.demo')}catch{}
 location.reload()
}
async function loadPool(items,config){
 const next=[]
 for(const item of items){
  const url=item.url||URL.createObjectURL(item)
  try{
   const img=new Image();img.src=url;await img.decode()
   const small=document.createElement('canvas')
   const factor=Math.min(1,2160/Math.max(img.width,img.height))
   small.width=Math.max(1,Math.round(img.width*factor));small.height=Math.max(1,Math.round(img.height*factor))
   small.getContext('2d').drawImage(img,0,0,small.width,small.height)
   next.push({img:small,ratio:small.width/small.height,month:item.month||new Date(item.lastModified).getMonth()+1,album:item.album||'Test'})
  }catch{}finally{if(!item.url)URL.revokeObjectURL(url)}
 }
 if(!next.length){el('error').textContent=en?'No readable images':'Geen leesbare afbeeldingen';return}
 pool=next;custom=!items[0].url
 if(!pool.some(p=>p.album===config.album))config.album=''
 ready=false;el('album').dataset.key='';el('saveResult').textContent=''
 generate(config);await update()
 if(next.length!==items.length)el('error').textContent=en?'Some files were skipped':'Enkele bestanden zijn overgeslagen'
}
el('files').onchange=async e=>{
 const files=[...e.target.files]
 if(!files.length)return
 if(files.length>24){el('error').textContent=en?'Choose up to 24 photos':'Kies maximaal 24 foto’s';return}
 el('fields').disabled=true;el('make').disabled=true
 try{await loadPool(files,{...snapshot.config,album:''})}
 finally{el('fields').disabled=false;el('make').disabled=false}
}
let config=defaults
try{config={...defaults,...JSON.parse(localStorage.getItem('moments.demo'))}}catch{}
loadPool(samples,config)
