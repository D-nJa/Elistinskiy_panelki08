areas=[f'{k}-й микрорайон' for k in range(1,11)]+['Сити-Чесс','Парк «Дружба»','Площадь Ленина','Степь','Пагода']
services=['Квартира • Больница','Скидка на воду','Соседи','Работа +50 ₽ • Клуб','Кухня','Прогулка','Родник','Транспорт','Элитное жильё','Новостройки','Шахматы','Прогулка','Праздник','Ферма • Выпас скота','Центр города • Администрация']
guide='🌇 Элиста · ❤️ Здоровье и ⚡ Энергия'
import play43
def install(c):
 c.execute("CREATE TABLE IF NOT EXISTS residents(num INTEGER PRIMARY KEY,uid INTEGER UNIQUE,name TEXT DEFAULT '',area INTEGER DEFAULT 1,health INTEGER DEFAULT 100,meal INTEGER DEFAULT 100,drink INTEGER DEFAULT 100,mood INTEGER DEFAULT 100,wash INTEGER DEFAULT 100,bottles INTEGER DEFAULT 1,stamp INTEGER,rest INTEGER DEFAULT 0)")
def play(c,i,s,t,classic,engine):
 q=c.execute;q('INSERT OR IGNORE INTO residents(uid,stamp) VALUES(?,?)',(i,t));v=dict(q('SELECT * FROM residents WHERE uid=?',(i,)).fetchone())
 def save(**kw):
  v.update(kw);q('UPDATE residents SET '+','.join(k+'=?' for k in kw)+' WHERE uid=?',(*kw.values(),i))
 base=lambda:engine(c,i,s,t,classic)
 profile=engine(c,i,'профиль',t,classic)
 if s=='профиль':return f"👤 {v['name'] or 'Житель'} • №{v['num']} • {areas[v['area']-1]}\n❤️ {v['health']}/100\n"+profile
 r=q('SELECT * FROM players JOIN life USING(id) WHERE id=?',(i,)).fetchone();a=v['area'];name=v['name'] or 'Новичок'
 if s=='инвентарь':return f"👤 {name} • №{v['num']} • {areas[a-1]}\n❤️ Здоровье: {v['health']}/100 • 💧 Вода в запасе: {v['bottles']} • 🧰 Аптечки: {play43.kits(c,i)}\n"+base()
 if s in ('начать','старт','меню','помощь','город'):return guide+'\n'+base()
 if s in ('жизнь','регистрация'):return guide
 if s=='карта':return '🗺 Идти 1–15 • 📍 ты здесь\n'+'\n'.join(f'{k}. {x} {"📍" if k==a else ""} — {services[k-1]}' for k,x in enumerate(areas,1))
 if s=='магазин':return play43.shop(a)
 if r['jail']>t:return base()
 def charge(n):q('UPDATE players SET cash=cash-? WHERE id=?',(n,i))
 if s.startswith('имя '):
  x=s[4:].split()
  if v['name']:return 'Имя уже выбрано.'
  if not 1<=len(x)<=2 or not all(z.isalpha() and 2<=len(z)<=15 for z in x):return 'Пример: Имя Иван Петров'
  save(name=' '.join(x).title());return 'Добро пожаловать, '+v['name']+'! Напиши «Карта».'
 if s.startswith('идти '):
  if s[5:] not in '1 2 3 4 5 6 7 8 9 10 11 12 13 14 15'.split():return 'Идти 1–15'
  k=int(s[5:]);save(area=k);return areas[k-1]+' • '+services[k-1]
 result=play43.use(c,i,s,t,r,v)
 if result is not None:return result
 if a==14 and s in ('купить дом','бизнес'):return '🌾 В Степи доступна только ферма.'
 if s=='купить дом' and 3<=r['home']<5 and a!=9:return 'Элитное жильё в 9-м микрорайоне: Идти 9.'
 if s in ('работа','дело','такси','курьер','заезд') and v['health']<20:return '❤️ Нужно лечение.'
 ans=base()
 if s=='работа' and q('SELECT shifts FROM life WHERE id=?',(i,)).fetchone()[0]>r['shifts']:
  extra=50*(a==4)+20*(v['health']>=80);charge(-extra);ans+=f' Район и самочувствие: +{extra} ₽.'
 return ans
