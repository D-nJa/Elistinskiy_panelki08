import labor
import roads
import garage
def migrate(c):
 garage.install(c)
 c.execute('''CREATE TABLE IF NOT EXISTS life(id INTEGER PRIMARY KEY,bank INTEGER DEFAULT 0,home INTEGER DEFAULT 0,car INTEGER DEFAULT 0,energy INTEGER DEFAULT 100,tick INTEGER,food INTEGER DEFAULT 0,shifts INTEGER DEFAULT 0,stage INTEGER DEFAULT 0,crew TEXT DEFAULT '')''')
 labor.install(c)
 import phone;phone.install(c)
city='''🌆 Элистинские панельки 3.7
🏦 Банк • Вклад 100 • Снять 100 • Перевод 123456 100 (из банка по ID игрока)
🏘 Дом — купить следующий уровень (+10 к максимуму энергии)
🚘 Автосалон — 150 моделей • Транспорт — сервис • Гараж — управление машинами
🎒 Магазин • Еда +30 ⚡ • Вода +5 ⚡
⚡ Работа −10, Дело −20. Восстановление: 1 в минуту.
📋 Задания • Награда • Карьера
👥 Банда — состав • Создать имя (1000 ₽) • Вступить имя • Выйти • Банды (рейтинг по опыту)
В беседе ставь ! перед командой.'''
homes=['Комната','Студия','Квартира','Особняк','Пентхаус','Усадьба']; cars=['Пешком','Компакт','Седан','Спорткар']
def engine(c,i,s,t,classic):
 def q(sql,*a):return c.execute(sql,a)
 q('INSERT OR IGNORE INTO players(id,cash) VALUES(?,5000)',i);q('INSERT OR IGNORE INTO life(id,tick) VALUES(?,?)',i,t)
 r=q('SELECT * FROM players JOIN life USING(id) WHERE id=?',i).fetchone();cash=r['cash'];bank=r['bank'];h=r['home'];a=garage.init(c,i,r['car']);f=r['food'];j=r['shifts'];g=r['crew'];cap=100+h*10
 e=min(cap,r['energy']+max(0,t-r['tick'])//60)
 def save(**kw):q('UPDATE life SET '+','.join(k+'=?' for k in kw)+' WHERE id=?',*kw.values(),i)
 tick=t if e==cap else t-(t-r['tick'])%60
 if (e,tick)!=(r['energy'],r['tick']):save(energy=e,tick=tick)
 def pay(n):q('UPDATE players SET cash=cash-? WHERE id=?',n,i)
 rank=min(3,j//5);career=f"{['Стажёр','Курьер','Диспетчер','Управляющий'][rank]} • смен: {j} • премия {rank*100+garage.bonus[a]} ₽/смену. Повышение каждые 5 смен до управляющего."
 inv=f'⚡ {e}/{cap} • 🍔 {f}\n🏠 {homes[h]} • 🚗 {garage.label(a)}'
 result=roads.run(c,i,s,r,a,t)
 if result is not None:return result
 result=garage.drive(c,i,s,r,a,r['jail']>t)
 if result is not None:return result
 if s=='профиль':return classic(c,i,s,t)+f'\n{inv}\n🏦 {bank} ₽ • Банда: {g or "нет"}\n'+career
 if s in ('старт','начать','меню','помощь'):return classic(c,i,s,t)+'\n\n'+city
 if s=='город':return city
 if s=='инвентарь':return inv
 if s=='карьера':return career
 if s=='банк':return f'В банке {bank} ₽ • наличные {cash} ₽\nВклад 100 / Снять 100 / Перевод ID 100'
 if s=='банды':return '🏆 Опыт банд\n'+'\n'.join(f'{name}: {xp}' for name,xp in q("SELECT crew,sum(xp) FROM life JOIN players USING(id) WHERE crew!='' GROUP BY crew ORDER BY 2 DESC LIMIT 10"))
 if s=='банда':return g+': '+', '.join(str(x[0]) for x in q('SELECT id FROM life WHERE crew=? LIMIT 50',g)) if g else 'Создать имя / Вступить имя'
 step=r['stage'];goal=3*(step+1);reward=300+step*100
 if s=='задания':return f'📋 Контракт №{step+1}: отработай суммарно {goal} смен. Выполнено: {j}. Приз {reward} ₽. Команда: Награда.'
 if r['jail']>t:return classic(c,i,s,t)
 if s=='награда':
  if j<goal:return 'Осталось смен: '+str(goal-j)
  save(stage=step+1);pay(-reward);return f'Получено {reward} ₽!'
 w=s.split();op=w[0] if w else ''
 if op in ('вклад','снять','перевод'):
  if len(w)!=(3 if op=='перевод' else 2) or not all(x.isdecimal() and len(x)<=12 and int(x)>0 for x in w[1:]):return 'Пример: Вклад 100 / Снять 100 / Перевод 123456 100'
  n=int(w[-1]);
  if n>(cash if op=='вклад' else bank):return 'Недостаточно средств.'
  if op=='перевод':
   dest=int(w[1]);
   if dest==i or not q('SELECT 1 FROM players WHERE id=?',dest).fetchone():return 'Нужен ID другого игрока.'
   q('INSERT OR IGNORE INTO life(id,tick) VALUES(?,?)',dest,t);q('UPDATE life SET bank=bank+? WHERE id=?',n,dest);save(bank=bank-n);return f'Переведено {n} ₽ игроку {dest}.'
  d=n if op=='вклад' else -n;pay(d);save(bank=bank+d);return f'Баланс банка: {bank+d} ₽.'
 if op in ('создать','вступить'):
  if g:return 'Сначала выйди из своей банды.'
  if len(w)!=2 or not w[1].isalnum() or not 2<=len(w[1])<=16:return 'Имя: 2–16 букв или цифр без пробелов.'
  name=w[1];exists=q('SELECT 1 FROM life WHERE crew=?',name).fetchone()
  if op=='создать':
   if exists:return 'Имя занято.'
   if cash<1000:return 'Нужно 1000 ₽.'
   pay(1000)
  elif not exists:return 'Нет такой банды.'
  save(crew=name);return 'Твоя банда: '+name
 if s=='выйти':save(crew='');return 'Теперь ты без банды.'
 if s in ('дом','авто','купить дом','купить авто'):
  house=s.endswith('дом');level=h if house else a;names=homes if house else cars
  if level==5:return 'Максимальный уровень.'
  price=(350000 if house else 2000)*(level+1)**2
  if len(w)==1 or cash<price:return f'{names[level+1]} — {price} ₽. Команда: Купить {w[-1]}'
  pay(price);save(**{'home' if house else 'car':level+1});return 'Покупка: '+names[level+1]
 if s in ('работа','дело'):
  job=s=='работа';cost=10 if job else 20
  if job:
   z=labor.state(c,i)
   if z['prof']<0:return 'Сначала выбери профессию.'
   if z['vac']>t:return 'Сейчас отпуск.'
  if r['job' if job else 'risk']<=t:
   if e<cost:return 'Мало энергии. Отдохни или купи еду.'
   save(energy=e-cost);ans=classic(c,i,s,t)
   if job:
    import live394
    citybonus=live394.work(c,i,t)
    base=q('SELECT cash FROM players WHERE id=?',i).fetchone()[0]-cash
    extra,ans=labor.shift(c,i,z['prof'],j,garage.bonus[a],base);pay(-extra-citybonus);save(shifts=j+1);ans+=f'Город: +{citybonus} ₽\nЗа смену с городским бонусом: {base+extra+citybonus} ₽\n'
   return ans
 return classic(c,i,s,t)
