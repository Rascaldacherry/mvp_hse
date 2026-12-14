const tokenPacks={10:149,30:349,100:899}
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
function tokenShop(){
 if(!state.profile)return ['Токены','<p>Войдите, чтобы пополнить баланс.</p>'+button('Войти','go:account','primary')]
 return ['Купить токены',`<p>На балансе · <b>${state.tokens}</b></p>
 <p>Базовый подбор бесплатный. Расширенный подбор из пяти идей стоит 1 токен.</p>
 <small>Тестовая оплата. Деньги не списываются.</small>`+
 Object.entries(tokenPacks).map(([count,cost])=>`<article class="pack"><h2>${count} токенов</h2>
 ${button('Купить за '+price(cost),'pack:'+count,'primary')}</article>`).join('')+
 row(button('К Гифти','go:ai')+button('Мой профиль','go:account'))+'<dialog class="demo-dialog"></dialog>']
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
 const tokens=kind==='pack'
 const dialog=$('.demo-dialog')
 dialog.innerHTML=`<h2>${tokens?value+' токенов':'Продвижение на 24 часа'}</h2>
 ${tokens?'':'<p>'+find(value).name+'</p>'}
 <p>Тестовая оплата. Реальные деньги не списываются.</p>
 ${row(button('Отмена','cancelDemo')+button('Оплатить '+price(tokens?tokenPacks[value]:99),(tokens?'buyTokens:':'buyAd:')+value,'primary'))}`
 dialog.showModal()
}
async function runCommerce(key,value){
 if(commerceBusy)return
 commerceBusy=true
 try{
  await writes
  if(key==='buyTokens'){
   const profile=state.profile
   const result=await demoRequest('tokens',{count:Number(value),version:profile.version})
   if(profile!==state.profile)return
   profile.version=result.version
   state.tokens=result.balance
  }else if(key==='buyAd'){
   await demoRequest('promote',{item:value})
  }else if(key==='completeOrder'){
   const list=receipts(),order=list.find(o=>o.key===value)
   if(!order||order.done)return
   const storage=receiptKey()
   await demoRequest('complete',{key:value})
   order.done=true
   localStorage.setItem(storage,JSON.stringify(list))
  }
  if(key!=='buyTokens')await refreshCommerce()
  $('.demo-dialog')?.close()
  render(true)
  if(key==='buyTokens'||key==='buyAd'){
   const message=document.createElement('p')
   message.setAttribute('role','status')
   message.textContent=key==='buyTokens'?'Зачислено токенов: '+value:'Продвижение включено на 24 часа.'
   $('#heading').after(message)
  }
 }catch(err){alert(err.message)}
 finally{commerceBusy=false}
}
