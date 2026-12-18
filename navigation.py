import json,time,hashlib,logging
# Only fixed, non-destructive commands are exposed to callback events.
sections={
 'меню':['Профиль|Жизнь|Двор','Транспорт|Экономика','Элиста|Сообщество','Быстрые действия|Помощь'],
 'быстрые действия':['Работа|Дело|Бонус','Задания|Статистика','Меню'],
 'транспорт':['Автосалон|Гараж','Паспорт|Рынок','Поездки|Сервис','Справка раздела|Меню'],
 'поездки':['Такси|Курьер|Заезд','Транспорт|Меню'],
 'сервис':['АЗС|СТО|Мойка','Транспорт|Меню'],
 'экономика':['Предприятия|Мои фирмы','Прибыль|Бизнес|Доход','Финансы|Банк|Выписка','Справка раздела|Меню'],
 'жизнь':['Карта|Магазин','Сон|Душ|Есть|Пить','Дом|Инвентарь','Справка раздела|Меню'],
 'двор':['Семья|Семьи','Одежда|Телефоны|Гардероб','Питомцы|Питомец','Развлечения|Коллекция','Меню'],
 'элиста':['Квартира|Соседи|Кухня','Карта|Погода','Справка раздела|Меню'],
 'сообщество':['Награды|VIP','Почта|Настройки','Достижения|Рефералы','Организация|Влияние','Поддержка|Меню'],
 'профиль':['Выписка|Финансы','Карьера|Репутация','Инвентарь|Гараж','Меню'],
 'награды':['Бонус|Недельная награда','Меню']}
nav=set(sections)-{'профиль','награды'}
def layout(section):
 rows=[]
 for line in sections[section]:
  row=[]
  for label in line.split('|'):
   cmd=label.lower();payload=json.dumps({'panel':section,'pick':cmd},ensure_ascii=False,separators=(',',':'))
   row.append({'action':{'type':'callback','label':label,'payload':payload},'color':'secondary' if cmd in ('меню','справка раздела') else 'primary' if cmd in nav else 'positive' if cmd=='бонус' else 'secondary'})
  rows.append(row)
 return json.dumps({'inline':True,'buttons':rows},ensure_ascii=False)
def caption(section):return ('🏢 Главное меню' if section=='меню' else section.capitalize())+'\nВыберите действие.'
def keyboard(cmd):return layout(cmd if cmd in sections else 'меню')
def handle(bot,c,e):
 o=e['object'];i=o['user_id'];peer=o['peer_id'];event=o['event_id'];mid=o.get('conversation_message_id');p=o.get('payload')
 if i!=peer or not mid:return
 if isinstance(p,str):
  try:p=json.loads(p)
  except ValueError:return
 if not isinstance(p,dict):return
 src=p.get('panel');cmd=p.get('pick')
 if not isinstance(src,str) or src not in sections or cmd not in [b.lower() for row in sections[src] for b in row.split('|')]:return
 key=f'cb:{peer}:{event}';answer=None
 with c:
  c.execute('BEGIN IMMEDIATE')
  if c.execute('SELECT 1 FROM events WHERE k=?',(key,)).fetchone():return
  now=int(time.time());m=c.execute('SELECT role,ban FROM member WHERE id=?',(i,)).fetchone();owner=i==int(bot.os.getenv('CITY_OWNER') or 0)
  locked=not owner and ((m and m[1]>now) or ((not m or m[0]<4) and c.execute('SELECT maintenance FROM switches').fetchone()[0]))
  if bot.too_fast(i):answer='Подождите несколько секунд.';target=src
  elif cmd in nav and not locked:
   target=cmd;answer=caption(target);c.execute('UPDATE presence SET last=?,hits=hits+1 WHERE uid=?',(now,i))
  else:
   actual=src if cmd=='справка раздела' else cmd
   answer=bot.game(c,i,actual,now);target=cmd if cmd in ('профиль','награды') else src
  c.execute('INSERT INTO events VALUES(?,?)',(key,answer))
 try:bot.api('messages.sendMessageEventAnswer',event_id=event,user_id=i,peer_id=peer)
 except Exception:logging.warning('Не удалось подтвердить нажатие')
 try:bot.api('messages.edit',peer_id=peer,conversation_message_id=mid,message=answer,keyboard=layout(target))
 except RuntimeError as exc:
  # Never post another copy just because the panel was not editable.
  logging.warning('VK: редактирование меню %s',exc)
