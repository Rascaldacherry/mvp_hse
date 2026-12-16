'use strict'

// Curated pairs share a theme. Prices and lead times come from the seller catalog.
const giftPairs=[
 ['Завтрак без спешки','Уют','coffee','handmade-0'],
 ['Чай у камина','Уют','gift0','handmade-1'],
 ['Домашняя кофейня','Уют','coffee','cozy-collection-4'],
 ['Вечер с книгой','Уют','light','gift0'],
 ['Букет для дома','Цветы','flowers-2','cozy-collection-1'],
 ['Весна на подоконнике','Цветы','flowers-1','cozy-collection-1'],
 ['Аромат Прованса','Цветы','flowers-4','handmade-1'],
 ['Чай с десертом','Уют','gift0','cakes-2'],
 ['Йога дома','Спорт','sport-collection-0','sport-collection-3'],
 ['На тренировку','Спорт','sport-collection-1','sport-collection-2'],
 ['Кардио на улице','Спорт','sport-collection-4','sport-collection-1'],
 ['Игровой вечер','Игры','gaming-collection-2','gaming-collection-3'],
 ['Игровое место','Игры','gaming-collection-0','gaming-collection-1'],
 ['Музыка в дороге','Техника','tech-collection-0','tech-collection-2'],
 ['Пленэр в городе','Творчество','sketch','gift12'],
 ['Дневник художника','Творчество','sketch','gift3'],
 ['Вечер вдвоём','Творчество','family-collection-1','family-collection-4'],
 ['Семейный альбом','Творчество','family-collection-0','family-collection-4']
]
let smartFilters=null
function matchSets(filters){
 const list=[]
 for(const [title,theme,first,second] of giftPairs){
  const pair=[find(first),find(second)]
  if(pair.some(item=>!item?.local))continue
  const city=locationsByShop[pair[0].shop][0]
  const total=pair[0].price+pair[1].price
  const days=Math.max(...pair.map(readyIn))
  if(total>Number(filters.limit)||days>Number(filters.days)||filters.city&&filters.city!==city||
     filters.theme&&filters.theme!==theme||pair.some(item=>locationsByShop[item.shop][0]!==city))continue
  list.push({title,pair,total,days,city})
 }
 return list.sort((a,b)=>a.total-b.total||a.days-b.days)
}
function smartPage(){
 const intro='Соберите два подарка в один комплект. Гифти сравнит до трёх вариантов по вашим пожеланиям и напишет текст для открытки.'
 if(!extendedAccess())return ['Умный поиск',`<article><h2>Букет и ваза или кофе и кружка?</h2><p>${intro}</p>
 <p>Открывается с любым тарифом. Обычный чат остаётся бесплатным.</p>
 ${row(button(state.profile?'Посмотреть тарифы':'Войти в профиль',state.profile?'go:plans':'go:account','primary')+button('В чат','go:ai'))}</article>`]
 const f=smartFilters||{city:cities.find(c=>normalize(c)===normalize(state.profile.city||'')),limit:5000,days:7}
 const options=(values,current)=>values.map(v=>`<option ${v===current?'selected':''}>${v}</option>`).join('')
 const sets=smartFilters?matchSets(f):[]
 const cards=sets.map(({title,pair,total,days,city},index)=>`<article class="gift-pair">
 <label><input type="checkbox" name="choice" value="${index}" ${index<3?'checked':''}>${title}</label>
 ${pair.map(item=>`<a href="#product-${item.id}">${photo(item)}<span>${item.name}</span><b>${price(item.price)}</b></a>`).join('')}
 <strong>Итого ${price(total)} · остаток ${price(f.limit-total)}</strong>
 <small>${city} · ${readyLabel(pair.find(i=>readyIn(i)===days))}</small></article>`).join('')
 return ['Умный поиск',`<a class="shop-link" href="#ai">← К Гифти</a>
 <p>${intro}</p><form class="set-search">
 <label>Бюджет на оба подарка, ₽<input type="number" name="limit" min="1" max="10000000" required value="${f.limit}"></label>
 <label>Готовность за сколько дней<input type="number" name="days" min="0" max="365" required value="${f.days}"></label>
 <label>Город<select name="city"><option value="">Все города</option>${options(cities,f.city)}</select></label>
 <label>Интересы<select name="theme"><option value="">Все темы</option>${options([...new Set(giftPairs.map(p=>p[1]))],f.theme)}</select></label>
 ${submit('Найти комплекты')}</form>
 <p><small>Демокаталог местных продавцов. Цены без доставки. Срок указан по готовности обоих товаров.</small></p>
 <div id="set-results">${!smartFilters?'':!sets.length?'<p role="status">Таких комплектов пока нет. Попробуйте другую тему, город или увеличьте бюджет и срок.</p>':`
 <h2>Выберите до трёх комплектов</h2>
 <label>Для кого выбираем? Что любит человек?<textarea id="set-wishes" maxlength="400" placeholder="Например, маме на юбилей. Любит чаепития, не любит сильные запахи."></textarea></label>
 ${button('Сравнить и написать открытку · 100 токенов','compareSets','primary')}
 <div id="set-advice" role="status"></div>${cards}`}</div>`]
}
async function compareSets(){
 if(!extendedAccess()||!smartFilters)return
 const advice=$('#set-advice'),wishes=$('#set-wishes').value.trim()
 const sets=matchSets(smartFilters)
 const selected=[...panel.querySelectorAll('[name=choice]:checked')].map(el=>sets[el.value])
 if(!selected.length||selected.length>3||selected.includes(undefined)){
  advice.textContent='Отметьте от одного до трёх комплектов.'
  return
 }
 if(!wishes){advice.textContent='Добавьте пару слов о получателе.';$('#set-wishes').focus();return}
 const options=selected.map(s=>s.title+' · '+s.pair.map(i=>i.name).join(' + ')+' · '+price(s.total)+' · '+s.city)
 const action=panel.querySelector('[data-action=compareSets]')
 action.disabled=true
 advice.textContent='Гифти обдумывает варианты…'
 try{
  const result=await requestCreative('compare',{options,wishes})
  advice.innerHTML='<article><h2>'+escapeText(selected[result.choice-1].title)+'</h2><p>'+escapeText(result.reason)+'</p><b>Для открытки</b><p>'+escapeText(result.card)+'</p></article>'
 }catch(err){advice.textContent=err.message}
 finally{action.disabled=false}
}
