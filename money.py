import random,town
names='Ларёк|Кофейня|Продуктовый магазин|Таксопарк|Автосервис|АЗС|Ресторан|Отель|Завод|Частный банк'.split('|')
cost=[5000,15000,35000,75000,120000,250000,500000,1000000,3000000,10000000]
rate=[150,400,900,1800,2800,5000,9000,16000,40000,100000]
menu='''💼 Большие деньги • 3.7
Предприятия → Открыть 1 → Мои фирмы → Прибыль. Продать фирму 1 — городу за 70%, сначала собери доход.
Финансы • Депозит 1000 • Забрать депозит • Кредит 1000 • Погасить • Предприниматели
Репутация • Путь закон / Путь тень • Поручение • Сдать • Суд (во время ареста)
Организация • Внести 100 • Развить • Влияние. Очки района дают выполненные поручения.'''
cost[:]=[350000,1250000,2900000,5800000,8500000,17000000,24000000,46000000,75000000,99000000]
rate[:]=[1200,3400,6500,11800,16500,28500,39000,66000,94000,120000]
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS firms(uid INTEGER,k INTEGER,stamp INTEGER,PRIMARY KEY(uid,k));
 CREATE TABLE IF NOT EXISTS ledger(uid INTEGER PRIMARY KEY,plus INTEGER DEFAULT 0,minus INTEGER DEFAULT 0,dep INTEGER DEFAULT 0,start INTEGER DEFAULT 0,debt INTEGER DEFAULT 0,path TEXT DEFAULT 'закон',rep INTEGER DEFAULT 0,shadow INTEGER DEFAULT 0,goal INTEGER DEFAULT 0,ready INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS unions(name TEXT PRIMARY KEY,boss INTEGER,fund INTEGER DEFAULT 0,lvl INTEGER DEFAULT 1);
 CREATE TABLE IF NOT EXISTS zones(name TEXT,area INTEGER,score INTEGER DEFAULT 0,PRIMARY KEY(name,area));''')
def game(c,i,s,t,classic,engine):
 q=c.execute
 def old(cmd):return town.play(c,i,cmd,t,classic,engine)
 profile=old('профиль');q('INSERT OR IGNORE INTO ledger(uid) VALUES(?)',(i,))
 if s=='профиль':return profile
 def row():return q('SELECT * FROM ledger JOIN players ON id=ledger.uid JOIN life USING(id) JOIN residents ON residents.uid=id WHERE id=?',(i,)).fetchone()
 r=row();g=r['crew'];cash=r['cash'];legal=r['path']=='закон';field='rep' if legal else 'shadow';jailed=r['jail']>t
 def pay(x):q('UPDATE players SET cash=cash-? WHERE id=?',(x,i))
 def save(**kw):q('UPDATE ledger SET '+','.join(k+'=?' for k in kw)+' WHERE uid=?',(*kw.values(),i))
 u=q('SELECT * FROM unions WHERE name=?',(g,)).fetchone() if g else None
 if g and not u:
  q('INSERT OR IGNORE INTO unions(name,boss) SELECT ?,min(id) FROM life WHERE crew=?',(g,g));u=q('SELECT * FROM unions WHERE name=?',(g,)).fetchone()
 w=s.split();op=' '.join(w[:-1]);n=int(w[-1]) if w and w[-1].isdecimal() and len(w[-1])<=9 else 0
 firms=list(q('SELECT k,stamp FROM firms WHERE uid=? ORDER BY k',(i,))) if s in ('мои фирмы','прибыль') or op in ('открыть','продать фирму') else []
 def hours(z):return min(24,max(0,(t-z)//3600))
 gross=sum(rate[k]*hours(z) for k,z in firms);tax=gross//10;salary=gross//5;net=gross-tax-salary
 interest=r['dep']*max(0,min(30,(t-r['start'])//86400))//1000
 def action():
  if s in ('экономика','деньги'):return menu
  if s in ('начать','меню','помощь','город','старт'):return '💼 Напиши «Экономика» для команд версии 3.3.\n'+old(s)
  if s=='предприятия':return '🏢 Цена • выручка/час\n'+'\n'.join(f'{k+1}. {x} — {cost[k]} ₽ • {rate[k]} ₽' for k,x in enumerate(names))+'\nОткрыть 1 • Мои фирмы • Прибыль. Налог 10%, зарплаты 20%. Накопление до 24 ч.'
  if s=='мои фирмы':return '🏢 '+('\n'.join(f'{k+1}. {names[k]} • {hours(z)} ч' for k,z in firms) or 'Нет предприятий')+f'\nВыручка {gross} − налог {tax} − зарплаты {salary} = {net} ₽. Получить: Прибыль'
  if s=='предприниматели':return '🏆 Стоимость предприятий\n'+'\n'.join(f'{name or uid}: {total} ₽' for name,uid,total in q('SELECT name,f.uid,sum(CASE k '+''.join(f'WHEN {j} THEN {x} ' for j,x in enumerate(cost))+'END) total FROM firms f JOIN residents r ON r.uid=f.uid GROUP BY f.uid ORDER BY total DESC LIMIT 10'))
  if s=='финансы':return f"Наличные {cash} ₽ • банк {r['bank']} ₽\nПоступления наличными {r['plus']} ₽ • списания {r['minus']} ₽ (с 3.3, включая переводы между своими счетами)\nДепозит {r['dep']} + {interest} ₽ (0,1% за полные сутки, до 30 дней). Долг {r['debt']} ₽. Кредит до {min(500000,10000+r['xp']*50)} ₽, разовая надбавка 10%. Погашение целиком. Все операции из наличных."
  if s=='репутация':return f"Путь: {r['path']} • репутация {r['rep']} • авторитет {r['shadow']}\nПуть закон / Путь тень → Поручение → Сдать. Работа даёт репутацию на пути закона, успешное дело — авторитет на пути тени."
  if s=='организация':return (f"{g} • уровень {u['lvl']} • казна {u['fund']} ₽\nЛидер: {u['boss']} (ID ВК) • твоя роль: "+('лидер' if u['boss']==i else 'участник')+f"\nВнести 100 • Развить: {u['lvl']*1000} ₽ из казны, только лидер. Уровень даёт очки влияния за поручения." if u else 'Создать название / Вступить название')
  if s=='влияние':return influence44(c)
  if s=='суд':
   if not jailed:return 'Нет активного ареста.'
   if cash<500:return 'Для досрочного освобождения нужно 500 ₽.'
   pay(500);q('UPDATE players SET jail=0 WHERE id=?',(i,));return 'Штраф 500 ₽. Ты свободен. Розыск сохранён.'
  if jailed:return old(s)
  if r['area']==14 and (op=='открыть' or s in ('бизнес','купить дом')):return '🌾 В Степи доступна только ферма.'
  if op in ('открыть','продать фирму'):
   if not 1<=n<=10:return 'Нужен номер 1–10.'
   k=n-1;owned=k in dict(firms)
   if op=='открыть':
    if owned or cash<cost[k]:return 'Уже куплено или недостаточно наличных.'
    pay(cost[k]);q('INSERT INTO firms VALUES(?,?,?)',(i,k,t));return 'Открыто: '+names[k]
   if not owned:return 'Нет такой фирмы.'
   if hours(dict(firms)[k]):return 'Сначала собери доход: Прибыль.'
   q('DELETE FROM firms WHERE uid=? AND k=?',(i,k));pay(-cost[k]*7//10);return f'Продано за {cost[k]*7//10} ₽.'
  if s=='прибыль':
   for k,z in firms:
    if hours(z):q('UPDATE firms SET stamp=? WHERE uid=? AND k=?',(t-(t-z)%3600,i,k))
   pay(-net);return f'Чистая прибыль: {net} ₽.'
  if op=='депозит' or s=='забрать депозит':return '🏦 Вклады доступны в личном меню банка.'
  if op=='кредит' and q('SELECT 1 FROM dep42 WHERE uid=?',(i,)).fetchone():return 'Сначала закройте вклады.'
  if op in ('депозит','кредит','внести'):
   if not n:return 'Укажи положительную сумму.'
   if op=='кредит':
    if r['debt'] or n>min(500000,10000+r['xp']*50):return 'Есть долг или превышен лимит. См. Финансы.'
    pay(-n);save(debt=(11*n+9)//10);return f'Выдано {n} ₽. Вернуть {(11*n+9)//10} ₽.'
   if n>cash:return 'Недостаточно наличных.'
   if op=='депозит':
    if r['dep']:return 'Сначала забери старый депозит.'
    save(dep=n,start=t)
   else:
    if not u:return 'Нужна организация.'
    q('UPDATE unions SET fund=fund+? WHERE name=?',(n,g))
   pay(n);return f'Внесено {n} ₽.'
  if s=='забрать депозит':
   amount=r['dep']+interest;pay(-amount);save(dep=0);return f'Возвращено {amount} ₽.'
  if s=='погасить':
   if cash<r['debt']:return 'Недостаточно наличных.'
   pay(r['debt']);save(debt=0);return 'Долга нет.'
  if s=='развить':
   if not u or i!=u['boss'] or u['fund']<1000*u['lvl']:return 'Нужны права лидера и средства в казне.'
   q('UPDATE unions SET fund=fund-lvl*1000,lvl=lvl+1 WHERE name=?',(g,));return 'Уровень повышен.'
  if s in ('путь закон','путь тень'):
   if r['goal']:return 'Сначала заверши поручение.'
   save(path=w[-1]);return 'Выбран путь: '+w[-1]
  if s=='поручение':
   if t<r['ready']:return f"Осталось {r['ready']-t} сек."
   dest=r['goal'] or random.choice([k for k in range(1,len(town.areas)+1) if k!=r['area']]);save(goal=dest);return ('Саяна: доставь афиши.' if legal else 'Север: передай приглашение на закрытый вечер.')+f' {town.areas[dest-1]} → Идти {dest} → Сдать.'
  if s=='сдать':
   if r['area']!=r['goal']:return 'Проверь команду «Поручение».'
   event=random.choice([('Фестиваль',100),('Пробки',-50),('Тихий вечер',0)]);reward=250+event[1]+min(300,r[field]);pay(-reward);save(goal=0,ready=t+60,**{field:r[field]+3})
   if u:q('INSERT INTO zones VALUES(?,?,?) ON CONFLICT(name,area) DO UPDATE SET score=score+excluded.score',(g,r['area'],u['lvl']))
   import streets
   team=streets.mission(c,g,r['area'],t,i) if u else ''
   return f'{event[0]} • +{reward} ₽ • +3 к статусу пути. Следующее через 1 минуту.'+team
  ans=old(s);after=row()
  if (legal and after['shifts']>r['shifts']) or (not legal and s=='дело' and after['xp']>r['xp']):save(**{field:r[field]+1})
  if not g and after['crew'] and s.startswith('создать '):q('INSERT OR IGNORE INTO unions(name,boss) VALUES(?,?)',(after['crew'],i))
  if u and not after['crew']:
   new=q('SELECT min(id) FROM life WHERE crew=?',(g,)).fetchone()[0]
   if new is None:
    q('DELETE FROM zones WHERE name=?',(g,));q('DELETE FROM unions WHERE name=?',(g,))
   elif u['boss']==i:q('UPDATE unions SET boss=? WHERE name=?',(new,g))
  return ans
 ans=action();delta=row()['cash']-cash
 if delta:save(plus=r['plus']+max(0,delta),minus=r['minus']+max(0,-delta))
 return ans

INFLUENCE44=' UNION ALL '.join(f'SELECT * FROM (SELECT area,name,score FROM zones WHERE area={n} ORDER BY score DESC,name LIMIT 3)' for n in range(1,len(town.areas)+1))

def influence44(c):
 groups={}
 for area,name,score in c.execute(INFLUENCE44):groups.setdefault(area,[]).append(f'{name} ({score})')
 return '🏙 Лидеры районов\n'+'\n'.join(x+' · '+(', '.join(groups.get(j,[])) or '—') for j,x in enumerate(town.areas,1))
