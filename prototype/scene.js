"use strict"
const room=$('#room'), main=$('main'), options=$('#options')
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
const cloudArt=`<svg viewBox="0 0 200 126" aria-hidden="true">
<defs><radialGradient id="mist"><stop stop-color="#fffdf3"/><stop offset="1" stop-color="#fff9ed" stop-opacity=".85"/></radialGradient></defs>
<path fill="url(#mist)" d="M43 91C3 95 3 48 32 46Q39 20 68 27C85 -5 134 0 140 27Q164 22 172 47C207 57 184 97 158 90Q134 105 109 94Q84 108 65 93Q54 99 43 91"/>
<circle cx="60" cy="107" r="7" fill="#fff9eb"/><circle cx="48" cy="120" r="4" fill="#fff9eb"/>
<g><path d="M79 52h42v27H79zM75 43h50v11H75zM100 43C75 41 92 14 100 43C108 14 125 41 100 43Z"/><path d="M96 44h8v35h-8z" fill="#ea7551"/></g>
<g><path d="M78 42h40v17Q98 98 78 59ZM118 46Q141 42 116 62M74 78h51"/><path d="M91 35q-7-6 0-12m12 12q-7-6 0-12" fill="none"/></g>
<g><path d="M76 59V50a24 24 0 0 1 48 0v9" fill="none"/><rect x="70" y="51" width="15" height="25" rx="6"/><rect x="115" y="51" width="15" height="25" rx="6"/></g></svg>`
let busy=false,burst=-5000,travel,openingTimer,routeTimer
const pointer={x:0,y:0}
main.addEventListener('pointermove',e=>{
 if(reduced||busy||e.pointerType!=='mouse')return
 const rect=main.getBoundingClientRect()
 pointer.x=2*(e.clientX-rect.left)/rect.width-1
 pointer.y=2*(e.clientY-rect.top)/rect.height-1
 room.style.setProperty('--dx',pointer.x*6+'px')
 room.style.setProperty('--dy',pointer.y*4+'px')
 room.style.setProperty('--tilt',pointer.x*2.5+'deg')
})
main.onpointerleave=()=>{
 pointer.x=pointer.y=0
 room.style.removeProperty('--dx')
 room.style.removeProperty('--dy')
 room.style.removeProperty('--tilt')
}
function stopTravel(){
 clearTimeout(openingTimer)
 clearTimeout(routeTimer)
 travel?.cancel()
 busy=false
 room.classList.remove('opening','travelling')
 highlight()
}
window.addEventListener('hashchange',()=>{
 stopTravel()
 if(!main.hidden&&!reduced)main.animate([{opacity:.35},{opacity:1}],{duration:320})
})
$('.logo').addEventListener('click',stopTravel)
function approach(a,duration){
 if(reduced)return
 // Keep the selected object in view, including at the edges of a scrolled room.
 const dx=(.5-a.offsetLeft/room.offsetWidth)*44
 const dy=(.5-a.offsetTop/room.offsetHeight)*44
 const close=`translate(${dx}%,${dy}%) scale(1.44)`
 travel=room.animate([
  {transform:'none',opacity:1},
  {transform:close,opacity:1,offset:.81},
  {transform:close,opacity:0}
 ],{duration,easing:'cubic-bezier(.42,0,.62,1)',fill:'forwards'})
 room.classList.add('travelling')
}
let pageTurn=-Infinity
const links=new Map()
const basket=$('.basket')
const welcome=$('#welcome')
welcome.querySelector('.close').onclick=$('#stay').onclick=()=>welcome.close()
$('#sign-in').onclick=()=>{
 welcome.close()
 register=false
 location.hash='account'
}
welcome.onclose=()=>highlight()
window.addEventListener('hashchange',()=>welcome.close())
basket.onanimationend=()=>basket.classList.remove('moving')
function highlight(a){
 if(busy||(main.hidden&&a))return
 if(a?.hash==='#cart'&&!reduced)basket.classList.add('moving')
 if(a?.hash==='#wish'&&room.dataset.effect!=='wish'&&performance.now()-pageTurn>1050)pageTurn=performance.now()
 room.dataset.effect=a?.hash.slice(1)||''

 for(const link of links.values())link.classList.toggle('lit',link===a)
}
function connect(trigger,a){
 trigger.onpointerenter=()=>highlight(a)
 trigger.onpointerleave=()=>highlight()
 trigger.onfocus=()=>highlight(a)
 trigger.onblur=()=>highlight()
 trigger.onclick=e=>{
  if(main.hidden||e.ctrlKey||e.metaKey||e.shiftKey)return
  e.preventDefault()
  if(busy)return
  const id=a.hash.slice(1)
  if(trigger===a&&id==='account'&&!state.profile){
   welcome.showModal()
   return
  }
  if(a.dataset.photo){q={};step=0}
  if(trigger!==a)main.scrollLeft=a.offsetLeft-main.clientWidth/2
  choose(false)
  highlight(a)
  if(!reduced){
   for(let i=0;i<12;i++){
    const star=document.createElement('i')
    star.textContent='✦'
    star.setAttribute('aria-hidden','true')
    star.style.cssText='position:absolute;color:#fff4af;text-shadow:0 0 7px orange;pointer-events:none'
    a.append(star)
    const angle=i*Math.PI/6
    const radius=40+i%3*20
    star.animate([{opacity:0,transform:'scale(0)'},{opacity:1,offset:.35},
     {opacity:0,transform:`translate(${radius*Math.cos(angle)}px,${radius*Math.sin(angle)}px) rotate(90deg)`}],
     {duration:640,delay:i*8}).onfinish=()=>star.remove()
   }
  }
  busy=true
  const duration=reduced?0:id==='wish'?1150:id==='surprise'?1100:900
  approach(a,duration)
  if(id==='surprise')openingTimer=setTimeout(()=>room.classList.add('opening'),reduced?0:340)
  routeTimer=setTimeout(()=>{
   if(location.hash===a.hash){stopTravel();render()}
   else location.hash=id
  },duration)
 }
}
for(const [id,label,x,y,w,h] of [...tabs,['about','Что мы умеем?',86.7,41.05,12,16.5],['quiz','Кому дарим?',53,22,17,31]]){
 const photo=label==='Кому дарим?',cloud=id==='quiz'&&!photo
 const a=document.createElement('a')
 a.className=cloud?'spot cloud':'spot'
 a.href='#'+id
 a.setAttribute('aria-label',label)
 a.style.cssText=`left:${x}%;top:${y}%;width:${w}%;height:${h}%`
 if(cloud)a.innerHTML=cloudArt
 if(photo)a.dataset.photo='1'
 room.append(a)
 links.set(photo?'photo':id,a)
 connect(a,a)
 if(!photo)connect($('nav a[href="#'+id+'"]'),a)
}
const greeting=$('.invitation')
const aiSpot=links.get('ai')
const greetingsFromGifty=[
 'Давай вместе придумаем подарок!',
 'Кого хочешь порадовать сегодня?',
 'Поищем подарок с историей?',
 'Есть идея? Давай её обсудим!'
]
let phrase=0,nextGreeting,endGreeting,fadeGreeting,waveTimer
function hideGreeting(fade=false){
 clearTimeout(endGreeting)
 clearTimeout(fadeGreeting)
 clearTimeout(waveTimer)
 room.classList.remove('greeting')
 if(fade&&!reduced&&!greeting.hidden){
  greeting.classList.add('leaving')
  fadeGreeting=setTimeout(()=>hideGreeting(),450)
 }else{
  greeting.hidden=true
  greeting.classList.remove('leaving')
 }
}
function greetVisitor(){
 clearTimeout(nextGreeting)
 hideGreeting()
 if(main.hidden||document.hidden)return
 nextGreeting=setTimeout(greetVisitor,30000+Math.floor(Math.random()*10001))
 if(busy||welcome.open)return
 greeting.querySelector('span').textContent=greetingsFromGifty[phrase%greetingsFromGifty.length]
 greeting.hidden=false
 if(!phrase&&main.scrollWidth>main.clientWidth)main.scrollLeft=greeting.offsetLeft-main.clientWidth/2
 phrase++
 room.classList.add('greeting')
 waveTimer=setTimeout(()=>room.classList.remove('greeting'),2800)
 endGreeting=setTimeout(()=>hideGreeting(true),7000)
}
greeting.querySelector('button').onclick=()=>hideGreeting(true)
greeting.onclick=e=>{
 if(e.target.closest('button'))return
 e.preventDefault()
 hideGreeting()
 aiSpot.click()
}
window.addEventListener('hashchange',greetVisitor)
document.addEventListener('visibilitychange',greetVisitor)
main.scrollLeft=(main.scrollWidth-main.clientWidth)*.31
greetVisitor()
main.onpointerdown=()=>$('.hint').hidden=true
const person=$('#person')
syncProfile()
function choose(show){
 show=show&&!state.profile
 options.hidden=!show
 $('#choose').setAttribute('aria-expanded',String(show))
 room.classList.toggle('thinking',show)
 for(const b of options.children)b.classList.toggle('on',b.dataset.person===room.dataset.person)
}
person.onpointerenter=e=>{if(e.pointerType==='mouse')choose(true)}
person.onpointerleave=e=>{if(e.pointerType==='mouse')choose(false)}
$('#choose').onclick=()=>choose(true)
person.onfocusout=e=>{if(!person.contains(e.relatedTarget))choose(false)}
document.addEventListener('pointerdown',e=>{if(!person.contains(e.target))choose(false)})
options.onclick=e=>{
 if(state.profile)return
 const value=e.target.dataset.person
 if(!value)return
 choose(false)
 burst=performance.now()
 room.dataset.person=value
 localStorage.setItem('gifty-avatar',JSON.stringify(value))
}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&!document.querySelector('dialog[open]')){stopTravel();choose(false);location.hash='home'}
})
const ctx=$('#effects').getContext('2d')
const {sin,cos,PI}=Math
function glow(x,y,r,color){
 const g=ctx.createRadialGradient(x,y,0,x,y,r)
 g.addColorStop(0,color)
 g.addColorStop(1,'transparent')
 ctx.fillStyle=g
 ctx.fillRect(x-r,y-r,r*2,r*2)
}
function flames(t){
 const hot=room.dataset.effect==='account'||welcome.open
 const speed=hot?2:1
 glow(1536,580,hot?200:153,'#ff7600aa')
 ctx.save()
 ctx.globalCompositeOperation='screen'
 for(let i=0;i<11;i++){
  const x=1480+i*11,y=613-12*cos(i),w=9+5*sin(t*7+i)
  const h=(84+52*sin(i*.27)+25*sin(t*6+i*2)+11*cos(t*13+i))* (hot?1.12:1)
  const curl=21*sin(i+t*5)
  const g=ctx.createLinearGradient(x,y,x,y-h)
  g.addColorStop(0,'#ffb42c12');g.addColorStop(.18,'#ffec6566');g.addColorStop(.4,'#ff950095');g.addColorStop(1,'#ff450012')
  ctx.fillStyle=g
  ctx.beginPath()
  ctx.moveTo(x-w,y)
  ctx.bezierCurveTo(x-w*2,y-h*.42,x+curl,y-h*.57,x+curl*1.6,y-h)
  ctx.bezierCurveTo(x-curl,y-h*.6,x+w*2,y-h*.3,x+w,y)
  ctx.fill()
 }
 for(let i=0;i<(hot?54:15);i++){
  const p=(t*speed*(.45+i%5*.08)+i*.618)%1
  const x=1480+i*41%115+sin(i+p*9)*10,y=629-p*(hot?202:166)
  ctx.globalAlpha=1-p
  glow(x,y,6,'#ffb62b')
  ctx.fillStyle='#ffec8a';ctx.fillRect(x,y,2,3*speed)
 }
 ctx.restore()
}
function paper(lines){
 const sheet=document.createElement('canvas')
 sheet.width=400
 sheet.height=480
 const pen=sheet.getContext('2d')
 const wash=pen.createLinearGradient(0,0,400,0)
 wash.addColorStop(0,'#dfa05a')
 wash.addColorStop(.25,'#ffdea2')
 wash.addColorStop(.87,'#ffebc1')
 wash.addColorStop(1,'#e4ad68')
 pen.fillStyle=wash
 pen.fillRect(0,0,400,480)
 pen.fillStyle='#753c23'
 lines.forEach((line,i)=>{
  pen.font=i?'italic 28px Georgia':'bold italic 33px Georgia'
  pen.fillText(line,30,61+i*45,340)
 })
 pen.font='32px Georgia'
 pen.fillText('♡',182,448)
 const texture=document.createElement('canvas')
 texture.width=160
 texture.height=192
 const brush=texture.getContext('2d')
 brush.imageSmoothingQuality='high'
 brush.drawImage(sheet,0,0,160,192)
 return texture
}
const leaves=[
 paper(['Мои желания','Книга зимних сказок','Тёплый шарф','Набор для какао','Билеты в театр','Звёздный проектор','Чашка с рисунком','Снежный шар']),
 paper(['Для близких','Маме — акварель','Папе — старый джаз','Сестре — фотокамера','Брату — коньки','Друзьям — открытки','И всем по печенью','с корицей и мёдом'])
]
// Map successive strips of printed paper onto a curling leaf.
function turnPage(now){
 const elapsed=now-pageTurn
 if(elapsed>=1050||reduced)return
 const progress=(1-cos(PI*elapsed/1050))/2
 function edge(u){
  const angle=PI*progress-.5*sin(PI*progress)*u
  return [267+89*u*cos(angle),815-16*u*cos(angle)-76*u*sin(angle)-6*sin(PI*u)]
 }
 ctx.save()
 ctx.globalAlpha=Math.min(1,elapsed/80,(1050-elapsed)/110)
 for(let i=0;i<50;i++){
  const [x,y]=edge(i/50),[nx,ny]=edge((i+1)/50)
  const dx=nx-x,dy=ny-y
  const back=dx*46-dy*73<0
  ctx.save()
  ctx.transform(dx/8,dy/8,73/480,46/480,x,y)
  if(back){ctx.translate(8,0);ctx.scale(-1,1)}
  ctx.drawImage(leaves[+back],(back?49-i:i)*3.2,0,3.6,192,0,0,9,480)
  ctx.restore()
 }
 ctx.restore()
}
function steam(t){
 ctx.save()
 ctx.lineCap='round'
 ctx.filter='blur(2px)'
 for(let strand=0;strand<3;strand++){
  for(let k=0;k<32;k++){
   const h=((t*.31+k/32+strand*.27)%1)
   const x=v=>269+(strand-1)*8+(3+v*13)*sin(9*v-t*2+strand)+7*v*sin(5*v-t)
   ctx.strokeStyle='rgba(255,244,226,'+(.24*(1-h)**1.4)+')'
   ctx.lineWidth=2+8*h
   ctx.beginPath()
   ctx.moveTo(x(h),736-113*h)
   ctx.lineTo(x(h+.032),736-113*(h+.032))
   ctx.stroke()
  }
 }
 ctx.restore()
}
// Fixed glass boundaries in the interior illustration's native coordinates.
const winter=$('.snow').getContext('2d')
const panes=new Path2D([
 'M104 80L143 83L146 58L172 35L195 40V145L102 132Z',
 'M205 42Q249 52 286 94V161L204 148Z',
 'M296 112Q311 135 318 165L296 162Z',
 'M13 180L36 137L89 143V274L0 267V201Z',
 'M101 145L194 156V281L100 275Z',
 'M204 158L285 169V288L204 281Z',
 'M296 171L322 175Q328 227 325 290L296 288Z',
 'M0 280L88 285V457L41 460V410L58 384L45 356L0 342Z',
 'M100 286L192 293V460H100Z',
 'M203 294L284 298V381Q252 410 260 460H203Z',
 'M296 299L325 301V358L296 369Z'
].join(' '))
const flakes=Array.from({length:155},()=>({
 x:Math.random()*334,y:Math.random()*466,depth:.3+Math.random()*.7
}))
function snowfall(t){
 winter.clearRect(0,0,334,466)
 winter.save()
 winter.clip(panes)
 if(room.dataset.effect==='sellers'){
  winter.save()
  winter.filter='blur(1px)'
  winter.lineCap='round'
  for(const [x,y] of [[266,244],[246,236],[184,296],[238,306]]){
   for(let i=0;i<24;i++){
    const h=(i/24+t*.44)%1
    const drift=v=>x-14*v+sin(v*9-t*3+x)*(1+v*5)
    winter.strokeStyle='rgba(236,245,255,'+.52*(1-h)+')'
    winter.lineWidth=2+8*h
    winter.beginPath()
    winter.moveTo(drift(h),y-h*57)
    winter.lineTo(drift(h+.045),y-(h+.045)*57)
    winter.stroke()
   }
  }
  winter.restore()
 }
 winter.fillStyle='#eef7ff'
 for(const {x,y,depth} of flakes){
  winter.globalAlpha=.35+.55*depth
  winter.beginPath()
  winter.arc(x+8*sin(t*.8+y), (y+t*(12+30*depth))%466,1.65*depth,0,2*PI)
  winter.fill()
 }
 winter.restore()
}
// Trace each stocking independently, keeping the hooks and mantel stationary.
const stockings=[
 [104,42,new Path2D('M104 41Q110 41 116 68L112 70L127 141Q130 156 112 167L94 189Q78 204 66 191Q58 181 67 164L77 145L70 93L65 97L58 72Z')],
 [173,43,new Path2D('M173 42L183 70L178 73L189 132Q190 151 173 161L151 184Q137 192 129 179Q124 170 132 154L140 137L134 97L131 100L126 73Z')],
 [225,40,new Path2D('M225 39L235 62L232 65L244 121Q245 134 231 141L215 158Q203 169 194 159Q188 152 195 137L200 126L192 84L188 86L184 70Z')]
]
const interior=$('#room img')
const mantel=new Image()
const brickwork=document.createElement('canvas')
brickwork.width=300
brickwork.height=235
mantel.onload=()=>{
 const layer=brickwork.getContext('2d')
 layer.filter='blur(4px)'
 layer.fillRect(42,35,221,176)
 layer.filter='none'
 layer.globalCompositeOperation='source-in'
 layer.drawImage(mantel,-1300,-280,1672,941)
 // Keep the original suspension loops anchored to the shelf.
 for(const [x,y] of stockings){
  layer.clearRect(x-4,0,8,y)
 }
}
mantel.src='mantel.png'
let swingStart=0,swingStrength=0,lastSwing=0
function swayStockings(now){
 if(reduced||!interior.naturalWidth||!mantel.naturalWidth)return
 const active=room.dataset.effect==='about'
 if(active&&!swingStrength)swingStart=now
 const dt=Math.min(48,now-lastSwing)
 lastSwing=now
 swingStrength=Math.max(0,Math.min(1,swingStrength+dt/(active?240:-360)))
 ctx.save()
 ctx.translate(1300,280)
 // Reveal the bare bricks behind all three stockings as one continuous surface.
 ctx.drawImage(brickwork,0,0)
 stockings.forEach(([x,y,shape],i)=>{
  const angle=.066*swingStrength*sin((now-swingStart)*.0046-i*.8)
  ctx.save()
  ctx.translate(x,y)
  ctx.rotate(angle)
  ctx.translate(-x,-y)
  ctx.clip(shape)
  ctx.drawImage(interior,-1300,-280,1672,941)
  ctx.restore()
 })
 ctx.restore()
}
function snowGlobe(t){
 const active=room.dataset.effect==='santa'
 glow(1294,225,active?66:34,active?'#ffcd6cba':'#ffd99355')
 ctx.save()
 ctx.beginPath()
 ctx.arc(1294,224,33,0,2*PI)
 ctx.clip()
 ctx.fillStyle='#fff9ed'
 for(let i=0;i<(active?58:13);i++){
  const y=190+(i*19+t*(active?36:8))%68
  const x=1260+i*31%68+sin(t*3+i+y*.05)*(active?9:2)
  ctx.beginPath()
  ctx.arc(x,y,.8+i%3*.35,0,2*PI)
  ctx.fill()
 }
 ctx.restore()
}
function paintRoom(now){
 if(!main.hidden){
 const t=now/1000
 snowfall(t)

 const glance=!reduced&&!busy&&t%15>11&&t%15<12.9&&now-burst>1800
 room.classList.toggle('idle',glance)
 ctx.clearRect(0,0,1672,941)
 if(now>=pageTurn)turnPage(now)
 flames(t)
 swayStockings(now)
 if(room.dataset.effect!=='ai'){
  glow(1056,508,17+4*sin(t*2),'#82ffffa0')
 }
 for(const [x,y] of [[48,37],[124,31],[281,43],[356,112],[367,204],[1292,260],[1428,300],[1588,266],[1650,214]]){
  glow(x,y,16+7*sin(t*1.65+x),'#ffcc6a88')
 }
 steam(t)
 snowGlobe(t)
 const age=(now-burst)/1250
 if(age>=0&&age<1&&!reduced){
  for(let i=0;i<56;i++){
   const a=i*2.4+age,r=80+age*164+40*cos(i)
   const x=488+r*cos(a),y=445+r*sin(a),s=(7+6*sin(12*age+i))*sin(PI*age)
   glow(x,y,s*3,'#ffba45')
   ctx.fillStyle='#fff9ce'
   ctx.beginPath()
   for(let j=0;j<8;j++){
    const d=j%2?s*.25:s
    ctx.lineTo(x+d*cos(j*PI/4),y+d*sin(j*PI/4))
   }
   ctx.fill()
  }
 }
 }
 if(!reduced)requestAnimationFrame(paintRoom)
}
paintRoom(performance.now())
