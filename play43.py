import time
import manage378 as gm

def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS kit43(uid INTEGER PRIMARY KEY,n INTEGER NOT NULL DEFAULT 0 CHECK(n>=0));
 CREATE TABLE IF NOT EXISTS free43(uid INTEGER PRIMARY KEY,ready INTEGER);

 CREATE INDEX IF NOT EXISTS audit43 ON audit(actor,num DESC);''')

def kits(c,i):return (c.execute('SELECT n FROM kit43 WHERE uid=?',(i,)).fetchone() or [0])[0]
def give(c,i,n):c.execute('INSERT INTO kit43 VALUES(?,?) ON CONFLICT(uid) DO UPDATE SET n=n+excluded.n',(i,n))
def shop(a):return f'🛒 Магазин\n🍔 Еда · +30 ⚡ · 250 ₽\n💧 Вода · +5 ⚡ · {35 if a==2 else 50} ₽\nЭнергия пополняется сразу.'
def pharmacy(c,i):return f'💊 Аптека\n🩹 Пластырь · +10 ❤️ · 80 ₽\n🧰 Аптечка · +40 ❤️ · 250 ₽\nПластырь применяется сразу. Аптечка остаётся в запасе.\n📦 Аптечек: {kits(c,i)}'
def use(c,i,s,t,r,v):
 q=c.execute;cap=100+10*r['home'];en=r['energy'];hp=v['health']
 if s=='аптека':return pharmacy(c,i)
 if s=='больница':q('UPDATE residents SET health=100 WHERE uid=?',(i,));return '🏥 Здоровье: 100/100 · бесплатно'
 if s=='купить аптечку':
  if kits(c,i)>=99:return 'Лимит: 99 аптечек.'
  if not q('UPDATE players SET cash=cash-250 WHERE id=? AND cash>=250',(i,)).rowcount:return 'Недостаточно наличных.'
  give(c,i,1);return f'✅ Аптечка · −250 ₽\n📦 В запасе: {kits(c,i)}'
 if s in ('пластырь','лечиться'):
  if hp>=100:return '❤️ Здоровье уже полное.'
  if s=='пластырь':
   if not q('UPDATE players SET cash=cash-80 WHERE id=? AND cash>=80',(i,)).rowcount:return 'Недостаточно наличных.'
   gain=10
  else:
   if not q('UPDATE kit43 SET n=n-1 WHERE uid=? AND n>0',(i,)).rowcount:return 'Нет аптечек.'
   gain=40
  gain=min(gain,100-hp);q('UPDATE residents SET health=health+? WHERE uid=?',(gain,i));return f'❤️ +{gain} · {hp+gain}/100'+(' · −80 ₽' if s=='пластырь' else ' · использована аптечка')
 if s in ('есть','пить','купить еду','купить воду','родник','сон','прогулка','клуб'):
  if en>=cap:return '⚡ Энергия уже полная.'
  if s=='сон' and t<v['rest']:return f"До сна {v['rest']-t} сек."
  if s=='родник' and v['area']!=7 or s=='прогулка' and v['area'] not in (6,12) or s=='клуб' and v['area']!=4:return 'Нужен другой район.'
  if s in ('родник','прогулка'):
   if q('SELECT 1 FROM free43 WHERE uid=? AND ready>?',(i,t)).fetchone():return '⏳ Родник и прогулка доступны раз в минуту.'
   q('INSERT OR REPLACE INTO free43 VALUES(?,?)',(i,t+60))
  if s=='есть' and not q('UPDATE life SET food=food-1 WHERE id=? AND food>0',(i,)).rowcount:return 'В запасе нет еды.'
  if s=='пить' and not q('UPDATE residents SET bottles=bottles-1 WHERE uid=? AND bottles>0',(i,)).rowcount:return 'В запасе нет воды.'
  price={'купить еду':250,'купить воду':35 if v['area']==2 else 50,'клуб':40}.get(s,0)
  if price and not q('UPDATE players SET cash=cash-? WHERE id=? AND cash>=?',(price,i,price)).rowcount:return 'Недостаточно наличных.'
  if s=='сон':q('UPDATE residents SET rest=? WHERE uid=?',(t+1800,i))
  gain=min(cap-en,{'есть':30,'купить еду':30,'пить':5,'купить воду':5,'сон':cap,'родник':5,'клуб':10,'прогулка':5}[s]);q('UPDATE life SET energy=energy+?,tick=CASE WHEN energy+?=? THEN ? ELSE tick END WHERE id=?',(gain,gain,cap,t,i));return f'⚡ +{gain} · {en+gain}/{cap}'+(f' · −{price} ₽' if price else '')

def admin(c,i,t,s,finish,sel):
 q=c.execute;level=gm.role(c,i);w=s.split();op=w[0]
 def B(x,a):return (x,'@dash '+a,'')
 def out(text,rows=None):return finish(text,(rows or [])+[[B('Обзор','home'),'Админ','Меню']],'админ')
 if level<3:return finish('Нет прав.',[['Меню']],'меню')
 if op=='home':
  n,on,new=q('SELECT count(*),count(CASE WHEN last>=? THEN 1 END),count(CASE WHEN joined>=? THEN 1 END) FROM presence',(t-300,t-86400)).fetchone();b=[[B('Активные','online 0'),B('Новые','new 0')],[B('Мои действия','log')]]
  if level>=4:b.append([B('Экономика','money')])
  return out(f'🛡 Обзор города\n👥 Игроков: {n}\n🟢 За 5 минут: {on}\n🆕 За сутки: {new}',b)
 if op=='log':return out('📋 Последние действия\n'+('\n'.join(time.strftime('%d.%m %H:%M',time.gmtime(ts+10800))+' · '+x[:90] for ts,x in q('SELECT stamp,cmd FROM audit WHERE actor=? ORDER BY num DESC LIMIT 10',(i,))) or 'Пусто'))
 if op=='money' and level>=4:
  import bank42
  return out('🏦 Экономика\n'+'\n'.join(name+': '+bank42.rub(q('SELECT coalesce(sum('+col+'),0) FROM '+tab).fetchone()[0]) for name,col,tab in [('Наличные','cash','players'),('Банк','bank','life'),('Вклады','bal','dep42'),('Долги','debt','ledger'),('Казна команд','fund','unions')]))
 if op in ('online','new'):
  page=int(w[1]);off=page*6
  col='last' if op=='online' else 'joined';a=list(q('SELECT uid,num FROM presence JOIN residents USING(uid) WHERE '+col+'>=? ORDER BY '+col+' DESC,uid LIMIT 7 OFFSET ?',(t-(300 if op=='online' else 86400),off)));b=[[(f'#{n} · {uid}',f'@mgr person {uid}','')] for uid,n in a[:6]];title='Активные за 5 минут' if op=='online' else 'Новые за сутки'
  nav=([B('Ранее',f'{op} {page-1}')] if page else [])+([B('Далее',f'{op} {page+1}')] if len(a)>6 else [])
  return out(title+('' if a else ' · пусто'),b+([nav] if nav else []))
 return out('Раздел недоступен.')
