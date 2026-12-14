"use strict";

const ideas = [
    { id: "coffee", category: "cozy", name: "Набор для фильтр-кофе", price: 2490, glyph: "◒", theme: "lilac",
      intro: "Воронка, фильтры и кофе для неспешных утренних ритуалов.",
      detail: "К набору можно добавить два сорта кофе и записку с любимым рецептом." },
    { id: "ceramics", category: "experience", name: "Мастер-класс по керамике", price: 3200, glyph: "✿", theme: "lemon",
      intro: "Пара часов за гончарным кругом и собственная чашка на память.",
      detail: "Формат на двоих превращает подарок в совместный план на выходные." },
    { id: "audio", category: "tech", name: "Портативная колонка", price: 4490, glyph: "♫", theme: "sky",
      intro: "Любимые плейлисты дома, на прогулке и в поездках.",
      detail: "Для поездок особенно важны вес, время работы и защита от воды." },
    { id: "sketch", category: "hobby", name: "Набор для городских скетчей", price: 1890, glyph: "✎", theme: "peach",
      intro: "Компактный скетчбук и материалы для зарисовок в городе.",
      detail: "В городской набор удобно положить линер, карандаш и небольшую акварель." },
    { id: "light", category: "cozy", name: "Лампа с тёплым светом", price: 3590, glyph: "✺", theme: "mint",
      intro: "Мягкий свет для чтения и вечернего отдыха.",
      detail: "Небольшая настольная лампа с регулировкой яркости подойдёт для полки или тумбы." },
    { id: "walk", category: "experience", name: "Прогулка с фотографом", price: 5490, glyph: "◎", theme: "pink",
      intro: "Маршрут по любимым местам и серия живых фотографий.",
      detail: "Предложи получателю выбрать дату и район. Такой подарок подойдёт и одному человеку, и паре." },
];

const $=s=>document.querySelector(s), sheet=$('#page'), panel=$('section')
const tabs=[
 ['quiz','Идеи подарков',35,14,19,10,'M3 9h18v4H3z M5 13v8h14v-8 M12 9v12 M12 9C0 8 7 -4 12 9C17 -4 24 8 12 9'],
 ['account','Авторизация',14.3,30.5,10,14,'M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M4 21a8 8 0 0 1 16 0'],
 ['cart','Корзина',9,46,15,17,'M2 4h3l3 12h11l3-9H6 M10 20h-1 M19 20h-1'],
 ['ai','Gifty-ИИ',64,51,13,25,'M12 2v4 M5 6h14q3 0 3 4v6q0 4-4 4H6q-4 0-4-4v-6q0-4 3-4 M8 12v2 M16 12v2'],
 ['wish','Вишлисты',18,89,17,14,'M12 21L3 12C-2 4 8 0 12 7C16 0 26 4 21 12Z'],
 ['surprise','Сюрпризы',50,80,16,24,'M10 3Q10 11 2 12Q10 13 10 21Q11 13 18 12Q11 11 10 3 M19 2v6 M16 5h6'],
 ['santa','Тайный Санта',77.4,23.6,5.5,9,'M12 2v20 M3 7l18 10 M3 17L21 7 M9 4l3 3 3-3 M9 20l3-3 3 3'],
 ['sellers','Продавцы',86.7,41.8,12,18,'M3 9l2-6h14l2 6q0 5-6 2-3 3-6 0-6 3-6-2Z M5 13v8h14v-8 M10 21v-6h4v6']
]
$('nav').innerHTML=[0,4,5,3,6,7,2,1].map(i=>tabs[i]).map(([id,label,,,,,path])=>`<a href="#${id}"><svg viewBox="0 0 24 24"><path d="${path}"/></svg>${label}</a>`).join('')
const read=(key,fallback)=>{try{return JSON.parse(localStorage.getItem(key))??fallback}catch{return fallback}}
$('nav').insertAdjacentHTML('afterbegin','<a href="#about">Что мы умеем?</a>')
let state,saved,storageKey,authReady=false,authBusy=false
function loadWorkspace(profile){
 storageKey='gifty-local:'+(profile?.id??'guest')
 const local=read(storageKey,{})
 state={cart:[],wish:[],history:[],tokens:10,...local,profile}
 saved=new Set(local.saved||[])
}
loadWorkspace(null)
async function authenticate(action,data){
 if(authBusy)return
 authBusy=true
 const error=$('#authError')
 if(error)error.textContent=''
 try{
  const res=await fetch('/api/'+action,data?{
   method:'POST',headers:{'Content-Type':'application/json','X-Gifty':'1'},body:JSON.stringify(data)
  }:{cache:'no-store'})
  const result=await res.json()
  if(!res.ok){
   if(action==='gender'&&res.status===401){loadWorkspace(null);render()}
   if($('#authError'))$('#authError').textContent=result.error||'Не удалось выполнить запрос.'
   return
  }
  authReady=true
  loadWorkspace(result.profile)
  register=false
  if(page()==='account'||page()==='sellers'||action!=='session')render()
  else syncProfile()
 }catch{
  if(error)error.textContent='Сервер недоступен. Повторите попытку.'
 }finally{
  authBusy=false
  const field=$('section select[name="gender"]')
  if(field&&state.profile)field.value=avatar()
 }
}
function avatar(){
 return (state.profile?.gender || read('gifty-avatar','woman'))==='man'?'man':'woman'
}
function syncProfile(){
 const label=state.profile?'Профиль':'Авторизация'
 $('nav a[href="#account"]').lastChild.textContent=label
 $('.spot[href="#account"]')?.setAttribute('aria-label',label)
 $('#room').dataset.person=avatar()
 $('#choose').hidden=!!state.profile
 $('#options').hidden=true
 $('#choose').setAttribute('aria-expanded','false')
}
function persist(){
 const {profile,...local}=state
 localStorage.setItem(storageKey,JSON.stringify({...local,saved:[...saved]}))
}
const escapeText=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const button=(name,action,cls='')=>`<button type="button" class="${cls}" data-action="${action}">${name}</button>`
const row=s=>'<div class="row">'+s+'</div>'
const submit=s=>'<button class="primary">'+s+'</button>'
const input=(label,name,attr='')=>`<label>${label}<input required name="${name}" ${attr}></label>`
const people='Маме|Папе|Девушке|Парню|Жене|Мужу|Сестре|Брату|Подруге|Другу|Бабушке|Дедушке|Коллеге|Ребёнку|Учителю|Тёще|Тестю|Свекрови|Начальнику|Другому человеку'.split('|')
const interests='Для души|Полезное|ЗОЖ|Геймеру|Необычное|Официальное|Забавное|Хобби|Техника'.split('|')
const budgets=[[0,1000],[1000,2000],[2000,3000],[3000,4000],[4000,5000],[5000,10000],[10001,Infinity]]
const times=['До 3 дней','3–5 дней','5–7 дней','1–2 недели','Больше двух недель']
const ranges=()=>q.person===13?[[0,0],[1,3],[4,6],[7,10],[11,14],[15,17]]:[[18,24],[25,34],[35,44],[45,54],[55,64],[65,120]]
const occasions=()=>['День рождения','Новый год',...([1,3,5,7,9,11,16].includes(q.person)?[]:['8 Марта']),...([0,2,4,6,8,10,15,17].includes(q.person)?[]:['23 Февраля']),'Юбилей','Просто так']
let q={},step=0,randomIdea,draw=[],revealed=-1,register=false
const choices=(list,key)=>row(list.map((s,i)=>button(s,key+':'+i,q[key]===i?'on':'')).join(''))
const price=n=>n.toLocaleString('ru-RU')+' ₽'
function quiz(){
 const title=['Кому выбираем подарок?', 'Сколько лет '+people[q.person]?.toLowerCase()+'?', 'Что порадует получателя?', 'Какой бюджет?', 'Когда нужен подарок?', 'Идеи для вас'][step]
 let body=''
 if(step===0)body=choices(people,'person')
 if(step===1){
 body=choices(ranges().map(([a,b])=>a===0?'До 1 года':a===65?'65 и старше':a+'–'+b),'range')
 if(q.range!=null){
 const [a,b]=ranges()[q.range]
 body+=`<form>${input(a?'Точный возраст, лет':'Возраст, месяцев','age',`type="number" min="${a}" max="${b||11}" value="${q.age??''}"`)}
 <label>Повод<select name="occasion" required><option value="">Выберите повод</option>${occasions().map(v=>`<option ${q.occasion===v?'selected':''}>${v}</option>`).join('')}</select></label>${submit('Продолжить')}</form>`
 }}
 if(step===2)body=choices(interests,'interest')
 if(step===3)body=choices(['До 1 000 ₽','1 000–2 000 ₽','2 000–3 000 ₽','3 000–4 000 ₽','4 000–5 000 ₽','5 000–10 000 ₽','Больше 10 000 ₽'],'budget')+
 '<form>'+input('Свой лимит, ₽','limit','type="number" min="1"')+submit('Продолжить')+'</form>'
 if(step===4)body=choices(times,'time')
 if(step===5){
 const matches=ideas.filter(i=>i.price>=q.low&&i.price<=q.high&&i.days<=[3,5,7,14,Infinity][q.time]&&i.child===(q.person===13)&&(!i.child||i.minAge<=(q.range===0?0:q.age)))
 const rank=i=>Number(i.tags.includes(q.interest))
 matches.sort((a,b)=>rank(b)-rank(a))
 body=`<p>${people[q.person]} · ${q.age} ${q.person===13&&q.range===0?'мес.':'г.'} · ${q.occasion} · ${interests[q.interest]} · ${times[q.time]}</p><small>Демо-каталог · фильтр по возрастной группе, цене и сроку. Сначала показываем совпадения по интересам.</small>`+cards(matches,'Нет подходящих товаров. Попробуйте увеличить срок или бюджет.')+button('Начать заново','reset')
 }
 return [title,(step<5?`<small>Шаг ${step+1} из 5</small><progress max="5" value="${step+1}"></progress>`:'')+body+row((step?button('← Назад','back'):'')+button('Весь каталог','go:catalog'))]
}


;[[0,1],[7,4],[8,3],[7,0],[1,8],[4,0]].forEach((tags,i)=>Object.assign(ideas[i],{tags,child:false,days:i===5?5:2,local:i!==2}))
;[
 ['Чай с таёжными ягодами',790,[0,5],1],['Бутылка для тренировок',1490,[1,2],2],
 ['Коврик для мыши с принтом',2190,[3,6],3],['Кожаный ежедневник',3900,[5,1],3],
 ['Портрет домашнего питомца',7600,[4,6],7],['Курс гончарного дела',12000,[0,7],3],
 ['Мягкая книжка из ткани',890,[0,6],2,0],['Плед с именной вышивкой',1990,[1,0],3,0],
 ['Набор деревянных кубиков',2450,[7,6],2,3],['Детский фотоаппарат',3900,[8,7],3,6],
 ['Игровые наушники',4500,[8,3],2,7],['Мастер-класс по анимации',5800,[7,4],5,7],
 ['Набор для юного художника',3200,[7,0],2,4],['Семейная фотосессия',11500,[0,4],7,0]
].forEach(([name,price,tags,days,minAge],i)=>ideas.push({name,price,tags,days,minAge,child:minAge!=null,id:'gift'+i,local:![1,9,10].includes(i)}))
const find=id=>ideas.find(i=>i.id===id)
const stores=[
 ['Тёплый дом',['coffee','light','gift0','gift7']],
 ['Цвет и форма',['ceramics','sketch','gift3','gift5','gift6','gift8','gift12']],
 ['Семейный альбом',['walk','gift4','gift11','gift13']]
]
function sellers(){
 const intro=state.profile?.role==='seller'?'Вы вошли как продавец.':state.profile?'':button('Стать продавцом','signupSeller','primary')
 return ['Продавцы',intro+'<p>Демонстрационные витрины местных магазинов и мастерских.</p>'+
 stores.map(([name,ids])=>`<details class="store"><summary>${name} · ${ids.length}</summary>${cards(ids.map(find))}</details>`).join('')]
}
function cards(list,empty='Здесь пока пусто'){
 return list.length?list.map(i=>`<article><small>${i.local?'Локальный продавец':'Маркетплейс'} · срок в днях — ${i.days}</small><h2>${i.name} · ${price(i.price)}</h2>
 ${i.intro?'<details><summary>'+i.intro+'</summary>'+i.detail+'</details>':''}
 ${row(button(saved.has(i.id)?'♥ В избранном':'♡ В избранное','save:'+i.id)+
 button(state.wish.includes(i.name)?'✓ В вишлисте':'+ В вишлист','wish:'+i.id)+
 (i.local?button(state.cart.includes(i.id)?'Убрать из корзины':'В корзину','cart:'+i.id,'primary'):''))}</article>`).join(''): '<p>'+empty+'</p>'
}
function account(){
 const p=state.profile
 if(!authReady)return ['Авторизация','<p>Для входа запустите сервер Gifty AI и откройте http://127.0.0.1:8002/.</p><p id="authError" role="alert"></p>'+button('Повторить подключение','retry')]
 const gender=`<label>Пол<select name="gender"><option value="woman" ${avatar()==='woman'?'selected':''}>Женский</option><option value="man" ${avatar()==='man'?'selected':''}>Мужской</option></select></label>`
 const role=`<label>Роль<select name="role"><option value="user">Пользователь</option><option value="seller" ${register==='seller'?'selected':''}>Продавец</option></select></label>`
 const fields=role+input('Имя','name','maxlength="100" autocomplete="given-name"')+
  input('Возраст, лет','age','type="number" min="1" max="120"')+gender+
  input('Город','city','maxlength="120" autocomplete="address-level2"')
 const error='<p id="authError" role="alert"></p>'
 if(!p)return [register?'Регистрация':'Авторизация',`<form method="post">
  ${register?fields:''}
  ${input('Электронная почта','email','type="email" maxlength="254" autocomplete="username"')}
  ${input(register?'Пароль (от 12 символов)':'Пароль','password','type="password" maxlength="128" '+(register?'minlength="12" autocomplete="new-password"':'autocomplete="current-password"'))}
  ${error}${row(submit(register?'Создать аккаунт':'Войти')+button(register?'Уже есть профиль':'Регистрация','register'))}</form>`]
 return ['Мой профиль',`<p>${escapeText(p.name)} · ${escapeText(p.city||'')} · ${p.role==='seller'?'Продавец':'Пользователь'}</p>
 <p>Возраст — ${p.age??'не указан'}</p>${gender}<small>Персонаж в комнате меняется автоматически.</small>${error}`+row(button('Выйти','logout'))+
 row(button('Избранное · '+saved.size,'go:saved')+button('Корзина · '+state.cart.length,'go:cart'))+
 '<p>Демо-токены · '+state.tokens+'</p><h2>История Gifty-ИИ</h2><small>Общая для этого браузера</small>'+state.history.map(h=>'<article>'+escapeText(h.text)+' — '+h.ids.map(id=>find(id).name).join(', ')+'</article>').join('')]
}
function assistant(){
 const last=state.history[0]
 return ['Gifty-ИИ',`<p>Опишите человека и его увлечения. Например, «Друг любит кофе и рисование».</p>
 <small>Демо-подбор по ключевым словам. ИИ и соцсети не подключены. Ссылка не открывается и не сохраняется.</small>
 <form><textarea required name="prompt" placeholder="Кому и что нравится?" maxlength="400"></textarea>
 <label>Ссылка на профиль (необязательно)<input name="url" type="url" placeholder="https://…"></label>
 <label>Анализ<select name="mode"><option value="0">Базовый · 2 идеи</option><option value="1" ${state.tokens?'':'disabled'}>Расширенный · 5 идей за 1 демо-токен</option></select></label>
 ${submit('Подобрать')} · Осталось токенов — ${state.tokens}</form>`+(last?'<h2>Последняя подборка</h2>'+escapeText(last.text)+cards(last.ids.map(find)):'')]
}
function santa(){
 return ['Тайный Санта',draw.length?'<p>Передавайте устройство по очереди. Нажмите своё имя, узнайте получателя и скройте его.</p>'+[...draw].sort().map(n=>row(button(escapeText(n),'show:'+draw.indexOf(n))+(revealed===draw.indexOf(n)?' → '+escapeText(draw[(revealed+1)%draw.length])+button('Скрыть','show:-1'):''))).join('')+button('Новая игра','new'):
 '<form><label>Имена участников, по одному в строке<textarea name="names" rows="5" required placeholder="Аня\nПетя\nКатя"></textarea></label>'+submit('Провести жеребьёвку')+'</form>']
}
const pages={
 about:()=>['Что мы умеем?',[
  ['Подобрать подарок','Ответьте на пять вопросов о получателе, поводе, интересах, бюджете и сроке.','Пройти подбор','quiz'],
  ['Подсказать идеи в чате','Расскажите Гифти, что любит человек. Пока помощник ищет совпадения по ключевым словам в демокаталоге.','Поговорить с Гифти','ai'],
  ['Сохранить желания','Соберите вишлист из товаров или добавьте свои мечты. Списки сохраняются в этом браузере.','Мой вишлист','wish'],
  ['Познакомить с продавцами','Посмотрите витрины местных мастерских и соберите корзину. Оплата пока недоступна.','К продавцам','sellers'],
  ['Устроить праздник','Распределите подарки в Тайном Санте или откройте случайную идею.','Тайный Санта','santa']
 ].map(([title,text,label,id])=>`<article><h2>${title}</h2><p>${text}</p>${button(label,'go:'+id)}${id==='santa'?button('Сюрприз','go:surprise'):''}</article>`).join('')],
 quiz,account,ai:assistant,santa,sellers,
 catalog:()=>['Каталог идей',button('Подобрать по шагам','go:quiz')+cards(ideas)],
 saved:()=>['Избранное',cards([...saved].map(find).filter(Boolean))+button('Каталог','go:catalog')],
 cart:()=>['Корзина','<p>Только товары локальных продавцов · демо без оплаты</p>'+cards(state.cart.map(find))+'<h2>Итого '+price(state.cart.reduce((n,id)=>n+find(id).price,0))+'</h2>'+button('Выбрать подарки','go:catalog')],
 wish:()=>['Мой вишлист','<form>'+input('Что хочется получить?','wish','maxlength="100"')+submit('Добавить желание')+'</form>'+state.wish.map((n,i)=>'<article>'+escapeText(n)+' '+button('Удалить','remove:'+i)+'</article>').join('')+row(button('Каталог','go:catalog'))],
 surprise:()=>['Сюрпризы',button('Открыть случайный подарок','random','primary')+(randomIdea?cards([randomIdea]):'')]
}
const page=()=>location.hash.slice(1)
function render(keep=false){
 syncProfile()
 const openStores=keep?[...panel.querySelectorAll('.store')].map(el=>el.open):[]
 const id=page()
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash===location.hash))
 const home=!Object.hasOwn(pages,id)
 sheet.classList.toggle('entering',sheet.hidden&&!home)
 if(sheet.hidden!==home)sheet.hidden=home
 if($('main').hidden===home)$('main').hidden=!home
 if(home)return
 const y=keep?sheet.scrollTop:0
 const [title,content]=pages[id]()
 panel.innerHTML='<h1 id="heading">'+title+'</h1>'+content
 panel.querySelectorAll('.store').forEach((el,i)=>el.open=!!openStores[i])
 if(!keep)panel.focus({preventScroll:true})
 sheet.scrollTop=y
}
const toggle=(list,v)=>list.includes(v)?list.splice(list.indexOf(v),1):list.push(v)
panel.onclick=e=>{
 const action=e.target.closest('[data-action]')?.dataset.action
 if(!action)return
 const [key,value]=action.split(':'),i=Number(value)
 switch(key){
 case 'go':location.hash=value;return
 case 'reset':q={};step=0;break
 case 'back':step--;break
 case 'person':q={person:i};step=1;break
 case 'range':q.range=i;delete q.age;break
 case 'interest':q.interest=i;step=3;break
 case 'budget':[q.low,q.high]=budgets[i];step=4;break
 case 'time':q.time=i;step=5;break
 case 'cart':toggle(state.cart,value);break
 case 'save':saved.has(value)?saved.delete(value):saved.add(value);break
 case 'wish':toggle(state.wish,find(value).name);break
 case 'remove':state.wish.splice(i,1);break
 case 'register':register=!register;break
 case 'signupSeller':register='seller';location.hash='account';return
 case 'retry':return authenticate('session')
 case 'logout':return authenticate('logout',{})
 case 'random':{
 const pool=ideas.filter(v=>v!==randomIdea)
 randomIdea=pool[Math.floor(Math.random()*pool.length)];break}
 case 'show':revealed=i;break
 case 'new':draw=[];revealed=-1;break
 }
 persist();render(['save','cart','wish','show','remove'].includes(key))
}
panel.onchange=e=>{
 if(state.profile&&e.target.name==='gender'){
  authenticate('gender',{gender:e.target.value})
 }
}
panel.onsubmit=e=>{
 e.preventDefault()
 const data=Object.fromEntries(new FormData(e.target))
 switch(page()){
 case 'quiz':
 if(step===1){q.age=Number(data.age);q.occasion=data.occasion;step=2}
 else{q.low=0;q.high=Number(data.limit);step=4}
 break
 case 'account':return authenticate(register?'register':'login',data)
 case 'wish':if(data.wish.trim()&&!state.wish.includes(data.wish.trim()))state.wish.push(data.wish.trim());break
 case 'ai':{
 const text=data.prompt.trim(),cost=Number(data.mode)
 if(!text||cost>state.tokens)return
 const words=text.toLowerCase().split(/[^а-яёa-z]+/).filter(w=>w.length>2).map(w=>w.slice(0,4))
 const tags=[/уют|душ/,/полез/,/спорт|зож/,/игр|геймер/,/необыч/,/офиц|коллег/,/юмор/,/рисов|хобби/,/техн|гаджет/]
 const score=v=>words.filter(w=>(v.name+' '+(v.intro||'')).toLowerCase().includes(w)).length*3+v.tags.filter(t=>tags[t].test(text.toLowerCase())).length
 const ids=ideas.filter(v=>v.child===/реб[её]н|малыш|детск/i.test(text)).sort((a,b)=>score(b)-score(a)).slice(0,cost?5:2).map(v=>v.id)
 state.tokens-=cost;state.history.unshift({text,ids});break}
 case 'santa':{
 const names=data.names.split('\n').map(s=>s.trim()).filter(Boolean)
 if(names.length<2||new Set(names).size!==names.length){alert('Нужно минимум два разных имени без повторов');return}
 for(let i=names.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[names[i],names[j]]=[names[j],names[i]]}
 draw=names;break}
 }
 persist();render()
}
window.onhashchange=()=>render()
render()
if(location.protocol!=='file:')authenticate('session')
