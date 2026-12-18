import secrets,datetime
import manage378 as gm
elite=dict(zip('А001АА А008АА О008ОО А777АА М008ММ Е008ЕЕ К008КК Х008ХХ В008ВВ Т008ТТ'.split(),'Легенда Элисты|Сердце Калмыкии|Гордость региона|Золотая серия|Элистинская классика|Столица степей|Калмыкия|Эксклюзив|Особая серия|Степной ветер'.split('|')))
names=['Обычный','Необычный','Редкий','Эпический','Легендарный','Эксклюзивный'];prices=[5000,50000,250000,1000000,5000000,10000000]
plans=[(10000,[90,9,1,0,0,0]),(50000,[55,35,9,1,0,0]),(250000,[0,57,36,6,1,0])]
def grade(x):
 if x in elite:return 5 if x=='А001АА' else 4
 a,b=x[1:-2],x[0]+x[-2:];same=len(set(b))==1;triple=len(set(a))==1
 return 4 if same and triple else 3 if same else 2 if triple or a in ('001','007','008','123') else 1 if a[0]==a[-1] or a.endswith('00') else 0
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS box382(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER NOT NULL,code TEXT UNIQUE NOT NULL);
 CREATE TRIGGER IF NOT EXISTS store382 AFTER INSERT ON box382 BEGIN INSERT INTO reg08 VALUES(-NEW.id,NEW.code); END;
 CREATE TRIGGER IF NOT EXISTS release382 AFTER DELETE ON box382 BEGIN DELETE FROM reg08 WHERE vin=-OLD.id; END;
 CREATE TABLE IF NOT EXISTS sale382(id INTEGER PRIMARY KEY AUTOINCREMENT,item INTEGER UNIQUE,price INTEGER,ends INTEGER,bidder INTEGER DEFAULT 0);
 CREATE INDEX IF NOT EXISTS end382 ON sale382(ends);
 CREATE TABLE IF NOT EXISTS hist382(stamp INTEGER,code TEXT,uid INTEGER,action TEXT,amount INTEGER);
 CREATE INDEX IF NOT EXISTS find382 ON hist382(code,stamp);
 CREATE TABLE IF NOT EXISTS val382(code TEXT PRIMARY KEY,rank INTEGER,value INTEGER);
 CREATE TRIGGER IF NOT EXISTS transfer382 AFTER UPDATE OF owner ON cars WHEN NEW.owner<>OLD.owner BEGIN INSERT INTO hist382 SELECT strftime('%s','now'),code,NEW.owner,'Покупка с машиной',0 FROM reg08 WHERE vin=NEW.plate; END;
 CREATE TRIGGER IF NOT EXISTS issue382 AFTER INSERT ON reg08 WHEN NEW.vin>0 BEGIN INSERT INTO hist382 SELECT strftime('%s','now'),NEW.code,owner,'Выдача',0 FROM cars WHERE plate=NEW.vin; END;
 INSERT INTO hist382 SELECT strftime('%s','now'),code,owner,'На момент обновления',0 FROM reg08 JOIN cars ON vin=plate WHERE NOT EXISTS(SELECT 1 FROM hist382 h WHERE h.code=reg08.code);''')
def log(c,t,x,i,s,n=0):c.execute('INSERT INTO hist382 VALUES(?,?,?,?,?)',(t,x,i,s,n))
def store(c,t,i,x,s,n=0):
 c.execute('INSERT INTO box382(uid,code) VALUES(?,?)',(i,x));log(c,t,x,i,s,n)
def money(c,i,n):
 c.create_function('reason37',0,lambda:'номера 08');q=c.execute
 if not q('UPDATE players SET cash=cash+? WHERE id=? AND cash+?>=0',(n,i,n)).rowcount:
  if n>0:raise RuntimeError('Нет получателя')
  return False
 k='plus' if n>0 else 'minus';q(f'UPDATE ledger SET {k}={k}+? WHERE uid=?',(abs(n),i));return True
def settle(c,t):
 for sid,item,price,buyer,seller,x in c.execute('SELECT s.id,item,price,bidder,uid,code FROM sale382 s JOIN box382 b ON item=b.id WHERE ends>0 AND ends<=?',(t,)).fetchall():
  if buyer:
   money(c,seller,price);c.execute('UPDATE box382 SET uid=? WHERE id=?',(buyer,item));log(c,t,x,buyer,'Аукцион',price)
  c.execute('DELETE FROM sale382 WHERE id=?',(sid,))
def draw(c,k):
 import plates08 as p
 z=secrets.randbelow(100)
 for rank,w in enumerate(plans[k][1]):
  z-=w
  if z<0:break
 for _ in range(400):
  l=''.join(secrets.choice(p.LETTERS) for _ in range(3));n=secrets.randbelow(999)+1
  if rank>=3:l=l[0]*3
  if rank in (2,4):n=111*(1+secrets.randbelow(9))
  x=f'{l[0]}{n:03}{l[1:]}'
  if grade(x)==rank and x not in elite and x not in p.PRICES and not c.execute('SELECT 1 FROM reg08 WHERE code=? UNION ALL SELECT 1 FROM val382 WHERE code=?',(x,x)).fetchone():return x
 return None
def B(label,s):return (label,'@box '+s,'')
def ui(c,i,t,r,s,finish,selected):
 import plates08 as p,garage as g
 q=c.execute;w=s.split();op=w[0];rub=p.rub;fmt=p.fmt;one=lambda sql,*a:q(sql,a).fetchone();role=gm.role(c,i)
 def show(text,bb=None,ask=''):
  return finish(text,(bb or [])+[[B('Номера 08','home'),'Транспорт','Меню']],'транспорт','@box '+ask if ask else '')
 def value(x):
  z=one('SELECT rank,value FROM val382 WHERE code=?',x);k=grade(x);return tuple(z) if z else (k,p.PRICES.get(x,prices[k]))
 def card(x):
  k,v=value(x);return fmt(x)+' · '+names[k]+'\nОценка: '+rub(v)+('\n👑 '+elite[x] if x in elite else '')
 def who(j):
  a=one('SELECT num FROM residents WHERE uid=?',j);return f'#{a[0]}' if a else 'Резерв'
 def owner(x):return one('SELECT owner FROM cars JOIN reg08 ON plate=vin WHERE code=? UNION ALL SELECT uid FROM box382 WHERE code=?',x,x)
 def page(sql,args,cmd,n):
  data=q(sql+' LIMIT 7 OFFSET ?',(*args,n*6)).fetchall()
  nav=([B('Ранее',f'{cmd} {n-1}')] if n else [])+([B('Далее',f'{cmd} {n+1}')] if len(data)>6 else [])
  return data[:6],([nav] if nav else [])
 def pairs(a):return [a[j:j+2] for j in range(0,len(a),2)]
 def confirm(text,action):return show(text,[[B('Подтвердить',action),B('Отмена','home')]])
 m=r['car']-100;car=p.car(c,i,m);valid=car and not car['lot'];label=g.label(m)+' · '+fmt(car['code']) if car else 'Без активной машины'
 if op=='home':
  rows=[[B('Хранилище','list 0'),B('Снять номер','off')],[B('Каталог','catalog'),B('Случайный номер','random')],[B('Рынок номеров','market 0'),B('Аукционы','auction 0')],[B('Проверить номер','find'),B('Элита 08','elite')],[B('Коллекционеры','top'),B('Дорогие сделки','deals')]]
  return finish('🔢 Регион 08\n'+label+('\n'+elite[car['code']] if car and car['code'] in elite else '')+'\nВ хранилище: '+str(one('SELECT count(*) FROM box382 WHERE uid=?',i)[0]),rows+[['Транспорт','Меню']],'транспорт')
 if op=='elite':return show('👑 Элита 08\n\n'+'\n'.join(fmt(x)+' · '+z for x,z in elite.items()))
 if op=='find':
  if len(w)==1:return show('Госномер · М123КЕ 08',ask='find')
  x=p.parse(''.join(w[1:]));
  if not x:return show('Неверный формат · М123КЕ 08',ask='find')
  a=owner(x);lines=[card(x),'Владелец: '+(who(a[0]) if a else 'свободен'),'Последние изменения']
  for ts,j,event,n in q('SELECT * FROM (SELECT stamp,uid,action,amount FROM hist382 WHERE code=? ORDER BY stamp DESC,rowid DESC LIMIT 8)',(x,)):lines.append(datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).strftime('%d.%m.%y')+' '+who(j)+' · '+event+(' '+rub(n) if n else ''))
  return show('\n'.join(lines),[[B('Другой номер','find')]])
 if op=='top':
  totals={}
  for j,x,override in q('SELECT owner,code,value FROM cars JOIN reg08 ON plate=vin LEFT JOIN val382 USING(code) UNION ALL SELECT uid,code,value FROM box382 LEFT JOIN val382 USING(code) WHERE uid>0'):
   totals[j]=totals.get(j,0)+(override if override is not None else p.PRICES.get(x,prices[grade(x)]))
  return show('🏆 Коллекционеры\n'+'\n'.join(who(j)+' · '+rub(n) for j,n in sorted(totals.items(),key=lambda z:-z[1])[:10]))
 if op=='deals':return show('💰 Дорогие сделки\n'+('\n'.join(fmt(x)+' · '+rub(n) for x,n in q("SELECT code,amount FROM hist382 WHERE action IN ('Аукцион','Рынок') ORDER BY amount DESC LIMIT 10")) or 'Пока нет сделок.'))
 if r['jail']>t:return show('Недоступно во время ареста.')
 if op=='catalog':return p.ui(c,i,t,r,'home',finish,selected)
 if op=='list':
  items,nav=page('SELECT b.id,code,s.id FROM box382 b LEFT JOIN sale382 s ON item=b.id WHERE uid=? ORDER BY b.id DESC',(i,),'list',int(w[1]));return show('📦 Хранилище\n'+('\n'.join(fmt(x)+(' · лот' if sid else ' · '+rub(value(x)[1])) for u,x,sid in items) or 'Пока пусто.'),pairs([B(fmt(x),f'lot {sid}' if sid else f'item {u}') for u,x,sid in items])+nav)
 if op in ('off','detach'):
  if not valid:return show('Нужна активная машина вне продажи.')
  x=car['code'];v=car['plate']
  if op=='off':return confirm(label+'\nНомер перейдёт в хранилище. Замена на случайный номер: 5 000 ₽.',f'detach {v} {x}')
  if selected and w[1:]==[str(v),x]:
   if not money(c,i,-5000):return show('Недостаточно наличных.')
   q('DELETE FROM reg08 WHERE vin=?',(v,));store(c,t,i,x,'Снятие');return show('В хранилище: '+fmt(x)+'\nНовый: '+fmt(p.issue(c,v)),[[B('Хранилище','list 0')]])
 if op=='random':return show('🎲 Случайный номер в хранилище',[[B(rub(a),f'odds {j}')] for j,(a,_) in enumerate(plans)])
 if op in ('odds','roll'):
  k=int(w[1]);cost,odds=plans[k]
  if op=='odds':return confirm('Стоимость: '+rub(cost)+'\n'+'\n'.join(f'{a}: {b}%' for a,b in zip(names,odds))+'\nЕсли серия исчерпана, списания нет.',f'roll {k}')
  if selected:
   x=draw(c,k)
   if not x:return show('Нет доступного варианта. Списания нет.')
   if not money(c,i,-cost):return show('Недостаточно наличных.')
   store(c,t,i,x,'Случайная выдача',cost);return show('✅ В хранилище\n'+card(x),[[B('Хранилище','list 0')]])
 if op in ('item','fit','swap','sell','publish'):
  u=int(w[1]);z=one('SELECT code FROM box382 WHERE id=? AND uid=? AND NOT EXISTS(SELECT 1 FROM sale382 WHERE item=?)',u,i,u)
  if not z:return show('Номер недоступен.')
  x=z[0]
  if op=='item':return show(card(x),[[B('На машину',f'fit {u}'),B('История',f'find {x}')],[B('Продать',f'sell {u} 0'),B('На аукцион',f'sell {u} 1')],[B('Хранилище','list 0')]])
  if op in ('fit','swap'):
   if not valid:return show('Нужна активная машина вне продажи.')
   v=car['plate'];old=car['code']
   if op=='fit':return confirm(label+' → '+fmt(x)+'\nСтарый номер останется в хранилище.',f'swap {u} {v} {old}')
   if selected and w[2:]==[str(v),old]:
    q('DELETE FROM box382 WHERE id=?',(u,));q('UPDATE reg08 SET code=? WHERE vin=?',(x,v));store(c,t,i,old,'Снятие');log(c,t,x,i,'Установка');return show('✅ '+g.label(m)+' · '+fmt(x),[['Паспорт']])
  else:
   auction=int(w[2]);text='Аукцион на 24 часа · стартовая цена' if auction else 'Цена продажи'
   if len(w)!=4 or not 1<=gm.number(w[3])<=100000000:return show(text+' от 1 до 100 000 000 ₽',ask=f'sell {u} {auction}')
   amount=int(w[3]);
   if op=='sell':return confirm(fmt(x)+'\n'+text+': '+rub(amount),f'publish {u} {auction} {amount}')
   if selected:
    sid=q('INSERT INTO sale382(item,price,ends) VALUES(?,?,?)',(u,amount,t+86400 if auction else 0)).lastrowid;return show('Опубликовано: '+fmt(x),[[B('Мой лот',f'lot {sid}')]])
 if op in ('market','auction'):
  items,nav=page('SELECT s.id,code,price FROM sale382 s JOIN box382 b ON item=b.id WHERE (ends>0)=? ORDER BY s.id DESC',(int(op=='auction'),),op,int(w[1]));return show(('Аукционы' if op=='auction' else 'Рынок номеров')+'\n'+('\n'.join(fmt(x)+' · '+rub(n) for sid,x,n in items) or 'Нет лотов.'),pairs([B(fmt(x),f'lot {sid}') for sid,x,n in items])+nav)
 if op in ('lot','cancel','deal','pay'):
  sid=int(w[1]);z=one('SELECT item,price,ends,bidder,uid,code FROM sale382 s JOIN box382 b ON item=b.id WHERE s.id=?',sid)
  if not z:return show('Лот закрыт.')
  u,n,end,bid,j,x=z;amount=n+(max(1,n//20) if bid else 0);text=card(x)+'\nПродавец: '+who(j)+'\nЦена: '+rub(n)
  if end:text+=f'\nОсталось: {(end-t+59)//60} мин.\nЛидер: '+(who(bid) if bid else 'нет ставок')
  if op=='lot':return show(text,([[B('Снять с продажи',f'cancel {sid}')]] if not bid else []) if i==j else ([] if i==bid else [[B('Ставка' if end else 'Купить',f'deal {sid} {amount}')]]))
  if op=='cancel' and i==j and not bid and selected:q('DELETE FROM sale382 WHERE id=?',(sid,));return show('Лот снят.')
  if i in (bid,j) or len(w)!=3 or int(w[2])!=amount:return show('Условия изменились.')
  if op=='deal':return confirm(text+'\n'+('Ставка: ' if end else 'К оплате: ')+rub(amount),f'pay {sid} {amount}')
  if op=='pay' and selected:
   if not money(c,i,-amount):return show('Недостаточно наличных.')
   if end:
    if bid:money(c,bid,n)
    q('UPDATE sale382 SET bidder=?,price=? WHERE id=?',(i,amount,sid));return show('Ставка принята: '+rub(amount))
   money(c,j,n);q('DELETE FROM sale382 WHERE id=?',(sid,));q('UPDATE box382 SET uid=? WHERE id=?',(i,u));log(c,t,x,i,'Рынок',n);return show('В хранилище: '+fmt(x))
 if op=='admin' and role>=3:return show('🔢 Управление номерами',[[B('Выдать в хранилище','grant'),B('Владелец номера','find')]]+([[B('Резерв','reserve'),B('Изъять','take')],[B('Оценка','value')]] if role==5 else []))
 if op in ('grant','reserve','take','value','apply') and role>=3:
  apply=op=='apply'
  if apply:w=w[1:];op=w[0]
  if op!='grant' and role!=5:return show('Только для владельца.')
  if op=='grant' and len(w)==1:return show('Игровой #номер или ID ВК',ask='grant')
  j=gm.resolve(c,w[1]) if op=='grant' else 0
  if op=='grant' and (not one('SELECT 1 FROM players WHERE id=?',j) or not p.can(c,i,j)):return show('Нет прав или игрок не найден.')
  x=p.parse(w[1]) if apply and op=='take' else p.parse(''.join(w[2:] if op=='grant' else w[1:])) if op!='value' or len(w)<4 else p.parse(w[1])
  if not x:return show('Номер без пробелов · М123КЕ',ask=op+(f' {j}' if j else ''))
  a=owner(x);desc=card(x);action=op+' '+(str(j)+' ' if j else '')+x
  if op=='value':
   if len(w)!=4 or not 1<=gm.number(w[2])<=6 or not 1<=gm.number(w[3])<=100000000:return show(desc+'\nРедкость 1–6 и оценка в ₽ через пробел',ask='value '+x)
   action+=' '+' '.join(w[2:]);desc+='\n'+names[int(w[2])-1]+' · '+rub(int(w[3]))
  elif op=='take':
   if not a:return show('Номер свободен.')
   desc+='\nИзъять у '+who(a[0])+' и освободить?';action+=' '+str(a[0])
  else:
   if a:return show('Номер занят.')
   desc+='\n'+('Выдать '+who(j) if j else 'Зарезервировать')
  if not apply:return confirm(desc,'apply '+action)
  if not selected:return show('Подтверждение устарело.')
  if op=='value':q('INSERT OR REPLACE INTO val382 VALUES(?,?,?)',(x,int(w[2])-1,int(w[3])))
  elif op=='take':
   if str(a[0])!=w[2]:return show('Владелец изменился.')
   v=one('SELECT vin FROM reg08 WHERE code=?',x)[0]
   if one('SELECT 1 FROM sale382 WHERE item=?',-v) or one('SELECT 1 FROM lots WHERE plate=?',v):return show('Сначала снимите лот.')
   if v<0:q('DELETE FROM box382 WHERE id=?',(-v,))
   else:q('DELETE FROM reg08 WHERE vin=?',(v,));p.issue(c,v)
   log(c,t,x,a[0],'Изъятие')
  else:store(c,t,j,x,'Выдача' if j else 'Резерв')
  gm.audit(c,i,t,'08 '+action);return show('Готово: '+fmt(x))
 return show('Меню устарело.')
