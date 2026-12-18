import re,datetime,town,garage,plates08 as p
roles=['Новичок','Участник','Старший','Куратор','Управляющий','Заместитель','Лидер']
titles=['Житель','Дворовый','Свой человек','Уважаемый','Бригадир','Авторитет','Смотрящий','Легенда улиц','Хозяин района','Легенда Элисты']
steps=[0,50,150,300,500,1000,2500,5000,7500,10000]
plots=[('Саяна нашла в старой панельке коробку с фотографиями снесённого двора. Кому доверить архив?','Городскому музею','Старшим двора','Музей открыл выставку.','Соседи узнали на фото своих родителей.'),('Вечером во дворе погас свет. На стене дома уже натянут экран для кинопоказа.','Перенести в клуб','Рассказать байки','В клубе не осталось свободных мест.','До полуночи двор слушал истории.'),('На площади спорят, что нарисовать на пустой стене. Художница ждёт твоего решения.','Степные тюльпаны','Портреты соседей','На стене расцвела весна.','Теперь у каждого подъезда своё лицо.'),('Бывший гонщик Бадма отдаёт ключи от старого гаража. Чем станет это место?','Мастерской','Клубом водителей','Местные ребята собрали первый велосипед.','По пятницам весь двор собирается здесь.')] 
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS org393(g TEXT PRIMARY KEY,tag TEXT UNIQUE,hq INTEGER DEFAULT 0,car INTEGER DEFAULT 0,news TEXT DEFAULT '');
 CREATE TABLE IF NOT EXISTS rank393(uid INTEGER PRIMARY KEY,lvl INTEGER);
 CREATE TABLE IF NOT EXISTS log393(g TEXT,ts INTEGER,body TEXT);
 CREATE INDEX IF NOT EXISTS logs393 ON log393(g,ts);
 CREATE TABLE IF NOT EXISTS week393(w INTEGER,g TEXT,area INTEGER,n INTEGER,PRIMARY KEY(w,g,area));
 CREATE TABLE IF NOT EXISTS day393(d INTEGER,g TEXT,n INTEGER,PRIMARY KEY(d,g));
 CREATE TABLE IF NOT EXISTS worker393(d INTEGER,g TEXT,uid INTEGER,PRIMARY KEY(d,g,uid));
 CREATE TABLE IF NOT EXISTS pay393(uid INTEGER PRIMARY KEY,d INTEGER);
 CREATE TABLE IF NOT EXISTS prize393(w INTEGER PRIMARY KEY,g TEXT);
 CREATE TABLE IF NOT EXISTS plot393(uid INTEGER PRIMARY KEY,d INTEGER,chapter INTEGER,choice INTEGER);
 CREATE TABLE IF NOT EXISTS jail393(uid INTEGER,ts INTEGER,PRIMARY KEY(uid,ts));
 CREATE TABLE IF NOT EXISTS act393(uid INTEGER PRIMARY KEY,ts INTEGER);
 CREATE TRIGGER IF NOT EXISTS leave393 AFTER UPDATE OF crew ON life WHEN OLD.crew<>NEW.crew BEGIN DELETE FROM rank393 WHERE uid=NEW.id;END;
 CREATE TRIGGER IF NOT EXISTS boss393 AFTER UPDATE OF boss ON unions BEGIN DELETE FROM rank393 WHERE uid=NEW.boss;END;
 CREATE TRIGGER IF NOT EXISTS disband393 AFTER DELETE ON unions BEGIN DELETE FROM org393 WHERE g=OLD.name;DELETE FROM week393 WHERE g=OLD.name;DELETE FROM day393 WHERE g=OLD.name;DELETE FROM log393 WHERE g=OLD.name;END;
 CREATE TRIGGER IF NOT EXISTS remove_worker401 AFTER DELETE ON unions BEGIN DELETE FROM worker393 WHERE g=OLD.name;END;
 CREATE TRIGGER IF NOT EXISTS arrest393 AFTER UPDATE OF jail ON players WHEN NEW.jail>OLD.jail AND NEW.jail>0 BEGIN INSERT OR IGNORE INTO jail393 VALUES(NEW.id,NEW.jail);END;''')
def day(t):return (t+10800)//86400
def week(t):return (day(t)+3)//7
def log(c,g,t,text):c.execute('INSERT INTO log393 VALUES(?,?,?)',(g,t,text))
def mission(c,g,a,t,i):
 c.execute('INSERT OR IGNORE INTO worker393 VALUES(?,?,?)',(day(t),g,i))
 q=c.execute;d=day(t);w=week(t);a0=q('SELECT hq,car FROM org393 WHERE g=?',(g,)).fetchone() or (0,0);pts=1+a0[0]+bool(a0[1]);prev=q('SELECT g FROM week393 WHERE w=? AND area=? ORDER BY n DESC,g LIMIT 1',(w,a)).fetchone()
 q('INSERT INTO week393 VALUES(?,?,?,?) ON CONFLICT(w,g,area) DO UPDATE SET n=n+excluded.n',(w,g,a,pts));q('INSERT INTO day393 VALUES(?,?,1) ON CONFLICT(d,g) DO UPDATE SET n=n+1',(d,g));n=q('SELECT n FROM day393 WHERE d=? AND g=?',(d,g)).fetchone()[0];fund=100+(1000 if n==5 else 0)+(50 if prev and prev[0]==g else 0);q('UPDATE unions SET fund=fund+? WHERE name=?',(fund,g));log(c,g,t,f'Поручение · +{fund} ₽');return f'\nКоманда: +{pts} влияния · +{fund} ₽ в казну.'
def B(x,s):return (x,'@street '+s,'')
def ui(c,i,t,r,s,finish,sel,raw):
 q=c.execute;one=lambda sql,*args:q(sql,args).fetchone();w=s.split();op=w[0];g=r['crew'];d=day(t);wk=week(t);rub=p.rub;jailed=r['jail']>t
 def out(text,bb=None,ask=''):return finish(text,(bb or [])+[[B('Улицы','home'),'Меню']],'репутация','@street '+ask if ask else '')
 def yes(text,s):return out(text,[[B('Подтвердить',s),B('Отмена','home')]])
 def num(j):return '#%d'%one('SELECT num FROM residents WHERE uid=?',j)[0]
 if op=='home':
  k=sum(r['shadow']>=x for x in steps)-1
  scale=10 if k==9 else int(10*(r['shadow']-steps[k])/(steps[k+1]-steps[k]));meter='▰'*scale+'▱'*(10-scale)
  return finish(f"🌃 Улицы Элисты\n🎖 {titles[k]} · {k+1}/10\n⚖️ Путь: {r['path']}\n🔥 Авторитет: {r['shadow']}\n✨ Репутация: {r['rep']}"+(f"\n{meter}\nДо звания «{titles[k+1]}»: {steps[k+1]-r['shadow']}" if k<9 else ''),[[('Тени Элисты','@city home','')],[B('Истории двора','story'),B('Личное дело','file')],[B('Карта влияния','map'),B('Сезон','week')],['Организация','Репутация'],['Меню']],'репутация')
 if op=='file':
  dates=[datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).strftime('%d.%m %H:%M') for ts, in q('SELECT ts+10800 FROM jail393 WHERE uid=? ORDER BY ts DESC LIMIT 5',(i,))];return out('Аресты с 3.9.3: '+str(one('SELECT count(*) FROM jail393 WHERE uid=?',i)[0])+'\nНазначенные сроки освобождения · МСК\n'+'\n'.join(dates)+(f"\nДо выхода: {r['jail']-t} с" if jailed else '\nСейчас на свободе.'),[[B('Адвокат','law'),B('Библиотека','read')],['Суд']] if jailed else [])
 if op in ('law','hire','read') and jailed:
  if op=='law':return yes('Адвокат · 200 ₽\nСокращение оставшегося срока вдвое.',f"hire {r['jail']}")
  if op=='hire' and sel and int(w[1])==r['jail']:
   if not q('UPDATE players SET cash=cash-200,jail=? WHERE id=? AND cash>=200',(t+(r['jail']-t)//2,i)).rowcount:return out('Недостаточно денег.')
   q('UPDATE ledger SET minus=minus+200 WHERE uid=?',(i,));return out('Срок сокращён. Списано 200 ₽.',[[B('Личное дело','file')]])
  if op=='read' and sel:
   if one('SELECT 1 FROM act393 WHERE uid=? AND ts>?',i,t-180):return out('Повторное чтение через 3 минуты после предыдущего.')
   q('INSERT OR REPLACE INTO act393 VALUES(?,?)',(i,t));q('UPDATE players SET xp=xp+5 WHERE id=?',(i,));return out('📖 Книга о старой Элисте · +5 опыта.')
 if op in ('week','map','prize'):
  if op=='map':
   leaders={}
   for a,name,n in q('SELECT area,g,n FROM week393 WHERE w=? ORDER BY n DESC,g',(wk,)):leaders.setdefault(a,f'{name} · {n}')
   return out('Лидеры недели\n'+'\n'.join(x+' — '+leaders.get(a,'свободно') for a,x in enumerate(town.areas,1)),[['Влияние',B('Сезон','week')]])
  last=one('SELECT g,sum(n) total FROM week393 WHERE w=? GROUP BY g ORDER BY total DESC,g LIMIT 1',wk-1)
  if op=='prize' and sel and last and g==last[0] and q('INSERT OR IGNORE INTO prize393 VALUES(?,?)',(wk-1,g)).rowcount:
   q('UPDATE unions SET fund=fund+5000 WHERE name=?',(g,));log(c,g,t,'Победа недели · +5 000 ₽');return out('В казну поступило 5 000 ₽.')
  lines=[f'{name} · {score}' for name,score in q('SELECT g,sum(n) total FROM week393 WHERE w=? GROUP BY g ORDER BY total DESC,g LIMIT 10',(wk,))];return out('🏆 Неделя · до понедельника 00:00 МСК\n'+('\n'.join(lines) or 'Пока нет очков.')+'\nПобедитель прошлой недели: '+(last[0] if last else '—'),[[B('Забрать 5 000 ₽','prize')]] if last and g==last[0] and not one('SELECT 1 FROM prize393 WHERE w=?',wk-1) else [])
 if jailed:return out('До освобождения доступны суд и личное дело.',[[B('Личное дело','file'),'Суд']])
 if op in ('story','choice'):
  z=one('SELECT d,chapter,choice FROM plot393 WHERE uid=?',i);a=(z[1]+1)%len(plots) if z else 0
  if z and z[0]>=d:return out(plots[z[1]][3+z[2]]+'\nНовая история завтра.')
  story=plots[a]
  if op=='story':return out(story[0]+'\nПервый выбор: +5 репутации\nВторой: +5 авторитета',[[B(story[j+1],f'choice {a} {j} {d}')] for j in range(2)])
  if sel and int(w[1])==a and int(w[3])==d:
   j=int(w[2]);field=['rep','shadow'][j];q('INSERT OR REPLACE INTO plot393 VALUES(?,?,?,?)',(i,d,a,j));q(f'UPDATE ledger SET {field}={field}+5 WHERE uid=?',(i,));return out(story[3+j]+('\n+5 авторитета' if j else '\n+5 репутации'))
 u=one('SELECT * FROM unions WHERE name=?',g)
 if not u:return out('Нет организации.',[['Организация']])
 q('INSERT OR IGNORE INTO org393(g) VALUES(?)',(g,));_,tag,hq,car,news=one('SELECT * FROM org393 WHERE g=?',g);boss=u['boss'];leader=boss==i
 def rank(j):return 6 if j==boss else (one('SELECT lvl FROM rank393 WHERE uid=?',j) or [0])[0]
 lvl=rank(i);fund=u['fund'];count=(one('SELECT n FROM day393 WHERE d=? AND g=?',d,g) or [0])[0];wage=100+lvl*50;back=[[B('Штаб','base')]]
 def debit(n):return q('UPDATE unions SET fund=fund-? WHERE name=? AND fund>=?',(n,g,n)).rowcount
 if op=='base':
  text=f'🏢 {g} · {tag or "без тега"}\n{roles[lvl]} · {rub(fund)}\nШтаб: {hq}/3 · Гараж: '+(garage.label(car) if car else 'пусто')+f'\nЗадание: {min(count,5)}/5 поручений · 1 000 ₽\n'+(news or 'Нет объявлений.')
  bb=[[B('Состав','team 0'),B('Зарплата','pay')],[B('Имущество','assets'),B('Журнал штаба','log')],[B('Карта влияния','map'),B('Сезон','week')]]
  if lvl>=5:bb.append([B('Объявление','news')]+([B('Тег','tag')] if leader else []))
  return out(text,bb)
 if op=='log':return out('Журнал штаба\n'+'\n'.join(x for x, in q('SELECT body FROM log393 WHERE g=? ORDER BY rowid DESC LIMIT 10',(g,))),back)
 if op=='team':
  page=int(w[1]);members=q('SELECT id FROM life WHERE crew=? ORDER BY id LIMIT 7 OFFSET ?',(g,page*6)).fetchall();bb=[[B(num(j)+' · '+roles[rank(j)],f'member {j}')] for j, in members[:6]];nav=([B('Ранее',f'team {page-1}')] if page else [])+([B('Далее',f'team {page+1}')] if len(members)>6 else []);return out('Участники',bb+([nav] if nav else [])+back)
 if op in ('member','set'):
  j=int(w[1]);l=rank(j)
  if not one('SELECT 1 FROM life WHERE crew=? AND id=?',g,j):return out('Участник вышел.')
  if op=='member':return out(num(j)+' · '+roles[l],([[B('Повысить',f'set {j} {l+1}')]] if lvl>=5 and l+1<lvl else [])+([[B('Понизить',f'set {j} {l-1}')]] if lvl>=5 and 0<l<lvl else [])+back)
  a=int(w[2]);
  if sel and lvl>=5 and max(a,l)<lvl and abs(a-l)==1 and a>=0:
   q('INSERT OR REPLACE INTO rank393 VALUES(?,?)',(j,a));log(c,g,t,f'{num(i)} → {num(j)}: {roles[a]}');return out('Назначен: '+roles[a],back)
 if op in ('news','tag') and lvl>=5 and (op=='news' or leader):
  if len(w)==1:return out('Тег: 2–6 букв или цифр' if op=='tag' else 'Объявление до 160 символов',ask=op)
  if op=='tag':
   raw=raw.upper()
   if not re.fullmatch('[А-ЯЁA-Z0-9]{2,6}',raw) or one('SELECT 1 FROM org393 WHERE tag=?',raw):return out('Тег занят или неверный формат.',back)
  elif not 1<=len(raw)<=160:return out('Слишком длинный текст.',back)
  q(f'UPDATE org393 SET {op}=? WHERE g=?',(raw,g));log(c,g,t,num(i)+' · '+raw);return out('Сохранено.',back)
 if op=='pay':
  if count<5:return out('Команде нужно сдать 5 поручений сегодня.',[['Поручение']]+back)
  if not one('SELECT 1 FROM worker393 WHERE d=? AND g=? AND uid=?',d,g,i):return out('Нужно личное поручение за эту команду сегодня.',back)
  if one('SELECT 1 FROM pay393 WHERE uid=? AND d>=?',i,d):return out('Сегодня уже получено.',back)
  if not debit(wage):return out('Недостаточно средств в казне.',back)
  q('INSERT OR REPLACE INTO pay393 VALUES(?,?)',(i,d));q('UPDATE players SET cash=cash+? WHERE id=?',(wage,i));q('UPDATE ledger SET plus=plus+? WHERE uid=?',(wage,i));log(c,g,t,num(i)+' зарплата '+rub(wage));return out('Получено: '+rub(wage),back)
 if op=='assets':return out('Каждый уровень штаба и служебная машина дают по +1 очку за поручение. Авто остаётся у команды.',([[B('Штаб · '+rub(5000*(hq+1)),f'upgrade {hq}')]] if leader and hq<3 else [])+([[B('Лада · 10 000 ₽','garage')]] if leader and not car else [])+back)
 if leader and op in ('upgrade','garage','build','park'):
  auto=op in ('garage','park');price=10000 if auto else 5000*(hq+1)
  if (auto and car) or (not auto and (hq>=3 or int(w[1])!=hq)):return out('Имущество изменилось.')
  if op in ('upgrade','garage'):return yes('Из казны: '+rub(price),'park' if auto else f'build {hq}')
  if sel and debit(price):
   q('UPDATE org393 SET '+('car=7' if auto else 'hq=hq+1')+' WHERE g=?',(g,));log(c,g,t,('Авто' if auto else 'Штаб')+' −'+rub(price));return out('Имущество обновлено.',back)
  return out('Проверьте казну.',back)
 return out('Действие недоступно.',back)
