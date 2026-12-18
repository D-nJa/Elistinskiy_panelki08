import datetime,secrets,yard
special={'08000008':500000,'08111111':150000,'08222222':150000,'08333333':150000,'08555555':200000,'08777777':500000,'08888888':750000,'08999999':300000,'08000001':1000000}
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS sim391(uid INTEGER PRIMARY KEY,tel TEXT UNIQUE,alerts INTEGER DEFAULT 1,private INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS link391(a INTEGER,b INTEGER,kind TEXT,PRIMARY KEY(a,b));
 CREATE INDEX IF NOT EXISTS incoming391 ON link391(b,kind);
 CREATE TABLE IF NOT EXISTS sms391(id INTEGER PRIMARY KEY,a INTEGER,b INTEGER,body TEXT,ts INTEGER,seen INTEGER DEFAULT 0);
 CREATE INDEX IF NOT EXISTS inbox391 ON sms391(b,seen,id);
 CREATE INDEX IF NOT EXISTS chat391 ON sms391(a,b,id);
 CREATE TABLE IF NOT EXISTS feed391(id INTEGER PRIMARY KEY,author INTEGER,parent INTEGER,body TEXT,ts INTEGER);
 CREATE INDEX IF NOT EXISTS thread391 ON feed391(parent,id);
 CREATE TABLE IF NOT EXISTS follow391(a INTEGER,b INTEGER,PRIMARY KEY(a,b));
 CREATE TABLE IF NOT EXISTS likes391(post INTEGER,uid INTEGER,PRIMARY KEY(post,uid));''')
def B(x,s):return (x,'@sim '+s,'')
def rows(v):return [v[k:k+2] for k in range(0,len(v),2)]
def fmt(x):return x[:2]+'-'+x[2:5]+'-'+x[5:]
def stamp(t):return datetime.datetime.fromtimestamp(t+10800,datetime.timezone.utc).strftime('%d.%m %H:%M')
def ui(c,i,t,r,s,finish,selected,raw):
 q=c.execute;one=lambda sql,*a:q(sql,a).fetchone();w=s.split();op=w[0];home=B('Телефон','home')
 def out(txt,b=None,ask=''):return finish(txt,(b or [])+[[home,'Меню']],'сообщество','@sim '+ask if ask else '')
 device=one('SELECT item FROM outfits WHERE uid=? AND item>=11 AND worn=1',(i))
 if not device:return out('📱 Активного телефона нет.',[['Телефоны','Гардероб']])
 z=one('SELECT * FROM sim391 WHERE uid=?',i)
 if not z:
  while True:
   tel='08'+str(100000+secrets.randbelow(900000))
   if tel not in special and q('INSERT OR IGNORE INTO sim391(uid,tel) VALUES(?,?)',(i,tel)).rowcount:break
  z=one('SELECT * FROM sim391 WHERE uid=?',i)
 def name(j):
  a=one('SELECT num,tel FROM residents JOIN sim391 USING(uid) WHERE uid=?',j);return f'#{a[0]} · {fmt(a[1])}' if a else 'Недоступен'
 def link(a,b):return (one('SELECT kind FROM link391 WHERE a=? AND b=?',a,b) or [''])[0]
 def blocked(j):return 'block' in (link(i,j),link(j,i))
 def pages(sql,args,cmd,n):
  data=q(sql+' LIMIT 7 OFFSET ?',(*args,6*n)).fetchall();nav=([B('Ранее',f'{cmd} {n-1}')] if n else [])+([B('Далее',f'{cmd} {n+1}')] if len(data)>6 else []);return data[:6],([nav] if nav else [])
 def alerts():
  count=one("SELECT count(*) FROM link391 WHERE b=? AND kind='ask'",i)[0]
  return f"✉️ Новых сообщений: {one('SELECT count(*) FROM sms391 WHERE b=? AND seen=0',i)[0]}\n👥 Заявок: {count}"
 if op=='home':
  text='📱 '+yard.items[device[0]]+' · '+stamp(t)[6:]+' МСК\nИгровой номер: '+fmt(z['tel'])
  if z['alerts']:text+='\n'+alerts()
  return finish(text,[[B('Контакты','friends 0'),B('Диалоги','chats 0'),B('Найти','find')],[B('Заявки','requests 0'),B('Лента','feed 0'),B('Мой номер','sim')],[B('Приложения','apps'),'Базар 08',B('Настройки','prefs')],['Общение','Меню']],'сообщество')
 if op=='apps':return out('Приложения',[['Банк','Работа','Карта'],['Транспорт','Такси','Недвижимость'],['Телефоны','Гардероб','Почта']])
 if op=='prefs':return out('Уведомления на экране телефона: '+('да' if z['alerts'] else 'нет')+'\nСообщения: '+('только друзья' if z['private'] else 'все игроки')+'\nЧёрный список действует внутри телефона.',[[B('Скрыть счётчики' if z['alerts'] else 'Показать счётчики','alerts'),B('Открыть входящие' if z['private'] else 'Только друзья','private')],[B('Чёрный список','blocked 0')],['Настройки','Поддержка']])
 if op in ('alerts','private') and selected:q(f'UPDATE sim391 SET {op}=1-{op} WHERE uid=?',(i,));return out('Сохранено.',[[B('Настройки','prefs')]])
 if op=='sim':
  free=[x for x in special if not one('SELECT 1 FROM sim391 WHERE tel=?',x)]
  return out('Мой номер: '+fmt(z['tel'])+'\nКрасивые номера · игровые ₽\n'+'\n'.join(fmt(x)+' · '+f'{special[x]:,}'.replace(',',' ')+' ₽' for x in free),rows([B(fmt(x),'offer '+x) for x in free]))
 if op in ('offer','buy'):
  x=w[1];cost=special[x]
  if one('SELECT 1 FROM sim391 WHERE tel=?',x):return out('Номер занят.')
  if op=='offer':return out(fmt(x)+f' · {cost} ₽\nСтарый номер освободится. Контакты и переписка сохранятся.',[[B('Купить','buy '+x),B('Отмена','sim')]])
  if selected:
   c.create_function('reason37',0,lambda:'номер телефона')
   if not q('UPDATE players SET cash=cash-? WHERE id=? AND cash>=?',(cost,i,cost)).rowcount:return out('Не хватает наличных.')
   q('UPDATE ledger SET minus=minus+? WHERE uid=?',(cost,i));q('UPDATE sim391 SET tel=? WHERE uid=?',(x,i));return out('Новый номер: '+fmt(x))
 if op=='find':
  if len(w)==1:return out('Игровой номер 08-XXX-XXX или #ID',ask='find')
  x=''.join(w[1:]).replace('-','');a=one('SELECT uid FROM sim391 JOIN residents USING(uid) WHERE num=?',int(x[1:])) if x.startswith('#') and x[1:].isdecimal() and len(x)<13 else one('SELECT uid FROM sim391 WHERE tel=?',x)
  if not a or a[0]==i:return out('Другой игрок с активированным телефоном не найден.',[[B('Найти','find')]])
  op='person';w=[op,str(a[0])]
 if op in ('friends','requests','blocked','chats','subs'):
  if op=='chats':sql='SELECT j FROM (SELECT a j,id FROM sms391 WHERE b=? UNION ALL SELECT b,id FROM sms391 WHERE a=?) GROUP BY j ORDER BY max(id) DESC';args=(i,i)
  elif op=='subs':sql='SELECT b FROM follow391 WHERE a=? ORDER BY rowid DESC';args=(i,)
  elif op=='requests':sql="SELECT a FROM link391 WHERE b=? AND kind='ask' ORDER BY rowid DESC";args=(i,)
  else:sql='SELECT b FROM link391 WHERE a=? AND kind=? ORDER BY rowid DESC';args=(i,'block' if op=='blocked' else 'friend')
  data,nav=pages(sql,args,op,int(w[1]));opts=[]
  for j, in data:
   mark='● ' if op=='chats' and one('SELECT 1 FROM sms391 WHERE a=? AND b=? AND seen=0',j,i) else ''
   opts.append(B(mark+name(j),('chat ' if op=='chats' else 'person ')+str(j)))
  return out(alerts()+'\n'+('Выберите контакт.' if opts else 'Список пуст.'),rows(opts)+nav+[[B('Найти','find')]])
 if op in ('feed','following','post','publish','comment','reply','like','remove','thread'):
  if op in ('feed','following'):
   page=int(w[1]);extra=' AND author IN (SELECT b FROM follow391 WHERE a=?)' if op=='following' else '';data,nav=pages("SELECT id,author,body FROM feed391 WHERE parent=0"+extra+" AND author NOT IN (SELECT b FROM link391 WHERE a=? AND kind='block' UNION SELECT a FROM link391 WHERE b=? AND kind='block') ORDER BY id DESC",(i,i,i) if extra else (i,i),op,page)
   return out('📰 Элиста онлайн · публичная лента\n\n'+('\n\n'.join(f'№{n} · {name(j)}\n{body}' for n,j,body in data) or 'Пока нет записей.'),[[B('Создать запись','post'),B('Подписки','subs 0')],[B('Все записи','feed 0') if extra else B('Только подписки','following 0')]]+rows([B('№'+str(n),f'thread {n} 0') for n,j,_ in data])+nav)
  if op=='post':return out('Публичная запись · до 250 символов',ask='publish')
  if op=='publish':
   if not raw or len(raw)>250:return out('Нужно от 1 до 250 символов.',ask='publish')
   if one('SELECT 1 FROM feed391 WHERE author=? AND parent=0 AND ts>?',i,t-60):return out('Одна запись в минуту.')
   q('INSERT INTO feed391(author,parent,body,ts) VALUES(?,0,?,?)',(i,raw,t));return out('Опубликовано.',[[B('Лента','feed 0')]])
  n=int(w[1]);a=one('SELECT author,body FROM feed391 WHERE id=? AND parent=0',n)
  if not a or blocked(a[0]):return out('Запись недоступна.')
  if op=='remove' and selected and (a[0]==i or r['role']>=3 or __import__('manage378').role(c,i)==5):
   q('DELETE FROM feed391 WHERE id=? OR parent=?',(n,n));q('DELETE FROM likes391 WHERE post=?',(n,));return out('Запись удалена.',[[B('Лента','feed 0')]])
  if op=='comment':return out('Публичный комментарий · до 180 символов',ask=f'reply {n}')
  if op=='reply':
   if not raw or len(raw)>180:return out('Нужно от 1 до 180 символов.',ask=f'reply {n}')
   q('INSERT INTO feed391(author,parent,body,ts) VALUES(?,?,?,?)',(i,n,raw,t))
  if op=='like' and selected:
   if not q('DELETE FROM likes391 WHERE post=? AND uid=?',(n,i)).rowcount:q('INSERT INTO likes391 VALUES(?,?)',(n,i))
  comments,nav=pages("SELECT author,body FROM feed391 WHERE parent=? AND author NOT IN (SELECT b FROM link391 WHERE a=? AND kind='block' UNION SELECT a FROM link391 WHERE b=? AND kind='block') ORDER BY id DESC",(n,i,i),f'thread {n}',int(w[2]) if op=='thread' else 0)
  bb=[[B('Нравится',f'like {n}'),B('Комментарий',f'comment {n}')]]+nav+[[B('Лента','feed 0')]]
  if a[0]!=i:bb.append([B('Автор',f'person {a[0]}')])
  if a[0]==i or __import__('manage378').role(c,i)>=3:bb.append([B('Удалить запись',f'remove {n}')])
  return out(name(a[0])+'\n'+a[1]+'\n❤️ '+str(one('SELECT count(*) FROM likes391 WHERE post=?',n)[0])+'\n'+'\n'.join(name(j)+': '+b for j,b in comments),bb)
 j=int(w[1]);mine=link(i,j);other=link(j,i);who=name(j)
 if j==i or not one('SELECT 1 FROM sim391 WHERE uid=?',j):return out('Недоступно.')
 if op=='unblock' and selected:q("DELETE FROM link391 WHERE a=? AND b=? AND kind='block'",(i,j));return out('Блокировка снята.')
 if blocked(j):return out('Контакт недоступен.',[[B('Разблокировать',f'unblock {j}')]] if mine=='block' else [])
 if op=='follow' and selected:
  if not q('DELETE FROM follow391 WHERE a=? AND b=?',(i,j)).rowcount:q('INSERT INTO follow391 VALUES(?,?)',(i,j))
  op='person'
 if op=='person':
  bb=[[B('Диалог',f'chat {j}'),B('Написать',f'write {j}')]]
  if mine=='friend':bb.append([B('Удалить из друзей',f'drop {j}')])
  elif mine=='ask':bb.append([B('Отозвать заявку',f'drop {j}')])
  elif other=='ask':bb.append([B('Принять',f'accept {j}'),B('Отклонить',f'drop {j}')])
  else:bb.append([B('Добавить в друзья',f'add {j}')])
  bb.append([B('Отписаться' if one('SELECT 1 FROM follow391 WHERE a=? AND b=?',i,j) else 'Подписаться',f'follow {j}')])
  who+='\nПодписчиков: '+str(one('SELECT count(*) FROM follow391 WHERE b=?',j)[0])
  return out(who,bb+[[B('Заблокировать',f'block {j}')]])
 if op in ('block','drop') and selected:
  q('DELETE FROM link391 WHERE (a=? AND b=?) OR (a=? AND b=?)',(i,j,j,i))
  if op=='block':q('DELETE FROM follow391 WHERE (a=? AND b=?) OR (a=? AND b=?)',(i,j,j,i));q("INSERT INTO link391 VALUES(?,?,'block')",(i,j));q('UPDATE sms391 SET seen=1 WHERE a=? AND b=?',(j,i))
  return out('Готово.')
 if op=='add' and selected and not mine and not other:q("INSERT INTO link391 VALUES(?,?,'ask')",(i,j));return out('Заявка отправлена.')
 if op=='accept' and selected and other=='ask':q("INSERT OR REPLACE INTO link391 VALUES(?,?,'friend'),(?,?,'friend')",(i,j,j,i));return out('Теперь вы друзья.',[[B('Написать',f'write {j}')]])
 if op in ('write','send'):
  if not one('SELECT 1 FROM member JOIN sim391 ON uid=id WHERE id=? AND mail=1 AND (private=0 OR ?)',j,int(mine=='friend')):return out('Входящие закрыты.')
  if op=='write':return out('✉️ '+who+'\nДо 350 символов',ask=f'send {j}')
  if not raw or len(raw)>350:return out('Нужно от 1 до 350 символов.',ask=f'send {j}')
  q('INSERT INTO sms391(a,b,body,ts) VALUES(?,?,?,?)',(i,j,raw,t))
 if op in ('chat','send'):
  page=int(w[2]) if op=='chat' and len(w)>2 else 0;data,nav=pages('SELECT id,a,body,ts FROM sms391 WHERE (a=? AND b=?) OR (a=? AND b=?) ORDER BY id DESC',(i,j,j,i),f'chat {j}',page)
  c.executemany('UPDATE sms391 SET seen=1 WHERE id=? AND b=? AND seen=0',[(n,i) for n,_,_,_ in data]);return out(who+'\n\n'+('\n'.join(stamp(ts)+(' Вы: ' if a==i else ' Собеседник: ')+b for _,a,b,ts in reversed(data)) or 'Пока нет сообщений.'),[[B('Написать',f'write {j}'),B('Контакт',f'person {j}')]]+nav+[[B('Диалоги','chats 0')]])
 return out('Меню устарело.')
