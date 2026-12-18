from datetime import datetime,timezone,timedelta
import random
welcome='''🏢 Элистинские панельки
Добро пожаловать в Элисту! За окном шумит двор, а за последними домами начинается степь. На старте у тебя 5 000 ₽ и комната в первом микрорайоне. Кем станешь — предпринимателем, лидером организации или соседом, которого знает весь двор?

Имя Иван Петров — представься. «Элиста» — местные занятия. «Карта» → «Идти 4» → «Работа» — первая смена. «Меню» — все разделы.'''
food=[('Джомба',25,5,40),('Бёрики',80,60,0),('Махан',100,75,15),('Борцоки',35,25,0)]
def install(c):c.execute('CREATE TABLE IF NOT EXISTS flats(uid INTEGER PRIMARY KEY,kind INTEGER DEFAULT 0,untiltime INTEGER DEFAULT 0,repair INTEGER DEFAULT 0,party INTEGER DEFAULT -1,chess INTEGER DEFAULT 0,steppe INTEGER DEFAULT 0)')
def play(c,i,s,t,r):
 if s in ('начать','старт'):return welcome
 if s.split(' ')[0] not in ('элиста','погода','кухня','заказать','квартира','аренда','выкупить','ремонт','соседи','праздник','шахматы','степь'):return None
 q=c.execute;q('INSERT OR IGNORE INTO flats(uid) VALUES(?)',(i,));v=q('SELECT * FROM flats WHERE uid=?',(i,)).fetchone();a=q('SELECT area FROM residents WHERE uid=?',(i,)).fetchone()[0];dt=datetime.fromtimestamp(t,timezone(timedelta(hours=3)));day=(t+10800)//86400
 weather=__import__('winter510').weather(t)[0];clock=dt.strftime('%H:%M')+(' '+__import__('city500').clock(t)[1][1])+' • '+weather
 def save(**kw):q('UPDATE flats SET '+','.join(k+'=?' for k in kw)+' WHERE uid=?',(*kw.values(),i))
 def charge(n):
  if n>r['cash']:return False
  q('UPDATE players SET cash=cash-? WHERE id=?',(n,i));q('UPDATE ledger SET minus=minus+?,plus=plus+? WHERE uid=?',(max(n,0),max(-n,0),i));return True
 if s in ('погода','элиста'):return '🏘 Элиста • '+clock+' (игровая погода)\nКухня • Квартира • Соседи • Карта\nИдти 11 → Шахматы • 12 → Прогулка • 13 → Праздник по выходным • 14 → Степь'
 if s=='кухня':return 'Заказать 1 • Джомба — калмыцкий чай\n'+'\n'.join(f'{k}. {x} {p} ₽ • энергия +{max(1,(f+d)//5)}' for k,(x,p,f,d) in enumerate(food,1))
 if s.startswith('заказать '):
  if s[9:] not in ['1','2','3','4']:return 'Смотри: Кухня'
  x,p,f,d=food[int(s[9:])-1]
  gain=min(max(1,(f+d)//5),100+10*r['home']-r['energy'])
  if gain<=0:return '⚡ Энергия уже полная.'
  if not charge(p):return 'Недостаточно наличных.'
  q('UPDATE life SET energy=energy+? WHERE id=?',(gain,i));return f'{x} · −{p} ₽ · ⚡ +{gain}'
 own=v['kind']==2;active=own or v['untiltime']>t;floors=9 if i%2 else 5;entrance=i%4+1;flat=(entrance-1)*floors*4+i//4%(floors*4)+1
 if s=='квартира':return f"🏢 Игровой адрес: 1-й мкр., дом {i%30+1}, {floors} этажей, подъезд {entrance}, кв. {flat}\n"+('Собственность' if own else f"Аренда ещё {(v['untiltime']-t+59)//60} мин." if active else 'Стартовая комната')+f" • ремонт {v['repair']}/3\nАренда — 900 ₽ за сутки. Выкупить — 1450000 ₽. Ремонт — 25000 ₽ за уровень после выкупа. Бонус за смену: +20 ₽ при аренде или владении, +10 ₽ за уровень ремонта. Отдельно от «Дом»."
 if s=='аренда':
  if active or not charge(900):return 'Уже есть квартира или не хватает 900 ₽.'
  save(kind=1,untiltime=t+86400);return 'Аренда на сутки.'
 if s=='выкупить':
  if a==14:return '🌾 В Степи доступна только ферма.'
  if own or not charge(1450000):return 'Уже куплено или нужно 1450000 ₽.'
  save(kind=2);return 'Квартира куплена.'
 if s=='ремонт':
  if not own or v['repair']>=3 or not charge(25000):return 'Нужна своя квартира, 25000 ₽ и свободный уровень.'
  save(repair=v['repair']+1);return 'Ремонт завершён.'
 if s=='соседи':return random.choice(['Баир: «В Сити-Чесс ищут соперника. Идти 11 → Шахматы».','Саяна: «Загляни в парк: Идти 12 → Прогулка».','Эрдни: «На площади по выходным ярмарка! Идти 13 → Праздник».'])
 spots={'шахматы':11,'праздник':13,'степь':14}
 if s in spots and a!=spots[s]:return f'Сначала: Идти {spots[s]}'
 if s=='праздник':
  if dt.weekday()<5 or v['party']==day:return 'Ярмарка по субботам и воскресеньям, раз в день.'
  save(party=day);charge(-300);return '🎉 Ярмарка • +300 ₽'
 if s=='шахматы':
  if t<v['chess']:return 'Турнир раз в час.'
  save(chess=t+3600);n=random.choice([50,100,200]);charge(-n);return f'♟ Турнир завершён • приз {n} ₽'
 if s=='степь':
  if t<v['steppe']:return 'Прогулка раз в час.'
  save(steppe=t+3600);x=random.choice(['Степной тюльпан','Фото сайгака','Открытка со степью']);q('INSERT OR IGNORE INTO souvenirs VALUES(?,?)',(i,x));return 'В коллекции: '+x
