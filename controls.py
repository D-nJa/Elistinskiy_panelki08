import region44
import play43
import key411
import labor
import vault
import tuning
import plates08 as plates
import manage378 as gm
import json,re,time,os,secrets
import garage as g, money as biz, yard, town,elista
# label, internal game command, keyboard to retain after the action
def B(label,cmd,dest=''):return (label,cmd,dest)
menus={
'места':['Соседи|Родник|Клуб','Погода','Больница|Квартира'],
'поездки':['Курьер|Заезд','Карта|АЗС'],
'ещё':['Задания|Награды|Промокод', 'Улицы|Топ|Статистика', 'Помощь|Настройки|Поддержка'],
'меню':['Профиль|Работа|Бонус', 'Жизнь|Транспорт|Деньги', 'Общение|Элиста|Ещё'],
'профиль':['Инвентарь|Гардероб|Гараж', 'Карьера|Репутация|Награды', 'Достижения|VIP|Настройки'],
'репутация':['Путь закон|Путь тень','Поручение|Карта','Улицы|Дело|Откуп','Суд|Профиль'],
'задания':['Работа|Награда','Награды|Поручение','Репутация'],
'награды':['Бонус|Награда','Недельная награда','Задания|Достижения|Промокод'],
'магазин':['Купить еду|Купить воду','Аптека|Инвентарь','Одежда|Телефоны','Питомцы|Кухня'],
'аптека':['Пластырь|Купить аптечку','Лечиться|Магазин'],
'транспорт':['Гараж|Автосалон|Рынок', 'Госномера|Тюнинг|Сервис', 'Такси|Курьер|Заезд'],
'сервис':['Паспорт|АЗС|СТО','Мойка|Парковка|Покраска'],
'покраска':['Сервис'],
'экономика':['Банк|Финансы|Выписка', 'Предприятия|Мои фирмы|Прибыль', 'Базар 08|Бизнес-клуб|Доход'],
'бизнес-клуб':['Доход|Экономика'],
'банк':['Внести в банк|Снять деньги','Перевод|Финансы|Выписка','Вклады|Калькулятор','Экономика'],
'финансы':['Вклады|Калькулятор','Кредит|Погасить','Банк|Выписка|Экономика'],
'жизнь':['Магазин|Инвентарь','Сон|Больница','Недвижимость|Двор'],
'инвентарь':['Есть|Пить|Лечиться','Гардероб|Жизнь'],
'дом':['Купить дом|Квартира|Карта'],
'квартира':['Аренда|Выкупить|Ремонт','Дом|Элиста'],
'двор':['Семья|Семьи','Одежда|Телефоны|Гардероб','Питомцы|Питомец','Развлечения|Коллекция'],
'семья':['Знакомство|Предложение|Подарок','Заявки|Семьи|Почта','Копилка|Вернуть|Обустроить','Расстаться|Развод'],
'элиста':['Карта|Город|Места', 'Кухня|Развлечения|Прогулка', 'Шахматы|Праздник','Пагода|Степь'],
'развлечения':['Рыбалка|Кино','Ресторан|Спортзал','Путешествие|Лотерея','Коллекция'],
'питомец':['Кормить|Гулять|Кличка','Двор'],
'сообщество':['Телефон|Почта|Семья', 'Организация|Банды|Влияние', 'Рефералы|Семьи|Поддержка'],
'организация':['Банда|Банды|Влияние','Создать|Вступить|Выйти','Внести|Развить|Поручение'],
'почта':['Письмо|Заявки|Настройки','Сообщество'],
'настройки':['Графика|Кнопки','Письма да|Письма нет','Почта|Сообщество'],
'рефералы':['Друг|Сообщество'],'поддержка':['Жалоба|Почта'],
'админ':['Жалобы|Ответ|Проверить','Бан|Разбан|Выдать','Уровень|Роль|Назначить VIP','Создать промокод|Событие','Журнал|Состояние','Техработы вкл|Техработы выкл'],
'помощь':['Профиль|Карта|Магазин','Репутация|Задания|Поддержка']}
forms={'промокод':('промо','Код акции'),'жалоба':('жалоба','Текст обращения'),'кличка':('кличка','Имя питомца'),'создать':('создать','Название организации'),'выставить':('выставить','Цена продажи, ₽'),'письмо':('письмо','ID получателя'),'перевод':('перевод','ID получателя'),'друг':('друг','ID друга'),'знакомство':('знакомство','ID игрока'),'подарок':('подарок','ID получателя • букет 100 ₽')}
for op in ('проверить','бан','разбан','выдать','уровень','роль','назначить vip','ответ','событие','создать промокод'):
 forms[op]=({'назначить vip':'вип','создать промокод':'промокод'}.get(op,op),{'ответ':'Номер обращения и ответ','событие':'Длительность в минутах','создать промокод':'Код, сумма и лимит через пробел','бан':'ID и минуты (0 — бессрочно)','выдать':'ID и сумма','уровень':'ID и уровень','роль':'ID и ранг 0–4','назначить vip':'ID и ступень 0–5'}.get(op,'ID игрока'))
amounts={'внести в банк':'вклад','снять деньги':'снять','депозит':'депозит','кредит':'кредит','внести':'внести','копилка':'копилка','вернуть':'вернуть'}
cats='автосалон лада гараж рынок одежда телефоны гардероб питомцы кухня предприятия карта заявки вступить'.split()+['мои фирмы']
parents={'автосалон':'транспорт','лада':'транспорт','гараж':'транспорт','рынок':'транспорт','одежда':'магазин','телефоны':'магазин','гардероб':'магазин','питомцы':'магазин','кухня':'магазин','предприятия':'экономика','мои фирмы':'экономика','карта':'элиста','заявки':'семья','вступить':'организация'}
def rub(v):return f'{v:,}'.replace(',','\u00a0')+' ₽'
def pretty(cmd,ans,q,i,t,r):
 if ans.startswith(('🔒','🔧','Доступ ограничен','Не больше','Нет прав','❓')):return ans
 if cmd=='развлечения':
  icons=['🎣','🎬','🍽','🏋','🧳','🎟'];ls=[f'{icon} {name.capitalize()} — {rub(price) if price else "бесплатно"}' for icon,(name,price) in zip(icons,yard.activities.items())]
  wait=max(0,q('SELECT fun FROM yard WHERE id=?',(i,)).fetchone()[0]-t)
  return '\n'.join(['🎡 Досуг','',*ls,'','Перерыв между занятиями — 5 мин','До +5 ⚡ · ресторан до +30 ⚡','Шанс найти сувенир — 30%','','Лотерея: шанс выиграть 300 ₽ — 10%.','Путешествие меняет район.']+([f'До следующего занятия: {wait//60}:{wait%60:02}'] if wait else []))
 if cmd=='коллекция':return '🎁 Сувениры\n\n'+('\n'.join('• '+x[0] for x in q('SELECT item FROM souvenirs WHERE uid=? ORDER BY item',(i,))) or 'Пока пусто.')
 if cmd=='сервис':return '🔧 Сервис\n\n⛽ Заправка — 62 ₽/л\nРемонт — 120 ₽ за 1%\n🚿 Мойка — 550 ₽\n🅿️ Парковка — 100 ₽/ч\n🎨 Покраска — 25000 ₽'
 if cmd=='магазин':return play43.shop(r['area'])+'\n💵 Наличные: '+rub(r['cash'])+f"\n⚡ {r['energy']}/{100+10*r['home']}"
 if cmd=='квартира':return ans.split('\nАренда 900')[0].replace(' • ремонт','\nРемонт')+'\n\nАренда — 900 ₽/сутки\nВыкуп — 1 450 000 ₽\nРемонт — 25 000 ₽ за уровень'
 if cmd in ('vip','вип'):return ans.split(' • ')[0]+'\n\nК ежедневной награде:\nBronze — 50 ₽\nSilver — 100 ₽\nGold — 150 ₽\nPlatinum — 200 ₽\nDiamond — 250 ₽'
 if cmd=='достижения':return ans.split('. ')[0]+'\n\nРаботяга — 1 смена\nВетеран — 10 смен\nМагнат — 100 000 ₽ наличными'
 if cmd=='финансы':
  interest=r['dep']*max(0,min(30,(t-r['start'])//86400))//1000
  return '\n'.join(['💳 Финансы','', 'Наличные: '+rub(r['cash']),'В банке: '+rub(r['bank']),'','Оборот наличных с версии 3.3','Поступления: '+rub(r['plus']),'Списания: '+rub(r['minus']),'Включая переводы между своими счетами.','','Депозит: '+rub(r['dep']),'Проценты: '+rub(interest),'0,1% за полные сутки, до 30 дней.','','Долг: '+rub(r['debt']),'Лимит кредита: '+rub(min(500000,10000+r['xp']*50)),'Комиссия 10%. Погашение целиком.'])
 if cmd=='влияние':return ans
 if cmd=='организация':return ans.replace(' • уровень ','\nУровень: ').replace(' • казна ','\nКазна: ').replace(' • твоя роль: ','\nРоль: ')
 if cmd in ('профиль','инвентарь','паспорт','карьера','награды','задания','банк','питомец','репутация','статистика','семья','погода'):
  if cmd=='инвентарь':return ans.replace(' • ','\n').replace('\n№',' • №',1)
  if cmd=='профиль':return ans
  if cmd=='семья':return ans.replace(' • бюджет','\nБюджет').replace(' • жильё','\nЖильё').replace(' • получено','\nПолучено')
  if cmd=='паспорт':return ans.replace(' • владелец','\n👤 владелец').replace(' • ','\n')
  if cmd=='погода':return ans
  if cmd=='задания':ans=ans.replace(' • награда ', '\nНаграда: ')
  if cmd=='карьера':ans=ans.replace('. Повышение','\nПовышение')
  return ans.replace(' • ','\n')
 if cmd in ('помощь','регистрация'):return '🏢 Элистинские панельки\n\nРабота — деньги и опыт.\n100 опыта — новый уровень.\nПоручения — репутация или авторитет.'
 if cmd in yard.activities:return ans.replace(' • ','\n').replace('. Сувенир:', '.\nСувенир:').replace('. Выигрыш:', '.\nВыигрыш:').replace('. Район:', '.\nРайон:')
 return ans

def arrange(data):
 out=[];seen=set()
 for row in data:
  line=[]
  for item in row:
   label,cmd,_=item if isinstance(item,tuple) else B(item,item.lower())
   if cmd=='лада' or label.lower() in seen:continue
   seen.add(label.lower())
   if line and (len(line)>=3 or (len(line)==2 and max([len(label)]+[len(x[0] if isinstance(x,tuple) else x) for x in line])>11) or len(label)>17 or len(line[0][0] if isinstance(line[0],tuple) else line[0])>17):out.append(line);line=[]
   line.append(item)
  if line:out.append(line)
 return out

def rows(items,n=2):return [items[k:k+n] for k in range(0,len(items),n)]
def kb(data,art=False):
 token=secrets.token_hex(5);buttons=[];mapping={}
 for row in data:
  line=[]
  for entry in row:
   label,cmd,dest=entry if isinstance(entry,tuple) else B(entry,entry.lower());key=token+str(len(mapping))
   label,color=key411.paint(label,art);mapping[key]=[label.lower(),cmd,dest]
   line.append({'action':{'type':'text','label':label,'payload':'{\"ui\":\"'+key+'\"}'},'color':color})
  if line:buttons.append(line)
 return json.dumps(dict(one_time=False,inline=False,buttons=buttons),ensure_ascii=False,separators=(',',':')),mapping

def catalog(q,i,cat,t,market=None):
 if cat in ('автосалон','лада','гараж'):
  own={x[0] for x in q('SELECT model FROM garage WHERE owner=?',(i,))}
  tags=dict(q('SELECT m,code FROM reg08 JOIN cars ON vin=plate WHERE owner=?',(i,)))
  return [(j,g.models[j],(plates.fmt(tags[j])+' • ' if j in tags else '')+f'{g.prices[j]} ₽ • +{g.bonus[j]} ₽/смену'+(' • в гараже' if j in own else ''),('выбрать ' if j in own else 'купить авто ')+str(j)) for j in (sorted(own) if cat=='гараж' else market if cat=='автосалон' and market is not None else range(1,15 if cat=='лада' else len(g.models)))]
 if cat in ('одежда','телефоны','гардероб'):
  own=dict(q('SELECT item,worn FROM outfits WHERE uid=?',(i,)))
  return [(j+1,yard.items[j],f'{yard.prices[j]} ₽'+(' • выбрано' if own.get(j) else ' • куплено' if j in own else ''),('надеть ' if j in own else 'купить вещь ')+str(j+1)) for j in (sorted(own) if cat=='гардероб' else range(11) if cat=='одежда' else range(11,len(yard.items)))]
 if cat in ('предприятия','мои фирмы'):
  own={x[0] for x in q('SELECT k FROM firms WHERE uid=?',(i,))}
  return [(j+1,biz.names[j],f'{biz.cost[j]} ₽ • {biz.rate[j]} ₽/ч'+(' • открыто' if j in own else ''),'прибыль' if j in own else 'открыть '+str(j+1)) for j in range(10) if cat=='предприятия' or j in own]
 if cat=='рынок':return [(n,f'№{n} {g.models[m]}',f'{plates.fmt(code)} • {p} ₽ • {km} км • {h}% • {f} л'+tuning.details(q.__self__,vin),('снять лот ' if owner==i else 'купить лот ')+str(n)) for n,m,p,km,h,f,owner,code,vin in q('SELECT id,m,price,km,hp,fuel,owner,code,vin FROM lots JOIN cars USING(plate) JOIN reg08 ON vin=plate '+(market[0] if market else 'ORDER BY id DESC'),market[1] if market else ())]
 if cat=='кухня':return [(j,x,f'{p} ₽ • энергия +{max(1,(a+b)//5)}',f'заказать {j}') for j,(x,p,a,b) in enumerate(elista.food,1)]
 if cat=='питомцы':return [(j,x,'300 ₽',f'взять {j}') for j,x in enumerate(yard.pets,1)]
 if cat=='карта':return [(j,x,town.services[j-1],f'идти {j}') for j,x in enumerate(town.areas,1)]
 if cat=='заявки':return [(j,f'#{num} • {kind}','Входящая заявка',f'принять {j}') for j,kind,num in q('SELECT src,kind,num FROM invites JOIN residents ON uid=src WHERE dst=? AND expires>?',(i,t))]
 if cat=='вступить':return [(j,x,f'Участников: {n}','вступить '+x) for j,x,n in q("SELECT min(id),crew,count(*) FROM life WHERE crew!='' GROUP BY crew ORDER BY crew")]
 return []

def neat(cmd,ans):
 if cmd in ('начать','старт'):return '🏢 Элистинские панельки\nДобро пожаловать в Элисту! За окном шумит двор, а за последними домами начинается степь.'
 if cmd=='организация':ans='\n'.join(ans.splitlines()[:2])
 if cmd in ('банк','репутация','семья','погода'):ans=ans.split('\n')[0]
 if cmd=='квартира':ans='\n'.join(ans.splitlines()[:2])+'\nАренда 900 ₽/сутки • выкуп 1 450 000 ₽ • ремонт 25 000 ₽'
 if ans.startswith('Сначала сними лот'):return 'Машина выставлена на продажу.'
 if ans.startswith('Пример:'):return 'Некорректные данные.'
 if ans.startswith('Проверь условия: Питомцы'):return 'Уже есть питомец или недостаточно денег.'
 if ans.startswith('Проверь статус: Семья'):return 'Семейный статус не подходит.'
 if ans.startswith('Выбери автомобиль'):return 'Нет активной машины.'
 if ans.startswith('Элитное жильё'):return 'Нужен другой район.'
 if cmd=='поручение':ans=ans.split(' →')[0]
 if cmd=='развлечения':return ans
 if cmd=='соседи':return {'Баир':'Баир: «В Сити-Чесс ищут соперника».','Саяна':'Саяна: «В парке сегодня хорошо гулять».','Эрдни':'Эрдни: «По выходным на площади ярмарка!»'}.get(ans.split(':')[0],ans)
 if cmd=='рефералы':ans=ans.split(' До первой')[0]+' Бонус за три смены друга — по 300 ₽.'
 if cmd=='настройки':ans=ans.split(' Переключить')[0]
 if cmd=='почта':ans=ans.replace(' • Письмо ID текст','');ans=re.sub(r' • Принять \d+ / Отклонить \d+','',ans)
 if cmd=='банда' and ans.startswith('Создать имя'):return 'Вы не состоите в организации.'
 if cmd=='организация' and ans.startswith('Создать название'):return 'Вы не состоите в организации.'
 if cmd=='поддержка':return 'Обращения и ответы администрации'
 if cmd=='питомец' and 'выбери' in ans:return 'У вас пока нет питомца.'
 if cmd=='админ':ans=ans.split('\n')[0]
 if cmd in ('помощь','регистрация'):return '🏢 Элистинские панельки • Справочная\nРабота приносит деньги и опыт. Уровень растёт каждые 100 опыта. За поручения растёт репутация или авторитет.'
 if cmd in ('карта','магазин'):return ans
 ans=re.sub(r'\. Команда:.*| → Идти .*|\. Выбрать \d+|\. Напиши .*|\. См\. Финансы\.|\. Иди к роднику:.*','.',ans)
 ans=re.sub('Сначала: Идти [0-9]+','Нужен другой район.',ans)
 return {'Команда не найдена.':'Действие недоступно.', 'Сначала купи клуб: Бизнес.':'Клуб пока не куплен.','Идти 1 → Больница':'Нужно лечение.','Проверь команду «Поручение».':'Поручение не выполнено.','Сначала собери доход: Прибыль.':'Есть несобранная прибыль.','Нужна организация.':'Вы не состоите в организации.'}.get(ans,ans)

def dispatch(c,i,text,payload,t,game,raw=None):
 q=c.execute

 prev=q('SELECT state FROM vk_controls WHERE uid=?',(i,)).fetchone();state=json.loads(prev[0]) if prev else {};current=state.get('screen','меню');mapping=state.get('buttons',{})
 trail=state.get('trail',[])
 emoji=state.get('emoji',True)
 full415=False
 def finish(answer,buttons,screen,prompt=''):
  nonlocal trail
  if screen=='админ' and gm.role(c,i)>=3 and any('Жалобы' in row for row in buttons):buttons.insert(1,[B('Установить номер','@reg admin'),B('Жильё','@flat admin')])
  if screen=='админ' and gm.role(c,i)>=3:
   for row in buttons:
    if row==['Бан','Разбан']:row.append(B('Базар','@bz mod 0'))
  if screen=='меню' and not prompt:
   trail=[]
   if len(buttons)==3:buttons=buttons+[['Улицы','Топ',B('Опции','настройки')],[B('Зима','@snow home'),B('Газета 08','@snow news')]]
   if gm.role(c,i)>0 and ['Админ'] not in buttons:buttons.append(['Админ'])
  elif screen!=current:
   if screen in trail:trail=trail[:trail.index(screen)]
   elif current!='меню' and current in menus:trail=(trail+[current])[-5:]
  if screen in cats and not prompt:
   parent=trail[-1] if trail else parents[screen]
   for row in buttons:
    for idx,x in enumerate(row):
     if isinstance(x,tuple) and x[0]=='Назад' and x[1]==parents[screen]:row[idx]=B('Назад',parent)
  elif screen!='меню' and trail and not prompt and buttons and buttons[-1]==['Меню'] and not any(isinstance(x,tuple) and x[0]=='Назад' for row in buttons for x in row):
   parent=trail[-1]
   buttons=[[x for x in row if not (isinstance(x,str) and x.lower()==parent)] for row in buttons]
   buttons[-1]=[B('Назад',parent),'Меню']

  if screen in cats and not prompt:
   targets={x[1] for row in buttons for x in row if isinstance(x,tuple) and x[0]=='Назад'}
   buttons=[[x for x in row if not (isinstance(x,str) and x.lower() in targets)] for row in buttons]
  if screen=='жизнь' and not prompt:
   buttons=[[B('Двор','двор') if x=='Двор' else x for x in row] for row in buttons]
  buttons=[[B('Деньги','экономика') if x=='Экономика' else B('Общение','сообщество') if x=='Сообщество' else x for x in row] for row in buttons]
  if screen=='транспорт' and cmd=='транспорт' and not prompt:buttons=[[B('Автопарк','@motor home'),B('Сервис+','@motor service')]]+buttons
  grid=key411.layout(arrange(buttons))
  if cmd=='профиль' and answer.startswith('🏢') and len(grid)<10:
   grid.insert(0,[B('Кратко','профиль') if full415 else B('Подробнее','@full415')])
  keyboard,links=kb(grid,emoji)
  if any(v[1].startswith('@cat ') and v[1].split(' ',3)[2]!='0' and (v[1].split(' ',3)[3] in ('гараж','автосалон') or v[1].split(' ',3)[3].startswith('brand:')) for v in links.values()) or any(v[1]=='@cars view 0' for v in links.values()):
   keyboard=json.dumps(dict(json.loads(keyboard),one_time=True),ensure_ascii=False,separators=(',',':'))
  q('INSERT OR REPLACE INTO vk_controls VALUES(?,?)',(i,json.dumps(dict(emoji=emoji,screen=screen,buttons=links,prompt=prompt,trail=trail),ensure_ascii=False,separators=(',',':'))));return cmd,answer,keyboard
 try:payload=json.loads(payload) if isinstance(payload,str) else payload
 except ValueError:payload=None
 key=payload.get('ui') if isinstance(payload,dict) else None
 selected=mapping.get(str(key)) if key else next((x for x in mapping.values() if x[0]==text),None)
 cmd=text;dest='';prompt=state.get('prompt');hint='';custom=False
 if key and (not selected or selected[0]!=text):return finish('Меню обновлено.',[x.split('|') for x in menus['меню']],'меню')
 # direct441: accept a quote only on an active deposit plan or its amount prompt.
 if not selected and current=='банк' and text and text[0] in '0123456789+−-':
  direct441=prompt or next((x[1].replace('@bank input ','@bank sum ',1) for x in mapping.values() if re.fullmatch(r'@bank input [0-6]',x[1])), '')
  if re.fullmatch(r'@bank sum [0-6]',direct441):
   m441=re.fullmatch(r'([0-9]{1,10}|[0-9]{1,3}(?:[ .][0-9]{3}){1,3})\s*₽?',text)
   amount441=re.sub(r'[ .]','',m441[1]) if m441 else ''
   if not amount441 or len(amount441)>10 or int(amount441)==0:
    return finish('Сумма в целых рублях: 50000 или 50 000.',[['Отмена','Меню']],'банк',direct441)
   prompt=direct441;text=amount441
 if selected:_,cmd,dest=selected;custom=True
 elif prompt and text not in ('отмена','меню','начать','старт'):
  custom=True;dest=current
  if prompt in ('перевод','письмо'):
   if not re.fullmatch(r'#?\d{1,12}',text):return finish('Некорректный ID.',[['Отмена','Меню']],current,prompt)
   return finish('Сумма, ₽' if prompt=='перевод' else 'Текст письма',[['Отмена','Меню']],current,prompt+' '+text)
  cmd=prompt+' '+text
 elif cmd.startswith('@'):cmd='меню'
 elif cmd in ('перевод','знакомство','письмо','кличка','жалоба','создать','внести','депозит','кредит','выставить'):custom=True
 if cmd=='отмена' and prompt:cmd=current
 if cmd=='@full415' and selected:full415=True;cmd='профиль';dest='профиль'
 if cmd=='купить авто':cmd='автосалон'
 if cmd in ('авто','лада'):cmd='автосалон'
 if cmd in ('общение','деньги','еще'):cmd={'общение':'сообщество','деньги':'экономика','еще':'ещё'}[cmd]
 if cmd=='город':cmd='@live home'
 if cmd in ('начать','старт','меню'):dest='меню'
 # Refresh needs and enforce account restrictions through the existing engine.
 import bank42
 bank42.settle(c,i,t)
 vault.settle(c,t)
 def info():return q('SELECT * FROM players JOIN life USING(id) JOIN residents ON players.id=residents.uid JOIN ledger ON players.id=ledger.uid JOIN member ON players.id=member.id WHERE players.id=?',(i,)).fetchone()
 import core401
 r=core401.quick(c,i,t,'карточка' if cmd=='профиль' else cmd)
 if r is not None and cmd=='профиль':
  import social,panel
  tag='Магнат' if r['cash']>=100000 else 'Ветеран' if r['shifts']>=10 else 'Работяга' if r['shifts'] else 'Новичок'
  rank=5 if i==int(os.getenv('CITY_OWNER') or 0) else r['role']
  check=panel.profile(c,i,t,f"{social.roles[rank]} • VIP {social.vips[r['vip']]}",tag)
 if r is None:
  token=labor.quick.set(cmd!='профиль')
  try:check=game('профиль')
  finally:labor.quick.reset(token)
  if check.startswith(('🔧','Доступ ограничен')) and cmd not in ('почта','жалоба','поддержка','техработы выкл') and not cmd.startswith('жалоба '):return finish(check,[['Поддержка','Почта'],['Меню']],'поддержка')
  r=info()
 if r is None:return finish(game(cmd) if cmd in ('поддержка','почта','техработы выкл') else check,[['Поддержка','Почта'],['Меню']],'поддержка')
 admin=i==int(os.getenv('CITY_OWNER') or 0) or r['role']>0
 if r['area']==14 and (cmd in ('купить дом','@ask купить дом','выкупить','@ask выкупить','бизнес','@ask бизнес') or cmd.startswith('открыть ')):
  return finish(region44.NOTICE,[['Ферма','Карта'],['Меню']],'элиста')
 if cmd=='влияние':return finish(biz.influence44(c),[['Организация','Карта'],['Меню']],'организация')
 if cmd in ('пагода','степь'):
  cmd='@zone go '+('15' if cmd=='пагода' else '14');selected=True
 if cmd=='@walk44' and selected:cmd='степь'
 if cmd=='администрация':
  if r['area']!=15:return finish('🏛 Администрация · Пагода',[[region44.B('В центр','go 15')],['Карта','Меню']],'элиста')
  cmd='@live hall'
 if cmd in ('карта','ферма','предприятия') or cmd.startswith('@zone '):
  action={'карта':'map','ферма':'farm','предприятия':'biz 0'}.get(cmd,cmd[6:])
  return region44.mapui(c,i,t,r,action,finish,bool(selected),game)
 if cmd.startswith('идти ') and cmd[5:] in [str(n) for n in range(1,len(town.areas)+1)]:return region44.mapui(c,i,t,r,'go '+cmd[5:],finish,True,game)
 if cmd=='кнопки' or selected and cmd in ('@icons yes','@icons no'):
  if cmd.startswith('@icons '):emoji=cmd.endswith('yes')
  return finish('Кнопки: '+('с эмодзи' if emoji else 'без эмодзи'),[[B('С эмодзи','@icons yes'),B('Без эмодзи','@icons no')],['Настройки','Меню']],'настройки')
 if cmd.startswith('@dash ') and selected:return play43.admin(c,i,t,cmd[6:],finish,True)
 if cmd in ('вклады','депозит','забрать депозит','калькулятор','мои вклады') or cmd.startswith(('@bank ','депозит ')):
  if r['jail']>t:return finish('🔒 Дождись освобождения.',[['Меню']],'меню')
  sub=cmd[6:] if cmd.startswith('@bank ') else {'калькулятор':'pick','мои вклады':'mine','забрать депозит':'mine'}.get(cmd,'home')
  return bank42.ui(c,i,t,r,sub,finish,bool(selected))
 if cmd in ('банк','финансы'):
  if r['jail']>t:return finish('🔒 Дождись освобождения.',[['Меню']],'меню')
  cnt,total=q('SELECT count(*),coalesce(sum(bal),0) FROM dep42 WHERE uid=?',(i,)).fetchone()
  msg='🏦 Панель Банк\n💵 Наличные: '+rub(r['cash'])+'\n💳 Счёт: '+rub(r['bank'])+f'\n💰 Вклады ({cnt}/3): '+rub(total)+'\n📉 Долг: '+rub(r['debt'])
  if cmd=='финансы':msg+='\nЛимит кредита: '+rub(min(500000,10000+r['xp']*50))+'\nКомиссия 10% · погашение целиком\nПоступления: '+rub(r['plus'])+'\nСписания: '+rub(r['minus'])
  return finish(msg,[['Внести в банк','Снять деньги'],['Перевод','Выписка'],[B('💰 Вклады','вклады'),B('🧮 Расчёт','калькулятор')],['Кредит','Погасить'],['Финансы' if cmd=='банк' else 'Банк','Деньги'],['Меню']],cmd)
 if cmd.startswith('@live '):
  import live394
  return live394.ui(c,i,t,r,cmd[6:],finish,bool(selected),(text if raw is None else raw).strip())
 if cmd in ('графика','@art on','@art off'):
  import visual
  if selected and cmd.startswith('@art '):q('INSERT OR REPLACE INTO look3921 VALUES(?,?)',(i,int(cmd.endswith('on'))))
  return finish('Оформление: '+('с картинками' if visual.enabled(c,i) else 'только текст'),[[B('С картинками','@art on'),B('Только текст','@art off')],['Настройки','Меню']],'настройки')
 if cmd in ('автопарк','сервис+','моя машина') or cmd.startswith('@motor ') and (selected or prompt=='@motor find'):
  import motor520
  route={'автопарк':'home','сервис+':'service','моя машина':'active'}.get(cmd,cmd[7:]);parts=route.split()
  if parts[0] in ('card','fav'):cmd='@car513 '+parts[1]
  if parts[0]=='active' and r['car']>100:cmd='@car513 '+str(r['car']-100)
  return motor520.ui(c,i,t,r,route,finish)
 import seasons530
 if seasons530.g.owner(i):
  if text=='сезоны' and not selected:cmd='@winterart home';return seasons530.ui(c,i,t,'home',finish)
  if selected and cmd.startswith('@winterart '):return seasons530.ui(c,i,t,cmd.split(' ',1)[1],finish)
  if not selected and prompt and prompt.startswith('@winterart input ') and cmd.startswith(prompt+' '):
   cmd=prompt;return seasons530.ui(c,i,t,prompt.split(' ',1)[1],finish)
 import cars522
 if cars522.g.owner(i):
  if selected and cmd.startswith('@cars '):return cars522.ui(c,i,t,cmd[6:],finish,raw or '')
  if not selected and prompt and prompt.startswith('@cars ') and cmd.startswith(prompt+' '):return cars522.ui(c,i,t,prompt[6:],finish,raw or '')
  if cmd=='фото авто':return cars522.ui(c,i,t,'home',finish,'')
 import album513
 if album513.g.owner(i) and (cmd=='импорт' or cmd.startswith('@batch ') and (selected or prompt=='@batch input')):
  return album513.ui(c,i,t,'home' if cmd=='импорт' else cmd[7:],finish,raw or '')
 import gallery511
 if gallery511.owner(i) and (cmd=='галерея' or cmd.startswith('@gallery ') and (selected or prompt and prompt.startswith('@gallery input '))):
  return gallery511.ui(c,i,t,'list 0' if cmd=='галерея' else cmd[9:],finish,raw)
 import winter510
 if (selected and cmd.startswith('@snow ')) or cmd in ('зима','газета','газета 08','зимняя элиста','опции'):
  if cmd=='опции':cmd='настройки'
  else:return winter510.city(c,i,t,cmd[6:] if cmd.startswith('@snow ') else 'news' if cmd.startswith('газета') else 'home',finish)
 import city500
 if gm.role(c,i)>0 and (cmd=='админ' or (cmd.startswith('@desk ') and selected)):
  return city500.admin(c,i,t,cmd[6:],finish)
 if cmd in ('тени','тени элисты') or (cmd.startswith('@city ') and selected):
  return city500.story(c,i,t,r,cmd[6:] if selected and cmd.startswith('@city ') else 'home',finish)
 if cmd=='улицы' or cmd.startswith('@street '):
  import streets
  return streets.ui(c,i,t,r,cmd[8:] if cmd.startswith('@street ') else 'home',finish,bool(selected),(text if raw is None else raw).strip())
 if cmd in ('базар','базар 08') or cmd.startswith('@bz '):
  import bazar
  return bazar.ui(c,i,t,r,cmd[4:] if cmd.startswith('@bz ') else 'home',finish,bool(selected),(text if raw is None else raw).strip())
 if cmd=='телефон' or cmd.startswith('@sim '):
  import phone
  return phone.ui(c,i,t,r,cmd[5:] if cmd.startswith('@sim ') else 'home',finish,bool(selected),(text if raw is None else raw).strip())
 if cmd=='@job work' and selected:
  result=game('работа');balance=q('SELECT cash FROM players WHERE id=?',(i,)).fetchone()[0];diff=balance-r['cash']
  if diff>0:result+=f'\n💵 Получено за смену: {diff} ₽\nБаланс: {balance} ₽'
  if result.startswith('❤️ Нужно лечение'):return finish(result,[['Больница','Аптека'],['Работа','Меню']],'жизнь')
  cmd='работа';return finish(result,[[B('На смену','@job work'),'Карьера'],['Задания','Профиль'],['Меню']],'профиль')
 if cmd in ('карьера','работа','профессии','характеристики','автошкола') or cmd.startswith('@job '):
  action=cmd[5:] if cmd.startswith('@job ') else {'профессии':'jobs','характеристики':'stats','автошкола':'drive'}.get(cmd,'home')
  return labor.ui(c,i,t,r,action,finish,bool(selected))
 if cmd=='тюнинг' or cmd.startswith('@tune '):return tuning.ui(c,i,t,r,cmd[6:] if cmd.startswith('@tune ') else 'home',finish,bool(selected))
 if cmd=='недвижимость' or cmd.startswith('@flat '):
  import estate
  return estate.ui(c,i,t,r,cmd[6:] if cmd.startswith('@flat ') else 'home',finish,bool(selected))
 if cmd in ('госномера','номера','госномер') or cmd.startswith('@box '):return vault.ui(c,i,t,r,cmd[5:] if cmd.startswith('@box ') else 'home',finish,bool(selected))
 if cmd.startswith('@reg '):
  return plates.ui(c,i,t,r,cmd[5:] if cmd.startswith('@reg ') else 'home',finish,bool(selected))
 if cmd=='дело' and current=='меню' and selected:
  return finish('Меню обновлено.',[row.split('|') for row in menus['меню']],'меню')
 if cmd.startswith('@mgr '):
  return gm.wizard(c,i,t,cmd[5:],finish,typed=not bool(selected))
 if cmd=='промокод' or cmd=='промо':
  return finish('🎟 Код акции',[['Отмена','Меню']],current,'промо')
 if cmd.startswith('промо '):
  if len(cmd.split())!=2:return finish('Некорректный код.',[['Отмена','Меню']],current,'промо')
  result=game(cmd)
  return finish(result,[['Промокод','Награды'],['Меню']],'награды')
 if cmd in forms and (custom or cmd not in ('промокод',)):
  prefix,title=forms[cmd];return finish(title,[['Отмена','Меню']],current,prefix)
 if cmd.startswith('@input '):return finish('Сумма, ₽',[['Отмена','Меню']],current,cmd[7:])
 if cmd in amounts:
  op=amounts[cmd];return finish('Сумма, ₽',rows([B(f'{x} ₽',f'{op} {x}',current) for x in [1000,5000,10000,50000,100000,500000]])+[[B('Другая сумма','@input '+op),B('Назад',current)],['Меню']],current)
 if cmd.startswith('@wear ') and selected:
  n=int(cmd.split()[1]);return finish(yard.items[n-1]+' · '+rub(yard.prices[n-1]),[[B('Подтвердить',f'купить вещь {n}',current),B('Отмена',current)],['Меню']],current)
 if cmd.startswith('@transfer450 ') and selected:
  _,who,amount=cmd.split();cmd=f'перевод {who} {amount}'
 elif cmd.startswith('перевод '):
  z=cmd.split();back=[['Банк','Меню']]
  if len(z)!=3 or not re.fullmatch(r'#?[0-9]{1,12}',z[1]) or not re.fullmatch(r'[0-9]{1,12}',z[2]) or not int(z[2]):return finish('Пример: Перевод #2 500. Без # указывается ID ВК.',back,current)
  col='num' if z[1].startswith('#') else 'uid';to=q('SELECT uid,num FROM residents WHERE '+col+'=?',(int(z[1].lstrip('#')),)).fetchone()
  if not to or to[0]==i:return finish('Нужен другой игрок. Для игрового номера укажи # перед числом.',back,current)
  v=int(z[2]);who,num=to
  if v>r['bank']:return finish('Недостаточно денег на счёте.',back,current)
  return finish(f'🏦 Перевод со счёта\nПолучатель: #{num} · VK {who}\nСумма: {rub(v)}\nОстанется: {rub(r["bank"]-v)}',[[B('Подтвердить',f'@transfer450 {who} {v}',current),B('Отмена','банк')],['Меню']],current)
 if cmd=='версия':
  from release450 import VERSION
  return finish('🏙 Элистинские панельки · '+VERSION+'\nАвтомобильная Элиста · Автопарк и Сервис+',[['Меню']],'ещё')
 if not selected and cmd.startswith('продать авто '):cmd='@ask '+cmd
 if cmd.startswith('@ask '):
  real=cmd[5:]
  if real.startswith('продать авто '):
   v=real.split()
   if len(v)!=3 or v[2] not in map(str,range(1,len(g.models))):return finish('Укажи номер модели из гаража.',[['Гараж','Меню']],current)
   n=int(v[2]);return finish('🚘 Продать '+g.label(n)+' за '+rub(g.prices[n]*7//10)+'?',[[B('Подтвердить',real,current),B('Отмена','гараж')],['Меню']],current)
  if real=='выкупить':return finish('Покупка квартиры • 1 450 000 ₽',[[B('Подтвердить',real,current),B('Отмена',current)],['Меню']],current)
  if real in ('купить дом','бизнес'):
   price=350000*(r['home']+1)**2 if real=='купить дом' else 150000*(r['shop']+1)
   if price<10000:return finish(f'Стоимость: {price} ₽',[[B('Подтвердить',real,current),B('Отмена',current)],['Меню']],current)
   cmd=real;dest=current
  else:
   description='Продажа автомобиля' if real.startswith('продать авто') else 'Продажа предприятия' if real.startswith('продать фирму') else 'Выход из организации' if real=='выйти' else 'Расторжение отношений';return finish(description+' • подтвердить?',[ [B('Подтвердить',real,current),B('Отмена',current)],['Меню']],current)
 extra527=None
 if selected and cmd.startswith('@panel527 '):
  _,extra527,cmd=cmd.split(' ',2)
 brand=None
 if cmd=='марки' or cmd.startswith('@brands528 '):
  names=sorted(brand_ids44);last=max(0,(len(names)-1)//6);p=min(last,int(cmd.split()[1]) if cmd.startswith('@') else 0);cmd='@brands528 '+str(p)
  nav=([B('◀ Ранее',f'@brands528 {p-1}')] if p else [])+([B('Далее ▶',f'@brands528 {p+1}')] if p<last else [])
  return finish(f'🚘 Марки · {p+1}/{last+1}',rows([B(x,'@brand '+x) for x in names[p*6:p*6+6]],2)+([nav] if nav else [])+[[B('Все модели','@all528'),'Меню']],'автосалон')
 if cmd in ('все модели','@all528','автосалон'):cmd='@cat 0 1 автосалон'
 if cmd.startswith('@brand '):
  brand=cmd[7:];cmd=f'@cat 0 {brand_ids44[brand][0]} brand:{brand}'
 if cmd=='@garage528':
  first=q('select model from garage where owner=? order by model limit 1',(i,)).fetchone()
  if not first:return finish('🔑 В гараже пока нет машин.',[[B('В автосалон','@all528'),'Меню']],'гараж')
  cmd=f'@cat 0 {first[0]} гараж'
 page=0;pick=None
 if cmd.startswith('@cat '):
  _,page,pick,cmd=cmd.split(' ',3);page=int(page);pick=int(pick) or None
 if cmd.startswith('brand:'):brand=cmd[6:];cmd='автосалон'
 if cmd=='питомцы' and q('SELECT 1 FROM yard WHERE id=? AND pet>0',(i,)).fetchone():cmd='питомец';dest='питомец'
 if cmd in cats:
  cat=cmd;key381=cat
  if cat=='автосалон':
   ids=brand_ids44.get(brand,()) if brand else range(1,len(g.models));last=max(0,(len(ids)-1)//6);page=min(page,last);key381='brand:'+brand if brand else cat
   subset=[pick] if pick and pick in ids else ids[page*6:page*6+6]
   data=part=catalog(q,i,cat,t,subset)
  elif cat=='рынок':
   last=max(0,(q('SELECT count(*) FROM lots').fetchone()[0]-1)//6);page=min(last,page)
   data=catalog(q,i,cat,t,('WHERE id=?',(pick,))) if pick else []
   part=[] if data else catalog(q,i,cat,t,('ORDER BY id DESC LIMIT 6 OFFSET ?',(page*6,)))
  else:
   data=catalog(q,i,cat,t)
   if brand:
    data=[x for x in data if brand381(x[0])==brand];key381='brand:'+brand
   last=max(0,(len(data)-1)//6);page=min(last,page);part=data[page*6:page*6+6]
  back=f'@cat {page} 0 {key381}'
  if pick:
   item=next((x for x in data if x[0]==pick),None)
   if item:
    n,name,detail,action=item;verb='Купить'
    if action.startswith('выбрать'):verb='Выбрать'
    if action.startswith('надеть'):verb='Надеть' if n<=11 else 'Использовать'
    if action.startswith('снять'):verb='Снять лот'
    if action=='прибыль':verb='Получить прибыль'
    if cat=='заявки':verb='Принять'
    if cat=='вступить':verb='Вступить'
    if cat=='питомцы':verb='Забрать за 300 ₽'
    if action.startswith('купить вещь ') and yard.prices[n-1]>=10000:action='@wear '+str(n)
    buttons=[[B(verb,action,cat)]]
    if cat=='гараж':ids=[x[0] for x in data]
    if cat in ('автосалон','гараж') and len(ids)>1:
     pos=ids.index(n);name+=f' · {pos+1}/{len(ids)}'
     def arrow526(label,offset):
      index=(pos+offset)%len(ids)
      return B(label,f'@cat {index//6} {ids[index]} {key381}')
     buttons.insert(0,[arrow526('◀ Пред.',-1),arrow526('След. ▶',1)])
    if cat=='автосалон':
     import motor520 as m527
     route527=f'@cat {page} {n} {key381}'
     if extra527=='add':q('insert or ignore into fav520(uid,m) values(?,?)',(i,n))
     if extra527=='remove':q('delete from fav520 where uid=? and m=?',(i,n))
     star=q('select 1 from fav520 where uid=? and m=?',(i,n)).fetchone()
     def panel527(x,y):return B(x,'@panel527 '+y+' '+route527)
     buttons.append([panel527('★ Убрать','remove') if star else panel527('☆ В избранное','add'),panel527('Кратко','short') if extra527=='spec' else panel527('Характеристики','spec')])
     if extra527=='spec':detail+='\n'+m527.groups[m527.country(n)]+'\n'+(m527.specs(n).strip() or 'Заводские данные не указаны.')
    if cat=='гараж':
     v527=q('select * from cars where owner=? and m=?',(i,n)).fetchone()
     if v527:
      detail=plates.display(c,v527['plate'])+f"\n⛽ {v527['fuel']}/50 л · состояние {v527['hp']}%\n🛣 {v527['km']} км · +{g.bonus[n]} ₽/смену"
      if r['car']==100+n:
       detail+='\n✓ Активная машина';buttons.append(['Сервис+','Тюнинг'])
    if cat=='заявки':buttons.append([B('Отклонить',f'отклонить {n}',cat)])
    if cat=='гараж':buttons.append([B('Продать за '+str(g.prices[n]*7//10)+' ₽',f'@ask продать авто {n}')])
    if cat=='мои фирмы':buttons.append([B('Продать фирму',f'@ask продать фирму {n}')])
    if cat in ('предприятия','мои фирмы') and n==5:name='🔧 Автосервис'
    if cat=='автосалон':
     buttons.append([B('Марки','@brands528 0'),B('Гараж','@garage528')]);back='транспорт'
    if cat=='гараж':buttons.append([B('Автосалон','@all528')])
    if cat in ('гараж','автосалон'):cmd='@car513 '+str(n)
    return finish(name+'\n\n'+detail.replace(' • ','\n')+'\n\nНаличные: '+rub(r['cash']),buttons+[[B('Назад',back),'Меню']],cat)
  title=(brand or cat.capitalize())+(f' • {page+1}/{last+1}' if last else '')
  if cat=='карта':title+='\n📍 '+town.areas[r['area']-1]
  elif cat not in ('вступить','заявки','гардероб','гараж','мои фирмы'):title+='\nНаличные: '+rub(r['cash'])
  hours={}
  if cat=='мои фирмы':
   hours={k:min(24,max(0,(t-z)//3600)) for k,z in q('SELECT k,stamp FROM firms WHERE uid=?',(i,))};gross=sum(biz.rate[k]*h for k,h in hours.items());title+=f'\n\nВсе предприятия\nВыручка: {rub(gross)}\nНалог: {rub(gross//10)}\nЗарплаты: {rub(gross//5)}\nК получению: {rub(gross-gross//10-gross//5)}'
  options=[]
  if part:title+='\n'
  for n,name,detail,act in part:
   if cat=='мои фирмы':detail=f'{hours[n-1]} ч • {rub(biz.rate[n-1]*hours[n-1])}'
   if cat=='карта':detail=detail.replace(' • ', ', ')
   detail=re.sub(r'(?<![0-9])([0-9]{4,}) ₽',lambda m:rub(int(m[1])),detail)
   if cat in ('автосалон','гараж','предприятия','кухня','рынок'):
    title+='\n'+name+'\n'+detail+'\n'
   else:title+='\n'+name+' — '+detail
   direct=cat=='карта';options.append(B(name[:36],act if direct else f'@cat {page} {n} {key381}',cat))
  if not part:title+='\nПока пусто.'
  title=title.rstrip()
  buttons=rows(options);pages=[]
  if page:pages.append(B('Ранее',f'@cat {page-1} 0 {key381}'))
  if page<last:pages.append(B('Далее',f'@cat {page+1} 0 {key381}'))
  if pages:buttons.append(pages)
  extra={'мои фирмы':['Прибыль','Предприятия'],'гараж':['Паспорт','Выставить','Автосалон'],'рынок':['Выставить','Гараж'],'автосалон':['Марки','Гараж'],'телефоны':['Гардероб','Телефон'],'одежда':['Гардероб'],'предприятия':['Мои фирмы'],'карта':['Поручение']}
  if cat in extra:buttons.append(extra[cat])
  buttons.append([B('Назад',parents[cat]),'Меню']);return finish(title,buttons,cat)
 if raw and not selected and cmd.split(' ',1)[0] in ('жалоба','ответ','письмо'):
  op=cmd.split()[0];n=1 if op=='жалоба' else 2
  parts=cmd.split(None,n)
  if len(parts)>n:
   body=parts[-1];original=raw.strip().lstrip('!/').split()
   if ' '.join(original).lower().endswith(body):body=' '.join(original[-len(body.split()):])
   cmd=' '.join(parts[:n]+[body])
   if op=='жалоба' and len(body)>300:return finish(f'📝 В обращении {len(body)} символов. Максимум 300. Сократи текст и отправь снова.',[['Отмена','Меню']],current,'жалоба')
 if cmd=='подтвердить' and r['pending']:dest=current
 if cmd=='заявки':dest='семья'
 if cmd=='деньги':cmd='экономика'
 if cmd in ('меню','жизнь','двор','сообщество','элиста','экономика','транспорт','сервис','покраска','ещё','поездки','места'):ans='Выберите действие.'
 elif cmd=='бизнес-клуб':ans=f"🏙 Клуб • уровень {r['shop']}\nУлучшение: {150000*(1+r['shop'])} ₽"
 elif cmd=='магазин':ans=play43.shop(r['area'])
 elif cmd=='профиль':ans=check+'\n'+labor.profile(c,i)
 else:ans=game(cmd)
 if ans.startswith('❓'):
  price=ans.split(' за ')[-1].split('?')[0];title='Покупка'
  if cmd.startswith('купить авто '):title=g.label(int(cmd.split()[-1]))
  elif cmd.startswith('открыть '):
   idx=int(cmd.split()[-1])-1;title=biz.names[idx]+' · выручка '+rub(biz.rate[idx])+'/ч';dest='экономика'
  elif cmd.startswith('купить лот '):title='Лот №'+cmd.split()[-1]
  elif cmd=='купить дом':title='Новое жильё'
  elif cmd=='бизнес':title='Улучшение клуба'
  return finish(f'{title} • {price}\nПодтверждение действительно 60 секунд.',[['Подтвердить','Отмена']],dest or current)
 if ans.startswith(('🔧','Доступ ограничен')):return finish(ans,[['Меню']],'меню')
 if ans.startswith('🔒'):return finish(ans,[['Суд','Профиль','Меню']],'меню')
 if cmd not in ('меню','жизнь','двор','сообщество','элиста','экономика','транспорт','сервис','покраска','ещё','поездки','места','магазин','профиль','бизнес-клуб'):r=info()
 ans=neat(cmd,ans)
 if cmd=='репутация':ans=f"⚖ Путь: {r['path']}\nРепутация: {r['rep']} • Авторитет: {r['shadow']}"+('\n📍 '+town.areas[r['goal']-1] if r['goal'] else '')
 elif cmd=='магазин':pass
 elif cmd=='задания':ans=f"📋 Контракт №{r['stage']+1}\nСмен: {r['shifts']} из {(r['stage']+1)*3} • награда {300+100*r['stage']} ₽"
 elif cmd=='награды':ans=f"Серия: {r['streak']} • смен за неделю {r['jobs']}/10\nНедельный приз 1500 ₽ • "+('получен' if r['claimed'] else 'доступен' if r['jobs']>=10 else 'в процессе')
 elif cmd=='соседи':ans=ans.replace(':»','.»').replace('».','»')
 if cmd in ('пластырь','купить аптечку','лечиться') and current!='инвентарь':dest='аптека'
 if not dest:dest=cmd if cmd in menus else {'награда':'задания','бонус':'награды','недельная награда':'награды','поручение':'репутация','сдать':'репутация','путь закон':'репутация','путь тень':'репутация','работа':'задания','дело':'репутация','паспорт':'транспорт','купить воду':'магазин','купить еду':'магазин','погода':'элиста'}.get(cmd,current)
 if dest in cats:
  buttons=[[B('К списку',dest),B('Назад',parents[dest])]]
  if dest in ('телефоны','одежда'):buttons.insert(0,['Гардероб','Телефон'] if dest=='телефоны' else ['Гардероб'])
  if dest in ('гараж','автосалон','лада','рынок'):buttons.insert(0,[x for x in ['Гараж','Паспорт','Рынок'] if x.lower()!=dest])
  if dest=='питомцы':buttons.insert(0,['Питомец','Кормить'])
  if dest in ('предприятия','мои фирмы'):buttons.insert(0,['Прибыль'] if dest=='мои фирмы' else ['Мои фирмы','Прибыль'])
  if dest=='карта':
   spot={1:'Больница',2:'Магазин',3:'Соседи',4:'Работа',5:'Кухня',6:'Прогулка',7:'Родник',8:'Транспорт',9:'Дом',10:'Квартира',11:'Шахматы',12:'Прогулка',13:'Праздник',14:'Ферма',15:'Администрация'}[r['area']];buttons.insert(0,[spot]);buttons.insert(1,['Клуб'] if r['area']==4 else [])
 else:
  if dest not in menus:dest='меню'
  buttons=[row.split('|') for row in menus[dest]]


  if dest=='покраска':buttons=rows([B(x,'покрасить '+x.lower(),'сервис') for x in ['Чёрный','Белый','Красный','Синий','Зелёный','Серый']])+buttons;ans='Покраска • 25 000 ₽'
  if dest=='сервис' and cmd=='сервис':ans='АЗС 62 ₽/л • СТО 120 ₽/% • мойка 550 ₽\nПарковка 100 ₽/ч • покраска 25 000 ₽'
  if dest=='семья' and r['jail']<=t:buttons[-1]=[B('Расстаться','@ask расстаться'),B('Развод','@ask развод')]
  if dest=='организация':buttons[1][-1]=B('Выйти','@ask выйти')
  if dest=='жизнь' and cmd=='жизнь':ans='Выберите действие.'
  if dest=='квартира':buttons[0][1]=B('Выкупить','@ask выкупить')
  if dest=='дом':buttons[0][0]=B('Купить дом','@ask купить дом')
  if dest=='бизнес-клуб':buttons.insert(0,[B('Улучшить','@ask бизнес')])

 if r['goal'] and dest in ('репутация','карта','задания'):
  k=r['goal'];buttons.insert(0,[B('Сдать поручение','сдать','репутация') if k==r['area'] else B('В путь • '+town.areas[k-1],f'идти {k}','репутация')])
 locations={'больница':1,'клуб':4,'родник':7,'прогулка':12,'шахматы':11,'праздник':13,'степь':14,'купить дом':9}
 if 'Нужен другой район' in ans or 'Идти 9' in ans or ans=='Нужно лечение.':
  n=locations.get(cmd,1);ans='📍 '+town.areas[n-1];buttons.insert(0,[B('Поехать',f'идти {n}','карта')])
 if dest!='меню':buttons.append(['Меню'])
 if dest=='задания':
  for row in buttons:
   for j,x in enumerate(row):
    if x=='Награда':row[j]=B('Забрать награду','награда')
    if x=='Награды':row[j]=B('Все награды','награды')
 if dest=='награды':buttons[0]=[B('Ежедневный бонус','бонус','награды'),B('За смены','награда','награды')]
 if dest=='организация':
  if r['crew']:
   leader=q('SELECT boss FROM unions WHERE name=?',(r['crew'],)).fetchone()
   buttons=[[B('Штаб','@street base'),B('Улицы','@street home')],['Банда','Банды','Влияние'],['Внести','Развить'] if leader and leader[0]==i else ['Внести'],['Поручение',B('Выйти','@ask выйти')],['Меню']]
  else:buttons=[['Создать','Вступить'],['Банды','Влияние'],['Меню']]
 if dest=='семья':
  pair=q('SELECT partner,married FROM yard WHERE id=?',(i,)).fetchone()
  if not pair or not pair[0]:buttons=[['Знакомство','Заявки'],['Подарок','Семьи','Почта'],['Меню']]
  elif pair[1]:buttons=[['Копилка','Вернуть','Обустроить'],['Подарок','Семьи','Заявки'],['Почта',B('Развод','@ask развод')],['Меню']]
  else:buttons=[['Предложение','Заявки'],['Подарок','Семьи','Почта'],[B('Расстаться','@ask расстаться')],['Меню']]
 if ans.startswith('❤️ Нужно лечение'):return finish(ans,[['Больница','Аптека'],['Меню']],'жизнь')
 if dest=='админ':buttons=gm.desk(gm.role(c,i))
 if dest=='двор':buttons[0]=['Семья',B('Рейтинг семей','семьи')]
 if dest=='двор' and q('SELECT 1 FROM yard WHERE id=? AND pet>0',(i,)).fetchone():buttons[2]=['Питомец']
 if dest=='двор' and not q('SELECT 1 FROM yard WHERE id=? AND pet>0',(i,)).fetchone():buttons[2]=['Питомцы']
 if dest=='магазин' and q('SELECT 1 FROM yard WHERE id=? AND pet>0',(i,)).fetchone():buttons[3]=['Питомец','Кухня']
 if dest=='питомец' and not q('SELECT 1 FROM yard WHERE id=? AND pet>0',(i,)).fetchone():buttons=[['Питомцы'],['Меню']]
 ans=pretty(cmd,ans,q,i,t,r)
 return finish(ans,buttons,dest)

def brand381(j):
 x=g.label(j).split()[0].split('-')[0]
 if x in ('Лада','LADA'):return 'LADA'
 return x if x in 'Toyota BMW Mercedes Audi Lexus Nissan Honda Kia Hyundai Volkswagen Renault УАЗ ГАЗ'.split() else 'Другие'

brand_ids44={}
for j44 in range(1,len(g.models)):brand_ids44.setdefault(brand381(j44),[]).append(j44)
