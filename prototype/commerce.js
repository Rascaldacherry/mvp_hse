const balanceText=n=>n.toLocaleString('ru-RU')
const member=()=>state.profile?.membership||{}
const activePlan=()=>member().until*1000>Date.now()?commerce.plans?.[member().plan]:null
const extendedAccess=()=>Boolean(activePlan()||member().legacy)
const specialOn=id=>member().specials?.[id]*1000>Date.now()
const santaLimit=()=>Math.max(member().legacy?50:4,activePlan()?.santa||4,specialOn('winter')?30:4)
const dayLabel=stamp=>new Date(stamp*1000).toLocaleDateString('ru-RU',{day:'numeric',month:'long',year:'numeric'})
function profileTabs(){
 return '<div class="wallet-tabs">'+Object.entries({account:'Обзор',plans:'Тарифы',tokens:'Купить токены',operations:'История операций'}).map(([id,label])=>button(label,'go:'+id,page()===id?'on':'')).join('')+'</div>'
}
function wallet(){
 const m=member(),plan=activePlan(),renew=commerce.plans?.[m.plan]
 if(page()!=='account')return `<div class="balance-bar"><div><b>${plan?.name||(m.legacy?'Бессрочный доступ':'Бесплатный тариф')}</b>
 ${renew?' · '+(plan?'до ':'истёк ')+dayLabel(m.until):''}<br>${balanceText(state.tokens)} токенов · Квестов в подарок ${m.quests||0}</div>
 ${renew?button('Продлить на 30 дней · '+price(renew.renew),'offer:renew'):''}</div>`
 return `<div class="wallet">
 <div><span>${plan?.name||(m.legacy?'Бессрочный доступ':'Бесплатный тариф')}</span><strong>${balanceText(state.tokens)} <small>токенов</small></strong></div>
 <p>${renew?(plan?'До ':'Тариф закончился ')+dayLabel(m.until):'Приветственный бонус · 5 000'}<br>Подарочных квестов · ${m.quests||0}</p>
 ${Object.entries(m.specials||{}).filter(([id])=>specialOn(id)).map(([id,end])=>'<p>'+commerce.specials[id].name+' до '+dayLabel(end)+'</p>').join('')}
 ${row((renew?button('Продлить · '+price(renew.renew),'offer:renew'):'')+button('Пополнить','go:tokens')+button('Тарифы','go:plans'))}
 <span class="wallet-coin" aria-hidden="true">G</span></div>`
}
function perks(){
 return `<div class="perks"><h2>Расширенные возможности</h2>
 <p>${extendedAccess()?'Доступ активен':'Выберите тариф или оплачивайте отдельные действия токенами.'}</p>
 <div class="wallet-grid">${[
 ['smart','Гифти · Умный поиск','Подбор комплектов по бюджету. Сравнение с ИИ за 100 токенов.'],
 ['surprise','Сюрпризы','Готовые квесты бесплатно. Новые истории за токены или в подарок.'],
 ['calendar','Календарь','Выбор срока уведомления за 1, 3, 7 или 14 дней по тарифу.'],
 ['santa','Тайный Санта','Сейчас можно пригласить до '+santaLimit()+' человек.'],
 ['wish','Мои желания','Узнайте, что друзья уже выбрали в подарок.'],
 ['workshop','Мастерская Гифти','Персональные поздравления, открытки, сценарии и память о близких.'],
 ['ai','Подобрать с Гифти','Базовый подбор бесплатно. Пять идей за 100 токенов.']
 ].map(([id,title,copy])=>`<a href="#${id}"><b>${title} ↗</b><span>${copy}</span></a>`).join('')}</div></div>`
}
const specialsInfo={
 winter:'Тайный Санта до 30 человек и 3 квеста',
 birthday:'Просмотр бронирований и приглашение на день рождения',
 romance:'Квест, открытка и сценарий свидания'
}
function billingPage(){
 if(!state.profile)return ['Мой профиль','<p>Войдите, чтобы управлять тарифом и балансом.</p>'+button('Войти','go:account','primary')]
 const m=member(),plan=activePlan()
 if(!commerce.plans)return ['Мой профиль',profileTabs()+button('Загрузить тарифы','retry')]
 let content=''
 if(page()==='operations'){
  content='<h2>Последние операции</h2>'+((m.log||[]).map(entry=>`<article class="transaction"><div><b>${escapeText(entry.label)}</b><br><small>${new Date(entry.at*1000).toLocaleString('ru-RU')} · Баланс ${balanceText(entry.balance)}</small></div>
  <strong>${entry.amount?(entry.amount>0?'+':'')+balanceText(entry.amount)+' ток. ':''}${entry.rubles?price(entry.rubles):''}</strong></article>`).join('')||'<p>Здесь появятся пополнения и списания.</p>')
 }else if(page()==='tokens'){
  content=`<h2>Пополнить баланс</h2><p>Токены бессрочные. Срок тарифа при пополнении не меняется.</p>
  <div class="wallet-grid top-ups">${Object.entries(commerce.packs||{}).map(([count,cost])=>`
  <div class="bundle"><strong>${balanceText(+count)}</strong> токенов${button('Купить за '+price(cost),'offer:'+count,'primary')}</div>`).join('')}</div>
  <h2>На что потратить</h2>${row(button('Расширенный подбор · 100','go:ai')+button('Квест · от 100','go:surprise')+button('Подсмотреть подарок · от 200','go:wish'))}`
 }else{
  content=`<h2>Выберите тариф</h2>
  <p>Во всех тарифах есть умный поиск, просмотр бронирований, свои загадки и гибкие напоминания. Автопродления нет.</p>
  <div class="wallet-grid">${['detail','experienced','master'].map(key=>{
   const p=commerce.plans[key]
   return `<div class="bundle tariff"><b>${p.name}</b><strong>${price(p.price)}</strong>на ${p.days} дней
   <p>+ ${balanceText(p.tokens)} токенов<br>Квестов в подарок · ${p.quests}<br>Тайный Санта · до ${p.santa}<br>Память о близких · ${p.people||'без лимита'}${key!=='detail'?'<br>Анализ описания из соцсетей и контроль цен':''}${key==='master'?'<br>Подарочный консьерж':''}</p>
   <small>Продление на 30 дней · ${price(p.renew)}</small>
   ${plan&&plan.price>p.price?'<p>После окончания тарифа</p>':button(plan===p?'Купить ещё раз':'Выбрать','offer:'+key,'primary')}</div>`
  }).join('')}</div>
  <h2>К особому случаю</h2><div class="wallet-grid">${Object.entries(commerce.specials).map(([id,p])=>`<div class="bundle tariff"><b>${p.name}</b>
  <p>${specialsInfo[id]}</p><small>${p.days} дней · +${balanceText(p.tokens)} токенов</small>
  ${button('Купить за '+price(p.price),'offer:'+id,'primary')}</div>`).join('')}</div>`
 }
 return ['Мой профиль',profileTabs()+wallet()+'<p><small>Тестовая оплата. Реальные деньги не списываются.</small></p>'+content+row(button('В мастерскую Гифти','go:workshop'))]
}
function selectOffer(key){
 const m=member(),renew=key==='renew'
 const plan=commerce.plans[renew?m.plan:key],special=commerce.specials[key]
 const type=renew?'renew':plan?'plan':special?'special':'tokens'
 const item=plan||special
 const cost=renew?plan.renew:item?.price||commerce.packs[key]
 const title=item?.name||balanceText(+key)+' токенов'
 const copy=renew?'Ещё 30 дней доступа без дополнительных токенов и квестов.':
  item?`Доступ на ${item.days} дней, +${balanceText(item.tokens)} токенов. Квестов в подарок · ${item.quests}.`+
   (plan&&activePlan()?' Оставшиеся дни сохранятся. Новый тариф начнёт действовать сразу.':''):
  'Пополнение баланса без изменения тарифа.'
 const dialog=$('#purchase')
 dialog.innerHTML=`<h2>${title}</h2><p>${copy}</p><small>Тестовая оплата. Деньги не списываются.</small>
 ${row(button('Отмена','cancelOffer')+button('Оплатить '+price(cost),'pay:'+(renew?m.plan:key),'primary'))}`
 dialog.dataset.kind=type
 dialog.showModal()
}
async function membershipAction(action,key='',extra={}){
 if(commerceBusy||!state.profile)return false
 commerceBusy=true
 const profile=state.profile
 try{
  await writes
  const result=await demoRequest(action,{...extra,key,count:Number(key),version:profile.version})
  if(profile!==state.profile)return false
  Object.assign(profile,{version:result.version,membership:result.membership,extended:result.extended})
  state.tokens=result.balance
  syncChatBalance()
  return true
 }catch(err){alert(err.message);return false}
 finally{commerceBusy=false}
}
async function payOffer(key){
 const dialog=$('#purchase')
 if(await membershipAction(dialog.dataset.kind,key)){
  dialog.close()
  render()
  const msg=document.createElement('p')
  msg.setAttribute('role','status')
  msg.textContent='Готово! '+member().log[0].label+' · Баланс '+balanceText(state.tokens)+' токенов'
  $('#heading').after(msg)
 }
}
let commerce={promotions:{},sales:{},rate:10},demoStore='flowers',commerceBusy=false
const promoted=id=>commerce.promotions[id]>Date.now()
const adLabel=id=>promoted(id)?'<small class="ad-label">Реклама</small>':''
async function refreshCommerce(){
 const res=await fetch('/api/demo',{cache:'no-store'})
 if(!res.ok)throw Error('Не удалось загрузить данные магазина.')
 commerce=await res.json()
}
async function demoRequest(action,data){
 const response=await fetch('/api/demo/'+action,{
  method:'POST',headers:{'Content-Type':'application/json','X-Gifty':'1'},
  body:JSON.stringify({...data,owner:state.profile?.id??null})
 })
 const result=await response.json()
 if(!response.ok)throw Error(result.error||'Операция недоступна.')
 return result
}
function sellerOffice(){
 if(state.profile?.role!=='seller')return ['Кабинет продавца','<p>Доступен для аккаунта продавца.</p>'+button('К профилю','go:account')]
 const shop=shops.find(s=>s.id===demoStore)
 const sales=commerce.sales[demoStore]||0,fee=sales*commerce.rate/100
 return ['Кабинет продавца',`<p>Выберите общую демонстрационную витрину. Покупки и продвижение тестовые.</p>
 <label>Магазин<select id="demo-store">${shops.map(s=>`<option value="${s.id}" ${s.id===demoStore?'selected':''}>${s.name}</option>`).join('')}</select></label>
 <article><h2>Выполненные заказы · ${price(sales)}</h2>
 <p>Комиссия Gifty AI (${commerce.rate}%) · ${price(fee)}</p>
 <strong>Продавцу · ${price(sales-fee)}</strong>
 <p>Учитываем только полученные товары. Доставка в расчёт не входит.</p>
 ${button('Обновить','updateSales')}</article>
 <h2>Продвижение товаров</h2>
 <p>99 ₽ за 24 часа. Товар с пометкой «Реклама» поднимется в каталоге продавцов при стандартной сортировке.</p>
 ${button('Открыть каталог','go:sellers')}
 ${shop.products.map(i=>`<article class="pack"><a href="#product-${i.id}">${photo(i)}${i.name}</a>
 ${promoted(i.id)?'<b>Реклама до '+new Date(commerce.promotions[i.id]).toLocaleString('ru-RU')+'</b>':button('Продвигать · 99 ₽','promote:'+i.id,'primary')}</article>`).join('')}
 <dialog class="demo-dialog"></dialog>`]
}
function confirmDemo(kind,value){
 const dialog=$('.demo-dialog')
 dialog.innerHTML=`<h2>Продвижение на 24 часа</h2><p>${find(value).name}</p>
 <p>Тестовая оплата. Реальные деньги не списываются.</p>
 ${row(button('Отмена','cancelDemo')+button('Оплатить '+price(99),'buyAd:'+value,'primary'))}`
 dialog.showModal()
}
async function runCommerce(key,value){
 if(commerceBusy)return
 commerceBusy=true
 try{
  await writes
  if(key==='buyAd'){
   await demoRequest('promote',{item:value})
  }else if(key==='completeOrder'){
   const list=receipts(),order=list.find(o=>o.key===value)
   if(!order||order.done)return
   const storage=receiptKey()
   await demoRequest('complete',{key:value})
   order.done=true
   localStorage.setItem(storage,JSON.stringify(list))
  }
  await refreshCommerce()
  $('.demo-dialog')?.close()
  render(true)
  if(key==='buyAd'){
   const message=document.createElement('p')
   message.setAttribute('role','status')
   message.textContent='Продвижение включено на 24 часа.'
   $('#heading').after(message)
  }
 }catch(err){alert(err.message)}
 finally{commerceBusy=false}
}
