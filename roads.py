import tuning
import plates08 as plates
import random
import garage as g
helptext='''🚦 Автогород • Паспорт — активная машина
Такси / Курьер / Заезд — раз в минуту, −2 л и базовый износ 2%. Чистая машина даёт +20 ₽. Заезд может не принести приз.
АЗС — полный бак (62 ₽/л), СТО — ремонт (120 ₽/%), Мойка 550 ₽, Покрасить синий 25000 ₽ (пиши только цвет после команды).
Парковка — 100 ₽ за час без износа в поездках, действует на весь гараж.
Рынок • Выставить 90000 (активную) • Снять лот 1 • Купить лот 1. Лот блокирует поездки на этой машине. Номер лота указан на рынке. Покупка окончательная.'''
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS cars(plate INTEGER PRIMARY KEY AUTOINCREMENT,owner INTEGER,m INTEGER,km INTEGER DEFAULT 0,fuel INTEGER DEFAULT 50,hp INTEGER DEFAULT 100,color TEXT DEFAULT 'графит',clean INTEGER DEFAULT 1,UNIQUE(owner,m));
 CREATE TABLE IF NOT EXISTS lots(id INTEGER PRIMARY KEY AUTOINCREMENT,plate INTEGER UNIQUE,price INTEGER);
 CREATE TABLE IF NOT EXISTS drivers(id INTEGER PRIMARY KEY,ready INTEGER DEFAULT 0,park INTEGER DEFAULT 0);
 CREATE TRIGGER IF NOT EXISTS clearcar AFTER DELETE ON garage BEGIN DELETE FROM cars WHERE owner=old.owner AND m=old.model; END;''')
def run(c,i,s,r,a,t):
 q=c.execute;w=s.split();op=' '.join(w[:-1]);arg=w[-1] if w else ''
 if s=='транспорт':return helptext
 if s not in ('паспорт','рынок','азс','сто','мойка','парковка','такси','курьер','заезд','продать авто '+str(a)) and op not in ('выставить','снять лот','купить лот','покрасить','продать авто'):return None
 if s=='рынок':return '🏷 Лоты • последние 30\n'+'\n'.join(f'№{n} {g.label(m)} • {p} ₽ • {km} км • {h}% • {f} л' for n,m,p,km,h,f in q('SELECT id,m,price,km,hp,fuel FROM lots JOIN cars USING(plate) ORDER BY id DESC LIMIT 30'))+'\nКупить лот N / Снять лот N'
 def pay(n):q('UPDATE players SET cash=cash-? WHERE id=?',(n,i))
 if r['jail']>t:return '🔒 Дождись освобождения.'
 if op in ('выставить','снять лот','купить лот'):
  if not arg.isdecimal() or len(arg)>10:return 'Нужно число.'
  n=int(arg)
  if op!='выставить':
   z=q('SELECT * FROM lots JOIN cars USING(plate) WHERE id=?',(n,)).fetchone()
   if not z:return 'Лот недоступен.'
   seller,m,p=z['owner'],z['m'],z['price']
   if op=='снять лот':
    if seller!=i:return 'Это чужой лот.'
    q('DELETE FROM lots WHERE id=?',(n,));return 'Лот снят.'
   if seller==i or r['cash']<p or q('SELECT 1 FROM garage WHERE owner=? AND model=?',(i,m)).fetchone():return 'Свой лот, недостаточно денег или модель уже есть.'
   pay(p);q('UPDATE players SET cash=cash+? WHERE id=?',(p,seller));q('UPDATE ledger SET plus=plus+? WHERE uid=?',(p,seller));q('UPDATE cars SET owner=? WHERE plate=?',(i,z['plate']));q('DELETE FROM garage WHERE owner=? AND model=?',(seller,m));q('UPDATE life SET car=100 WHERE id=? AND car=?',(seller,m+100));q('INSERT INTO garage VALUES(?,?)',(i,m));q('DELETE FROM lots WHERE id=?',(n,));return f'{g.label(m)} в гараже. Выбрать {m}'
 if op=='продать авто':
  if arg.isdecimal() and len(arg)<=12 and q('SELECT 1 FROM cars JOIN lots USING(plate) WHERE owner=? AND m=?',(i,int(arg))).fetchone():return 'Сначала сними лот.'
  return None
 if not a:return 'Выбери автомобиль в гараже.'
 q('INSERT OR IGNORE INTO drivers(id) VALUES(?)',(i,));d=q('SELECT * FROM drivers WHERE id=?',(i,)).fetchone();v=q('SELECT * FROM cars LEFT JOIN lots USING(plate) WHERE owner=? AND m=?',(i,a)).fetchone();b=v['plate'];h=v['hp'];f=v['fuel'];km=v['km'];lot=v['id']
 if s=='паспорт':return f"🚘 {g.label(a)} • владелец {i}\n{plates.display(c,b)} • {v['color']} • {km} км\n⛽ {f}/50 л • состояние {h}% • {'чистая' if v['clean'] else 'грязная'}\nЦена новой {g.prices[a]} ₽ • лот {lot or '—'}\nПарковка: {max(0,d['park']-t)} сек."+tuning.details(c,b,True)
 if lot:return f'Сначала сними лот: Снять лот {lot}'
 if op=='выставить':
  if not 1<=n<=500000000:return 'Цена 1–500 000 000 ₽.'
  return 'Лот №'+str(q('INSERT INTO lots(plate,price) VALUES(?,?)',(b,n)).lastrowid)
 if s in ('такси','курьер','заезд'):
  if t<d['ready']:return f"Подожди {d['ready']-t} сек."
  if f<2 or h<2:return 'Нужна АЗС или СТО.'
  prize={'такси':920,'курьер':780,'заезд':1900}[s]+g.bonus[a]+20*v['clean']+(tuning.extra(c,b) if s=='заезд' else 0)
  if s=='заезд' and random.random()<.5:prize=0
  import motor520
  loss,clean=motor520.wear(c,v,t)
  q('UPDATE cars SET km=km+12,fuel=fuel-2,hp=max(0,hp-?),clean=? WHERE plate=?',(0 if d['park']>t else loss,clean,b));q('UPDATE drivers SET ready=? WHERE id=?',(t+60,i));pay(-prize);return f'🏁 +12 км • получено {prize} ₽.'
 cost={'азс':62*(50-f),'сто':120*(100-h),'мойка':550*(1-v['clean']),'парковка':100}.get(s,25000)
 if cost>r['cash']:return f'Нужно {cost} ₽.'
 if op=='покрасить':
  if not arg.isalpha() or len(arg)>16:return 'Пример: Покрасить синий'
  q('UPDATE cars SET color=? WHERE plate=?',(arg,b))
 elif s=='парковка':q('UPDATE drivers SET park=max(park,?)+3600 WHERE id=?',(t,i))
 else:q('UPDATE cars SET '+{'азс':'fuel=50','сто':'hp=100','мойка':'clean=1'}[s]+' WHERE plate=?',(b,))
 pay(cost);return f'Готово. Списано {cost} ₽.'
