import json,time,os,re,requests
from pathlib import Path
icons={}
for line in '''👤 Профиль|Контакт|Персонаж
💼 Работа|Карьера|На смену|Бизнес|Центр занятости
🎁 Бонус|Награды|Подарок|Промокод
🏡 Жизнь|Недвижимость|Дом|Жильё
🚘 Транспорт|Авто|Автосалон
💰 Деньги|Прибыль|Доход|Финансы
💬 Общение|Диалоги|Написать
🌇 Элиста|Двор
📂 Ещё|Инвентарь|Коллекция
👑 Админ|VIP
📱 Телефон|Телефоны|Приложения
🏦 Банк|Депозит|Кредит
🛒 Магазин|Базар 08|Рынок|Каталог
🏢 Квартира|Предприятия|Мои фирмы|Бизнес-клуб
🔧 Сервис|Тюнинг|Ремонт|СТО
🔑 Гараж|Аренда
🔢 Госномера|Номера|Мой номер
🪪 Паспорт
👕 Гардероб|Одежда
💌 Почта|Письмо|Заявки
👥 Семья|Семьи|Банды|Организация|Контакты|Рефералы
🗺 Карта|Места|Поездки
📊 Статистика|Влияние|Характеристики
🏆 Топ|Достижения|Репутация
⚙️ Настройки|Управление|Графика
📋 Задания|Выписка|Трудовая книжка
🎓 Образование|Автошкола
💤 Сон|Отпуск
🚿 Мойка
🥤 Пить|Родник
🍽 Есть|Кухня
🏥 Больница
🐾 Питомец|Питомцы
🎡 Развлечения|Прогулка
🚕 Такси
⛽ АЗС
🌤 Погода
📰 Лента
🆘 Помощь|Поддержка
◀ Меню|Назад|Ранее
▶ Далее
✅ Подтвердить|Установить|Принять
✖ Отмена|Отклонить
🖼 С картинками
📝 Только текст'''.splitlines():
 emoji,words=line.split(' ',1);icons.update({x:emoji for x in words.split('|')})
def style(label):
 color='secondary';icon=icons.get(label,'')
 if label in ('Меню','Назад','Далее','Ранее','Админ'):color='primary'
 elif label.startswith(('Продать','Отмена','Уволиться','Удалить','Изъять','Снять лот','Отклонить')):color='negative';icon=icon or '✖'
 elif label.startswith(('Купить','Получить','Подтвердить','Забрать','Установить','Собрать','На смену','Принять')):color='positive';icon=icon or '💵'
 return ((icon+' '+label) if icon and len(label)<36 else label),color
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS vk_art40(grp TEXT,scene TEXT,photo TEXT,PRIMARY KEY(grp,scene));CREATE TABLE IF NOT EXISTS look3921(uid INTEGER PRIMARY KEY,enabled INTEGER);''')
def enabled(c,i):return (c.execute('SELECT enabled FROM look3921 WHERE uid=?',(i,)).fetchone() or [0])[0]
def format_text(i,cmd,text):
 if cmd=='профиль' and text.startswith('🏢'):
  lines=text.splitlines();
  for idx,line in enumerate(lines[:4]):
   if line.startswith('👤 ') or idx==1 and ' • ' in line:
    name,sep,rest=line.removeprefix('👤 ').partition(' • ');name=re.sub(r'[\[\]|]','',name);lines[idx]=f'👤 [id{i}|{name}]'+sep+rest;break
  return '\n'.join(lines)
 return text
cool={}
def upload(api,peer,scene):
 url=api('photos.getMessagesUploadServer',peer_id=peer,_timeout=5)['upload_url']
 if not url.startswith('https://'):raise ValueError('upload')
 with Path(__file__).with_name('art442').joinpath(scene+'.jpg').open('rb') as f:
  response=requests.post(url,files={'photo':(scene+'.jpg',f,'image/jpeg')},timeout=(4,10));response.raise_for_status();data=response.json()
 item=api('photos.saveMessagesPhoto',server=data['server'],photo=data['photo'],hash=data['hash'],_timeout=6)[0]
 return f"photo{int(item['owner_id'])}_{int(item['id'])}"+('_'+item['access_key'] if item.get('access_key') else '')
from functools import lru_cache
@lru_cache(maxsize=1)
def read5291(path,stamp,size,inode):
 data=json.loads(path.read_text())
 if not isinstance(data,dict):raise ValueError('album')
 return data
def album5291():
 path=Path(__file__).with_name('album443.json');st=path.stat()
 return read5291(path,st.st_mtime_ns,st.st_size,st.st_ino)
def send(c,api,i,cmd,text,**kwargs):
 import cars522
 if cmd.startswith('@cars ') and cars522.g.owner(i) and cars522.show.get():
  try:return api('messages.send',message=text,attachment=cars522.show.get(),**kwargs)
  except RuntimeError as err:return api('messages.send',message=text+'\n⚠ ВК отклонил вложение, код '+str(err.args[0] if err.args and type(err.args[0])==int else '—'),**kwargs)
 import view442
 scene='garage' if cmd in ('сто','@ask сто') else view442.scene.get(cmd)
 msg=compact(cmd,chat412(cmd,format_text(i,cmd,text)));group=os.getenv('VK_GROUP_ID','');key=(group,'442:'+str(scene));photo=None
 if cmd=="профиль" and "Подробнее" in (kwargs.get("keyboard") or ""):msg=card415(msg)
 import release450
 msg=release450.pretty(c,i,cmd,msg)
 import gallery511
 preview=cmd.startswith('@gallery ') and gallery511.owner(i)
 import seasons530
 if cmd.startswith('@winterart ') and gallery511.owner(i) and seasons530.show.get():
  try:return api('messages.send',message=text,attachment=seasons530.show.get(),**kwargs)
  except RuntimeError:return api('messages.send',message='ВК не принял фото. Не сохраняй его. Выбери другое.',**kwargs)
 graphics=enabled(c,i);custom=''
 if graphics and not preview and not cmd.startswith('@car513 '):
  winter=seasons530.pick(c,api,i,cmd,text)
  if winter:
   try:return api('messages.send',message=msg,attachment=winter,**kwargs)
   except RuntimeError:pass
 if cmd.startswith('@car513 '):
  scene='dealer'
  if graphics:custom=gallery511.get(c,'car'+cmd.split()[1]) or gallery511.get(c,'автосалон')
 elif preview or graphics:custom=gallery511.pick(c,i,cmd)
 if custom:
  try:return api('messages.send',message=msg,attachment=custom,**kwargs)
  except (RuntimeError,requests.RequestException) as err:
   if cmd.startswith('@car513 ') and gallery511.owner(i):return api('messages.send',message=msg+'\n⚠ Фото авто: ошибка ВК '+str(err.args[0] if err.args and type(err.args[0])==int else '—'),**kwargs)
   if preview:msg='⚠️ ВК не принял изображение. Выбери другое фото из открытого альбома.'
 # album443
 # routes449
 if cmd in ('общение','сообщество'):scene=None
 elif cmd in ('авто','транспорт'):scene='auto449'
 elif cmd in ('тюнинг','@tune home'):scene='tuning449'
 elif cmd in ('азс','@ask азс'):scene='fuel449'
 if cmd in ('улицы','@street home','@city home','тени','тени элисты'):scene='yard510'
 if scene and graphics:
  try:
   photos=album5291()
   photo=photos.get(scene)
   if cmd=='профиль':
    choice=profile448(api,i)
    photo=photos.get(choice) or photos.get('city') or photo
   elif cmd=='гараж':photo=photos.get('privategarage') or photo
   elif cmd in ('сто','@ask сто'):photo=photos.get('garage') or photo
   if scene=='auto449' and not photo:photo=photos.get('dealer')
   if cmd=='профиль' and not photo:photo=photos.get('city')
   if photo==photos.get('_blocked449'):photo=None
  except (OSError,ValueError):photo=None
  error='Фото для этого раздела не назначено.'
  original=photo
  if cmd=='меню' or scene=='yard510':
   import city500
   photo=city500.image(c,api,i,original,scene=='yard510')
  if photo:
   try:return api('messages.send',message=msg,attachment=photo,**kwargs)
   except RuntimeError as ex:
    if photo!=original and original:
     try:return api('messages.send',message=msg,attachment=original,**kwargs)
     except (RuntimeError,requests.RequestException):pass
    code=str(ex.args[0]) if ex.args and isinstance(ex.args[0],int) else '—'
    error='ВК отклонил вложение. Код: '+code
    print('Альбом:',scene,code,flush=True)
   except requests.RequestException:
    error='Нет ответа от ВК.'
  if cmd in ('@art on','графика'):msg+='\n⚠️ '+error
 return api('messages.send',message=msg,**kwargs)

sections={'меню':'🏠 Меню','транспорт':'🚘 Авто','экономика':'💰 Деньги','жизнь':'🏡 Жизнь','элиста':'🌇 Элиста','сообщество':'💬 Общение','двор':'🏘 Двор','ещё':'📂 Ещё','места':'📍 Места','поездки':'🗺 Поездки','покраска':'🎨 Покраска'}
marks={'💵':'Наличные:|Оклад:|К получению:|Поступления:','💳':'В банке:|К оплате:|Списания:|Списано','🏦':'Депозит:|Баланс банка:|Лимит кредита:','📈':'Проценты:|Выручка:|Надбавки:','📉':'Долг:|Налог:','📅':'Серия:|До повышения:|Смен за неделю:','💼':'Зарплаты:|По профессии:','🏙':'Город:','🎯':'За смену с городским бонусом:','🕒':'Подтверждение действительно|Осталось:|Аренда ещё','🚘':'Автосалон|Гараж|Лада |LADA |ВАЗ-','💰':'Цена:|Стоимость:|Выкуп —','🔧':'Ремонт —','📦':'В запасе:|Пока пусто','🏠':'Аренда —','⚡':'Энергия:|Запас энергии +','📍':'Район и самочувствие:','📱':'Телефоны|Игровой номер:','👕':'Одежда|Гардероб','🏢':'Мои фирмы|Предприятия|Все предприятия','🛒':'Рынок|Покупка •','🏆':'Недельный приз','🎁':'Дополнительно','🧾':'Оборот наличных'}
labels=tuple((v,k) for k,vs in marks.items() for v in vs.split('|'))
amount=re.compile(r'(?<![\d.,])\d{4,}(?= ₽)')
def chat412(cmd,text):
 if text=='Выберите действие.':return sections.get(cmd,'📋 Меню')+' · Выберите действие.'
 if cmd.startswith(('письмо','почта','@sim','@bz','жалоба','поддержка','@street','@live')):return text
 lines=text.splitlines()
 if not lines:return text
 if 'Подтверждение действительно' in text:lines[0]='🛒 '+lines[0]
 for n,line in enumerate(lines):
  if not line or '[id' in line:continue
  if n==0 and line.startswith(('Не хватает','Недостаточно','Нет прав','Доступ ограничен','Нельзя','Не удалось','Неверн','Нет актуальной','Нужн','Сначала ','Уже куплено')):line='⚠️ '+line
  elif n==0 and line.startswith(('Подожди','Не больше 6','До выплаты','До сна')):line='⏳ '+line
  elif n==0 and line.startswith(('Готово','Куплено','Открыто:','Переведено','Возвращено','Получено','Продано','Установлено','Принят на работу')):line='✅ '+line
  elif n==0 and line.startswith(('Отменено','Лот снят')):line='↩️ '+line
  elif re.match(r'^\d+ ₽',line):line='💰 '+line
  else:
   for prefix,icon in labels:
    if line.lstrip().startswith(prefix):line=icon+' '+line.lstrip();break
  lines[n]=amount.sub(lambda m:format(int(m[0]),',').replace(',',' '),line)
 out='\n'.join(lines);return out if len(out.encode('utf-16-le'))<=7900 else text

def compact(cmd,text):
 if cmd=='профиль':return text.replace('💍 Семейное положение: ','💍 ')
 if '\nОбщий стаж:' not in text or not text.startswith('💼'):return text
 def ending(m):
  n=int(m[1]);return m[1]+' '+('смен' if 11<=n%100<=14 else 'смена' if n%10==1 else 'смены' if 2<=n%10<=4 else 'смен')
 return re.sub(r'(\d+) смен\b',ending,text).replace('\nОбщий стаж:', '\n📋 Общий стаж:').replace('\nОчки навыков:', '\n⭐ Очки навыков:').replace('\nНадбавка профессии:', '\n💵 Надбавка:').replace('\nМожно выйти на смену','\n✅ Можно выйти на смену')

def card415(text):
 lines=text.splitlines()
 def get(prefix):return next((x for x in lines if x.startswith(prefix)),'')
 def val(prefix):return get(prefix).partition(': ')[2]
 def pair(*items):return ' · '.join(x for x in items if x)
 if not get('👤') or not val('⚡'):return text
 role=next((x for x in lines if x.startswith(('👑','🛡','🎮'))),'')
 stats=[]
 for icon in ['❤️','⚡']:
  v=val(icon);stats.append(icon+' '+(v if icon=='⚡' else v.split('/')[0]+'%'))
 job=next((x for x in lines if x.startswith('💼') and 'Отработано' not in x),'')
 return '\n'.join(filter(None,[get('👤'),pair(get('🆔'),role),get('💎'),get('🏅'),pair('📈 Ур. '+val('📈'),'✨ '+val('✨')),get('📍'),get('🔒'),get('⭐ Розыск') if '★' in get('⭐ Розыск') else '',get('💵'),get('💳'),'  '.join(stats[:2]),job,get('🚘'),get('🔢')]))

_cache448={}
def remember448(i,u):
 if len(_cache448)>=5000:_cache448.pop(next(iter(_cache448)))
 val=None if u.get('deactivated') else {1:'female',2:'male'}.get(u.get('sex'))
 _cache448[i]=(time.monotonic()+(1200 if val else 120),val)
 return val
def profile448(api,i):
 expiry,value=_cache448.get(i,(0,None))
 if expiry>time.monotonic():return value
 try:
  u=api('users.get',user_ids=str(i),fields='sex',lang=0)[0]
  if u.get('id')==i:return remember448(i,u)
 except Exception:pass
 return remember448(i,{})
