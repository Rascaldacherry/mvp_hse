"use strict";

const offers=(()=>{
 const enabled=location.protocol!=='file:'&&/^\/prototype\/(index\.html)?$/.test(location.pathname)
 const shops={avito:'Авито',wb:'Wildberries',ozon:'Ozon'}
 const sessions={}
 const savedItems=new Map()
 const prompt=()=>escapeText(sessions.ai?.profile.prompt||'')
 const cityField=city=>`<label>Город для Авито<input name="city" maxlength="80" placeholder="Все города" value="${escapeText(city||'')}"></label>`
 function fields(city){
  const last=sessions.ai?.profile
  return cityField(last?.city??city)+`<div class="offer-budget">
   <label>Бюджет от, ₽<input type="number" name="minimum" min="0" max="1000000000" placeholder="0" value="${last?.budget_min??''}"></label>
   <label>До, ₽<input type="number" name="maximum" min="0" max="1000000000" placeholder="Без лимита" value="${last?.budget_max??''}"></label></div>`
 }
 function external(url,label,shop){
  try{
   const link=new URL(url)
   const host={avito:'www.avito.ru',wb:'www.wildberries.ru',ozon:'www.ozon.ru'}[shop]
   if(link.protocol==='https:'&&link.host===host&&!link.username&&!link.password)
    return `<a href="${escapeText(link.href)}" target="_blank" rel="noopener noreferrer">${escapeText(label)} ↗</a>`
  }catch{}
  return ''
 }
 document.addEventListener('error',event=>{
  if(event.target.matches?.('.offer-photo img'))event.target.remove()
 },true)
 function photo(item){
  const image=item.image_url?.startsWith('https://')?
   `<img loading="lazy" decoding="async" referrerpolicy="no-referrer" src="${escapeText(item.image_url)}" alt="${escapeText(item.title)}">`:''
  return `<div class="offer-photo">${image}<span>
   <svg viewBox="0 0 32 32" aria-hidden="true"><rect x="4" y="13" width="24" height="15" rx="2"/>
   <rect x="2" y="9" width="28" height="5" rx="1.5"/><path d="M16 28V9C14 -2 1 4 9 9M16 9C18 -2 31 4 23 9"/></svg>
   Фото недоступно</span></div>`
 }
 function card(item,shop){
  const tags=[item.is_handmade?'Ручная работа':'',item.is_personalizable?'Персонализация':'',item.condition==='new'?'Новый':''].filter(Boolean)
  return `<article class="offer">${photo(item)}<strong>${escapeText(item.title)}</strong>
   <b>${price(item.price/100)}${item.price_condition==='wb_wallet'?' с WB Кошельком':item.price_condition==='ozon_card'?' с Ozon Картой':''}</b>
   ${item.city?'<small>'+escapeText(item.city)+'</small>':''}
   ${tags.length?'<small>'+tags.join(' · ')+'</small>':''}
   ${external(item.url,'Посмотреть на '+shops[shop],shop)}</article>`
 }
 function results(shop,rows,session){
  const title=shops[shop]
  let body='<p role="status">Ищем на '+shops[shop]+'…</p>'
  if(rows){
   const seen=new Set(),messages=new Set(),links=new Map()
   let cards=''
   for(const row of rows){
    if(row.error)messages.add(row.error.message)
    for(const link of row.search_links||[])links.set(link.url,link.query)
    for(const item of row.products){
     if(seen.has(item.external_id))continue
     seen.add(item.external_id)
     cards+=card(item,shop)
    }
   }
   body=cards?'<div class="offer-grid">'+cards+'</div>':''
   if(session.snapshots.has(shop))body='<p>Сохранённая выдача '+title+'. Уточните цену и наличие на площадке.</p>'+body
   if(!cards&&!messages.size)body+='<p>Подходящих товаров не нашлось.</p>'
   for(const message of messages)body+='<p>'+escapeText(message)+'</p>'
   if(links.size){
    const choices=[...links].map(([url,label])=>external(url,label,shop)).join('')
    body+='<details class="offer-links"'+(cards?'':' open')+'><summary>Искать на '+title+'</summary><div class="row">'+choices+'</div></details>'
   }
   if(shop==='avito'||shop==='ozon'){
    body+=`<details class="avito-file"><summary>Загрузить сохранённую выдачу</summary>
     <p>Откройте поиск ${title}, сохраните страницу с товарами через Ctrl + S в формате «Только HTML» и выберите файл. До 20 МБ.</p>
     <label>Страница ${title}<input type="file" accept=".html,.htm" data-page-file="${shop}"></label>
     <small>Файл остаётся в браузере. Для подбора локальный сервер получает только данные карточек.</small>
     <p role="alert"></p></details>`
    if(session.snapshots.has(shop))body+='<button type="button" data-page-clear="'+shop+'">Убрать сохранённую выдачу</button>'
   }
  }
  return `<div class="offers-${shop}"><h2>${title}</h2>${body}</div>`
 }
 function content(session){
  if(session.error)return '<p role="alert">'+escapeText(session.error)+'</p>'
  if(!session.search)return '<p role="status">Подбираем идеи…</p>'
  const {queries,city}=session.search
  const method=session.source==='ml'?'По рекомендации модели':session.source==='stub'?'Заглушка ML':'По ключевым словам'
  return `<small>${method} · ${escapeText(city||'Все города')}</small>
   <ul class="offer-queries" aria-label="Поисковые фразы">${queries.map(q=>'<li>'+escapeText(q)+'</li>').join('')}</ul>`+
   Object.keys(shops).map(shop=>results(shop,session.rows[shop],session)).join('')
 }
 function view(id){
  return sessions[id]?`<div class="offers" data-offers="${id}" tabindex="-1">${content(sessions[id])}</div>`:''
 }
 function update(id,session,shop){
  if(sessions[id]!==session)return
  const root=document.querySelector('[data-offers="'+id+'"]')
  if(!root)return
  const target=shop&&root.querySelector('.offers-'+shop)
  if(target)target.outerHTML=results(shop,session.rows[shop],session)
  else root.innerHTML=content(session)
 }
 async function post(url,data,signal){
  const response=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),signal})
  return response.json()
 }
 async function load(id,session,shop){
  try{
   if(savedItems.has(shop)){
    await preview(id,session,shop,savedItems.get(shop))
    return
   }
   const data=await post('/api/v1/products/search',{...session.search,marketplaces:[shop]},session.controller.signal)
   session.rows[shop]=data.results.map(row=>row.marketplaces[shop])
  }catch{
   session.rows[shop]=[{products:[],error:{message:'Не удалось загрузить товары. Попробуйте позже.'}}]
  }
  update(id,session,shop)
 }
 async function preview(id,session,shop,items){
  const data=await post('/api/v1/products/'+shop+'/preview',{search:session.search,items},session.controller.signal)
  if(sessions[id]!==session)return
  if(!data.results||data.status==='error')throw new Error('Не удалось распознать товары. Проверьте файл '+shops[shop]+'.')
  savedItems.set(shop,items)
  session.snapshots.add(shop)
  session.rows[shop]=data.results.map(row=>row.marketplaces[shop])
  update(id,session,shop)
 }
 document.addEventListener('change',async event=>{
  const input=event.target
  if(!input.matches('[data-page-file]')||!input.files.length)return
  const shop=input.dataset.pageFile
  const id=input.closest('[data-offers]').dataset.offers
  const session=sessions[id]
  const error=input.closest('details').querySelector('[role=alert]')
  input.disabled=true
  error.textContent=''
  try{
   await preview(id,session,shop,await readMarketplacePage(input.files[0],shop))
  }catch(e){
   error.textContent=e.message
  }finally{
   input.disabled=false
   input.value=''
  }
 })
 document.addEventListener('click',event=>{
  if(!event.target.matches('[data-page-clear]'))return
  const shop=event.target.dataset.pageClear
  savedItems.delete(shop)
  for(const [id,session] of Object.entries(sessions)){
   if(!session.snapshots.delete(shop))continue
   session.rows[shop]=null
   update(id,session,shop)
   load(id,session,shop)
  }
 })
 async function start(id,profile){
  sessions[id]?.controller.abort()
  const session={controller:new AbortController(),rows:{},profile,snapshots:new Set()}
  sessions[id]=session
  try{
   const data=await post('/api/v1/gifts/queries',profile,session.controller.signal)
   if(sessions[id]!==session)return
   if(!data.search)session.error=data.error||'Подбор недоступен.'
   else{
    session.search=data.search
    session.source=data.source
    for(const shop of Object.keys(shops))load(id,session,shop)
   }
  }catch{
   session.error='Сервис подбора недоступен. Проверьте запуск Flask.'
  }
  update(id,session)
 }
 function clear(){
  savedItems.clear()
  for(const key of Object.keys(sessions)){
   sessions[key].controller.abort()
   delete sessions[key]
  }
 }
 return {enabled,cityField,fields,view,start,clear,prompt}
})()
