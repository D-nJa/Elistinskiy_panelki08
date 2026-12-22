import datetime,random,time,town,plates08 as p
DAY=86400
def day(t):return (t+10800)//DAY
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS city394(id INTEGER PRIMARY KEY,start INTEGER,budget INTEGER);
 CREATE TABLE IF NOT EXISTS cand394(term INTEGER,uid INTEGER,PRIMARY KEY(term,uid));
 CREATE TABLE IF NOT EXISTS vote394(term INTEGER,uid INTEGER,choice INTEGER,PRIMARY KEY(term,uid));
 CREATE INDEX IF NOT EXISTS voter394 ON vote394(term,choice);
 CREATE TABLE IF NOT EXISTS news394(ts INTEGER,uid INTEGER,body TEXT);
 CREATE TABLE IF NOT EXISTS feast394(d INTEGER PRIMARY KEY);
 CREATE TABLE IF NOT EXISTS work394(d INTEGER,uid INTEGER,n INTEGER,PRIMARY KEY(d,uid));
 CREATE INDEX IF NOT EXISTS jobs394 ON work394(uid,d);
 CREATE TABLE IF NOT EXISTS win394(d INTEGER PRIMARY KEY);
 CREATE TABLE IF NOT EXISTS claim40(uid INTEGER,kind TEXT,n INTEGER,PRIMARY KEY(uid,kind,n));''');c.execute('INSERT OR IGNORE INTO city394 VALUES(1,?,10000)',(day(time.time()),));c.commit()
def event(d):return [('Ярмарка',40),('День мастеров',70),('Фестиваль степи',100),('День города',130),('Деловой форум',60)][d%5]
def work(c,i,t):
 d=day(t);q=c.execute;q('INSERT INTO work394 VALUES(?,?,1) ON CONFLICT(d,uid) DO UPDATE SET n=n+1',(d,i));q('UPDATE city394 SET budget=budget+10');return __import__('winter510').extra(c,t)+event(d)[1]+50*bool(q('SELECT 1 FROM feast394 WHERE d=?',(d,)).fetchone())
def B(x,s):return (x,'@live '+s,'')
def rows(v):return [v[k:k+2] for k in range(0,len(v),2)]
def ui(c,i,t,r,s,finish,sel,raw):
 q=c.execute;one=lambda sql,*a:q(sql,a).fetchone();w=s.split();op=w[0];d=day(t);start,budget=one('SELECT start,budget FROM city394');term=(d-start)//14;season=(d-start)//30;first=start+season*30;rub=p.rub;name=lambda j:'#%d'%one('SELECT num FROM residents WHERE uid=?',j)[0];may=one('SELECT choice,count(*) n FROM vote394 WHERE term=? GROUP BY choice ORDER BY n DESC,choice LIMIT 1',term-1);mayor=may[0] if may else 0
 def out(text,bb=None,ask=''):return finish(text,(bb or [])+[[B('Город','home'),'Меню']],'элиста','@live '+ask if ask else '')
 def valid():return sel and int(w[-1])==d
 def ok(text,cmd):return out(text,[[B('Подтвердить',cmd+' '+str(d)),B('Отмена','home')]])
 def money(n):
  c.create_function('reason37',0,lambda:'Элиста 4.0');k='plus' if n>0 else 'minus'
  if not q('UPDATE players SET cash=cash+? WHERE id=? AND cash+?>=0',(n,i,n)).rowcount:return False
  q(f'UPDATE ledger SET {k}={k}+? WHERE uid=?',(abs(n),i));return True
 def claimed(k,n):return one('SELECT 1 FROM claim40 WHERE uid=? AND kind=? AND n=?',i,k,n)
 def award(k,n,v,x):
  if not valid() or not q('INSERT OR IGNORE INTO claim40 VALUES(?,?,?)',(i,k,n)).rowcount:return out('Уже получено или меню устарело.')
  money(v);q('UPDATE players SET xp=xp+? WHERE id=?',(x,i));return out(f'🎁 +{rub(v)} · +{x} опыта',[[B('Сезон 4.0','season')]])
 if op=='home':
  dt=datetime.datetime.fromtimestamp(t+10800,datetime.timezone.utc);weather=__import__('winter510').weather(t)[0];online=one('SELECT count(*) FROM presence WHERE last>=?',t-300)[0];title,extra=event(d);extra+=__import__('winter510').extra(c,t)+50*bool(one('SELECT 1 FROM feast394 WHERE d=?',d));return finish(f'🌇 Элиста · {dt:%H:%M} МСК\n'+__import__('city500').clock(t)[1][1]+f' · {weather}\nАктивны за 5 минут: {online}\n{title} · +{extra} ₽ за смену',[[B('Мэрия','hall'),B('Новости','news'),B('Топ дня','top')],[B('Маршрутка','bus 0'),B('Таксопарк','taxi 0'),B('Клиника','clinic')],[B('Сезон 4.0','season'),B('Календарь','calendar')],['Элиста','Меню']],'элиста')
 if op=='news':return out('📰 '+event(d)[0]+'\n'+('\n'.join(datetime.datetime.fromtimestamp(ts+10800,datetime.timezone.utc).strftime('%d.%m')+' · '+name(j)+' · '+txt for ts,j,txt in q('SELECT * FROM news394 ORDER BY rowid DESC LIMIT 6')) or 'Нет сообщений мэрии.'))
 if op=='hall':
  bb=[[B('Кандидаты','votes 0'),B('Выдвинуться','run')]]
  if mayor==i:bb.append([B('Опубликовать','write'),B('Праздник','fund')])
  return out('🏛 Мэр: '+(name(mayor) if mayor else 'нет избранного')+'\nБюджет: '+rub(budget)+f'\nДо подведения итогов: {14-(d-start)%14} дн.\nОдин голос за цикл. При равенстве решает меньший номер игрока.',bb)
 if op=='votes':
  n=int(w[1]);data=q('SELECT a.uid,count(b.uid) FROM cand394 a LEFT JOIN vote394 b ON a.term=b.term AND b.choice=a.uid WHERE a.term=? GROUP BY a.uid ORDER BY a.uid LIMIT 7 OFFSET ?',(term,6*n)).fetchall();nav=([B('Ранее',f'votes {n-1}')] if n else [])+([B('Далее',f'votes {n+1}')] if len(data)>6 else []);return out('Кандидаты\n'+('\n'.join(name(j)+f' · {v}' for j,v in data[:6]) or 'Список пуст.'),rows([B(name(j),f'pick {j} {term}') for j,v in data[:6]])+([nav] if nav else []))
 if op=='top':
  win=one('SELECT uid FROM work394 WHERE d=? ORDER BY n DESC,uid LIMIT 1',d-1);return out('🏆 Смены сегодня\n'+('\n'.join(name(j)+' · '+str(n) for j,n in q('SELECT uid,n FROM work394 WHERE d=? ORDER BY n DESC,uid LIMIT 10',(d,))) or 'Ещё нет смен.')+'\nВчера: '+(name(win[0]) if win else '—'),[[B('Забрать 1 000 ₽',f'win {d}')]] if win and win[0]==i and not one('SELECT 1 FROM win394 WHERE d=?',d-1) else [])
 if r['jail']>t:return out('Доступно после освобождения.')
 if op=='win' and valid():
  if one('SELECT 1 FROM (SELECT uid FROM work394 WHERE d=? ORDER BY n DESC,uid LIMIT 1) WHERE uid=?',d-1,i) and q('INSERT OR IGNORE INTO win394 VALUES(?)',(d-1,)).rowcount:money(1000);return out('Победа дня · +1 000 ₽')
 if op=='run':
  if r['shifts']<10:return out('Для участия нужны 10 смен.')
  q('INSERT OR IGNORE INTO cand394 VALUES(?,?)',(term,i));return out('Кандидат зарегистрирован.',[[B('Кандидаты','votes 0')]])
 if op in ('pick','vote') and int(w[2])==term:
  j=int(w[1]);
  if not one('SELECT 1 FROM cand394 WHERE uid=? AND term=?',j,term):return out('Нет кандидата.')
  if op=='pick':return ok('Отдать голос за '+name(j)+'?',f'vote {j} {term}')
  if valid():return out('Голос принят.' if q('INSERT OR IGNORE INTO vote394 VALUES(?,?,?)',(term,i,j)).rowcount else 'Вы уже голосовали.')
 if i==mayor and op=='write':
  if len(w)==1:return out('Городская новость · до 180 символов',ask='write')
  if not 1<=len(raw)<=180 or one('SELECT 1 FROM news394 WHERE ts>?',t-600):return out('До 180 символов, раз в 10 минут.')
  q('INSERT INTO news394 VALUES(?,?,?)',(t,i,raw));return out('Опубликовано.',[[B('Новости','news')]])
 if i==mayor and op=='fund':return ok('Праздник до полуночи: +50 ₽ за каждую смену всем. Из бюджета 5 000 ₽.','fiesta')
 if i==mayor and op=='fiesta' and valid():
  if budget<5000 or not q('INSERT OR IGNORE INTO feast394 VALUES(?)',(d,)).rowcount:return out('Уже проведено или не хватает бюджета.')
  q('UPDATE city394 SET budget=budget-5000');return out('Праздник начался!')
 if op in ('bus','taxi'):
  n=int(w[1]);a=6*n;links=[B(x,f'trip {op} {j}') for j,x in enumerate(town.areas[a:a+6],a+1) if j!=r['area']];nav=([B('Ранее',f'{op} {n-1}')] if n else [])+([B('Далее',f'{op} {n+1}')] if a+6<len(town.areas) else []);return out('Маршрутка · 35 ₽ · +5 энергии' if op=='bus' else 'Такси · 150 ₽ · +15 энергии',rows(links)+[nav])
 if op in ('trip','ride'):
  j=int(w[2]);v,e=(35,5) if w[1]=='bus' else (150,15)
  if op=='trip':return ok(town.areas[j-1]+f' · {v} ₽\nДо +{e} энергии.',f'ride {w[1]} {j}')
  if valid() and r['area']!=j and money(-v):
   q('UPDATE residents SET area=? WHERE uid=?',(j,i));q('UPDATE life SET energy=min(100+home*10,energy+?) WHERE id=?',(e,i));q('UPDATE city394 SET budget=budget+?',(v,));return out('📍 '+town.areas[j-1],([['Ферма']] if j==14 else [['Администрация']] if j==15 else [])+[['Карта','Репутация']])
  return out('Проверьте баланс и район.')
 if op=='clinic':return ok('Выезд врача · 300 ₽\nВосстановить здоровье до 100%.','heal')
 if op=='heal' and valid():
  if r['health']>=100 or not money(-300):return out('Лечение не требуется или не хватает средств.')
  q('UPDATE residents SET health=100 WHERE uid=?',(i,));q('UPDATE city394 SET budget=budget+300');return out('Здоровье восстановлено.')
 n=(one('SELECT n FROM work394 WHERE d=? AND uid=?',d,i) or [0])[0];total=one('SELECT coalesce(sum(n),0) FROM work394 WHERE uid=? AND d BETWEEN ? AND ?',i,first,d)[0];level=min(50,total//2);kind='season'+str(season)
 if op=='season':
  nextlvl=one('SELECT coalesce(max(n),0)+1 FROM claim40 WHERE uid=? AND kind=?',i,kind)[0];bb=[[B('Задачи дня','daily'),B('Календарь','calendar')]]
  if nextlvl<=level:bb.insert(0,[B(f'Забрать ур. {nextlvl}',f'level {nextlvl} {d}')])
  return out(f'🏆 Сезон {season+1} · Дети панелек\nДень {d-first+1}/30 · уровень {level}/50\nСмен: {total} · 2 смены за уровень\nЗа уровень: 100 ₽ × уровень и 10 опыта.\nНаграды доступны до конца сезона.',bb)
 if op=='level' and valid():
  a=int(w[1]);
  if 1<=a<=level and (a==1 or claimed(kind,a-1)):return award(kind,a,100*a,10)
 if op=='calendar':
  v=100+50*(d-first)+ (3000 if d-first==29 else 0);return out(f'📆 День {d-first+1}/30 · {rub(v)}\nОбщий календарь сезона. Пропущенные дни не переносятся.',[] if claimed('gift',d) else [[B('Получить подарок',f'gift {d}')]])
 if op=='gift':return award('gift',d,100+50*(d-first)+(3000 if d-first==29 else 0),5)
 if op in ('daily','task'):
  goals=[1,3,5];bb=[];lines=['📋 Смены за сегодня: '+str(n)]
  for a in goals:
   done=claimed('task'+str(a),d);lines.append(f'{a} смен · {a*100} ₽'+(' ✓' if done else ''))
   if n>=a and not done:bb.append([B('Забрать '+rub(100*a),f'task {a} {d}')])
  if op=='task' and int(w[1]) in goals and n>=int(w[1]):return award('task'+w[1],d,int(w[1])*100,5)
  return out('\n'.join(lines),bb)
 return out('Обновите раздел.')
