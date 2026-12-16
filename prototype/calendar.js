// Federal holidays, article 112 of the Russian Labour Code. Dates are local civil dates.
const holidays=[
 ['0101','Новый год','Новый год',['gift0','cozy-collection-2','handmade-1']],
 ['0107','Рождество Христово','Рождество',['handmade-0','cakes-2','gift7']],
 ['0223','День защитника Отечества','23 Февраля',['coffee','gift3','tech-collection-2']],
 ['0308','Международный женский день','8 Марта',['flowers-1','cakes-0','handmade-4']],
 ['0501','Праздник Весны и Труда','1 Мая',['flowers-2','sport-collection-1','cozy-collection-3']],
 ['0509','День Победы','День Победы',['flowers-3','gift0','gift13']],
 ['0612','День России','День России',['walk','sketch','family-collection-4']],
 ['1104','День народного единства','День народного единства',['gift13','cakes-2','family-collection-1']]
].map(([id,title,occasion,ids])=>({id,title,occasion,ids}))
const two=n=>String(n).padStart(2,'0')
const dayId=d=>two(d.getMonth()+1)+two(d.getDate())
const civil=d=>d.getFullYear()+'-'+two(d.getMonth()+1)+'-'+two(d.getDate())
const dayText=d=>d.toLocaleDateString('ru-RU',{day:'numeric',month:'long',year:'numeric'})
function upcoming(h,today=new Date()){
 if(h.date&&!h.annual)return new Date(h.date+'T10:00:00')
 const md=h.date?h.date.slice(5).replace('-',''):h.id
 let year=Math.max(today.getFullYear(),h.date?Number(h.date.slice(0,4)):0)
 // A leap-day anniversary recurs only in leap years, as in an annual ICS rule.
 for(;;year++){
  const d=new Date(year,Number(md.slice(0,2))-1,Number(md.slice(2)),10)
  if(dayId(d)===md&&civil(d)>=civil(today))return d
 }
}
const leadOptions={1:'1 день',3:'3 дня',7:'7 дней',14:'14 дней'}
function leadDays(){
 const days=read(calendarKey()+'-lead',7)
 return extendedAccess()&&Object.hasOwn(leadOptions,days)?Number(days):7
}
function reminderDate(d){
 const result=new Date(d)
 result.setDate(result.getDate()-leadDays())
 return result
}
const holidayURL=h=>location.origin+location.pathname+'#holiday-'+h.id
const giftNames=h=>h.ids.map(id=>find(id).name).join(', ')
const giftMessage=h=>'Идеи подарков: '+giftNames(h)+'.\nПодобрать подарок в Gifty AI: '+holidayURL(h)
const personalHolidays=()=>state.events.map(event=>({
 ...event,title:event.birthday?'День рождения · '+event.title:event.title,
 occasion:event.birthday?'День рождения':'Другой повод',
 ids:event.birthday?['cakes-0','flowers-1','coffee']:['handmade-1','gift0','flowers-2']
}))
const allHolidays=()=>[...personalHolidays(),...holidays]
function agenda(){
 const today=new Date()
 return allHolidays().map(h=>({h,date:upcoming(h,today)}))
  .filter(entry=>civil(entry.date)>=civil(today))
  .sort((a,b)=>a.date-b.date).map(entry=>entry.h)
}
let viewDate=new Date(),activeHoliday=null,calendarStatus='',selectedDay='',automatic=true,editing=null
const calendarKey=()=>storageKey+'-holidays'
const enabledDates=()=>read(calendarKey(),null)??allHolidays().map(h=>h.id)
const enabledHolidays=()=>{const enabled=new Set(enabledDates());return agenda().filter(h=>enabled.has(h.id))}
const remindersOn=()=>read(calendarKey()+'-notify',false)
const holidayById=id=>allHolidays().find(h=>h.id===id)
function eventsOn(date,events){
 return events.filter(h=>h.date?(date===h.date||h.annual&&date>=h.date&&date.slice(5)===h.date.slice(5)):h.id===date.slice(5).replace('-',''))
}
function monthGrid(){
 const y=viewDate.getFullYear(),m=viewDate.getMonth(),today=civil(new Date())
 const start=new Date(y,m,1),count=new Date(y,m+1,0).getDate()
 const events=allHolidays()
 const cells=Array.from({length:count},(_,i)=>{
  const d=new Date(y,m,i+1),date=civil(d)
  const vacation=m===0&&i<8&&i!==6
  const entries=eventsOn(date,events)
  const labels=entries.map(h=>h.title)
  if(vacation&&i!==0)labels.push('Новогодние каникулы')
  const label=escapeText([dayText(d),...labels].join(', '))
  const classes=[vacation||entries.some(h=>!h.date)?'festive':'',entries.some(h=>h.date)?'personal-day':''].join(' ')
  return `<button ${date===today?'aria-current="date"':''} aria-pressed="${selectedDay===date}" data-action="calDate:${date}" class="${classes}" aria-label="${label}" title="${label}">${i+1}</button>`
 })
 return `<article class="month"><div class="month-title"><button aria-label="Предыдущий месяц" data-action="calMonth:-1">‹</button>
 <b>${start.toLocaleDateString('ru-RU',{month:'long',year:'numeric'})}</b>
 <button aria-label="Следующий месяц" data-action="calMonth:1">›</button></div>
 <div class="dates">${['Пн','Вт','Ср','Чт','Пт','Сб','Вс'].map(d=>'<small>'+d+'</small>').join('')}
 ${'<span></span>'.repeat((start.getDay()+6)%7)}${cells.join('')}</div>
 ${m===0?'<p>1–6 и 8 января · Новогодние каникулы<br>7 января · Рождество Христово</p>':''}
 <small>Красным отмечены государственные праздники, точкой — личные даты.</small>
 ${row(button('Сегодня','calToday')+button('+ Добавить событие','calAdd','primary'))}</article>`
}
function calendarPage(){
 if(!selectedDay||automatic&&!editing&&selectedDay<civil(new Date()))selectHoliday(agenda()[0],true)
 const h=activeHoliday,d=new Date(selectedDay+'T10:00:00'),before=reminderDate(d)
 const sameDay=eventsOn(selectedDay,allHolidays())
 const others=sameDay.filter(item=>item.id!==h?.id)
 const nearby=others.length?row(others.map(item=>button(escapeText(item.title),'calSame:'+item.id)).join('')):''
 const local=remindersOn(),enabled=enabledDates()
 return ['Календарь праздников',`<div class="calendar-layout"><div>${monthGrid()}
 <article class="cal-controls"><h2>Напомнить за ${leadOptions[leadDays()]}</h2>
 ${extendedAccess()?row(Object.entries(leadOptions).map(([n,label])=>button(label,'calLead:'+n,Number(n)===leadDays()?'on':'')).join('')):'<a class="shop-link" href="#plans">Другие сроки с расширенным доступом ↗</a>'}
 <p>В 10:00 по местному времени. Отметьте нужные праздники в списке.</p>
 ${button(local?'Отключить уведомления':'Включить уведомления','calNotify',local?'':'primary')}
 <small>Уведомления браузера работают при открытом сайте. Если вы пропустили дату, напомним при следующем визите до праздника.</small>
 <h2>Google Календарь</h2>
 <p>Откройте нужный праздник в Google и сохраните событие. Выберите уведомление за ${leadOptions[leadDays()]} или добавьте отдельное событие для подбора подарка.</p>
 ${button('Скачать выбранные в .ics','calFile')}
 <small>В файле есть напоминания. После импорта проверьте настройки вашего календаря.</small>
 <p id="cal-status" role="status">${escapeText(calendarStatus)}</p></article></div>
 <div><article class="cal-feature" id="cal-feature">
 ${automatic&&!editing?'<span class="closest-date">Ближайший праздник</span>':''}
 <small>${dayText(d)}</small>${nearby}
 ${editing?eventForm():!h?`<h2>На этот день событий нет</h2>${button('Добавить событие','calAdd:'+selectedDay,'primary')}`:`
 <h2>${escapeText(h.title)}</h2>
 ${h.date?row(button('Изменить','calEdit')+button('Удалить','calDelete')):''}
 <p>${before<new Date()?'Пора выбирать подарок':'Напоминание · '+dayText(before)}</p>
 ${h.ids.map(id=>{const i=find(id);return `<a class="cal-gift" href="#product-${id}">${photo(i)}<span>${i.name}<small>${i.seller}</small></span><b>${price(i.price)}</b></a>`}).join('')}
 ${row(button('Подобрать подарок','calQuiz:'+h.id,'primary')+'<a class="shop-link" target="_blank" rel="noopener noreferrer" href="'+escapeText(googleLink(h))+'">Добавить в Google Календарь ↗</a>')}
 ${before>new Date()?'<a class="shop-link" target="_blank" rel="noopener noreferrer" href="'+escapeText(googleLink(h,true))+'">Запланировать подбор · '+dayText(before)+' ↗</a>':''}
 `} </article>
 <article><h2>Ближайшие праздники</h2>
 ${agenda().map(v=>`<div class="cal-event"><input type="checkbox" aria-label="Напоминать · ${escapeText(v.title)}" data-holiday="${v.id}" ${enabled.includes(v.id)?'checked':''}>
 <button data-action="calDay:${v.id}" aria-pressed="${v.id===h?.id}"><small>${dayText(upcoming(v))}</small>${escapeText(v.title)}</button></div>`).join('')}
 <small>Одно напоминание на все новогодние каникулы. Рождество отмечено отдельно.</small></article></div></div>`]
}
function selectHoliday(h,auto=false,date=upcoming(h)){
 activeHoliday=h
 automatic=auto
 editing=null
 viewDate=date
 selectedDay=civil(date)
 calendarStatus=''
}
function checkHolidays(){
 if(automatic&&!editing&&selectedDay&&selectedDay<civil(new Date())&&page()==='calendar')render(true)
 if(!authReady||!remindersOn()||!('Notification' in window)||Notification.permission!=='granted')return
 const now=new Date()
 for(const h of enabledHolidays()){
  const d=upcoming(h,now),key=calendarKey()+'-shown-'+h.id
  if(now<reminderDate(d)||civil(now)>=civil(d)||localStorage.getItem(key)===civil(d))continue
  try{
   const alert=new Notification(h.title+' · '+dayText(d),{body:'Пора выбрать подарок! '+giftNames(h),tag:key})
   alert.onclick=()=>{window.focus();location.hash='holiday-'+h.id;alert.close()}
   localStorage.setItem(key,civil(d))
  }catch{calendarStatus='На этом устройстве используйте напоминания календаря.'}
 }
}
setInterval(checkHolidays,60000)
document.addEventListener('visibilitychange',()=>{if(!document.hidden)checkHolidays()})
function calendarResult(text){
 calendarStatus=text
 if($('#cal-status'))$('#cal-status').textContent=text
}
async function toggleReminders(){
 const key=calendarKey()+'-notify'
 if(remindersOn()){
  localStorage.removeItem(key)
  calendarStatus='Уведомления браузера отключены.'
 }else{
  if(!enabledHolidays().length)return calendarResult('Выберите хотя бы один праздник.')
  if(!('Notification' in window))return calendarResult('Уведомления недоступны. Используйте календарь.')
  try{
   if(await Notification.requestPermission()!=='granted')return calendarResult('Разрешите уведомления в настройках браузера.')
  }catch{return calendarResult('Браузер не поддерживает эти уведомления.')}
  localStorage.setItem(key,'true')
  calendarStatus='Напоминания в этом браузере включены.'
  checkHolidays()
 }
 render(true)
}

const compact=d=>civil(d).replaceAll('-','')
function googleLink(h,reminder=false){
 const date=new Date(selectedDay+'T10:00:00')
 const day=compact(reminder?reminderDate(date):date)
 return 'https://calendar.google.com/calendar/render?'+new URLSearchParams({
  action:'TEMPLATE',text:reminder?'Через '+leadOptions[leadDays()]+' — '+h.title+'. Выбрать подарок':h.title+' · Gifty AI',details:giftMessage(h),
  dates:day+'T100000/'+day+'T103000',...(!h.date||h.annual?{recur:'RRULE:FREQ=YEARLY'}:{})
 })
}
function foldCalendarLine(line){
 let bytes=0,out=''
 for(const ch of line){
  const n=new TextEncoder().encode(ch).length
  if(bytes+n>75){out+='\r\n ';bytes=1}
  out+=ch
  bytes+=n
 }
 return out
}
function downloadCalendar(){
 if(!enabledHolidays().length)return calendarResult('Выберите хотя бы один праздник.')
 const escape=s=>s.replaceAll('\\','\\\\').replaceAll('\n','\\n').replaceAll(',','\\,').replaceAll(';','\\;')
 const stamp=new Date().toISOString().replace(/[-:]/g,'').split('.')[0]+'Z'
 const lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Gifty AI//Holidays RU//RU','CALSCALE:GREGORIAN']
 for(const h of enabledHolidays()){
  const day=compact(upcoming(h))
  lines.push('BEGIN:VEVENT','UID:gifty-ru-'+h.id+'@gifty.local','DTSTAMP:'+stamp,
   'DTSTART:'+day+'T100000','DTEND:'+day+'T103000',...(!h.date||h.annual?['RRULE:FREQ=YEARLY']:[]),
   'SUMMARY:'+escape(h.title+' · Gifty AI'),'DESCRIPTION:'+escape(giftMessage(h)),'URL:'+holidayURL(h),
   'BEGIN:VALARM','ACTION:DISPLAY','TRIGGER:-P'+leadDays()+'D','DESCRIPTION:'+escape(h.title+' · '+giftNames(h)),
   'END:VALARM','END:VEVENT')
 }
 lines.push('END:VCALENDAR','')
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([lines.map(foldCalendarLine).join('\r\n')],{type:'text/calendar;charset=utf-8'}))
 a.download='Gifty-AI.ics'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),30000)
 calendarResult('Файл подготовлен. Импортируйте его в свой календарь один раз.')
}
function eventForm(){
 const birthday=editing.birthday
 return `<form id="personal-date">
 <h2>${editing.id?'Изменить событие':'Новое событие'}</h2>
 <label>Повод<select name="eventType"><option value="birthday">День рождения</option><option value="other" ${birthday?'':'selected'}>Другой повод</option></select></label>
 <label><span id="event-caption">${birthday?'У кого день рождения?':'Название события'}</span>
 <input required maxlength="80" name="title" value="${escapeText(editing.title)}" placeholder="${birthday?'Например, Марина':'Например, годовщина свадьбы'}"></label>
 <label>Дата<input required type="date" name="date" min="1000-01-01" max="9999-12-31" value="${editing.date}"></label>
 <label class="repeat-event"><input type="checkbox" name="annual" ${editing.annual?'checked':''}> Повторять каждый год</label>
 <p role="alert" id="event-error"></p>
 ${row(submit('Сохранить')+button('Отмена','calCancel'))}</form>`
}
function changeEventType(form){
 const birthday=form.elements.eventType.value==='birthday'
 form.elements.annual.checked=birthday
 form.elements.title.placeholder=birthday?'Например, Марина':'Например, годовщина свадьбы'
 $('#event-caption').textContent=birthday?'У кого день рождения?':'Название события'
}
function saveEvent(data){
 if(!editing)return
 const error=$('#event-error')
 if(!data.title.trim()){error.textContent='Укажите имя или название события.';return}
 if(!data.annual&&data.date<civil(new Date())){error.textContent='Для разового события выберите сегодняшнюю или будущую дату.';return}
 if(!editing.id&&state.events.length>=500){error.textContent='В календаре уже 500 личных дат.';return}
 const event={id:editing.id||'p'+crypto.randomUUID().replaceAll('-',''),date:data.date,title:data.title.trim(),
  annual:Boolean(data.annual),birthday:data.eventType==='birthday'}
 const enabled=new Set(enabledDates())
 if(!editing.id)enabled.add(event.id)
 state.events=state.events.filter(v=>v.id!==event.id).concat(event)
 updateEvents(enabled)
}
function updateEvents(enabled){
 localStorage.setItem(calendarKey(),JSON.stringify([...enabled]))
 persist()
 selectHoliday(agenda()[0],true)
 if(page().startsWith('holiday-'))history.replaceState(null,'','#calendar')
 render(true)
 checkHolidays()
}
function calendarAction(key,value){
 switch(key){
  case 'calQuiz':{
   const h=holidayById(value)
   q={holiday:h.id,occasion:h.occasion}
   step=0
   location.hash='quiz'
   return
  }
  case 'calMonth':viewDate=new Date(viewDate.getFullYear(),viewDate.getMonth()+Number(value),1);break
  case 'calToday':case 'calDate':case 'calDay':case 'calSame':{
   if(key==='calDay')selectHoliday(holidayById(value))
   else{
    const date=key==='calToday'?civil(new Date()):key==='calSame'?selectedDay:value
    const entries=eventsOn(date,allHolidays())
    selectHoliday(key==='calSame'?holidayById(value):entries[0]||null,false,new Date(date+'T10:00:00'))
   }
   render(true)
   $('#cal-feature').scrollIntoView({block:'nearest'})
   return
  }
  case 'calAdd':case 'calEdit':
   editing=key==='calEdit'?state.events.find(v=>v.id===activeHoliday.id):{birthday:true,title:'',date:value||(!automatic?selectedDay:''),annual:true}
   render(true)
   $('#personal-date select').focus()
   return
  case 'calCancel':editing=null;break
  case 'calDelete':{
   if(!activeHoliday?.date||!confirm('Удалить событие «'+activeHoliday.title+'»?'))return
   const enabled=new Set(enabledDates())
   enabled.delete(activeHoliday.id)
   state.events=state.events.filter(v=>v.id!==activeHoliday.id)
   localStorage.removeItem(calendarKey()+'-shown-'+activeHoliday.id)
   return updateEvents(enabled)
  }
  case 'calLead':
   if(!extendedAccess()||!Object.hasOwn(leadOptions,value))return
   localStorage.setItem(calendarKey()+'-lead',value)
   calendarStatus='Срок напоминания сохранён в этом браузере.'
   checkHolidays()
   break
  case 'calNotify':return toggleReminders()
  case 'calFile':return downloadCalendar()
 }
 render(true)
}
