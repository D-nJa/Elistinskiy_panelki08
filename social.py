import manage378 as gm
import panel
import elista
import yard
import os,garage,json
roles=['Игрок','Помощник','Модератор','Администратор','Главный администратор','Владелец']
vips=['—','Bronze','Silver','Gold','Platinum','Diamond']
menus={'меню':['Профиль|Карта|Жизнь','Работа|Бонус|Промокод','Экономика|Транспорт','Сообщество|Помощь'],'сообщество':['Награды|VIP','Почта|Настройки','Достижения|Рефералы','Поддержка|Админ','Меню'],'экономика':['Предприятия|Мои фирмы|Прибыль','Финансы|Банк','Организация|Влияние','Меню'],'транспорт':['Автосалон|Гараж','Паспорт|Рынок','Такси|Курьер|Заезд','АЗС|СТО|Мойка','Меню'],'жизнь':['Карта|Магазин','Сон|Душ|Есть|Пить','Дом|Инвентарь','Меню']}
menus['двор']=['Семья|Семьи','Одежда|Телефоны|Гардероб','Питомцы|Питомец','Развлечения|Коллекция','Меню']
menus['меню'].append('Двор|Элиста')
menus['элиста']=['Квартира|Соседи|Кухня','Карта|Погода','Меню']
menus['начать']=menus['меню']
menus['меню']=['Профиль|Бонус|Статистика','Работа|Задания','Транспорт|Экономика','Жизнь|Двор|Элиста','Сообщество|Помощь']
menus['профиль']=['Выписка|Финансы','Карьера|Репутация','Инвентарь|Гараж','Меню']
menus['начать']=menus['старт']=menus['меню']
menus['экономика'].insert(1,'Бизнес|Доход|Выписка')
menus['награды']=['Бонус|Недельная награда','Меню']
def keyboard(s,ans,default):
 rows=['Подтвердить|Отмена'] if ans.startswith('❓') else menus.get(s,menus['меню'])
 return json.dumps({'one_time':False,'buttons':[[{'action':{'type':'text','label':b},'color':('positive' if b in ('Подтвердить','Бонус') else 'negative' if b=='Отмена' else 'secondary' if b in ('Меню','Помощь','Статистика') else 'primary')} for b in x.split('|')] for x in rows]},ensure_ascii=False) if rows else default
def install(c):
 yard.install(c);elista.install(c)
 c.executescript('''CREATE TABLE IF NOT EXISTS member(id INTEGER PRIMARY KEY,role INTEGER DEFAULT 0,vip INTEGER DEFAULT 0,ban INTEGER DEFAULT 0,streak INTEGER DEFAULT 0,ref INTEGER DEFAULT 0,week INTEGER DEFAULT -1,jobs INTEGER DEFAULT 0,claimed INTEGER DEFAULT 0,mail INTEGER DEFAULT 1,pending TEXT DEFAULT '',expiry INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS post(num INTEGER PRIMARY KEY,src INTEGER,dst INTEGER,body TEXT);
 CREATE TABLE IF NOT EXISTS tickets(num INTEGER PRIMARY KEY,src INTEGER,body TEXT,done INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS audit(num INTEGER PRIMARY KEY,stamp INTEGER,actor INTEGER,cmd TEXT);
 CREATE TABLE IF NOT EXISTS promo(code TEXT PRIMARY KEY,amount INTEGER,qty INTEGER);
 CREATE TABLE IF NOT EXISTS redeemed(code TEXT,uid INTEGER,PRIMARY KEY(code,uid));
 CREATE TABLE IF NOT EXISTS festival(id INTEGER PRIMARY KEY,untiltime INTEGER);''')
 gm.install(c)
def run(c,i,s,t,old):
 q=c.execute;owner=int(os.getenv('CITY_OWNER') or 0);w=s.split();op=w[0] if w else '';s=' '.join(w)
 def one(sql,*a):return q(sql,a).fetchone()
 def num(k):return int(w[k]) if len(w)>k and len(w[k])<=12 and w[k].isdecimal() else 0
 def member(j):return one('SELECT * FROM member WHERE id=?',j)
 def rank(j):return 5 if j==owner and j>0 else (member(j) or {'role':0})['role']
 def save(**d):q('UPDATE member SET '+','.join(k+'=?' for k in d)+' WHERE id=?',(*d.values(),i))
 def gift(j,x):
  q('UPDATE players SET cash=cash+? WHERE id=?',(x,j));q('UPDATE ledger SET plus=plus+? WHERE uid=?',(x,j))
 q('INSERT OR IGNORE INTO member(id) SELECT id FROM players WHERE id=?',(i,))
 if not member(i):old('профиль');q('INSERT INTO member(id) VALUES(?)',(i,))
 m=member(i);level=rank(i);a=num(1);b=num(2);week=(t+3*86400+10800)//604800
 if m['ban']>t and level!=5 and op not in ('жалоба','почта','поддержка'):return 'Доступ ограничен. Жалоба текст • Почта'
 if week!=m['week']:save(week=week,jobs=0,claimed=0);m=member(i)
 def stats():return one('SELECT * FROM players JOIN life USING(id) WHERE id=?',i)
 r=stats();festival=bool(one('SELECT 1 FROM festival WHERE untiltime>?',t));title='Магнат' if r['cash']>=100000 else 'Ветеран' if r['shifts']>=10 else 'Работяга' if r['shifts'] else 'Новичок'
 if s=='сообщество':return '🌃 Награды • VIP • Достижения • Рефералы • Почта • Настройки • Поддержка • Промо КОД. Для команд с ID используй ID ВК.'
 if s=='админ':return roles[level]+('\n1+ Жалобы • Ответ номер текст • Проверить ID\n2+ Бан ID минуты (0 навсегда) • Разбан ID\n3+ Выдать ID сумма • Уровень ID число • Вип ID 0–5\n4+ Журнал • Промокод код сумма лимит • Событие минуты\n5 Роль ID 0–4' if level else ' • нет доступа')
 if s=='поддержка':return 'Жалоба текст → ответ придёт в «Почта». Пиши в личные сообщения.'
 if op=='жалоба' and len(w)>1:
  if len(s[7:])>300:return 'Максимум 300 символов. Сократи обращение.'
  n=q('INSERT INTO tickets(src,body) VALUES(?,?)',(i,s[7:307])).lastrowid;return f'Обращение №{n} принято.'
 def post(j,text):q('INSERT INTO post(src,dst,body) VALUES(?,?,?)',(i,j,text[:350]))
 if s=='почта':return '✉ Последние 8 • Письмо ID текст\n'+'\n'.join(f'{j}: {x}' for j,x in q('SELECT src,body FROM post WHERE dst=? ORDER BY num DESC LIMIT 8',(i,)))
 if op=='письмо' and len(w)>2:
  if not member(a) or not member(a)['mail'] or a==i:return 'Получатель недоступен.'
  post(a,' '.join(w[2:]));return 'Отправлено.'
 if s=='настройки':return 'Личные письма: '+('да' if m['mail'] else 'нет')+'. Переключить: Письма да / Письма нет'
 if s in ('письма да','письма нет'):save(mail=int(w[1]=='да'));return 'Сохранено.'
 need={'жалобы':1,'ответ':1,'проверить':1,'бан':2,'разбан':2,'выдать':3,'уровень':3,'вип':3,'журнал':4,'промокод':4,'событие':4,'роль':5}
 if op in need and s!='вип':
  if level<need[op]:return 'Нет прав.'
  def log():q('INSERT INTO audit(stamp,actor,cmd) VALUES(?,?,?)',(t,i,s[:350]))
  if op=='журнал':return 'Журнал\n'+'\n'.join(f'{x} {y}: {z}' for x,y,z in q('SELECT stamp,actor,cmd FROM audit ORDER BY num DESC LIMIT 8'))
  if op=='жалобы':return 'Открытые обращения\n'+'\n'.join(f'№{n} • {j}: {x}' for n,j,x in q('SELECT num,src,body FROM tickets WHERE done=0 LIMIT 8'))
  if op=='ответ':
   z=one('SELECT src FROM tickets WHERE num=? AND done=0',a)
   if not z or len(w)<3:return 'Ответ номер текст'
   post(z[0],f'Поддержка №{a}: '+' '.join(w[2:]));q('UPDATE tickets SET done=1 WHERE num=?',(a,))
  elif op=='промокод':
   if not (len(w)==4 and w[1].isalnum() and 0<b<=1000000 and 0<num(3)<=10000):return 'Промокод лето 500 100'
   if not q('INSERT OR IGNORE INTO promo VALUES(?,?,?)',(w[1],b,num(3))).rowcount:return 'Код уже существует.'
  elif op=='событие':
   if not 1<=a<=1440:return 'Событие 60 — удвоение базового бонуса на 60 минут.'
   q('INSERT OR REPLACE INTO festival VALUES(1,?)',(t+a*60,))
  else:
   if not a or not one('SELECT id FROM players WHERE id=?',a):return 'Игрок не найден.'
   q('INSERT OR IGNORE INTO member(id) VALUES(?)',(a,))
   if op=='проверить':log();return old('профиль',a)+'\n'+roles[rank(a)]
   if rank(a)>=level and not (a==i==owner and level==5 and op in ('выдать','уровень','вип')):return 'Нельзя менять себя или старшего.'
   if op!='разбан' and (len(w)!=3 or not w[2].isdecimal() or len(w[2])>9):return 'Нужны ID и число.'
   if op=='бан':q('UPDATE member SET ban=? WHERE id=?',(t+b*60 if b else 10**15,a))
   elif op=='разбан':q('UPDATE member SET ban=0 WHERE id=?',(a,))
   elif op=='роль' and b<=4:q('UPDATE member SET role=? WHERE id=?',(b,a))
   elif op=='вип' and b<=5:q('UPDATE member SET vip=? WHERE id=?',(b,a))
   elif op=='выдать' and 0<b<=10000000:gift(a,b)
   elif op=='уровень' and 1<=b<=10000:q('UPDATE players SET xp=? WHERE id=?',((b-1)*100,a))
   else:return 'Число вне диапазона.'
  log();return 'Готово. Действие записано.'
 if s in ('vip','вип'):return f"VIP: {vips[m['vip']]} • Bronze / Silver / Gold / Platinum / Diamond. +50 ₽ за ступень к ежедневному бонусу. Назначает администрация."
 if s=='достижения':return f"Титул: {title}. Работяга — 1 смена, Ветеран — 10, Магнат — 100 000 ₽ наличными. Титул зависит от текущих показателей."
 if s=='рефералы':return f'Твой номер: #{one("SELECT num FROM residents WHERE uid=?",i)[0]}. Пригласил: '+str(one('SELECT count(*) FROM member WHERE ref=?',i)[0])+'. До первой смены: Друг ID. После 3 смен оба получают 300 ₽.'
 if s=='награды':return f"Серия: {m['streak']} • Бонус каждые 24–48 ч, +50 ₽ за шаг до 7-го дня. Событие ×2 на базу: {'да' if festival else 'нет'}.\nСмен за неделю: {m['jobs']}/10. Недельная награда: 1500 ₽. Сброс в понедельник по Москве."
 if r['jail']>t:
  if s=='профиль':
   old(s)
   return panel.profile(c,i,t,f"{roles[level]} • VIP {vips[m['vip']]}",title)
  return old(s)
 if s in ('выкупить','купить дом','бизнес') or s.startswith('открыть '):
  if one('SELECT area FROM residents WHERE uid=?',i)[0]==14:return '🌾 В Степи доступна только ферма.'
 result=elista.play(c,i,s,t,r)
 if result is not None:return result
 result=yard.run(c,i,s,t,r)
 if result is not None:return result
 if op=='друг':
  if not a or a==i or not member(a) or m['ref'] or r['shifts']:return 'Приглашение недоступно.'
  save(ref=a);return 'Приглашение принято.'
 if s=='недельная награда':
  if m['jobs']<10 or m['claimed']:return 'Награда недоступна.'
  save(claimed=1);gift(i,1500);return '+1500 ₽'
 if op=='промо' and len(w)==2:return gm.claim(c,i,w[1],t)
 if s=='отмена':save(pending='');return 'Отменено.'
 from money import cost
 def price(x):
  parts=x.split();k=int(parts[-1]) if parts and parts[-1].isdecimal() and len(parts[-1])<12 else 0
  key=' '.join(parts[:-1]);
  if key=='открыть' and 1<=k<=10:return cost[k-1]
  if key=='купить авто' and 1<=k<len(garage.prices):return garage.prices[k]
  if key=='купить лот':return (one('SELECT price FROM lots WHERE id=?',k) or [0])[0]
  if x=='купить дом' and r['home']<5:return 350000*(r['home']+1)**2
  if x=='бизнес':return 150000*(r['shop']+1)
  return 0
 if s=='подтвердить':
  save(pending='')
  if not m['pending'] or t>=m['expiry']:return 'Нет актуальной покупки.'
  s,p=m['pending'].split('|')
  if price(s)!=int(p):return 'Условия изменились.'
 elif price(s)>=10000:
  if '|' in s:return 'Неверная команда.'
  p=price(s);save(pending=s+'|'+str(p),expiry=t+60);return f'❓ {s} за {p} ₽? Подтвердить / Отмена (60 сек.)'
 ans=old(s);after=stats()
 if after['shifts']>r['shifts']:
  flat=one('SELECT repair FROM flats WHERE uid=? AND (kind=2 OR untiltime>?)',i,t)
  if flat:
   extra=20+10*flat[0];gift(i,extra);ans+=f' Квартира +{extra} ₽.'
  save(jobs=m['jobs']+1)
  if after['shifts']==3 and m['ref']:gift(i,300);gift(m['ref'],300);ans+=' Оба получили 300 ₽.'
 if after['daily']>r['daily']:
  streak=m['streak']+1 if r['daily'] and t<=r['daily']+86400 else 1;save(streak=streak);extra=min(streak-1,6)*50+m['vip']*50+1500*festival;gift(i,extra);ans+=f' Серия {streak}. Дополнительно {extra} ₽.'
 if s=='профиль':ans=panel.profile(c,i,t,f"{roles[level]} • VIP {vips[m['vip']]}",title)
 if s in ('начать','помощь','меню','старт'):ans='🏘 Элистинские панельки 3.7 • Двор • Меню → Сообщество • Награды • Админ\n'+ans
 return ans
