'use strict'
let sharedItems=null, sharedLink='', shareError=''
function sharingPanel(){
 if(!state.profile)return row(button('Войти, чтобы поделиться списком','go:account'))
 const m=member()
 if(!m.share)return state.wish.length?`<article><h2>Подарки без повторов</h2>
 <p>Друзья смогут бесплатно забронировать подарок. По ссылке будут видны все текущие и будущие желания, включая внешние ссылки. Любой, у кого есть ссылка, увидит, какие подарки заняты.</p>
 ${button('Создать ссылку','share','primary')}</article>`:''
 const link=location.origin+location.pathname+'#shared-'+state.profile.id+'-'+m.share
 return `<article class="shared-owner"><h2>Может, оставить сюрприз?</h2>
 <p>Забронировано ${m.reserved} из ${state.wish.length}. Имена дарителей скрыты. Секретные брони не раскрываются в профиле.</p>
 ${m.hidden?row(button('Подсмотреть один · 200 токенов','peek:one')+(m.hidden>1?button('Все доступные · 500 токенов','peek:all'):'')+button('Сохранить интригу','intrigue')):''}
 ${m.shown?.length?'<b>Уже выбрали в подарок</b><ul>'+m.shown.map(key=>{
 const item=state.wish[m.keys.indexOf(key)]
 return item?'<li>'+escapeText(typeof item==='string'?item:item.title||item.url)+'</li>':''
 }).join('')+'</ul>':''}
 <label>Ссылка для друзей<input readonly id="wish-address" value="${escapeText(link)}"></label>
 ${['localhost','127.0.0.1'].includes(location.hostname)?'<small>Сейчас сайт запущен локально. Ссылка работает только на этом компьютере.</small>':''}
 ${row(button('Скопировать ссылку','copyWish','primary')+(specialOn('birthday')?button('Скопировать приглашение','copyInvite'):'')+button('Обновить брони','refreshWishes')+button('Закрыть доступ','unshare'))}
 <div role="status" id="share-status"></div></article>`
}
async function sharingAction(key,value){
 if(key==='intrigue'){panel.querySelector('.shared-owner .row').hidden=true;return}
 if(key==='refreshWishes')return authenticate('session')
 if(key==='copyWish'||key==='copyInvite'){
  const field=$('#wish-address')
  const prefix=key==='copyInvite'?'Приглашаю тебя на мой день рождения! Буду радоваться твоей компании. А если ищешь подарок, вот мой вишлист — ':''
  try{
   await navigator.clipboard.writeText(prefix+field.value)
   $('#share-status').textContent='Скопировано!'
  }catch{field.select();$('#share-status').textContent='Скопируйте выделенную ссылку.'}
  return
 }
 if(key==='unshare'&&!confirm('Отключить ссылку и удалить бронирования?'))return
 if(key==='peek'&&!confirm(value==='one'?'Открыть случайный подарок за 200 токенов?':'Открыть все доступные бронирования за 500 токенов?'))return
 if(await membershipAction(key,value))render(true)
}
const receiptFor=key=>'gifty-booking:'+sharedLink+':'+key
async function getShared(item,cancel=false){
 const hash=page(),match=hash.match(/^shared-(\d+)-([A-Za-z0-9_-]{32})$/)
 if(!match){shareError='Проверьте ссылку.';return}
 const body={owner:Number(match[1]),share:match[2],item}
 if(cancel)body.cancel=localStorage.getItem(receiptFor(item))
 else if(item)body.secret=$('#secret-'+item).checked
 try{
  const res=await fetch('/api/shared-wishes',{method:'POST',headers:{'Content-Type':'application/json','X-Gifty':'1'},body:JSON.stringify(body)})
  const result=await res.json()
  if(hash!==page())return
  if(!res.ok)throw Error(result.error)
  sharedItems=result.items
  shareError=''
  if(item){
   if(cancel)localStorage.removeItem(receiptFor(item))
   else localStorage.setItem(receiptFor(item),result.receipt)
  }
 }catch(err){if(hash!==page())return;shareError=err.message}
 render(true)
}
function sharedPage(){
 if(sharedLink!==page()){
  sharedLink=page()
  sharedItems=null
  shareError=''
  getShared()
 }
 return ['Вишлист для друзей',`<p>Выберите, что подарите. Бронирование бесплатно. Отменить его можно в этом браузере. Статус «занято» виден всем, у кого есть ссылка.</p>
 ${shareError?'<p role="alert">'+escapeText(shareError)+'</p>':''}
 ${button('Обновить','reloadShared')}
 ${(sharedItems||[]).map(({key,wish,booked})=>{
  const product=ideas.find(i=>i.name===wish)
  const url=wishURL(wish.url)
  const title=escapeText(typeof wish==='string'?wish:wish.title||url?.hostname)
  const mine=booked&&localStorage.getItem(receiptFor(key))
  return `<article><h2>${title}</h2>
  ${url?`<a class="shop-link" rel="noopener noreferrer" target="_blank" href="${escapeText(url.href)}">${escapeText(url.hostname)} ↗</a>`:product?`<a class="shop-link" href="#product-${product.id}">Смотреть подарок ↗</a>`:''}
  ${booked?row(mine?'Вы забронировали '+button('Отменить бронь','release:'+key):'Уже забронировано'):
  `<label class="repeat-event"><input type="checkbox" id="secret-${key}">Не раскрывать в профиле владельца</label>${button('Я подарю','reserve:'+key,'primary')}`}</article>`
 }).join('')}`]
}
