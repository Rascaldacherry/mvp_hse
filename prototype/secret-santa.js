'use strict'

const santaKey=()=>storageKey+':santa-v1'
let exchange=null
function loadExchange(){
 try{exchange=JSON.parse(sessionStorage.getItem(santaKey()))}
 catch{exchange=null}
}
function saveExchange(){
 try{
  if(exchange)sessionStorage.setItem(santaKey(),JSON.stringify(exchange))
  else sessionStorage.removeItem(santaKey())
 }catch{/* The drawing still works when browser storage is disabled. */}
}
function santaBanner(title,copy){
 return `<div class="santa-banner"><div><b>✦ Gifty AI</b><h2>${escapeText(title)}</h2><p>${escapeText(copy)}</p></div>
 <span aria-hidden="true" class="quest-art art-3"></span></div>`
}
function santaPerson(n){
 return `<div class="santa-person"><span>${n}</span>
 <div><input name="participant" aria-label="Участник ${n}" maxlength="50" autocomplete="off" placeholder="${n===1?'Ваше имя':n===2?'Имя друга':'Имя участника'}">
 <details><summary>Пожелание к подарку</summary>
 <input name="hint" aria-label="Пожелание ${n}" maxlength="180" placeholder="Например, люблю кофе или ссылка на вишлист"></details></div>
 <button type="button" aria-label="Убрать участника ${n}" data-action="santaRemove">×</button></div>`
}
function santa(){
 if(exchange)return santaResults()
 return ['Тайный Санта',santaBanner('Кому достанется ваш подарок?','Соберите компанию. Гифти перемешает имена и подготовит для каждого личный конверт.')+`
 <form id="santa-form">
 <article><h2><span>1</span> Обмен подарками</h2>
 <label>Название встречи<input name="party" maxlength="60" placeholder="Новый год с друзьями"></label>
 <div class="santa-pair"><label>Когда дарим?<input name="day" type="date" min="${civil(new Date())}"></label>
 <label>Бюджет на подарок, ₽<input type="number" min="1" max="10000000" name="budget" placeholder="1 500"></label></div>
 <small>Заполните по желанию. Дата и бюджет будут на каждом конверте.</small></article>
 <article><h2><span>2</span> Кто играет?</h2>
 <p>Впишите всех участников, включая себя, если тоже дарите подарок.</p>
 <div id="santa-people">${[1,2,3].map(santaPerson).join('')}</div>
 ${row(button('+ Добавить участника','santaAdd')+'<small>От 2 до '+santaLimit()+' человек · <a class="shop-link" href="#plans">Тарифы</a></small>')}
 <p id="draw-error" role="alert"></p></article>
 <div class="draw-start"><div><b>Каждый дарит и получает один подарок</b><br><small>Никто не вытянет себя. Токены не списываются.</small></div>
 ${submit('Провести жеребьёвку')}</div></form>`]
}
function startSanta(form,data){
 const people=[...form.querySelectorAll('.santa-person')].map(el=>({
  name:el.querySelector('[name=participant]').value.trim(),hint:el.querySelector('[name=hint]').value.trim()
 }))
 const error=$('#draw-error')
 if(people.some(p=>p.hint&&!p.name)){error.textContent='Укажите имя рядом с пожеланием.';return}
 const players=people.filter(p=>p.name)
 if(players.length<2||players.length>santaLimit()){error.textContent='Добавьте от 2 до '+santaLimit()+' участников.';return}
 if(new Set(players.map(p=>normalize(p.name))).size!==players.length){
  error.textContent='Имена повторяются. Добавьте инициалы, чтобы различить участников.';return
 }
 const order=players.map((_,i)=>i)
 for(let i=order.length-1;i>0;i--){
  const j=Math.floor(Math.random()*(i+1))
  ;[order[i],order[j]]=[order[j],order[i]]
 }
 order.forEach((id,n)=>players[id].to=order[(n+1)%order.length])
 exchange={title:data.party.trim()||'Тайный Санта',day:data.day,budget:Number(data.budget),players}
 saveExchange()
 render()
}
function santaInfo(){
 return [exchange.day&&dayText(new Date(exchange.day+'T12:00:00')),exchange.budget?'до '+price(exchange.budget):''].filter(Boolean).join(' · ')
}
function santaResults(){
 const {players,title}=exchange
 const done=players.filter(p=>p.opened||p.saved).length
 return ['Тайный Санта',santaBanner(title,[santaInfo(),'Конверты готовы!'].filter(Boolean).join(' · '))+`
 <article class="santa-results">
 <h2>Личные конверты <small>${done} из ${players.length}</small></h2>
 <progress value="${done}" max="${players.length}"></progress>
 <p>Передавайте телефон по кругу. Каждый открывает свой конверт и закрывает его перед передачей.</p>
 ${players.map((p,n)=>`<div class="santa-letter">
 <div><b>${escapeText(p.name)}</b><small>${p.opened?'Уже открывали':p.saved?'Файл сохранён':'Запечатано'}</small></div>
 ${button('Открыть','santaOpen:'+n,p.opened?'':'primary')}
 ${button('Скачать','santaFile:'+n)}</div>`).join('')}
 <p><b>Играете на расстоянии?</b> Скачайте для каждого его HTML-конверт и отправьте лично. Файл откроется в браузере без сайта.</p>
 <small>Каждый файл содержит одну пару. Открыть его может любой, у кого есть файл. Жеребьёвка хранится в этой вкладке до её закрытия.</small>
 </article>
 ${row(button('Новая игра','santaReset')+button('Подобрать подарок','go:ai'))}
 <dialog class="demo-dialog santa-envelope"></dialog>`]
}
function santaMessage(person){
 const recipient=exchange.players[person.to]
 const url=wishURL(recipient.hint)
 const hint=url?`<a href="${escapeText(url.href)}" target="_blank" rel="noopener noreferrer">Открыть вишлист · ${escapeText(url.hostname)} ↗</a>`:escapeText(recipient.hint)
 return `<p>Вы дарите подарок</p><h2>${escapeText(recipient.name)}</h2>
 ${hint?'<p>Пожелание · '+hint+'</p>':''}<p>${escapeText(santaInfo())}</p>`
}
function downloadEnvelope(person){
 const content=`<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
 <title>Тайный Санта · Gifty AI</title><style>body{background:#fff5e3;color:#193d36;font:18px/1.5 system-ui;text-align:center;padding:5vw;overflow-wrap:anywhere}main{max-width:480px;margin:auto;background:#fffdf6;padding:24px;border-radius:26px}summary{cursor:pointer;background:#ac3727;color:white;padding:12px;border-radius:18px}h2{color:#ac3727}</style>
 <main>✦ Gifty AI · Тайный Санта<h1>${escapeText(exchange.title)}</h1>
 <p>Лично для участника «${escapeText(person.name)}»</p><details><summary>Открыть или закрыть конверт</summary>${santaMessage(person)}</details></main></html>`
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([content],{type:'text/html;charset=utf-8'}))
 a.download='Санта — '+person.name.replace(/[^\p{L}\p{N} -]/gu,'_')+'.html'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
function santaAction(key,n,target){
 const list=$('#santa-people')
 if(key==='santaAdd'){
  if(list.children.length>=santaLimit()){$('#draw-error').textContent='Лимит этой игры — '+santaLimit()+' человек.';return}
  list.insertAdjacentHTML('beforeend',santaPerson(list.children.length+1))
  list.lastElementChild.querySelector('input').focus()
  $('#draw-error').textContent=''
  return
 }
 if(key==='santaRemove'){
  const item=target.closest('.santa-person')
  if(list.children.length<=2){item.querySelectorAll('input').forEach(el=>el.value='');return}
  item.remove()
  Array.from(list.children).forEach((el,i)=>{
   el.firstElementChild.textContent=i+1
   el.querySelector('[name=participant]').setAttribute('aria-label','Участник '+(i+1))
   el.querySelector('[name=hint]').setAttribute('aria-label','Пожелание '+(i+1))
   el.querySelector('button').setAttribute('aria-label','Убрать участника '+(i+1))
  })
  $('#draw-error').textContent=''
  return
 }
 if(key==='santaReset'){
  if(!confirm('Начать заново? Текущая жеребьёвка будет удалена из вкладки.'))return
  exchange=null
  saveExchange()
  render()
  return
 }
 const person=exchange.players[n],dialog=$('.santa-envelope')
 if(key==='santaFile'){
  downloadEnvelope(person)
  person.saved=true
  saveExchange()
  render(true)
 }else if(key==='santaOpen'){
  dialog.innerHTML=`<div class="sealed-letter" aria-hidden="true">♥</div><h2>${escapeText(person.name)}, это вы?</h2>
  <p>Убедитесь, что никто не смотрит на экран.</p>${button('Узнать, кому дарю','santaReveal:'+n,'primary')}${button('Назад','santaClose')}`
  dialog.onclose=()=>{dialog.innerHTML='';render(true)}
  dialog.showModal()
 }else if(key==='santaReveal'){
  person.opened=true
  saveExchange()
  dialog.innerHTML=santaMessage(person)+button('Скрыть и передать дальше','santaClose','primary')
  dialog.querySelector('button').focus()
 }else if(key==='santaClose')dialog.close()
}
document.addEventListener('visibilitychange',()=>{
 if(document.hidden)document.querySelector('.santa-envelope[open]')?.close()
})
