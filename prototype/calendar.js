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
const holidayDate=(h,year)=>new Date(year,Number(h.id.slice(0,2))-1,Number(h.id.slice(2)),10)
function upcoming(h,today=new Date()){
 const d=holidayDate(h,today.getFullYear())
 if(civil(d)<civil(today))d.setFullYear(d.getFullYear()+1)
 return d
}
function weekBefore(d){
 const result=new Date(d)
 result.setDate(result.getDate()-7)
 return result
}
const holidayURL=h=>location.origin+location.pathname+'#holiday-'+h.id
const giftNames=h=>h.ids.map(id=>find(id).name).join(', ')
const giftMessage=h=>'Идеи подарков: '+giftNames(h)+'.\nПодобрать подарок в Gifty AI: '+holidayURL(h)
const agenda=()=>[...holidays].sort((a,b)=>upcoming(a)-upcoming(b))
let viewDate=new Date(),activeHoliday=agenda()[0],calendarStatus=''
const calendarKey=()=>storageKey+'-holidays'
const enabledDates=()=>read(calendarKey(),holidays.map(h=>h.id))
const enabledHolidays=()=>holidays.filter(h=>enabledDates().includes(h.id))
const remindersOn=()=>read(calendarKey()+'-notify',false)
const holidayById=id=>holidays.find(h=>h.id===id)
function monthGrid(){
 const y=viewDate.getFullYear(),m=viewDate.getMonth(),today=civil(new Date())
 const start=new Date(y,m,1),count=new Date(y,m+1,0).getDate()
 const cells=Array.from({length:count},(_,i)=>{
  const d=new Date(y,m,i+1),id=dayId(d)
  const vacation=m===0&&i<8&&i!==6
  const h=vacation?holidays[0]:holidayById(id)
  const label=vacation&&i!==0?'Новогодние каникулы':h?.title
  const attr=civil(d)===today?'aria-current="date"':''
  return h?`<button ${attr} data-action="calDay:${h.id}" class="festive" aria-label="${dayText(d)}, ${label}" title="${label}">${i+1}</button>`:`<span ${attr}>${i+1}</span>`
 })
 return `<article class="month"><div class="month-title"><button aria-label="Предыдущий месяц" data-action="calMonth:-1">‹</button>
 <b>${start.toLocaleDateString('ru-RU',{month:'long',year:'numeric'})}</b>
 <button aria-label="Следующий месяц" data-action="calMonth:1">›</button></div>
 <div class="dates">${['Пн','Вт','Ср','Чт','Пт','Сб','Вс'].map(d=>'<small>'+d+'</small>').join('')}
 ${'<span></span>'.repeat((start.getDay()+6)%7)}${cells.join('')}</div>
 ${m===0?'<p>1–6 и 8 января · Новогодние каникулы<br>7 января · Рождество Христово</p>':''}
 <small>Красным отмечены федеральные праздники без переносов выходных.</small>
 ${row(button('Сегодня','calToday'))}</article>`
}
function calendarPage(){
 const h=activeHoliday,d=upcoming(h),before=weekBefore(d)
 const local=remindersOn(),enabled=enabledDates()
 return ['Календарь праздников',`<div class="calendar-layout"><div>${monthGrid()}
 <article class="cal-controls"><h2>Напомнить за неделю</h2>
 <p>В 10:00 по местному времени. Отметьте нужные праздники в списке.</p>
 ${button(local?'Отключить уведомления':'Включить уведомления','calNotify',local?'':'primary')}
 <small>Уведомления браузера работают при открытом сайте. Если вы пропустили дату, напомним при следующем визите до праздника.</small>
 <h2>Google Календарь</h2>
 <p>Откройте нужный праздник в Google и сохраните событие. Выберите уведомление за 7 дней или добавьте отдельное событие для подбора подарка.</p>
 ${button('Скачать выбранные в .ics','calFile')}
 <small>В файле есть напоминания. После импорта проверьте настройки вашего календаря.</small>
 <p id="cal-status" role="status">${escapeText(calendarStatus)}</p></article></div>
 <div><article class="cal-feature" id="cal-feature">
 <small>${dayText(d)}</small><h2>${h.title}</h2>
 <p>${before<new Date()?'Пора выбирать подарок':'Напоминание · '+dayText(before)}</p>
 ${h.ids.map(id=>{const i=find(id);return `<a class="cal-gift" href="#product-${id}">${photo(i)}<span>${i.name}<small>${i.seller}</small></span><b>${price(i.price)}</b></a>`}).join('')}
 ${row(button('Подобрать подарок','calQuiz:'+h.id,'primary')+'<a class="shop-link" target="_blank" rel="noopener noreferrer" href="'+escapeText(googleLink(h))+'">Добавить в Google Календарь ↗</a>')}
 ${before>new Date()?'<a class="shop-link" target="_blank" rel="noopener noreferrer" href="'+escapeText(googleLink(h,true))+'">Запланировать подбор за неделю · '+dayText(before)+' ↗</a>':''}
 </article>
 <article><h2>Ближайшие праздники</h2>
 ${agenda().map(v=>`<div class="cal-event"><input type="checkbox" aria-label="Напоминать · ${v.title}" data-holiday="${v.id}" ${enabled.includes(v.id)?'checked':''}>
 <button data-action="calDay:${v.id}" aria-pressed="${v.id===h.id}"><small>${dayText(upcoming(v))}</small>${v.title}</button></div>`).join('')}
 <small>Одно напоминание на все новогодние каникулы. Рождество отмечено отдельно.</small></article></div></div>`]
}
function selectHoliday(h){
 activeHoliday=h
 viewDate=upcoming(h)
}
function checkHolidays(){
 if(!authReady||!remindersOn()||!('Notification' in window)||Notification.permission!=='granted')return
 const now=new Date()
 for(const h of enabledHolidays()){
  const d=upcoming(h,now),key=calendarKey()+'-shown-'+h.id
  if(now<weekBefore(d)||civil(now)>=civil(d)||localStorage.getItem(key)===civil(d))continue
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
 const day=compact(reminder?weekBefore(upcoming(h)):upcoming(h))
 return 'https://calendar.google.com/calendar/render?'+new URLSearchParams({
  action:'TEMPLATE',text:reminder?'Через неделю — '+h.title+'. Выбрать подарок':h.title+' · Gifty AI',details:giftMessage(h),
  dates:day+'T100000/'+day+'T103000',recur:'RRULE:FREQ=YEARLY'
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
   'DTSTART:'+day+'T100000','DTEND:'+day+'T103000','RRULE:FREQ=YEARLY',
   'SUMMARY:'+escape(h.title+' · Gifty AI'),'DESCRIPTION:'+escape(giftMessage(h)),'URL:'+holidayURL(h),
   'BEGIN:VALARM','ACTION:DISPLAY','TRIGGER:-P7D','DESCRIPTION:'+escape(h.title+' · '+giftNames(h)),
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
  case 'calToday':viewDate=new Date();activeHoliday=agenda()[0];break
  case 'calDay':{
   activeHoliday=holidayById(value)
   if(viewDate.getMonth()!==upcoming(activeHoliday).getMonth())viewDate=upcoming(activeHoliday)
   render(true)
   $('#cal-feature').scrollIntoView({block:'nearest'})
   return
  }
  case 'calNotify':return toggleReminders()
  case 'calFile':return downloadCalendar()
 }
 render(true)
}
