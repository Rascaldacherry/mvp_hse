'use strict'

const guideIcon='<img class="guide-icon" src="gifty-face.svg" alt="">'
let assistantDraft=''
const guideHints={
 quiz:'Хочешь обсудить подарок вместо анкеты?',
 sellers:'Помочь выбрать подарок поблизости?',
 cart:'Подобрать что-нибудь к подарку?',
 wish:'Придумаем, что добавить в вишлист?',
 surprise:'Помочь выбрать приз для квеста?',
 santa:'Подберём подарок для Тайного Санты?',
 calendar:'Подобрать подарок к празднику?',
 saved:'Помочь выбрать из избранного?',
 catalog:'Рассказать, что подойдёт именно тебе?'
}
function guideHint(id){
 if(id==='quiz'&&step===5)return 'Уточним подбор по твоим ответам?'
 if(id.startsWith('product-'))return 'Показать похожие подарки?'
 if(id.startsWith('holiday-'))return guideHints.calendar
 if(shops.some(shop=>shop.id===id))return guideHints.sellers
 return guideHints[id]||'Кому будем выбирать подарок?'
}
function guidePrompt(id){
 const item=id.startsWith('product-')&&find(id.slice(8))
 if(item)return 'Подбери альтернативы подарку «'+item.name+'» в пределах '+price(item.price)+'.'
 if(activeHoliday&&(id==='calendar'||id.startsWith('holiday-')))return 'Помоги выбрать подарок к празднику «'+activeHoliday.title+'».'
 if(id==='cart'&&state.cart.length)return 'Что можно подарить вместе с «'+find(state.cart[0]).name+'»?'
 if(id==='saved'&&saved.size)return 'Помоги выбрать подарок из этих вариантов: '+[...saved].map(find).filter(Boolean).slice(0,5).map(i=>i.name).join(', ')
 if(id==='santa')return 'Помоги выбрать подарок для Тайного Санты.'
 if(id==='surprise')return 'Подбери подарок для финала домашнего квеста.'
 if(id==='wish')return 'Помоги придумать идеи для моего вишлиста.'
 if(id==='sellers'||shops.some(shop=>shop.id===id))return 'Помоги выбрать подарок, который можно купить рядом со мной.'
 if(id!=='quiz'||step!==5)return ''
 const age=q.age==null?rangeLabel(ranges()[q.range]):q.age+(q.person===13&&q.range===0?' мес.':' лет')
 const budget=q.high===Infinity?'больше 10 000 ₽':q.low?'от '+price(q.low)+' до '+price(q.high):'до '+price(q.high)
 return ['Помоги выбрать подарок. Кому: '+people[q.person],'Возраст: '+age,'Повод: '+q.occasion,
  'Предпочтения: '+interests[q.interest],'Бюджет: '+budget,'Срок: '+times[q.time],
  q.city?'Город: '+q.city:''].filter(Boolean).join('\n')
}
function guideResults(){
 return `<aside class="guide-results">${guideIcon}<div><b>Хочешь уточнить подбор?</b>
 <p>Перенесу ответы в черновик. Добавь детали и отправь сообщение.</p>
 ${button('Улучшить подбор с Гифти','askGuide','primary')}</div></aside>`
}
function openGuide(){
 assistantDraft=guidePrompt(page())
 location.hash='ai'
}
function fillAssistantDraft(){
 if(!assistantDraft||page()!=='ai')return
 const field=authReady?chatFrame.contentDocument?.querySelector('#chat textarea'):panel.querySelector('[name=prompt]')
 if(!field)return
 if(field.disabled){
  field.addEventListener('focus',fillAssistantDraft,{once:true})
  return
 }
 const previous=field.value.trim()
 const text=previous&&!previous.includes(assistantDraft)?previous+'\n\n'+assistantDraft:previous||assistantDraft
 if(text.length>field.maxLength){
  alert('В поле уже есть длинный черновик. Сократи его и повтори переход из анкеты.')
  assistantDraft=''
  return
 }
 assistantDraft=''
 field.value=text
 field.dispatchEvent(new Event('input',{bubbles:true}))
 field.focus({preventScroll:true})
}
function updateGuide(id,home){
 const guide=$('#guide')
 guide.hidden=home||id==='ai'||(id==='surprise'&&currentQuest().mode==='play')
 $('#guide-text').textContent=guideHint(id)
 if(guide.dataset.page!==id||guide.hidden){
  guide.dataset.page=id
  toggleGuide(false)
 }
}
function toggleGuide(open){
 $('#guide-card').hidden=!open
 $('#guide-toggle').setAttribute('aria-expanded',String(open))
}
function initGuide(){
 $('#guide-toggle').onclick=()=>toggleGuide($('#guide-card').hidden)
 $('#guide-close').onclick=()=>{toggleGuide(false);$('#guide-toggle').focus()}
 $('#guide-start').onclick=openGuide
 document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&!$('#guide-card').hidden){
   e.stopImmediatePropagation()
   $('#guide-close').click()
  }
 },true)
 chatFrame.addEventListener('load',fillAssistantDraft)
}
