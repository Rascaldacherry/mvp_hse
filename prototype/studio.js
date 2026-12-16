'use strict'
const creativeOptions={
 greeting:['Поздравление',50,'Кому пишем, какой повод и что вас связывает?'],
 bundle:['Идея комплекта',150,'Укажите интересы и общий бюджет на три подарка.'],
 card:['Открытка с иллюстрацией',300,'Гифти напишет текст для открытки с готовой иллюстрацией.'],
 party:['Сценарий праздника',700,'Где пройдёт праздник, сколько гостей и какой бюджет?'],
 social:['Интересы по описанию',500,'Вставьте разрешённое описание интересов из профиля без контактов. Ссылки не открываются.'],
 concierge:['Подарочный консьерж',0,'Добавьте бюджет и пожелания. Выберите, какие события передать Гифти.'],
 date:['Романтическая встреча',0,'Какие места вы любите? Гифти придумает свидание и текст для открытки.']
}
const premiumPlan=()=>activePlan()&&['experienced','master'].includes(member().plan)
function studioAllowed(id){
 if(id==='social')return premiumPlan()
 if(id==='concierge')return activePlan()===commerce.plans.master
 if(id==='date')return specialOn('romance')
 return true
}
function contacts(){
 const list=member().contacts||[]
 return `<article><h2>Память о близких</h2>
 ${list.map(v=>`<p><b>${escapeText(v.name)}</b> · ${escapeText(v.notes)}</p>
 ${row((activePlan()?button('Подобрать с Гифти','askContact:'+v.id):'')+button('Удалить','forget:'+v.id))}`).join('')}
 ${activePlan()?`<form id="contact-form">
 ${input('Имя или кем приходится','name','maxlength="60"')}${input('Увлечения и что уже дарили','notes','maxlength="400"')}
 ${submit('Запомнить')}</form>`:button('Выбрать тариф','go:plans')}</article>`
}
function studioPage(){
 if(!state.profile)return ['Мастерская Гифти',button('Войти','go:account','primary')]
 const list=member().contacts||[]
 return ['Мастерская Гифти',`<p>Баланс · ${balanceText(state.tokens)} токенов. Списание только при успешном ответе.</p>
 <form id="studio-form"><label>Что подготовить?<select name="kind">
 ${Object.entries(creativeOptions).map(([id,[title,cost]])=>`<option value="${id}" ${studioAllowed(id)?'':'disabled'}>${title} · ${cost?cost+' токенов':'включено'}${studioAllowed(id)?'':' · нужен доступ'}</option>`).join('')}</select></label>
 ${list.length&&activePlan()?`<label>Для кого<select name="contact"><option value="">Не использовать память</option>${list.map(p=>`<option value="${p.id}">${escapeText(p.name)}</option>`).join('')}</select></label>`:''}
 <label>Пожелания<textarea required rows="4" name="text" maxlength="1600" placeholder="${creativeOptions.greeting[2]}"></textarea></label>
 <div id="studio-dates" hidden>${agenda().slice(0,12).map(v=>`<label class="repeat-event"><input type="checkbox" value="${v.id}">${dayText(upcoming(v))} · ${escapeText(v.title)}</label>`).join('')}</div>
 ${submit('Создать · 50 токенов')}</form><div id="studio-result" role="status"></div>
 ${row(button('Тарифы','go:plans')+button('Купить токены','go:tokens'))}${contacts()}`]
}
function changeCreative(form){
 const kind=form.elements.kind.value
 const [,cost,hint]=creativeOptions[kind]
 form.elements.text.placeholder=hint
 form.querySelector('button').textContent=cost?'Создать · '+cost+' токенов':'Создать по пакету'
 $('#studio-dates').hidden=kind!=='concierge'
}
async function requestCreative(endpoint,data){
 const profile=state.profile
 if(commerceBusy||!profile)throw Error('Дождитесь окончания операции.')
 commerceBusy=true
 try{
  await writes
  const response=await fetch('/api/v1/assistant/'+endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
  const result=await response.json()
  if(!response.ok)throw Error(result.error.message)
  if(profile!==state.profile)throw Error('Профиль изменился.')
  if(result.version>=profile.version){
   profile.version=result.version
   profile.membership=result.membership
   state.tokens=result.balance
   syncChatBalance()
  }
  return result
 }finally{commerceBusy=false}
}
async function submitStudio(form,data){
 const output=$('#studio-result'),kind=data.kind
 const person=activePlan()&&member().contacts?.find(p=>p.id===data.contact)
 const dates=kind==='concierge'?[...form.querySelectorAll('input:checked')].map(el=>el.parentNode.textContent):[]
 const text=[person?person.name+' · '+person.notes:'',data.text,...dates].filter(Boolean).join('\n')
 if(text.length>2500||!text.trim()){output.textContent='Укажите пожелания. Общая длина — до 2 500 символов.';return}
 const btn=form.querySelector('button')
 btn.disabled=true
 output.textContent='Гифти готовит ответ…'
 try{
  const result=await requestCreative('create',{kind,text})
  output.innerHTML=`<article class="created-gift">${['card','date'].includes(kind)?'<img src="quest-moon.jpg" alt="Гифти у лунного замка">':''}<p>${escapeText(result.text)}</p></article>`
  if(output.isConnected)panel.querySelector('p').textContent='Баланс · '+balanceText(state.tokens)+' токенов'
 }catch(e){output.textContent=e.message}
 finally{btn.disabled=false}
}
function trackPrices(){
 if(!premiumPlan())return ''
 const watched=member().watched||{}
 return '<article><h2>Цены у продавцов</h2><small>Проверяем цены демокаталога при открытии профиля. Добавьте товар в отслеживание в его карточке.</small>'+
 Object.entries(watched).map(([id,base])=>{
  const item=find(id)
  if(!item)return ''
  return '<p><a class="shop-link" href="#product-'+id+'">'+item.name+'</a> · '+price(item.price)+(item.price<base?' · Подешевел на '+price(base-item.price):'')+'</p>'
 }).join('')+'</article>'
}
