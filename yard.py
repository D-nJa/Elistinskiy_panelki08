import random
items='Панама|Ветровка|Футболка|Джинсы|Кеды|Часы|Кулон|Рюкзак|Кепка|Куртка|Кроссовки|Кнопочный|Пейджер|Раскладушка|Кассетный плеер|Дисковый телефон|Таксофонная карта'.split('|')
slots=[1,2,3,4,5,6,7,8,1,2,5]+[9]*6
prices=[120,450,200,350,300,800,650,400,550,1900,2400,500,1800,3200,9000,2700,7500]
pets=['Кошка','Собака','Попугай','Хомяк']
activities={'рыбалка':0,'кино':100,'ресторан':200,'спортзал':120,'путешествие':500,'лотерея':50}
collect=['Магнит «Элиста»','Билет с премьеры','Значок «Двор»','Открытка со степью','Монета счастья']
helptext='''🏘 Элистинские панельки • Двор
Семья • Семьи • Подарок ID (цветы, 100 ₽)
Одежда • Телефоны • Гардероб • Купить вещь 1 • Надеть 1
Питомцы • Питомец • Развлечения • Коллекция
Для знакомства и подарков используй числовой ID ВК.'''
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS yard(id INTEGER PRIMARY KEY,partner INTEGER DEFAULT 0,married INTEGER DEFAULT 0,savings INTEGER DEFAULT 0,house INTEGER DEFAULT 0,flowers INTEGER DEFAULT 0,pet INTEGER DEFAULT 0,nick TEXT DEFAULT '',bond INTEGER DEFAULT 0,feed INTEGER DEFAULT 0,walk INTEGER DEFAULT 0,fun INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS invites(src INTEGER,dst INTEGER,kind TEXT,expires INTEGER,PRIMARY KEY(src,dst,kind));
 CREATE TABLE IF NOT EXISTS outfits(uid INTEGER,item INTEGER,worn INTEGER,PRIMARY KEY(uid,item));
 CREATE TABLE IF NOT EXISTS souvenirs(uid INTEGER,item TEXT,PRIMARY KEY(uid,item));''')
def run(c,i,s,t,r):
 q=c.execute
 def get(j):return q('SELECT * FROM yard WHERE id=?',(j,)).fetchone()
 q('INSERT OR IGNORE INTO yard(id) VALUES(?)',(i,));v=get(i);p=v['partner'];other=get(p);mar=v['married'];cash=r['cash'];w=s.split();op=w[0] if w else '';n=int(w[1]) if len(w)==2 and w[1].isdecimal() and len(w[1])<=12 else 0
 def save(**kw):q('UPDATE yard SET '+','.join(k+'=?' for k in kw)+' WHERE id=?',(*kw.values(),i))
 def pay(x,j=i):
  q('UPDATE players SET cash=cash-? WHERE id=?',(x,j));q('UPDATE ledger SET plus=plus+?,minus=minus+? WHERE uid=?',(max(-x,0),max(x,0),j))
 def note(j,text):q('INSERT INTO post(src,dst,body) VALUES(?,?,?)',(i,j,text))
 if s=='двор':return helptext
 if s=='семьи':return '🏡 Топ по общему имуществу\n'+'\n'.join(f'{a} + {b} • {x} ₽' for a,b,x in q('SELECT a.id,b.id,a.savings+b.savings+a.house*3000 AS total FROM yard a JOIN yard b ON a.partner=b.id WHERE a.married AND a.id<b.id ORDER BY total DESC LIMIT 10'))
 if s=='семья':
  status=(f'Брак • {p} • бюджет {v["savings"]+other["savings"]} ₽ • жильё ур. {v["house"]}/3' if mar else f'Встречаемся • {p}') if p else 'Нет пары'
  return f'''💍 {status} • получено букетов: {v['flowers']}
Знакомство ID → Принять ID → Предложение → Принять ID. Заявки в почте, срок 24 ч. Отклонить ID / Расстаться.
В браке: Копилка 500 • Вернуть 500 (только свой вклад: {v['savings']} ₽) • Обустроить → Принять ID (по 1500 ₽ из каждого вклада за уровень). Развод: остатки возвращаются, жильё продаётся за 70%, выручка поровну.'''
 if op in ('знакомство','подарок') or s in ('предложение','обустроить'):
  j=n if op in ('знакомство','подарок') else p
  if not j or j==i or not q('SELECT 1 FROM member WHERE id=? AND mail=1 AND ban<=?',(j,t)).fetchone():return 'Адресат недоступен.'
  q('INSERT OR IGNORE INTO yard(id) VALUES(?)',(j,))
  if op=='подарок':
   if cash<100:return 'Нужно 100 ₽.'
   pay(100);q('UPDATE yard SET flowers=flowers+1 WHERE id=?',(j,));note(j,'💐 Тебе прислали цветы!');return 'Букет отправлен.'
  if op=='знакомство' and (p or get(j)['partner']):return 'Кто-то уже в паре.'
  if op=='предложение' and mar:return 'Вы уже в браке.'
  if op=='обустроить' and (not mar or v['house']>=3 or min(v['savings'],other['savings'])<1500):return 'Нужен брак, свободный уровень и по 1500 ₽ в копилке.'
  q('DELETE FROM invites WHERE src=? AND dst=?',(i,j));q('INSERT INTO invites VALUES(?,?,?,?)',(i,j,op,t+86400));note(j,op+(' (по 1500 ₽ с каждого)' if op=='обустроить' else '')+f' • Принять {i} / Отклонить {i}');return 'Запрос в почте партнёра.'
 if op in ('принять','отклонить'):
  z=q('SELECT kind FROM invites WHERE src=? AND dst=? AND expires>?',(n,i,t)).fetchone()
  if not z:return 'Нет активной заявки.'
  q('DELETE FROM invites WHERE src=? AND dst=?',(n,i))
  if op=='отклонить':return 'Отклонено.'
  if z[0]=='знакомство' and not p and not get(n)['partner']:
   save(partner=n);q('UPDATE yard SET partner=? WHERE id=?',(i,n));ans='Теперь вы пара!'
  elif z[0]=='предложение' and p==n and not mar:
   q('UPDATE yard SET married=1 WHERE id IN (?,?)',(i,n));ans='💍 Свадьба! Теперь вы семья.'
  elif z[0]=='обустроить' and mar and n==p and v['house']<3 and min(v['savings'],other['savings'])>=1500:
   q('UPDATE yard SET house=house+1,savings=savings-1500 WHERE id IN (?,?)',(i,n));ans='Жильё улучшено.'
  else:return 'Условия изменились.'
  q('DELETE FROM invites WHERE src IN (?,?) OR dst IN (?,?)',(i,n,i,n));note(n,ans);return ans
 if op in ('копилка','вернуть'):
  if not mar or not 0<n<=(cash if op=='копилка' else v['savings']):return 'Проверь брак и сумму.'
  d=n if op=='копилка' else -n;pay(d);save(savings=v['savings']+d);return 'Твой вклад: '+str(v['savings']+d)
 if s in ('развод','расстаться'):
  if not p or mar!=(s=='развод'):return 'Проверь статус: Семья.'
  for j in (i,p):pay(-get(j)['savings']-1050*v['house'],j)
  q('UPDATE yard SET partner=0,married=0,house=0,savings=0 WHERE id IN (?,?)',(i,p));q('DELETE FROM invites WHERE src IN (?,?) OR dst IN (?,?)',(i,p,i,p));note(p,'Отношения завершены.');return 'Отношения завершены.'
 if s in ('одежда','телефоны'):
  return 'Купить вещь N • Надеть N\n'+'\n'.join(f'{k+1}. {x} • {prices[k]} ₽ • '+('эпическая' if prices[k]>=1800 else 'редкая' if prices[k]>=500 else 'обычная') for k,x in enumerate(items) if (k>=11)==(s=='телефоны'))
 if s=='гардероб':return 'Гардероб • ✓ выбрано\n'+'\n'.join(f'{k+1}. {items[k]} '+('✓' if active else '') for k,active in q('SELECT item,worn FROM outfits WHERE uid=?',(i,)))
 if s.startswith('купить вещь ') or op=='надеть':
  if not w[-1].isdecimal() or len(w[-1])>2 or not 1<=int(w[-1])<=len(items):return 'Нужен номер вещи.'
  k=int(w[-1])-1;own=dict(q('SELECT item,worn FROM outfits WHERE uid=?',(i,)))
  if op=='купить':
   if k in own or cash<prices[k]:return 'Уже куплено или недостаточно денег.'
   pay(prices[k]);q('INSERT INTO outfits VALUES(?,?,1)',(i,k))
  elif k not in own:return 'Нет такой вещи.'
  for j in own:
   if slots[j]==slots[k]:q('UPDATE outfits SET worn=0 WHERE uid=? AND item=?',(i,j))
  q('UPDATE outfits SET worn=1 WHERE uid=? AND item=?',(i,k));return 'Выбрано: '+items[k]
 if s=='питомцы':return 'Взять 1 • один питомец за 300 ₽\n1 Кошка • 2 Собака • 3 Попугай • 4 Хомяк\nКличка Барсик • Кормить (30 ₽) • Гулять • Питомец'
 if op=='взять':
  if v['pet'] or not 1<=n<=4 or cash<300:return 'Проверь условия: Питомцы.'
  pay(300);save(pet=n,nick=pets[n-1]);return 'Теперь с тобой '+pets[n-1]
 if op in ('кличка','кормить','гулять','питомец'):
  if not v['pet']:return 'Сначала выбери: Питомцы.'
  if op=='кличка':
   if len(w)!=2 or not w[1].isalpha() or len(w[1])>16:return 'Кличка Барсик'
   save(nick=w[1].title());return 'Кличка сохранена.'
  if op=='питомец':return f"🐾 {pets[v['pet']-1]} • {v['nick']} • привязанность {v['bond']}/100"
  key='feed' if op=='кормить' else 'walk';fee=30 if key=='feed' else 0
  if cash<fee or v[key]>t or v['bond']==100:return 'Проверь баланс и привязанность. Повтор раз в час.'
  pay(fee);save(bond=min(100,v['bond']+(10 if fee else 5)),**{key:t+3600});return 'Привязанность выросла.'
 if s=='развлечения':return 'Раз в 5 минут • +5 энергии • шанс сувенира 30%\n'+ ' • '.join(f'{x} {y} ₽' for x,y in activities.items())+'\nЛотерея: 10% на 300 игровых ₽. Путешествие меняет район.'
 if s=='коллекция':return 'Сувениры: '+(', '.join(x[0] for x in q('SELECT item FROM souvenirs WHERE uid=?',(i,))) or 'пока пусто')
 if s in activities:
  if v['fun']>t:return f"Подожди {v['fun']-t} сек."
  if cash<activities[s]:return 'Не хватает наличных.'
  pay(activities[s]);save(fun=t+300);boost=30 if s=='ресторан' else 5;q('UPDATE life SET energy=min(100+home*10,energy+?) WHERE id=?',(boost,i));ans=s.title()+f' • до +{boost} ⚡.'
  if s=='лотерея':
   win=300 if random.random()<.1 else 0;pay(-win);ans+=f' Выигрыш {win} ₽.'
  if s=='рыбалка':q('UPDATE life SET food=food+1 WHERE id=?',(i,));ans+=' +1 еда.'

  if s=='спортзал':q('UPDATE residents SET health=min(100,health+20) WHERE uid=?',(i,));ans+=' Здоровье +20.'
  if s=='путешествие':
   import town
   k=q('SELECT area FROM residents WHERE uid=?',(i,)).fetchone()[0];dest=(k-1+random.randint(1,len(town.areas)-1))%len(town.areas);q('UPDATE residents SET area=? WHERE uid=?',(dest+1,i));ans+=' Район: '+town.areas[dest]
  if random.random()<.3:
   x=random.choice(collect)
   if q('INSERT OR IGNORE INTO souvenirs VALUES(?,?)',(i,x)).rowcount:ans+=' Сувенир: '+x
  return ans

items.extend(['Nokia 3310','Siemens C35','Motorola StarTAC','Ericsson T10','Philips Savvy','Alcatel Easy']);slots.extend([9]*6);prices.extend([800,1900,4200,2600,3100,1400])

prices[:]=[890,3900,1200,3200,2700,5800,1900,2600,990,9400,7300,1590,14990,31990,79990,26990,54990,2490,16990,23990,109990,124990,84990]
assert len(prices)==len(items)
