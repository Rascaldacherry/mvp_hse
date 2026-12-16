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
 ['account','Авторизация',91.7,59,13,19,'M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M4 21a8 8 0 0 1 16 0'],
 ['cart','Корзина',9,46,15,17,'M2 4h3l3 12h11l3-9H6 M10 20h-1 M19 20h-1'],
 ['ai','Gifty-ИИ',64,51,13,25,'M12 2v4 M5 6h14q3 0 3 4v6q0 4-4 4H6q-4 0-4-4v-6q0-4 3-4 M8 12v2 M16 12v2'],
 ['wish','Вишлисты',18,89,17,14,'M12 21L3 12C-2 4 8 0 12 7C16 0 26 4 21 12Z'],
 ['surprise','Сюрпризы',50,80,16,24,'M10 3Q10 11 2 12Q10 13 10 21Q11 13 18 12Q11 11 10 3 M19 2v6 M16 5h6'],
 ['santa','Тайный Санта',77.4,23.6,5.5,9,'M12 2v20 M3 7l18 10 M3 17L21 7 M9 4l3 3 3-3 M9 20l3-3 3 3'],
 ['sellers','Продавцы',14.3,30.5,10,14,'M3 9l2-6h14l2 6q0 5-6 2-3 3-6 0-6 3-6-2Z M5 13v8h14v-8 M10 21v-6h4v6']
]
$('nav').innerHTML=[0,4,5,3,6,7,2,1].map(i=>tabs[i]).map(([id,label,,,,,path])=>`<a href="#${id}"><svg viewBox="0 0 24 24"><path d="${path}"/></svg>${label}</a>`).join('')
$('nav a[href="#ai"]').innerHTML=guideIcon+'<span>Подобрать с Гифти</span>'
const read=(key,fallback)=>{try{return JSON.parse(localStorage.getItem(key))??fallback}catch{return fallback}}
$('nav').insertAdjacentHTML('afterbegin','<a href="#about">Что мы умеем?</a>')
$('nav a[href="#santa"]').insertAdjacentHTML('beforebegin','<a href="#calendar"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18M8 15h2m4 0h2"/></svg>Календарь</a>')
let state,saved,storageKey,authReady=false,authBusy=false
let localMail=false,accountMode='',notice='',pendingEmail='',writes=Promise.resolve()
function loadWorkspace(profile){
 if(state?.profile?.id!==profile?.id){
  $('#chat-panel iframe').removeAttribute('src')
  if(state&&q.holiday){q={};step=0}
  smartFilters=null
  offers.clear()
 }else if(profile&&state.profile.name!==profile.name){
  const name=$('#chat-panel iframe').contentDocument?.querySelector('.personal em')
  if(name)name.textContent=profile.name
 }
 if(state?.profile?.id!==profile?.id||state?.profile?.city!==profile?.city){
  resetCheckout()
  const city=cities.find(c=>normalize(c)===normalize(profile?.city||''))
  resetArea(city||'')
  if(profile?.city&&!city)geoMessage='В вашем городе пока нет демомагазинов. Показываем все города.'
 }
 storageKey='gifty-local:'+(profile?.id??'guest')
 loadExchange()
 const local=profile?.workspace??read(storageKey,{})
 state={cart:[],wish:[],events:[],history:[],tokens:profile?5000:10,...local,profile}
 state.cart=state.cart.filter(id=>ideas.some(i=>i.id===id&&i.local))
 saved=new Set(local.saved||[])
 if(profile&&!profile.workspace&&localStorage.getItem(storageKey))persist()
}
async function authenticate(action,data){
 if(authBusy)return
 authBusy=true
 const error=$('#authError')
 if(error)error.textContent=''
 try{
  await writes
  const res=await fetch('/api/'+action,data?{
   method:'POST',headers:{'Content-Type':'application/json','X-Gifty':'1'},body:JSON.stringify(data)
  }:{cache:'no-store'})
  const result=await res.json()
  if(!res.ok){
   if(state.profile&&res.status===401){loadWorkspace(null);render()}
   if($('#authError'))$('#authError').textContent=result.error||'Не удалось выполнить запрос.'
   return
  }
  authReady=true
  if(action==='session')localMail=result.localMail
  notice=''
  if(result.sent){
   pendingEmail=data.email
   accountMode=action==='forgot'?'reset':'verify'
   render()
   return
  }
  accountMode=''
  if(['reset','password'].includes(action))notice='Пароль изменён. Войдите с новым паролем.'
  if(action==='edit')notice='Данные сохранены.'
  if(action==='verify')notice='Почта подтверждена.'
  loadWorkspace(result.profile)
  if(action==="session")openHoliday()
  checkHolidays()
  await refreshCommerce().catch(()=>{})
  register=false
  render()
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
 const workspace=JSON.parse(JSON.stringify({...local,saved:[...saved]}))
 if(!profile)return localStorage.setItem(storageKey,JSON.stringify(workspace))
 const key=storageKey
 writes=writes.then(async()=>{
  const response=await fetch('/api/workspace',{
   method:'POST',headers:{'Content-Type':'application/json','X-Gifty':'1'},
   keepalive:JSON.stringify(workspace).length<12000,body:JSON.stringify({owner:profile.id,version:profile.version,workspace})
  })
  if(!response.ok)throw Error()
  const result=await response.json()
  profile.version=result.version
  profile.membership=result.membership
  localStorage.removeItem(key)
 }).catch(()=>{alert('Не удалось сохранить изменения. Проверьте подключение и обновите страницу.');return false})
 return writes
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
const occasions=()=>[...new Set(['День рождения','Новый год',...([1,3,5,7,9,11,16].includes(q.person)?[]:['8 Марта']),...([0,2,4,6,8,10,15,17].includes(q.person)?[]:['23 Февраля']),'Юбилей','Просто так',...(holidayById(q.holiday)?[holidayById(q.holiday).occasion]:[])])]
let q={},step=0,randomIdea,register=false
const choices=(list,key)=>row(list.map((s,i)=>button(s,key+':'+i,q[key]===i?'on':'')).join(''))
const price=n=>n.toLocaleString('ru-RU')+' ₽'
const rangeLabel=([a,b])=>a===0?'До 1 года':a===65?'65 и старше':a+'–'+b
function quiz(){
 const title=['Кому выбираем подарок?', 'Сколько лет '+people[q.person]?.toLowerCase()+'?', 'Что порадует получателя?', 'Какой бюджет?', 'Когда нужен подарок?', 'Идеи для вас'][step]
 let body=''
 if(step===0)body=(q.holiday?'<p>Повод · '+q.occasion+'</p>':'')+choices(people,'person')
 if(step===1){
 body=choices(ranges().map(rangeLabel),'range')
 if(q.range!=null){
 const [a,b]=ranges()[q.range]
 body+=`<form>${offers.enabled?input(a?'Точный возраст, лет':'Возраст, месяцев','age',`type="number" min="${a}" max="${b||11}" value="${q.age??''}"`):''}
 <label>Повод<select name="occasion" required><option value="">Выберите повод</option>${occasions().map(v=>`<option ${q.occasion===v?'selected':''}>${v}</option>`).join('')}</select></label>${submit('Продолжить')}</form>`
 }}
 if(step===2)body=choices(interests,'interest')
 if(step===3)body=choices(['До 1 000 ₽','1 000–2 000 ₽','2 000–3 000 ₽','3 000–4 000 ₽','4 000–5 000 ₽','5 000–10 000 ₽','Больше 10 000 ₽'],'budget')+
 '<form>'+input('Свой лимит, ₽','limit','type="number" min="1" max="1000000000"')+submit('Продолжить')+'</form>'
 if(step===4)body=offers.enabled?
 `<form><label>Срок<select name="time">${times.map((t,i)=>`<option value="${i}" ${q.time===i?'selected':''}>${t}</option>`).join('')}</select></label>
 ${offers.cityField(q.city??state.profile?.city)}${submit('Подобрать')}</form>`:choices(times,'time')
 if(step===5){
 const range=ranges()[q.range]
 const maxDays=[3,5,7,14,Infinity][q.time]
 const eligible=products.filter(i=>i.child===(q.person===13)&&(!i.child||i.minAge<=range[0])&&i.days<=maxDays)
 const matches=eligible.filter(i=>i.price>=q.low&&i.price<=q.high)
 const rank=i=>Number(i.tags.includes(q.interest))+Number(q.holiday&&q.occasion===holidayById(q.holiday)?.occasion&&holidayById(q.holiday).ids.includes(i.id)||false)
 const nearby=i=>distances?.[i.shop]??Number(locationsByShop[i.shop][0]!==filters.city)
 matches.sort((a,b)=>rank(b)-rank(a)||nearby(a)-nearby(b))
 const sellers=[...new Map((matches.length?matches:eligible).map(i=>[i.shop,i])).values()]
 const budget=q.high===Infinity?'Больше 10 000 ₽':q.low?'От '+price(q.low)+' до '+price(q.high):'До '+price(q.high)
 body=`<p>${people[q.person]} · ${rangeLabel(range)} · ${q.occasion} · ${interests[q.interest]} · ${budget} · ${times[q.time]}</p>`
 body+=guideResults()+offers.view('quiz')
 body+=matches.length?'<h2>Подарки от местных продавцов</h2>':'<p>По этим условиям товаров нет. Попробуйте изменить бюджет или срок.</p>'
 if(sellers.length)body+=row((matches.length?'Магазины в подборке':'Другие предложения в магазинах')+sellers.map(shopLink).join(''))
 if(matches.length)body+=grid(matches)
 body+=row(button('Все продавцы','go:sellers','primary')+button('Начать заново','reset'))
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
const shops=[
 {id:'flowers',name:'Лепесток',category:'Цветы',intro:'Собираем букеты в день заказа. Вложим открытку с вашим пожеланием.',items:[
  ['Пионы «Румянец»',4290,'Розовые пионы в пудровой бумаге с широкой атласной лентой.',1],
  ['Жёлтые тюльпаны',2190,'Солнечный букет из плотных бутонов. В вазе они постепенно раскроются.',1],
  ['Ромашки «Летний луг»',1490,'Белые ромашки с мелкими полевыми цветами в бумаге крафт.',1],
  ['Алые розы',3290,'Бархатистые красные розы с зеленью и бордовым бантом.',1],
  ['Сухоцветы «Лаванда»',990,'Пучок душистой лаванды, перевязанный бечёвкой. Для сухой вазы.',1]
 ]},
 {id:'cakes',name:'Слой за слоем',category:'Торты',intro:'Печём небольшими партиями под заказ. Каждый торт упакуем в коробку с ручкой.',items:[
  ['Клубника и ваниль',2790,'Ванильный бисквит, сливочный крем и свежая клубника. 1 кг.',2],
  ['Вишня в шоколаде',3490,'Шоколадные коржи с вишнёвой прослойкой и тёмным ганашем. 1,2 кг.',3],
  ['Домашний медовик',2390,'Тонкие медовые коржи, сметанный крем и золотистая крошка. 1 кг.',2],
  ['Лимонное облако',2690,'Воздушный бисквит с лимонным курдом, кремом и дольками лимона. 1 кг.',2],
  ['Фисташка и малина',3890,'Фисташковый крем, малиновое конфи и свежие ягоды. 1,2 кг.',3]
 ]},
 {id:'handmade',name:'Тихая мастерская',category:'Хендмейд',intro:'Делаем подарки вручную. У каждого изделия свой узор и немного другой оттенок.',items:[
  ['Кружка «Северное море»',1890,'Керамика ручной лепки с голубой крапчатой глазурью. Объём 320 мл.',4],
  ['Свеча «У камина»',1190,'Соевый воск с ароматом кедра и ванили в янтарном стекле. 180 г.',2],
  ['Вязаный мишка Тёма',2490,'Медвежонок из хлопковой пряжи с кружевным бантом. Высота 22 см.',5],
  ['Шопер «Разнотравье»',2190,'Льняная сумка с ручной вышивкой полевых цветов. Размер 35 × 40 см.',5],
  ['Браслет «Лагуна»',1390,'Бирюзовые бусины с золотистыми вставками на эластичной нити. Обхват 17 см.',2]
 ]}
]
shops.forEach((shop,x)=>{
 shop.products=shop.items.map(([name,price,intro,days],y)=>({
  id:shop.id+'-'+y,name,price,intro,days,local:true,child:false,tags:x===2?[0,1,7]:[0],
  shop:shop.id,seller:shop.name,x,y
 }))
 ideas.push(...shop.products)
})
const descriptions={
 'flowers-0':['7 пионов · 45 см','Бутоны раскрылись на второй день, и букет стал вдвое пышнее.','Лента чуть светлее, чем на фото. Цветы свежие.'],
 'flowers-1':['15 тюльпанов · 40 см','Тюльпаны приехали ещё закрытыми. К утру распустились.','Попросила подписать открытку для мамы, всё сделали.'],
 'flowers-2':['Ромашки и гипсофила · 35 см','Простой полевой букет, как хотела сестра.','Букет компактный, хорошо встал в невысокую вазу.'],
 'flowers-3':['7 роз · 50 см','Розы насыщенного бордового оттенка, стебли крепкие.','Курьер приехал к началу ужина, упаковка целая.'],
 'flowers-4':['Сушёная лаванда · 30 см','Поставила у кровати. Запах лёгкий, ненавязчивый.','Немного осыпалась при распаковке, но смотрится красиво.'],
 'cakes-0':['1 кг · 6–8 порций','Клубника свежая, крем воздушный и не приторный.','На шестерых хватило, ещё остался кусочек.'],
 'cakes-1':['1,2 кг · 8–10 порций','Вишня с кислинкой отлично сочетается с шоколадом.','Очень насыщенный ганаш. Лучше нарезать небольшими порциями.'],
 'cakes-2':['1 кг · 6–8 порций','Тонкие коржи хорошо пропитались, прямо как в детстве.','Мёд чувствуется, крем в меру сладкий.'],
 'cakes-3':['1 кг · 6–8 порций','Лимонная начинка яркая, гости просили добавки.','Кислее, чем ожидала. Зато бисквит очень нежный.'],
 'cakes-4':['1,2 кг · 8–10 порций','Малины много и внутри, и сверху.','Понравились кусочки фисташки в креме.'],
 'handmade-0':['Керамика · 320 мл','Удобная ручка и красивая глазурь в крапинку.','Цвет чуть темнее на моей кухне. Пришла в целости.'],
 'handmade-1':['Соевый воск · 180 г','Аромат кедра заметный, ваниль совсем лёгкая.','Стекло красиво светится вечером.'],
 'handmade-2':['Хлопок · 22 см','Мишка аккуратно связан, бантик можно снять.','Поместился в маленькую подарочную коробку.'],
 'handmade-3':['Лён · 35 × 40 см','Вышивка очень аккуратная даже с изнанки.','Папка А4 помещается. Хотелось бы карман для ключей.'],
 'handmade-4':['Бусины · обхват 17 см','Приятный бирюзовый оттенок, хорошо сочетается с часами.','На тонкой руке сидит свободно.'],
 coffee:['Воронка · 30 фильтров · кофе 200 г','Сразу получилось заварить кофе по инструкции.','Воронка подошла к любимой кружке.'],
 ceramics:['2 часа · 1 участник','Впервые сел за круг и сделал чашку.','За готовой чашкой после обжига нужно приехать ещё раз.'],
 audio:['Bluetooth · до 8 часов работы','Для небольшой комнаты звука хватает.','Ремешок удобный, беру колонку на прогулку.'],
 sketch:['Скетчбук А6 · линер · акварель','Весь набор помещается в поясную сумку.','Бумага хорошо держит акварель в один слой.'],
 light:['Тёплый свет · 3 уровня яркости','На минимальной яркости удобно читать перед сном.','Основание устойчивое, свет мягкий.'],
 walk:['1 час · 20 снимков','Фотограф помог выбрать маршрут по набережной.','Понравились кадры в движении, почти не пришлось позировать.'],
 gift0:['Листовой чай · 100 г','Видны целые ягоды, особенно чувствуется смородина.','Приятный чай с лёгкой кислинкой.'],
 gift1:['700 мл · откидная крышка','Удобно открыть одной рукой на тренировке.','Поместилась в боковой карман рюкзака.'],
 gift2:['Текстиль и резина · 30 × 25 см','Мышь скользит плавно, коврик не сдвигается.','Горы на принте немного темнее, чем на экране.'],
 gift3:['Формат А5 · 160 страниц','Можно начать с любого дня, страницы без дат.','Обложка плотная, приятно держать в руках.'],
 gift4:['Акварель · 21 × 30 см','Художник точно передал взгляд нашего кота.','Рамка подошла к портрету, осталось только повесить.'],
 gift5:['4 занятия по 2 часа','Сделала целый набор пиал за курс.','Особенно понравилось выбирать цвета глазури.'],
 gift6:['Текстиль · 8 страниц','Ребёнок сразу заметил лисичку на обложке.','Странички удобно переворачивать маленькими руками.'],
 gift7:['Хлопок · 90 × 120 см','Имя вышито ровно, нитки не торчат.','Приятный на ощупь, берём в коляску.'],
 gift8:['Дерево · 24 детали','Из одного набора получается целый город.','Понравились спокойные цвета и гладкие грани.'],
 gift9:['Экран 2 дюйма · USB','Дочка сама разобралась с кнопками.','Лёгкий, но в сумерках снимки темноваты.'],
 gift10:['Проводные · микрофон · 3,5 мм','В голосовом чате слышно отчётливо.','Амбушюры мягкие, дужка регулируется.'],
 gift11:['2 часа · 1 участник','Сын снял свой первый мультфильм про динозавра.','Получили готовый ролик, показали всей семье.'],
 gift12:['12 цветов · 2 кисти','Краски яркие, удобно смешивать оттенки.','Деревянная коробка оказалась очень удобной.'],
 gift13:['1 час · альбом на 20 страниц','Удалось собрать всю семью в одном кадре.','У альбома плотная бумага, цвета естественные.']
}
;['audio','gift1','gift2','gift9','gift10'].forEach((id,n)=>{
 const i=find(id)
 Object.assign(i,{x:n%3,y:Math.floor(n/3),external:true,
 intro:i.intro||['','Полупрозрачная спортивная бутылка с петлёй и крышкой на защёлке.','Коврик с горным пейзажем, прошитыми краями и нескользящей основой. Мышь в комплект не входит.','Компактная детская камера с цветным экраном и крупными кнопками.','Полноразмерные наушники с регулируемым оголовьем и микрофоном для командных игр.'][n]})
})
const certificate=i=>i.digital||['ceramics','walk','gift5','gift11','gift13'].includes(i.id)
const stars=i=>['flowers-0','flowers-4','cakes-1','cakes-3','handmade-0','handmade-3','ceramics','gift2','gift9'].includes(i.id)?4:5
const score=i=>((5+stars(i))/2).toFixed(1).replace('.',',')

// Demo shops accept same-day orders until noon in the visitor's local time.
function readyIn(i){
 return i.days===1?(new Date().getHours()<12?0:1):i.days
}
function readyLabel(i){
 const days=readyIn(i)
 return days===0?'Сегодня':days===1?'Завтра':'Через '+days+(days<5?' дня':' дней')
}
function receiving(i){
 const city=i.shop?locationsByShop[i.shop][0]:escapeText(state.profile?.city||'Москва')
 const date=offset=>{
  const d=new Date()
  d.setDate(d.getDate()+offset)
  return d.toLocaleDateString('ru-RU',{day:'numeric',month:'long'})
 }
 const ready=readyIn(i)
 if(certificate(i))return `<h2>Электронный сертификат</h2><p>На почту до ${date(ready)} · бесплатно</p>
 <small>Дату занятия или съёмки согласуют отдельно с продавцом.</small>`
 return `<h2>Получение · ${city}</h2>
 <p><b>${i.external?'Пункт выдачи':'Самовывоз'}</b><br>${i.shop?pickupLink(i.shop)+'<br>':''}${ready?date(ready):'Сегодня, '+date(0)} · бесплатно</p>
 <p><b>Курьером</b><br>${date(ready)} · 14:00–20:00 · ${i.shop==='cakes'?490:290} ₽</p>`
}
function itemPage(i){
 const [spec,first,second]=descriptions[i.id]
 const seller=shops.find(s=>s.id===i.shop)
 const related=ideas.filter(p=>p.shop===i.shop&&p.id!==i.id).slice(0,4)
 const inCart=state.cart.includes(i.id)
 const crumb=i.local?'<a href="#sellers">Продавцы</a> / '+shopLink(i):'<a href="#catalog">Каталог идей</a> / Маркетплейс'
 const review=(name,rating,text)=>`<article><b>${name}</b> <span class="rating" aria-label="${rating} из 5">${'★'.repeat(rating)}${'☆'.repeat(5-rating)}</span><p>${text}</p></article>`
 return [i.name,`<div class="crumb">${crumb}</div>
 <div class="item-layout">
 <div><button class="zoom-photo" data-action="zoom" aria-label="Увеличить фото">${photo(i)}<span>＋</span></button>
 <dialog id="large-photo"><button class="close" data-action="unzoom" aria-label="Закрыть">×</button>${photo(i)}</dialog></div>
 <div class="item-info">${adLabel(i.id)}
 ${button('★ '+score(i)+' · 2 отзыва ↓','reviews','review-link')}
 <h2>О товаре</h2><p>${i.intro}</p>${i.detail?'<p>'+i.detail+'</p>':''}
 <h2>Характеристики</h2><p>${spec}</p>
 <p>Продавец · ${seller?shopLink(i):'Маркетплейс'}</p>
 ${seller?'<p class="place">'+areaLabel(i.shop)+'</p><small>Пример расположения продавца</small>':''}
 <small>Артикул · ${i.id.toUpperCase()}</small>
 </div>
 <article class="order-box"><strong>${price(i.price)}</strong>
 ${i.local?button(inCart?'Перейти в корзину':'В корзину',inCart?'go:cart':'cart:'+i.id,'primary'):'<p>Пример товара с маркетплейса. Покупка недоступна.</p>'}
 ${button(state.wish.includes(i.name)?'✓ В вишлисте':'+ В вишлист','wish:'+i.id)}
 ${button(saved.has(i.id)?'♥ В избранном':'♡ В избранное','save:'+i.id)}
 ${i.local&&premiumPlan()?button(member().watched?.[i.id]?'Не отслеживать цену':'Следить за ценой','watch:'+i.id):''}
 ${receiving(i)}
 <small>Пример условий получения. Доступно тестовое оформление.</small></article></div>
 <div id="reviews" tabindex="-1"><h2>Отзывы · ${score(i)} из 5</h2><small>Отзывы и оценки вымышлены</small>
 <div class="review-list">${review('Анна',5,first)}${review('Михаил',stars(i),second)}</div></div>
 <h2>${seller?'Ещё у продавца':'Другие идеи'}</h2>${grid(related)}`]
}

const photo=i=>`<span class="product-photo ${i.collection?'collection':i.external?'external':i.extra?'extra':''}" role="img" aria-label="${i.name}" style="background-position:${i.x*(i.collection?25:50)}% ${i.y*(i.external?50:25)}%"></span>`
const shopLink=i=>`<a class="shop-link" href="#${i.shop}">${i.seller}</a>`
function storefront(shop){
 return [shop.name,`<a class="shop-link" href="#sellers">← Все продавцы</a>
 <p class="place">${areaLabel(shop.id)}</p><p>${shop.intro}</p><p><b>Самовывоз</b> · ${pickupLink(shop.id)}</p><small>${shop.category} · Пример магазина · Товаров: ${shop.products.length}</small>${grid(shop.products)}
 ${row(button('В корзину','go:cart','primary')+button('Мой вишлист','go:wish'))}`]
}
function productCard(i){
 return `<article class="product"><div class="picture">${adLabel(i.id)}<a class="open-product" href="#product-${i.id}">${photo(i)}</a>
 <button class="heart" data-action="save:${i.id}" aria-label="Избранное — ${i.name}" aria-pressed="${saved.has(i.id)}">${saved.has(i.id)?'♥':'♡'}</button></div><div><span>${i.shop?shopLink(i):"Маркетплейс"} · ${readyLabel(i)}</span>
 ${i.shop?'<small class="place">'+areaLabel(i.shop)+'</small>':''}
 <h2><a href="#product-${i.id}">${i.name}</a></h2><a class="rating" href="#product-${i.id}">★ ${score(i)} · 2 отзыва</a><p>${i.intro}</p><strong>${price(i.price)}</strong>
 ${row((i.local?button(state.cart.includes(i.id)?'Убрать из корзины':'В корзину','cart:'+i.id,'primary'):'')+
 button(state.wish.includes(i.name)?'✓ В вишлисте':'+ В вишлист','wish:'+i.id))}</div></article>`
}
function wishURL(value){
 if(!value||/[\s\\\x00-\x1f\x7f]/.test(value))return null
 try{
  const url=new URL(/^https?:\/\//i.test(value)?value:'https://'+value)
  if(!['http:','https:'].includes(url.protocol)||url.username||url.password||url.port==='0')return null
  if(!url.hostname.includes('.')||url.hostname.split('.').some(part=>!part))return null
  return url
 }catch{return null}
}
function wishlist(){
 return ['Мой вишлист',`<form class="wish-form">
 <label>Что хочется получить?<input name="wish" maxlength="4096" placeholder="Например, керамическая кружка"></label>
 <label>Ссылка на подарок или вишлист<input name="wishLink" type="text" inputmode="url" autocomplete="url" maxlength="4096" placeholder="https://example.com/gift/123" spellcheck="false"></label>
 <small>Достаточно названия или ссылки. Можно добавить оба.</small>
 <p role="alert" id="wish-error"></p>${submit('Добавить желание')}</form>
 ${sharingPanel()}${state.wish.map(wishCard).join('')}${row(button('Каталог','go:catalog'))}`]
}
function addWish(data){
 const error=$('#wish-error')
 let title=data.wish.trim(),link=data.wishLink.trim()
 if(!link&&(/^(?:https?:|www\.)/i.test(title)||(/^[^\s/]+\.[a-zа-яё]{2,}(?:[/?#]|$)/i.test(title)&&wishURL(title)))){link=title;title=''}
 if(!title&&!link){error.textContent='Укажите название или вставьте ссылку.';return false}
 if(title.length>100){error.textContent='Сократите название до 100 символов.';return false}
 const url=wishURL(link)
 if(link&&(!url||url.href.length>4096)){
  error.textContent='Проверьте ссылку. Нужен адрес сайта HTTP или HTTPS длиной до 4 096 символов.'
  return false
 }
 if(state.wish.some(item=>url?item.url===url.href:item===title)){
  error.textContent='Это желание уже есть в списке.'
  return false
 }
 state.wish.unshift(url?{url:url.href,title}:title)
 return true
}
function wishCard(name,index){
 if(typeof name==='object'){
  const url=wishURL(name.url)
  if(!url)return '<article>Ссылка недоступна '+button('Удалить','remove:'+index)+'</article>'
  return `<article class="wish-link">
   <a href="${escapeText(url.href)}" target="_blank" rel="noopener noreferrer">
    <strong>${escapeText(name.title||url.hostname)}</strong>
    <small>${escapeText(name.title?url.hostname:url.href)}</small>
    <span>Открыть ссылку ↗</span>
   </a>${button('Удалить','remove:'+index)}</article>`
 }
 const product=ideas.find(i=>i.name===name)
 return product?productCard(product):'<article>'+escapeText(name)+' '+button('Удалить','remove:'+index)+'</article>'
}

const extraShops=[
 ['cozy','Тёплый дом','Для дома','Для уютных вечеров и тихих завтраков.',[
  ['coffee'],['light'],['gift0','Листовой чай со смородиной, брусникой и шиповником. 100 г.'],['gift7','Мягкий плед с вышивкой имени. Размер 90 × 120 см.']]],
 ['studio','Цвет и форма','Творчество','Материалы для творчества и занятия в мастерской.',[
  ['ceramics'],['sketch'],['gift3','Ежедневник без дат в кожаной обложке. Формат А5.'],['gift5','Четыре занятия по работе с глиной, обжиг и глазуровка.'],['gift6','Тканевые страницы с лесными зверями и разными фактурами.'],['gift8','Деревянные фигурки для строительства башен и домиков.'],['gift12','Акварель в деревянной коробке и две кисти.']]],
 ['family','Семейный альбом','Впечатления','Фотосессии и творческие подарки для всей семьи.',[
  ['walk'],['gift4','Акварельный портрет по фотографии в рамке. Формат А4.'],['gift11','За два часа снимем короткий мультфильм с пластилиновыми героями.'],['gift13','Час съёмки для всей семьи и альбом с лучшими кадрами.']]]
]
let tile=0
for(const [id,name,category,intro,items] of extraShops){
 const products=items.map(([key,description])=>{
  const item=find(key),index=tile++
  return Object.assign(item,{shop:id,seller:name,intro:description||item.intro,extra:true,x:index%3,y:Math.floor(index/3)})
 })
 shops.push({id,name,category,intro,products})
}
shops.push(
 {id:'sport',name:'В своём темпе',category:'ЗОЖ',intro:'Аксессуары для йоги, домашних тренировок и прогулок.',products:[]},
 {id:'gaming',name:'Игровая комната',category:'Геймеру',intro:'Контроллеры и аксессуары для уютного игрового места.',products:[]},
 {id:'tech',name:'Маленькие открытия',category:'Техника',intro:'Компактная техника для дома и путешествий.',products:[]}
)
// Each row corresponds to a row of photos in shop-collection.png.
const collections=[
 ['sport',[2,1],[
  ['Коврик для йоги «Мята»',2490,2,'Мягкий рельефный коврик для занятий дома и в студии.','183 × 61 см · 6 мм','Не скользит на паркете.','Удобно сворачивать после занятия.'],
  ['Термобутылка «Хвоя»',1590,1,'Бутылка из стали с двойными стенками и винтовой крышкой.','500 мл · нержавеющая сталь','Беру на долгие прогулки.','Крышка плотно закручивается.'],
  ['Набор фитнес-резинок',890,1,'Пять цветных лент с разным сопротивлением для тренировок.','5 лент · латекс','Легко подобрать нагрузку.','Все пять помещаются в карман сумки.'],
  ['Пробковые блоки для йоги',2190,2,'Две опоры со скруглёнными гранями для растяжки и баланса.','2 шт. · 23 × 15 × 8 см','Устойчивые даже на ребре.','Приятная на ощупь пробка.'],
  ['Скакалка «Лаванда»',790,1,'Плетёный шнур с гладкими деревянными ручками.','Длина 2,8 м · бук','Красивый сиреневый цвет.','Ручки хорошо лежат в ладонях.']
 ]],
 ['gaming',[3,7],[
  ['Игровая мышь «Спектр»',2690,1,'Мышь с цветной подсветкой и двумя боковыми кнопками.','USB · 6 кнопок','Удобно менять чувствительность.','Колесо крутится тихо.'],
  ['Клавиатура «Пастель»',5490,3,'Компактная механическая клавиатура со сменными цветными клавишами.','68 клавиш · USB-C','Освободилось место для мышки.','Особенно нравятся мятные клавиши.'],
  ['Беспроводной геймпад',3990,2,'Контроллер для игр на компьютере с двумя аналоговыми стиками.','Bluetooth · для ПК','Подключился с первого раза.','Кнопки нажимаются мягко.'],
  ['Накладки на стики',490,1,'Пара рельефных силиконовых колпачков для геймпада.','2 шт. · диаметр 17 мм','Легко наделись на стики.','Пальцы не соскальзывают.'],
  ['Гарнитура «Неон»',4590,2,'Полноразмерные наушники с микрофоном и цветной подсветкой.','USB · регулируемое оголовье','Хорошо слышно собеседников.','Мягкие амбушюры и длинный кабель.']
 ]],
 ['tech',[8,1],[
  ['Мини-колонка «Лимон»',1890,1,'Яркая колонка с петлёй для переноски и беспроводным подключением.','Bluetooth · 5 Вт','Беру на дачу каждые выходные.','Для такого размера звук громкий.'],
  ['Наушники «Облако»',4290,2,'Беспроводные вкладыши в компактном зарядном футляре.','Bluetooth · до 5 часов работы','Кейс помещается в карман.','Удобно слушать подкасты в пути.'],
  ['Внешний аккумулятор',2790,1,'Тонкий аккумулятор с индикатором заряда и двумя разъёмами.','10 000 мА·ч · USB-A и USB-C','Выручил в путешествии.','Виден остаток заряда.'],
  ['Будильник «Утро»',990,1,'Настольные часы с крупными цифрами и регулировкой яркости.','Питание USB · 3 уровня яркости','Хорошо видно издалека.','Ночью ставлю минимальную яркость.'],
  ['Карманный фотопринтер',6490,3,'Печатает снимки со смартфона на самоклеящейся фотобумаге.','Bluetooth · формат 5 × 7,6 см','Сделали альбом прямо на празднике.','Снимки удобно вклеивать в дневник.']
 ]],
 ['cozy',[0,1],[
  ['Плетёная корзина',1790,2,'Круглая корзина с ручками для хранения пледов и мелочей.','Диаметр 32 см · джут','Хорошо держит форму.','Удобно переносить за ручки.'],
  ['Ваза «Пудра»',2290,2,'Розовая керамическая ваза с рельефными стенками для небольших букетов.','Высота 21 см · керамика','Красиво смотрится с ромашками.','Устойчивая и без цветов.'],
  ['Подушка «Олива»',1390,1,'Декоративная подушка со съёмным чехлом и потайной молнией.','40 × 40 см · хлопок','Цвет подошёл к дивану.','Чехол легко снять.'],
  ['Поднос для завтрака',3190,3,'Деревянный поднос с высокими бортиками и прорезными ручками.','40 × 28 см · дуб','Вмещает две чашки и тарелки.','Дерево гладко отшлифовано.'],
  ['Подставки под чашки',690,1,'Четыре круглые подставки из натуральной пробки.','4 шт. · диаметр 10 см','Стол остаётся сухим.','Подошли даже для больших кружек.']
 ]],
 ['family',[4,7],[
  ['Студийный портрет',4900,2,'Фотограф поможет подобрать свет и позы. Получатель выберет пять снимков для обработки.','45 минут · 1 участник','В студии быстро расслабилась.','Очень понравился мягкий свет.'],
  ['Арт-вечер «Закат»',3500,2,'Напишите морской пейзаж акрилом под руководством художника. Материалы включены.','2 часа · холст 30 × 40 см','Забрала готовую картину домой.','Художник помог смешать оттенки.'],
  ['Мастерская бумажных цветов',1490,1,'Соберите букет из цветной бумаги и научитесь придавать форму лепесткам.','90 минут · 1 участник','Получились пышные цветы.','Повторили дома по шаблонам.'],
  ['Вечер в фотолаборатории',5900,3,'Вместе с мастером напечатайте чёрно-белые фотографии с плёнки.','3 часа · 3 отпечатка','Впервые увидел, как появляется снимок.','Понравилась атмосфера лаборатории.'],
  ['Скрапбукинг для двоих',2990,2,'Оформите общий альбом из любимых фотографий. Бумага и декор входят в стоимость.','2 часа · 2 участника','Принесли фото из путешествия.','За вечер собрали целую историю.']
 ]]
]
collections.forEach(([shopId,tags,items],y)=>{
 const shop=shops.find(s=>s.id===shopId)
 items.forEach(([name,price,days,intro,...details],x)=>{
  const id=shopId+'-collection-'+x
  const item={id,name,price,days,intro,tags,shop:shopId,seller:shop.name,local:true,child:false,collection:true,digital:shopId==='family',x,y}
  descriptions[id]=details
  ideas.push(item)
  shop.products.push(item)
 })
})
const themes=[...new Set(shops.map(s=>s.category).concat('Детям'))]
const products=shops.flatMap(s=>s.products.map((item,order)=>({...item,category:s.category,order}))).sort((a,b)=>a.order-b.order)
const defaults={city:'',radius:'',query:'',seller:'',theme:'',max:'',days:'',sort:''}
let filters={...defaults}
const normalize=s=>s.toLowerCase().replaceAll('ё','е').replaceAll('э','е').trim()
// Fictional pickup locations. The browser only retains distances for this tab.
const locationsByShop={
 sport:['Москва','Хамовники',55.735,37.588],
 gaming:['Москва','Арбат',55.751,37.595],
 tech:['Москва','Сокол',55.803,37.512],
 flowers:['Москва','Арбат',55.7502,37.591],
 cakes:['Москва','Замоскворечье',55.733,37.629],
 handmade:['Москва','Хамовники',55.724,37.564],
 cozy:['Москва','Сокол',55.805,37.515],
 studio:['Санкт-Петербург','Петроградская сторона',59.966,30.311],
 family:['Казань','Вахитовский район',55.788,49.122]
}
const pickupStreets={
 sport:'пер. Беговой, д. 4',
 gaming:'ул. Пиксельная, д. 8',
 tech:'пер. Солнечный, д. 12',
 flowers:'пер. Пионовый, д. 7',
 cakes:'ул. Ванильная, д. 12, стр. 2',
 handmade:'пер. Льняной, д. 5, мастерская 3',
 cozy:'ул. Чайная, д. 18, корп. 1',
 studio:'ул. Акварельная, д. 24, студия 6',
 family:'пер. Семейный, д. 9, офис 4'
}
function pickupAddress(id){
 const [city,district]=locationsByShop[id]
 return [city,district,pickupStreets[id]].join(', ')
}
function pickupLink(id){
 const [, ,lat,lon]=locationsByShop[id]
 const point=lon+','+lat
 const url='https://yandex.ru/maps/?ll='+point+'&amp;pt='+point+'&amp;z=16'
 return `<a class="pickup-link" href="${url}" target="_blank" rel="noopener noreferrer" title="Открыть в Яндекс Картах в новой вкладке">${escapeText(pickupAddress(id))} <span aria-hidden="true">↗</span></a>`
}
const cities=[...new Set(Object.values(locationsByShop).map(v=>v[0]))]
let distances=null,geoRequest=0,geoMessage='',locating=false
function resetArea(city=''){
 geoRequest++
 locating=false
 distances=null
 geoMessage=''
 filters.city=city
 filters.radius=''
 if(filters.sort==='near')filters.sort=''
}
function kilometers(coords,place){
 const rad=Math.PI/180
 const a=Math.sin((place[2]-coords.latitude)*rad/2)**2+
  Math.cos(coords.latitude*rad)*Math.cos(place[2]*rad)*Math.sin((place[3]-coords.longitude)*rad/2)**2
 return 12742*Math.asin(Math.sqrt(Math.min(1,a)))
}
function areaLabel(id){
 const [city,district]=locationsByShop[id]
 const km=distances?.[id]
 const label=km==null?'':km<0.1?' · менее 100 м':' · ≈ '+km.toLocaleString('ru-RU',{maximumFractionDigits:1})+' км'
 return city+' · '+district+label
}
function locate(){
 const request=++geoRequest
 locating=true
 geoMessage='Определяем местоположение…'
 render(true)
 const finish=(message)=>{
  locating=false
  geoMessage=message
  if(page()==='sellers')render(true)
  else if(page().startsWith('product-')||locationsByShop[page()])render(true)
 }
 const fail=err=>{
  if(request!==geoRequest)return
  finish((err?.code===1?'Доступ к геолокации закрыт.':'Не удалось определить местоположение.')+' Выберите город вручную.')
 }
 if(!navigator.geolocation)return fail()
 navigator.geolocation.getCurrentPosition(({coords})=>{
  if(request!==geoRequest)return
  distances=Object.fromEntries(Object.entries(locationsByShop).map(([id,place])=>[id,kilometers(coords,place)]))
  filters.city=''
  filters.radius='10'
  filters.sort='near'
  finish('Расстояние по прямой. Точность геолокации — около '+Math.ceil(coords.accuracy).toLocaleString('ru-RU')+' м.')
 },fail,{timeout:10000,maximumAge:0})
}
function locationBar(select){
 return `<div class="location-bar">
 <button class="primary" data-action="locate" ${locating?'disabled':''}>${distances?'Обновить геопозицию':'Рядом со мной'}</button>
 ${select('city','Город',[['','Все города'],...cities.map(c=>[c,c])])}
 ${distances?select('radius','Радиус поиска',[['','Любое расстояние'],...['1','3','5','10','25','50'].map(r=>[r,'До '+r+' км'])]):''}
 ${distances||locating?button(locating?'Отменить':'Отключить геолокацию','clearLocation'):''}
 </div><small class="geo-note" role="status">${geoMessage||'Координаты обрабатываются только в этой вкладке.'} Точки продавцов демонстрационные.</small>`
}

loadWorkspace(null)
function marketResults(){
 const words=normalize(filters.query).split(/\s+/)
 const list=products.filter(i=>{
  const place=locationsByShop[i.shop]
  if(filters.city&&place[0]!==filters.city)return false
  if(distances&&filters.radius&&distances[i.shop]>Number(filters.radius))return false
  const kids=i.child||i.id==='handmade-2'
  const text=normalize([i.name,i.seller,i.intro,i.category,place[0],place[1],kids?'Детям':''].join(' '))
  return words.every(w=>text.includes(w))&&(!filters.seller||filters.seller===i.shop)
   &&(!filters.theme||filters.theme===i.category||(filters.theme==='Детям'&&kids))
   &&(!filters.max||i.price<=Number(filters.max))&&(!filters.days||readyIn(i)<=Number(filters.days))
 })
 if(!filters.sort)list.sort((a,b)=>Number(promoted(b.id))-Number(promoted(a.id)))
 if(distances&&filters.sort==='near')list.sort((a,b)=>distances[a.shop]-distances[b.shop])
 if(filters.sort==='low')list.sort((a,b)=>a.price-b.price)
 if(filters.sort==='high')list.sort((a,b)=>b.price-a.price)
 if(filters.sort==='fast')list.sort((a,b)=>a.days-b.days)
 return `<div class="market-count"><span role="status">Товары: ${list.length} · Продавцы: ${new Set(list.map(i=>i.shop)).size}</span>${button('Сбросить фильтры','clearMarket')}</div>`+
 (list.length?grid(list):filters.radius?'<p>В этом радиусе по вашим фильтрам ничего нет.</p>'+button('Показать на любом расстоянии','allDistances'):'<p>Ничего не нашли. Попробуйте другой город или измените фильтры.</p>')
}
function grid(list){
 return '<div class="product-grid">'+list.map(productCard).join('')+'</div>'
}
function sellers(){
 const select=(key,label,options)=>`<select aria-label="${label}" data-filter="${key}">${options.map(([value,title])=>`<option value="${value}" ${filters[key]===value?'selected':''}>${title}</option>`).join('')}</select>`
 const intro=state.profile?.role==='seller'?button('Кабинет продавца','go:office','primary'):state.profile?'':button('Стать продавцом','signupSeller')
 return ['Продавцы',`<div class="market-top"><input type="search" data-filter="query" aria-label="Поиск товаров и продавцов" placeholder="Название товара, тема или магазин" value="${escapeText(filters.query)}">${intro}</div>
 ${locationBar(select)}
 <div class="topics">${['',...themes].map(t=>`<button data-action="theme:${t}" aria-pressed="${filters.theme===t}">${t||'Все темы'}</button>`).join('')}</div>
 <div class="market-filters">
 ${select('seller','Продавец',[['','Все продавцы'],...shops.map(s=>[s.id,s.name])])}
 <input aria-label="Максимальная цена в рублях" type="number" min="0" inputmode="numeric" placeholder="Цена до, ₽" data-filter="max" value="${escapeText(filters.max)}">
 ${select('days','Срок готовности',[['','Любой срок'],['0','Сегодня'],['1','До завтра'],['3','До 3 дней'],['5','До 5 дней']])}
 ${select('sort','Сортировка',[['','По умолчанию'],...(distances?[['near','Сначала ближайшие']]:[]),['low','Сначала дешевле'],['high','Сначала дороже'],['fast','Сначала быстрее']])}
 </div><div id="market-results">${marketResults()}</div><small>Примеры магазинов · Заказы и оплата недоступны</small>`]
}
panel.oninput=e=>{
 if(e.target.dataset.note!==undefined){currentQuest().notes[Number(e.target.dataset.note)]=e.target.value;return}
 if(e.target.form?.id==='checkout'){
  e.target.setCustomValidity('')
  draft[e.target.name]=e.target.value
  return
 }
 const key=e.target.dataset.filter
 if(!key)return
 if(key==='city'&&e.target.value){resetArea(e.target.value);render(true);return}
 filters[key]=e.target.value
 $('#market-results').innerHTML=marketResults()
}
function cards(list,empty='Здесь пока пусто'){
 return list.length?list.map(productCard).join(''):'<p>'+empty+'</p>'
}
function account(){
 const p=state.profile
 if(!authReady)return ['Авторизация','<p>Для входа запустите сервер Gifty AI и откройте http://127.0.0.1:8000/.</p><p id="authError" role="alert"></p>'+button('Повторить подключение','retry')]
 const gender=`<label>Пол<select name="gender"><option value="woman" ${avatar()==='woman'?'selected':''}>Женский</option><option value="man" ${avatar()==='man'?'selected':''}>Мужской</option></select></label>`
 const role=`<label>Роль<select name="role"><option value="user">Пользователь</option><option value="seller" ${register==='seller'?'selected':''}>Продавец</option></select></label>`
 const fields=role+input('Имя','name','maxlength="100" autocomplete="given-name"')+
  input('Возраст, лет','age','type="number" min="1" max="120"')+gender+
  input('Город','city','maxlength="120" autocomplete="address-level2"')
 const error=(notice?'<p role="status">'+notice+'</p>':'')+'<p id="authError" role="alert"></p>'
 const back=button('Назад','mode:')
 const form=(title,body,ok,extra=back)=>[title,'<form method="post">'+body+error+row(submit(ok)+extra)+'</form>']
 const mail=(value='')=>input('Электронная почта','email','type="email" maxlength="254" autocomplete="username" value="'+escapeText(value)+'"')
 const pass=(label,name='password',fresh=false)=>input(label,name,'type="password" maxlength="128" '+(fresh?'minlength="8" autocomplete="new-password"':'autocomplete="current-password"'))
 const reveal=row(button('Показать пароль','reveal'))
 const fresh=pass('Новый пароль (от 8 символов)','password',true)+pass('Повторите пароль','repeat',true)+reveal
 const code=(localMail?'<p><small>Тестовое письмо на этом компьютере — <code>instance/mail/latest.txt</code> в папке проекта.</small></p>':'')+input('Код из письма','code','autocomplete="one-time-code" maxlength="64"')
 const current=pass('Текущий пароль','current')
 if(!p){
  if(accountMode==='forgot')return form('Восстановление пароля','<p>Укажите почту, с которой вы зарегистрировались.</p>'+mail(),'Получить код')
  if(accountMode==='reset')return form('Новый пароль','<p>Если аккаунт существует, мы отправили код. Он действует 15 минут.</p>'+mail(pendingEmail)+code+fresh,'Сохранить пароль',button('Запросить снова','mode:forgot')+back)
  return form(register?'Регистрация':'Авторизация',(register?'<p>Дарим 5 000 токенов при регистрации.</p>'+fields:'')+mail()+(register?fresh:pass('Пароль')+reveal),
   register?'Создать аккаунт':'Войти',button(register?'Уже есть профиль':'Регистрация','register')+(register?'':button('Забыли пароль?','mode:forgot')))
 }
 if(accountMode==='edit'){
  const field=(title,key,attrs)=>input(title,key,attrs+' value="'+escapeText(p[key]??'')+'"')
  return form('Редактировать профиль',field('Имя','name','maxlength="100"')+field('Возраст','age','type="number" min="1" max="120"')+field('Город','city','maxlength="120"'),'Сохранить')
 }
 if(accountMode==='password')return form('Смена пароля','<p>После смены пароля потребуется войти заново на всех устройствах.</p>'+current+fresh,'Изменить пароль')
 if(accountMode==='send')return form('Смена почты',mail()+current+reveal,'Получить код')
 if(accountMode==='verify'){
  const changed=pendingEmail!==p.email
  return form('Подтверждение почты','<p>'+escapeText(pendingEmail)+' · Код действует 15 минут.</p>'+code+(changed?current+reveal:''),'Подтвердить',(changed?button('Другой адрес','mode:send'):button('Отправить код повторно','resend'))+back)
 }
 const controls='<p>'+escapeText(p.email)+(p.verified?' · Подтверждена':' · Не подтверждена')+'</p>'+
 row((p.verified?'':button('Подтвердить почту','mode:verify','primary'))+button('Редактировать профиль','mode:edit')+button('Сменить почту','mode:send')+button('Сменить пароль','mode:password'))
 return ['Мой профиль',profileTabs()+error+`
 <div class="profile-overview"><div class="identity">
 <div class="identity-head"><span>${escapeText(Array.from(p.name.trim())[0]||'G')}</span>
 <div><h2>${escapeText(p.name)}</h2>${escapeText(p.city||'')} · ${p.role==='seller'?'Продавец':'Пользователь'}</div></div>
 <p>Возраст — ${p.age??'не указан'}</p>${gender}
 </div>${wallet()}</div>
 ${row(button('Избранное · '+saved.size,'go:saved')+button('Корзина · '+state.cart.length,'go:cart')+button('Мои заказы','go:orders')+(p.role==='seller'?button('Кабинет продавца','go:office'):''))}
 ${perks()}${trackPrices()}
 <article><h2>Настройки аккаунта</h2>${controls}${button('Выйти','logout')}</article>
 <details class="profile-history"><summary>История быстрого подбора · ${state.history.length}</summary>
 ${state.history.map(h=>'<article>'+escapeText(h.text)+' — '+h.ids.map(find).filter(Boolean).map(i=>i.name).join(', ')+'</article>').join('')||'<p>Здесь появятся ваши подборки.</p>'}</details>`]
}
const chatPanel=$('#chat-panel'), chatFrame=chatPanel.querySelector('iframe')
const aiTabs=[...document.querySelectorAll('#ai-toolbar [role=tab]')]
function syncChatBalance(){
 const balance=chatFrame.contentDocument?.getElementById('token-count')
 if(balance&&state.profile)balance.textContent=String(state.tokens)
}
chatFrame.addEventListener('load',syncChatBalance)
function selectAssistantTab(tab){
 const chat=tab===aiTabs[0]
 for(const item of aiTabs){
  item.setAttribute('aria-selected',String(item===tab))
  item.tabIndex=item===tab?0:-1
 }
 chatPanel.hidden=!chat
 $('#new-chat').hidden=!chat
 panel.hidden=chat
 sheet.scrollTop=0
 if(chat)syncChatBalance()
 if(chat&&!chatFrame.hasAttribute('src'))chatFrame.src='/assistant?embedded=1'
}
for(const tab of aiTabs){
 tab.onclick=()=>selectAssistantTab(tab)
 tab.onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return
  e.preventDefault()
  const next=e.key==='Home'?aiTabs[0]:e.key==='End'?aiTabs[1]:aiTabs.find(item=>item!==tab)
  next.focus()
  selectAssistantTab(next)
 }
}
$('#new-chat').onclick=()=>chatFrame.contentWindow.location.replace('/assistant?embedded=1')
function assistant(){
 const last=state.history[0]
 return [authReady?'Быстрый подбор':'Gifty-ИИ',`<p>Опишите человека и его увлечения. Например, «Друг любит кофе и рисование».</p>
 <small>${offers.enabled?'Идеи из демокаталога и поиск товаров по площадкам.':'Демо-подбор по ключевым словам.'} Ссылка на профиль не открывается и не сохраняется.</small>
 <form><textarea required name="prompt" placeholder="Кому и что нравится?" maxlength="400">${offers.prompt()}</textarea>
 <label>Ссылка на профиль (необязательно)<input name="url" type="url" placeholder="https://…"></label>
 <label>Анализ<select name="mode"><option value="0">Базовый · 2 идеи</option><option value="100" ${state.tokens>=100?'':'disabled'}>Расширенный · 5 идей за 100 токенов</option></select></label>
 ${offers.enabled?offers.fields(state.profile?.city):''}
 ${submit('Подобрать')} · Осталось токенов — ${state.tokens}</form>${button('Купить токены','go:tokens')}`+offers.view('ai')+(last?'<h2>Последняя подборка · демо</h2>'+escapeText(last.text)+cards(last.ids.map(find).filter(Boolean)):'')]
}
const pages={
 workshop:studioPage,smart:smartPage,calendar:calendarPage,
 ...Object.fromEntries(holidays.map(h=>['holiday-'+h.id,calendarPage])),
 plans:billingPage,tokens:billingPage,operations:billingPage,office:sellerOffice,
 ...Object.fromEntries(ideas.map(i=>['product-'+i.id,()=>itemPage(i)])),
 ...Object.fromEntries(shops.map(shop=>[shop.id,()=>storefront(shop)])),
 about:()=>['Что мы умеем?',[
  ['Подобрать подарок','Ответьте на пять вопросов о получателе, поводе, интересах, бюджете и сроке.','Пройти подбор','quiz'],
  ['Подсказать идеи в чате',authReady?'Расскажите Гифти, что любит человек. Он уточнит пожелания и поищет подарки на маркетплейсах.':'Подберите идеи по ключевым словам из каталога.','Поговорить с Гифти','ai'],
  ['Сохранить желания','Добавляйте товары из каталога, свои желания и ссылки с других сайтов. Войдите, чтобы видеть список на других устройствах.','Мой вишлист','wish'],
  ['Познакомить с продавцами','Посмотрите витрины местных мастерских и соберите корзину. Можно оформить тестовый заказ.','К продавцам','sellers'],
  ['Удивить квестом','Выберите сюжет и тайники. Гифти составит маршрут до подарка с загадками для телефона или печати.','Выбрать квест','surprise'],
  ['Сыграть в Тайного Санту','Проведите жеребьёвку для друзей, семьи или коллег.','Тайный Санта','santa']
 ].map(([title,text,label,id])=>`<article><h2>${title}</h2><p>${text}</p>${button(label,'go:'+id)}</article>`).join('')],
 quiz,account,ai:assistant,santa,sellers,
 catalog:()=>['Каталог идей',row(button('Подобрать по шагам','go:quiz')+button('Открыть случайный подарок','random','primary'))+(randomIdea?'<h2>Подарок наугад</h2>'+cards([randomIdea])+'<h2>Все идеи</h2>':'')+cards(ideas)],
 saved:()=>['Избранное',cards([...saved].map(find).filter(Boolean))+button('Каталог','go:catalog')],
 cart:cartPage,checkout:checkoutPage,orders:orderPage,
 shared:sharedPage,wish:wishlist,
 surprise:surprisePage
}
const page=()=>location.hash.slice(1)
function render(keep=false){
 syncProfile()

 const id=page().startsWith('shared-')?'shared':page().startsWith('holiday-p')?'calendar':page()
 const withChat=id==='ai'&&authReady
 const enteringChat=withChat&&$('#ai-toolbar').hidden
 $('#ai-toolbar').hidden=!withChat
 sheet.classList.toggle('gifty-ai',withChat)
 if(!withChat){chatPanel.hidden=true;panel.hidden=false}
 const inCalendar=id==='calendar'||id.startsWith('holiday-')
 sheet.classList.toggle('santa-page',id==='santa')
 sheet.classList.toggle('profile-page',Boolean(state.profile)&&(['tokens','plans','operations'].includes(id)||(id==='account'&&!accountMode)))
 sheet.classList.toggle('market',(id==='surprise'&&currentQuest().mode==='intro')||inCalendar||(id==='quiz'&&step===5)||['cart','checkout','sellers'].includes(id)||id.startsWith('product-')||shops.some(shop=>shop.id===id))
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash===location.hash||(inCalendar&&a.hash==='#calendar')||(a.hash==='#sellers'&&shops.some(shop=>shop.id===id))))
 const home=!Object.hasOwn(pages,id)
 updateGuide(id,home)
 sheet.classList.toggle('entering',sheet.hidden&&!home)
 if(sheet.hidden!==home)sheet.hidden=home
 if($('main').hidden===home)$('main').hidden=!home
 if(home)return
 const y=keep?sheet.scrollTop:0
 const [title,content]=pages[id]()
 panel.innerHTML='<h1 id="heading">'+title+'</h1>'+content+(sheet.classList.contains('profile-page')?'<dialog class="demo-dialog" id="purchase"></dialog>':'')

 if(withChat){
  panel.id='quick-panel'
  panel.setAttribute('role','tabpanel')
  const active=enteringChat?aiTabs[0]:aiTabs.find(tab=>!tab.tabIndex)
  selectAssistantTab(active)
  if(!keep)active.focus({preventScroll:true})
 }else{
  panel.removeAttribute('id')
  panel.removeAttribute('role')
  if(!keep)panel.focus({preventScroll:true})
 }
 sheet.scrollTop=y
 if(id==='ai')fillAssistantDraft()
}
const toggle=(list,v)=>list.includes(v)?list.splice(list.indexOf(v),1):list.push(v)
panel.onclick=e=>{
 const action=e.target.closest('[data-action]')?.dataset.action
 if(!action)return
 const [key,value]=action.split(':'),i=Number(value)
 if(key.startsWith('santa'))return santaAction(key,i,e.target)
 if(key.startsWith('cal'))return calendarAction(key,value)
 switch(key){
 case 'compareSets':return compareSets()
 case 'story':currentQuest().draftStory=value;return questAction('setup')
 case 'askGuide':return openGuide()
 case 'quest':return questAction(value)
 case 'answer':return questAction('answer',i)
 case 'watch':return membershipAction('watch',value).then(ok=>{if(ok)render(true)})
 case 'forget':return membershipAction('memory',value).then(ok=>{if(ok)render(true)})
 case 'askContact':{
  const person=member().contacts.find(p=>p.id===value)
  assistantDraft='Подбери подарок. Получатель — '+person.name+'. Учти предпочтения и прошлые подарки: '+person.notes
  location.hash='ai';return
 }
 case 'share':case 'unshare':case 'peek':case 'copyWish':case 'copyInvite':case 'refreshWishes':case 'intrigue':return sharingAction(key,value)
 case 'reserve':case 'release':case 'reloadShared':return getShared(value,key==='release')
 case 'offer':return selectOffer(value)
 case 'cancelOffer':return $('#purchase').close()
 case 'pay':return payOffer(value)
 case 'promote':return confirmDemo(key,value)
 case 'cancelDemo':return $('.demo-dialog').close()
 case 'buyAd':case 'completeOrder':case 'updateSales':return runCommerce(key,value)
 case 'reviews':$('#reviews').focus({preventScroll:true});$('#reviews').scrollIntoView({block:'start'});return
 case 'zoom':$('#large-photo').showModal();return
 case 'unzoom':$('#large-photo').close();return
 case 'theme':filters.theme=value;render(true);return
 case 'locate':locate();return
 case 'clearLocation':resetArea();render(true);return
 case 'allDistances':filters.radius='';render(true);return
 case 'clearMarket':resetArea();filters={...defaults};render();return
 case 'go':location.hash=value;return
 case 'reset':q={};step=0;break
 case 'back':step--;break
 case 'person':q=q.holiday?{person:i,holiday:q.holiday,occasion:q.occasion}:{person:i};step=1;break
 case 'range':if(q.range!==i)delete q.age;q.range=i;break
 case 'interest':q.interest=i;step=3;break
 case 'budget':[q.low,q.high]=budgets[i];step=4;break
 case 'time':q.time=i;step=5;break
 case 'selectAll':{
  const all=selectedIds().length===cartIds().length
  excluded.clear()
  if(all)cartIds().forEach(id=>excluded.add(id))
  render(true);return}
 case 'plus':if(units(value)<99)state.cart.push(value);persist();render(true);return
 case 'minus':if(units(value)>1)state.cart.splice(state.cart.indexOf(value),1);persist();render(true);return
 case 'changeOrder':$('#payment').close();return
 case 'pay':return payDemo()
 case 'cart':
 excluded.delete(value)
 if(state.cart.includes(value))state.cart=state.cart.filter(id=>id!==value)
 else state.cart.push(value)
 break
 case 'save':saved.has(value)?saved.delete(value):saved.add(value);break
 case 'wish':toggle(state.wish,find(value).name);break
 case 'remove':state.wish.splice(i,1);break
 case 'reveal':{
  const passwords=panel.querySelectorAll('input[autocomplete$="-password"]')
  const show=passwords[0].type==='password'
  passwords.forEach(field=>field.type=show?'text':'password')
  e.target.textContent=show?'Скрыть пароль':'Показать пароль'
  return}
 case 'resend':return authenticate('send',{email:state.profile.email})
 case 'mode':accountMode=value;pendingEmail=state.profile?.email||'';notice='';render();return
 case 'register':register=!register;notice='';render();return
 case 'signupSeller':register='seller';location.hash='account';return
 case 'retry':return authenticate('session')
 case 'logout':return authenticate('logout',{})
 case 'random':{
 const pool=ideas.filter(v=>v!==randomIdea)
 randomIdea=pool[Math.floor(Math.random()*pool.length)];break}
 }
 if(['save','cart','wish','remove'].includes(key))persist()
 render(['save','cart','wish','show','remove'].includes(key))
}
panel.onchange=e=>{
 if(e.target.name==='kind'&&page()==='workshop')return changeCreative(e.target.form)
 if(e.target.name==='eventType')return changeEventType(e.target.form)
 if(e.target.name==='story'&&page()==='surprise'){
  $('#story-preview').innerHTML=questPreview(e.target.value)
  return
 }
 if(e.target.dataset.holiday){
  const selected=[...panel.querySelectorAll('[data-holiday]:checked')].map(el=>el.dataset.holiday)
  localStorage.setItem(calendarKey(),JSON.stringify(selected))
  calendarResult('Выбрано праздников: '+selected.length)
  checkHolidays()
  return
 }
 if(e.target.id==='demo-store'){demoStore=e.target.value;render(true);return}
 const id=e.target.dataset.pick
 if(id){if(e.target.checked)excluded.delete(id);else excluded.add(id);render(true);return}
 if(e.target.form?.id==='checkout'&&(e.target.name.endsWith('Method')||e.target.name==='recipient')){
  if(e.target.name==='recipient'){draft.person='';draft.phone=''}
  render(true);return
 }
 if(state.profile&&e.target.name==='gender'){
  authenticate('gender',{gender:e.target.value})
 }
}
panel.onsubmit=e=>{
 e.preventDefault()
 const data=Object.fromEntries(new FormData(e.target))
 if(e.target.id==='studio-form')return submitStudio(e.target,data)
 if(e.target.id==='contact-form')return membershipAction('memory','add',data).then(ok=>{if(ok)render(true)})
 if(e.target.id==='personal-date')return saveEvent(data)
 switch(page()){
 case 'smart':
  if(extendedAccess()){smartFilters=data;render();$('#set-results').scrollIntoView({block:'nearest'})}
  return
 case 'surprise':return submitQuest(e.target)
 case 'checkout':return reviewOrder(e.target)
 case 'quiz':
 if(step===1){
 if(offers.enabled)q.age=Number(data.age)
 q.occasion=data.occasion;step=2
 }
 else if(step===4){
 q.time=Number(data.time);q.city=data.city.trim();step=5
 offers.start('quiz',{recipient:people[q.person],age:q.age,age_unit:q.person===13&&q.range===0?'months':'years',
  occasion:q.occasion,interest:interests[q.interest],delivery:times[q.time],city:q.city||undefined,
  budget_min:q.low,budget_max:Number.isFinite(q.high)?q.high:undefined})
 }
 else{q.low=0;q.high=Number(data.limit);step=4}
 break
 case 'account':
 if('repeat' in data&&data.password!==data.repeat){$('#authError').textContent='Пароли не совпадают.';return}
 delete data.repeat
 if(accountMode==='verify')data.email=pendingEmail
 return authenticate(accountMode||(register?'register':'login'),data)
 case 'wish':if(!addWish(data))return;break
 case 'ai':{
 const text=data.prompt.trim(),cost=Number(data.mode)
 if(!text||cost>state.tokens)return
 if(data.minimum&&data.maximum&&Number(data.maximum)<Number(data.minimum)){
  alert('Верхняя граница бюджета должна быть не меньше нижней.');return
 }
 if(offers.enabled)offers.start('ai',{prompt:text,idea_limit:cost?5:2,city:data.city.trim()||undefined,
  budget_min:data.minimum?Number(data.minimum):undefined,budget_max:data.maximum?Number(data.maximum):undefined})
 const words=text.toLowerCase().split(/[^а-яёa-z]+/).filter(w=>w.length>2).map(w=>w.slice(0,4))
 const tags=[/уют|душ/,/полез/,/спорт|зож/,/игр|геймер/,/необыч/,/офиц|коллег/,/юмор/,/рисов|хобби/,/техн|гаджет/]
 const score=v=>words.filter(w=>(v.name+' '+(v.intro||'')).toLowerCase().includes(w)).length*3+v.tags.filter(t=>tags[t].test(text.toLowerCase())).length
 const ids=ideas.filter(v=>v.child===/реб[её]н|малыш|детск/i.test(text)).sort((a,b)=>score(b)-score(a)).slice(0,cost?5:2).map(v=>v.id)
 state.tokens-=cost;state.history.unshift({text,ids});break}
 case 'santa':return startSanta(e.target,data)
 }
 if(['wish','ai'].includes(page()))persist()
 render()
 if(page()==='ai')panel.querySelector('[data-offers]')?.scrollIntoView({block:'start'})
}
function openHoliday(){
 if(page()==='calendar'||page().startsWith('holiday-')){
  const h=page().startsWith('holiday-')&&holidayById(page().slice(8))
  selectHoliday(h||agenda()[0],!h)
 }
}
openHoliday()
initGuide()
window.onhashchange=()=>{
 if(!page().startsWith('shared-'))sharedLink=''
 if(page()==='wish'&&member().share&&!authBusy)authenticate('session')
 if(page()!=='ai')assistantDraft=''
 openHoliday()
 if(!['checkout','cart'].includes(page()))draft={}
 if(page()!=='account'){accountMode='';register=false;notice=''}
 render()
}
render()
if(location.protocol!=='file:')authenticate('session')
