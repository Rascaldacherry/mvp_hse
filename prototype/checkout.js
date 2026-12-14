// Demonstration only. Recipient details stay in memory and never enter the workspace.
const excluded=new Set()
let draft={},paying=false
const receiptKey=()=>storageKey+'-demo-orders'
const receipts=()=>read(receiptKey(),[])
function resetCheckout(){
 excluded.clear()
 draft={}
}
const cartIds=()=>[...new Set(state.cart)]
const units=id=>state.cart.filter(v=>v===id).length
const selectedIds=()=>cartIds().filter(id=>!excluded.has(id))
const lineTotal=id=>units(id)*find(id).price
const sumLines=ids=>ids.reduce((sum,id)=>sum+lineTotal(id),0)
function cartPage(){
 const ids=cartIds(),chosen=selectedIds()
 const links=row(button('К продавцам','go:sellers')+button('Мои заказы','go:orders'))
 if(!ids.length)return ['Корзина','<p>В корзине пока нет подарков.</p>'+links]
 const lines=ids.map(id=>{
  const i=find(id),qty=units(id)
  return `<article class="cart-line">
  <input type="checkbox" data-pick="${id}" aria-label="Выбрать ${i.name}" ${excluded.has(id)?'':'checked'}>
  <a href="#product-${id}">${photo(i)}</a>
  <div>${shopLink(i)}<h2><a href="#product-${id}">${i.name}</a></h2>
  <small>${certificate(i)?'Электронный сертификат':locationsByShop[i.shop][0]} · ${price(i.price)} за шт.</small>
  <div class="row"><div class="stepper">
  <button type="button" aria-label="Уменьшить количество" data-action="minus:${id}" ${qty<=1?'disabled':''}>−</button>
  <b>${qty}</b><button type="button" aria-label="Увеличить количество" data-action="plus:${id}" ${qty>=99?'disabled':''}>+</button></div>
  <strong>${price(lineTotal(id))}</strong>${button('Удалить','cart:'+id,'plain')}</div></div></article>`
 }).join('')
 return ['Корзина',`<div class="checkout-layout"><div>
 ${button(chosen.length===ids.length?'Снять выделение':'Выбрать всё','selectAll')}${lines}${links}</div>
 <article class="bill"><h2>Ваш заказ</h2><p>Выбрано, шт. · ${chosen.reduce((n,id)=>n+units(id),0)}</p>
 <strong>${price(sumLines(chosen))}</strong><p>Стоимость доставки рассчитаем на следующем шаге.</p>
 <button class="primary" data-action="go:checkout" ${chosen.length?'':'disabled'}>К оформлению</button>
 <small>Демо-заказ без списания денег</small></article></div>`]
}
function shipments(){
 const groups=new Map()
 for(const id of selectedIds()){
  const item=find(id),digital=certificate(item),key=item.shop+(digital?'Email':'Box')
  if(!groups.has(key))groups.set(key,{key,item,digital,ids:[]})
  groups.get(key).ids.push(id)
 }
 return [...groups.values()].map(g=>{
  const method=g.digital?'Электронная почта':draft[g.key+'Method']||'Курьер'
  const fee=method==='Курьер'?(g.item.shop==='cakes'?490:290):0
  const days=Math.max(...g.ids.map(id=>readyIn(find(id))))
  const dates=Array.from({length:14},(_,index)=>{
   const date=new Date()
   date.setDate(date.getDate()+days+index)
   return date.toLocaleDateString('ru-RU',{weekday:'short',day:'numeric',month:'long',year:'numeric'})
  })
  const slots=g.digital?['10:00','14:00','18:00']:['14:00–16:00','16:00–18:00','18:00–20:00']
  return {...g,method,fee,dates,slots}
 })
}
function choice(key,title,values){
 return `<label>${title}<select name="${key}">${values.map(v=>`<option ${draft[key]===v?'selected':''}>${v}</option>`).join('')}</select></label>`
}
function contact(key,title,attrs){
 return `<label>${title}<input name="${key}" ${attrs} value="${escapeText(draft[key]||'')}"></label>`
}
function shipmentBox(g){
 const {key,item,ids,digital,fee,dates,slots}=g
 const [city]=locationsByShop[item.shop]
 return `<article><h2>${item.seller}</h2>
 ${ids.map(id=>`<p>${find(id).name} × ${units(id)} · ${price(lineTotal(id))}</p>`).join('')}
 ${digital?'<b>Электронный сертификат</b><p>Выберите время отправки. Дату посещения получатель согласует с продавцом.</p>'+contact(key+'Email','Почта получателя','required type="email" maxlength="254"'):
 choice(key+'Method','Получение · '+city,['Курьер','Самовывоз'])+(fee?
 contact(key+'Address','Адрес в городе '+city,'required minlength="5" maxlength="180" placeholder="Улица, дом, квартира"'):
 '<p>Забрать в магазине · '+pickupLink(item.shop)+'</p>')}
 <div class="slot">${choice(key+'Date','Дата',dates)}${choice(key+'Time','Время',slots)}</div>
 <small>${digital?'Отправка':'Получение'} · ${fee?price(fee):'бесплатно'}</small></article>`
}
function checkoutPage(){
 const groups=shipments()
 if(!groups.length)return ['Оформление','<p>Сначала выберите подарки.</p>'+button('В корзину','go:cart')]
 const fee=groups.reduce((n,g)=>n+g.fee,0),goods=sumLines(selectedIds())
 return ['Оформление заказа',`<a class="shop-link" href="#cart">← Изменить корзину</a>
 <p>Тестовый заказ. Используйте вымышленные контакты. Продавцы не получат заказ.</p>
 <form id="checkout" method="post" autocomplete="off" class="checkout-layout"><div>
 <article><h2>Получатель</h2>
 ${choice('recipient','Кому отправить',['Мне','Другому человеку'])}
 ${contact('person',draft.recipient==='Другому человеку'?'Имя получателя':'Ваше имя','required maxlength="80"')}
 ${groups.some(g=>!g.digital)?contact('phone','Телефон получателя','required type="tel" maxlength="24" placeholder="+7 900 000 00 00"'):''}
 ${contact('note','Открытка к подарку · бесплатно','maxlength="180" placeholder="Напишите поздравление, если хотите"')}
 </article><h2>Доставка по магазинам</h2><small>Время местное. У каждого продавца свой срок готовности.</small>
 ${groups.map(shipmentBox).join('')}</div>
 <article class="bill"><h2>Итого</h2><p>Товары · ${price(goods)}</p><p>Доставка · ${price(fee)}</p>
 <strong>${price(goods+fee)}</strong>
 ${choice('payment','Способ оплаты',['Банковская карта','СБП'])}
 ${submit('Проверить заказ')}<small>Тестовая оплата без банковских данных и списаний.</small></article></form>
 <dialog id="payment"></dialog>`]
}

function reviewOrder(form){
 draft=Object.fromEntries(new FormData(form))
 for(const field of form.querySelectorAll('input[required]')){
  const value=field.value.trim()
  const invalid=field.name==='phone'?!/^\+?[\d ()-]+$/.test(value)||!/^\d{10,15}$/.test(value.replace(/\D/g,'')):value.length<Math.max(1,field.minLength)
  if(invalid){field.setCustomValidity('Проверьте поле «'+field.parentElement.textContent+'».');field.reportValidity();return}
 }
 const groups=shipments()
 if(groups.some(g=>!g.dates.includes(draft[g.key+'Date']))){render();alert('Срок готовности изменился. Проверьте дату.');return}
 const total=sumLines(selectedIds())+groups.reduce((n,g)=>n+g.fee,0)
 const dialog=$('#payment')
 dialog.innerHTML=`<h2>Проверьте заказ</h2><p>${escapeText(draft.person)} · ${escapeText(draft.phone||'')}</p>
 ${groups.map(g=>`<article><b>${g.item.seller} · ${g.method}</b>
 <p>${g.ids.map(id=>find(id).name+' × '+units(id)).join(', ')}</p>
 ${g.digital?escapeText(draft[g.key+'Email']):g.fee?escapeText(locationsByShop[g.item.shop][0]+', '+draft[g.key+'Address']):pickupLink(g.item.shop)}
 <br>${draft[g.key+'Date']} · ${draft[g.key+'Time']} · ${price(g.fee)}</article>`).join('')}
 ${draft.note?'<p>Открытка · '+escapeText(draft.note)+'</p>':''}
 <p>${draft.payment} · Тестовая оплата, деньги не спишутся.</p>
 ${row(button('Изменить','changeOrder')+button('Оплатить '+price(total),'pay','primary'))}`
 dialog.showModal()
}
async function payDemo(){
 if(paying||!$('#payment')?.open)return
 const groups=shipments()
 if(!groups.length||groups.some(g=>!g.dates.includes(draft[g.key+'Date']))){render();return}
 paying=true
 const original=state.cart
 const key=receiptKey()
 const order={
  key:crypto.randomUUID().replaceAll('-',''),
  number:Date.now().toString(36).toUpperCase(),method:draft.payment,
  total:sumLines(selectedIds())+groups.reduce((n,g)=>n+g.fee,0),
  lines:groups.map(g=>g.item.seller+' · '+g.ids.map(id=>find(id).name+' × '+units(id)).join(', ')+' · '+g.method+(g.method==='Самовывоз'?' · '+pickupAddress(g.item.shop):'')+' · '+draft[g.key+'Date']+' · '+draft[g.key+'Time']+' · получение '+price(g.fee))
 }
 try{
  await demoRequest('order',{key:order.key,lines:Object.fromEntries(selectedIds().map(id=>[id,units(id)]))})
  state.cart=original.filter(id=>excluded.has(id))
  if(await persist()===false){state.cart=original;return}
  resetCheckout()
  $('#payment')?.close()
  try{localStorage.setItem(key,JSON.stringify([order,...receipts()].slice(0,30)))}
  catch{alert('Тестовый заказ завершён, но браузер не сохранил историю.');location.hash='cart';return}
  location.hash='orders'
 }catch{state.cart=original;alert('Не удалось сохранить корзину. Попробуйте ещё раз.')}
 finally{paying=false}
}
function receiptLine(line){
 const text=escapeText(line).replace(' (пример) · ', ' · ')
 const shop=shops.find(s=>text.includes('Самовывоз · '+pickupAddress(s.id)+' · '))
 return shop?text.replace(pickupAddress(shop.id),pickupLink(shop.id)):text
}
function orderPage(){
 const list=receipts()
 return ['Мои заказы','<p>История тестовых заказов в этом браузере. Деньги не списывались, доставка не оформлялась.</p>'+
 (list.length?list.map(o=>`<article><h2>Заказ № ${escapeText(o.number)}</h2>
 <strong>Тестовая оплата прошла · ${price(o.total)} · ${escapeText(o.method)}</strong>
 ${o.lines.map(line=>'<p>'+receiptLine(line)+'</p>').join('')}
 ${o.done?'<b>Заказ получен</b>':/^[a-f0-9]{32}$/.test(o.key)?button('Подтвердить получение','completeOrder:'+o.key,'primary'):''}</article>`).join(''):'<p>Заказов пока нет.</p>')+
 row(button('В корзину','go:cart')+button('К продавцам','go:sellers','primary'))]
}
