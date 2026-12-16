// Each clue leads to a different hiding place. Only the host sees the full route.
const hidingPlaces=[
 ['Зеркало','Кто без кисточки рисует тебя каждое утро?','Улыбнись — и тебе улыбнутся в ответ.','Ищи там, где всё меняется местами, а ты остаёшься собой.'],
 ['Диван','На мне сидят рядом, когда смотрят кино.','Загляни между мягкими подушками.','У меня есть спинка, но я не стул. На мне помещается целая компания.'],
 ['Книжная полка','Где живут сказки, пока их никто не читает?','Ищи ряд разноцветных корешков.','Здесь сотни голосов молчат, пока ты не откроешь одну из дверей из бумаги.'],
 ['Холодильник','Откроешь дверцу — и даже летом там зима.','Там молоко и сыр. Проверь дверцу снаружи.','Я тихонько гудю, прячу лето от жары и зажигаю свет, когда меня открывают.'],
 ['Обувная полка','Где отдыхают ботинки после прогулки?','Посмотри рядом с входной дверью.','Здесь путешественники ночуют парами, а утром расходятся с ноги на ногу.'],
 ['Шкаф','В каком домике рубашки висят на плечиках?','Поищи среди вешалок.','Внутри меня целый лес плечиков, но ни одной головы.'],
 ['Обеденный стол','Где собирается вся семья, когда пора обедать?','Вокруг меня стоят стулья.','Каждый вечер вокруг меня встречаются ложки, тарелки и семейные истории.'],
 ['Подушка','На что ты кладёшь голову перед сном?','Ищи под наволочкой или подо мной.','Днём я жду, а ночью собираю сны.'],
 ['Шторы','Что закрывает окно, когда пора спать?','Ищи за тканью у окна, у самого пола.','Утром мы расходимся в стороны, чтобы впустить день.'],
 ['Рюкзак','Кто ездит на спине и носит твои вещи?','Проверь карманы и лямки.','Я путешествую за твоими плечами и храню секреты под молнией.']
]
const questStories=[
 ['Потерянная посылка','Гифти перепутал адреса, и посылка спряталась в доме. Собери все улики!',['Изобрази лупу пальцами и осмотрись.','Назови три предмета одного цвета.','Сделай пять бесшумных шагов.','Придумай себе секретное имя.','Найди вокруг что-нибудь круглое.','Назови предмет, который был здесь вчера.','Произнеси свой пароль шёпотом.']],
 ['Звёздная экспедиция','Корабль Гифти потерял сигнал с планеты подарков. Восстанови маршрут по звёздам!',['Начни обратный отсчёт с пяти.','Придумай название для новой планеты.','Пройди три шага, будто на Луне.','Передай привет с Земли на языке роботов.','Покажи руками орбиту спутника.','Назови цвет далёкой звезды.','Изобрази посадку космического корабля.']],
 ['Наши маленькие истории','Гифти собрал воспоминания в один маршрут. На каждой остановке тебя ждёт маленький вопрос.',['Какой наш день хочется повторить?','Какая песня напоминает тебе о нас?','Что недавно заставило тебя улыбнуться?','Куда бы мы отправились на выходных?','Какая у нас самая смешная фотография?','Какой наш завтрак был самым вкусным?','Какую общую традицию стоит придумать?']]
]
const greetings=['С днём рождения!','С Новым годом!','С годовщиной!','Спасибо за то, что ты рядом!','Пусть этот день станет особенным!']
const questStore=new Map()
function currentQuest(){
 if(!questStore.has(storageKey))questStore.set(storageKey,{mode:'intro',config:{},places:hidingPlaces.map((_,n)=>n),route:[],notes:[]})
 return questStore.get(storageKey)
}
function shuffleQuest(values){
 const copy=[...values]
 for(let n=copy.length-1;n>0;n--){
  const k=Math.floor(Math.random()*(n+1))
  ;[copy[n],copy[k]]=[copy[k],copy[n]]
 }
 return copy
}
function questArt(n){
 if(Number(n)>=3)return `<img class="quest-extra" src="quest-${upcomingQuests[Number(n)-3][3]}.jpg" alt="">`
 return `<span aria-hidden="true" class="quest-art art-${n}"></span>`
}
function questPreview(n){
 const [title,description]=questStories[n]
 return questArt(n)+'<div><h2>'+title+'</h2>'+description+'</div>'
}
function questSetup(game){
 const c={...game.config,story:game.draftStory??game.config.story??'0'}
 const select=(title,key,list)=>`<label>${title}<select name="${key}">${list.map(([id,text])=>`<option value="${id}" ${String(id)===c[key]?'selected':''}>${text}</option>`).join('')}</select></label>`
 const places=hidingPlaces.map(([name],n)=>[n,name])
 return ['Создать квест',`<div id="story-preview">${questPreview(c.story)}</div><form id="quest-form">
 <label>Имя получателя<input name="recipient" maxlength="40" placeholder="Например, Саша" value="${escapeText(c.recipient||'')}"></label>
 <div class="quest-pair">${select('Сюжет','story',questStories.map(([name],n)=>[n,name+(n>=3?' · '+upcomingQuests[n-3][2]+' токенов':'')]))}
 ${select('Повод','occasion',['День рождения','Новый год','Годовщина','В знак благодарности','Просто так'].map((v,n)=>[n,v]))}
 ${select('Длина маршрута','length',[3,5,7].map(n=>[n,n+' '+(n===3?'загадки':'загадок')]))}
 ${select('Сложность','level',[[0,'Простые загадки'],[1,'Нужно подумать']])}</div>
 <fieldset class="quest-places"><legend>Где можно спрятать записки?</legend>
 ${places.map(([n,name])=>`<label><input type="checkbox" name="place" value="${n}" ${game.places.includes(n)?'checked':''}>${name}</label>`).join('')}</fieldset>
 ${select('Где будет сам подарок?','finish',[['auto','Выбрать случайно'],...places])}
 ${extendedAccess()?`<details class="custom-clues"><summary>Свои загадки для тайников</summary>
 <p>Оставьте поле пустым, чтобы использовать загадку Гифти.</p>
 ${places.map(([n,name])=>`<label>${name}<input name="clue${n}" maxlength="240" value="${escapeText(c['clue'+n]||'')}" placeholder="${escapeText(hidingPlaces[n][1])}"></label>`).join('')}</details>`:'<p><a class="shop-link" href="#plans">Свои загадки с расширенным доступом ↗</a></p>'}
 <label>Финальное послание<textarea name="message" maxlength="350" rows="2" placeholder="Что хочется сказать в момент вручения?">${escapeText(c.message||'')}</textarea></label>
 <p role="alert" id="quest-error"></p>
 ${row(submit('Сгенерировать квест')+button('Назад','quest:intro'))}</form>`]
}
function buildQuest(game){
 const c=game.config,story=questStories[c.story]
 const finish=c.finish==='auto'?null:Number(c.finish)
 const pool=game.places.filter(id=>id!==finish)
 const next=()=>shuffleQuest(pool).slice(0,Number(c.length)-(finish===null?0:1)).concat(finish===null?[]:[finish])
 const route=next()
 if(route.join()===game.route.join())[route[0],route[1]]=[route[1],route[0]]
 const tasks=shuffleQuest(story[2])
 const name=c.recipient.trim()
 game.route=route
 game.notes=route.map((id,n)=>[
  n===0?(name?name+', ':'')+story[1]:'',
  tasks[n],(extendedAccess()&&c['clue'+id]?.trim())||hidingPlaces[id][c.level==='1'?3:1]
 ].filter(Boolean).join('\n\n'))
 game.notes.push([name?name+'!':'',greetings[c.occasion],c.message.trim()||'Все загадки разгаданы. Этот подарок для тебя!'].filter(Boolean).join(' '))
 game.mode='plan'
}
async function submitQuest(form){
 const game=currentQuest(),data=new FormData(form)
 const c=Object.fromEntries(data),places=data.getAll('place').map(Number)
 const error=$('#quest-error')
 if(places.length<Number(c.length)){error.textContent='Выберите ещё тайники или сократите маршрут.';return}
 if(c.finish!=='auto'&&!places.includes(Number(c.finish))){error.textContent='Отметьте финальный тайник в списке доступных мест.';return}
 if(Number(c.story)>=3&&!await payForQuest(c.story))return
 delete game.draftStory
 game.config=c
 game.places=places
 buildQuest(game)
 render()
}
function questPlan(g){
 const cards=g.notes.map((note,n)=>{
  const final=n===g.route.length
  const label=final?'Финальная открытка':'Записка '+(n+1)
  const place=n?hidingPlaces[g.route[n-1]][0]:''
  return `<article><h2>${label}</h2><p>${!n?'Вручите лично':final?'Положите вместе с подарком · '+place:'Спрячьте здесь · '+place}</p>
  <textarea aria-label="${label}" rows="5" data-note="${n}" maxlength="700">${escapeText(note)}</textarea>
  ${final?'':'<small>Ответ · '+hidingPlaces[g.route[n]][0]+'</small>'}</article>`
 }).join('')
 return [questStories[g.config.story][0],`<div class="quest-banner">${questArt(g.config.story)}<b>План для организатора</b>
 <p>Спрячьте подарок и открытку в финальном тайнике — <b>${hidingPlaces[g.route.at(-1)][0]}</b>.</p>
 <p>Для игры на телефоне передайте устройство игроку после старта. Для бумажной версии распечатайте и разложите записки по плану.</p></div>
 ${row(button('Играть на телефоне','quest:play','primary')+button('Печать / PDF','quest:print'))}
 <small>Текст можно изменить прямо в записках. Ответы и инструкции на печать не попадут.</small>
 ${cards}
 ${row(button('Изменить настройки','quest:setup')+button('Другой маршрут','quest:again')+button('К сюрпризам','quest:intro'))}
 <div class="quest-paper"></div>`]
}
function questPlayer(g){
 const n=g.step,total=g.route.length
 if(n===total)return ['Подарок найден!',`<span class="quest-art art-3"></span><article class="quest-letter">${escapeText(g.notes[n])}</article>${row(button('К сюрпризам','quest:intro')+button('Сыграть снова','quest:play'))}`]
 const right=g.route[n]
 return [questStories[g.config.story][0],`<b>Загадка ${n+1} из ${total}</b><progress max="${total}" value="${n+1}"></progress>
 <article class="quest-letter">${questArt(g.config.story)}${escapeText(g.notes[n])}</article>
 ${g.solved?`<p>Верно! ${hidingPlaces[right][0]} — ${n===total-1?'там ждёт подарок!':'отправляйся туда за следующей загадкой.'}</p>
 ${button(n===total-1?'Подарок найден':'Я на месте','quest:next','primary')}`:
 '<h2>Куда идти?</h2>'+row(g.answers.map(id=>button(hidingPlaces[id][0],'answer:'+id)).join(''))+
 '<p id="quest-feedback" role="status"></p><details><summary>Нужна подсказка?</summary><p>'+hidingPlaces[right][2]+'</p></details>'}`]
}
async function questAction(action,id){
 const g=currentQuest()
 if(action==='answer'){
  if(id!==g.route[g.step]){$('#quest-feedback').textContent='Попробуй ещё раз или открой подсказку.';return}
  g.solved=true
 }else if(action==='play'||action==='next'){
  g.mode='play'
  g.step=action==='play'?0:g.step+1
  g.solved=false
  const right=g.route[g.step]
  g.answers=shuffleQuest([right,...shuffleQuest(g.places.filter(n=>n!==right)).slice(0,2)])
 }else if(action==='print'){
  window.print()
  return
 }else if(action==='again'){
  if(!confirm('Создать новый маршрут и заменить тексты записок?'))return
  if(Number(g.config.story)>=3&&!await payForQuest(g.config.story))return
  buildQuest(g)
 }else{
  if(action==='intro')delete g.draftStory
  g.mode=action
 }
 render()
}
// The first three stories stay free. A new premium route uses one credit or its listed price.
const upcomingQuests=[
 ['Часы, которые пошли назад','Стрелки бегут вспять. Расшифруйте записки из будущего и узнайте, в какую минуту исчез подарок.',100,'clock'],
 ['Остров двух капитанов','Два капитана меняются ролями и выполняют задания вместе. Найдите сокровище до заката!',200,'island'],
 ['Ключ от лунного замка','Пройдите испытания лунного замка, произнесите заклинание и откройте последнюю дверь.',300,'moon']
]
const premiumTasks=[
 ['Переведи воображаемые стрелки на час назад.','Назови вчерашний день недели.','Сделай три шага назад, глядя под ноги.','Прочитай своё имя задом наперёд.','Покажи час, когда ты просыпаешься.','Вспомни самый смешной момент прошлой недели.','Отсчитай десять секунд без часов.'],
 ['Выберите двух капитанов. Один ищет, другой читает.','Придумайте название кораблю.','Вместе изобразите волну.','Поменяйтесь ролями и приветствуйте команду.','Один капитан показывает направление жестом, второй ищет.','Придумайте общий пиратский пароль.','Сложите ладони домиком и поднимите парус.'],
 ['Выбери символ ключа — звезду или луну.','Придумай волшебное слово для первой двери.','Найди самый светлый предмет вокруг.','Изобрази лунную походку.','Назови три вещи, которые взял бы на Луну.','Загадай желание про себя.','Подними воображаемый ключ и поверни его трижды.']
]
upcomingQuests.forEach(([title,text],i)=>questStories.push([title,text,premiumTasks[i]]))
async function payForQuest(story){
 if(!state.profile){alert('Войдите в профиль, чтобы создать расширенный квест.');return false}
 const [title,,cost,key]=upcomingQuests[Number(story)-3]
 const amount=member().quests?'1 подарочный квест':cost+' токенов'
 return confirm('Создать маршрут «'+title+'»? Будет списано — '+amount+'.')&&await membershipAction('quest',key)
}
function questPreviews(){
 return `<h2 class="upcoming-title">Расширенные сценарии</h2>
 <div class="story-grid">${upcomingQuests.map(([title,text,cost,art],n)=>`
 <div class="quest-preview">
 <div class="preview-art"><img src="quest-${art}.jpg" width="800" height="800" loading="lazy" alt=""><span>Расширенный</span></div>
 <div class="story-copy"><b>${title}</b><span>${text}</span><strong>${cost} токенов</strong>${button(state.profile?(member().quests?'Использовать подарок':'Создать квест'):'Войти',state.profile?'story:'+(n+3):'go:account','primary')}</div>
 </div>`).join('')}</div>`
}
function surprisePage(){
 const g=currentQuest()
 if(g.mode==='setup')return questSetup(g)
 if(g.mode==='plan')return questPlan(g)
 if(g.mode==='play')return questPlayer(g)
 return ['Сюрпризы',`<div class="story-shelf">
 <h2>Какой квест устроим?</h2>
 <p>Выберите историю и спрячьте подарок. Гифти подготовит от 3 до 7 загадок и финальную открытку.</p>
 ${g.route.length?row(button('Мой квест · '+questStories[g.config.story][0],'quest:plan','primary')):''}
 <div class="story-grid">${questStories.slice(0,3).map(([title,text],n)=>`
 <button class="story-choice" data-action="story:${n}">${questArt(n)}
 <span class="story-copy"><b>${title}</b><span>${text}</span><strong>Создать квест →</strong></span></button>`).join('')}</div>
 <p>Готовые загадки бесплатно · Можно играть на телефоне или распечатать записки.</p>
 <small>Квест хранится до обновления страницы.</small>
 ${questPreviews()}</div>`]

}

window.addEventListener('beforeprint',()=>{
 const g=currentQuest()
 if(page()!=='surprise'||g.mode!=='plan'||!$('.quest-paper'))return
  $('.quest-paper').innerHTML=g.notes.map((note,n)=>`<article><b>Gifty AI · ${n===g.route.length?'Финал':'Записка '+(n+1)}</b><p>${escapeText(note)}</p></article>`).join('')
})
