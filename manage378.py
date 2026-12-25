import datetime,os,re

def install(c):
 c.execute('CREATE TABLE IF NOT EXISTS promo_meta(code TEXT PRIMARY KEY,xp INTEGER NOT NULL DEFAULT 0,expires INTEGER DEFAULT 0,enabled INTEGER DEFAULT 1,author INTEGER,created INTEGER)')
 c.execute('CREATE INDEX IF NOT EXISTS redeemed_by_user ON redeemed(uid)')

def promo(c,code):
 return c.execute('''SELECT p.rowid AS number,p.code,amount,qty,coalesce(xp,0) xp,coalesce(expires,0) expires,coalesce(enabled,1) enabled,(SELECT count(*) FROM redeemed WHERE code=p.code) used FROM promo p LEFT JOIN promo_meta m ON m.code=p.code WHERE p.code=?''',(code,)).fetchone()

def prize(m,x):return ' и '.join(z for z in [f'+{m} ₽' if m else '',f'+{x} опыта' if x else ''] if z)
def status(p,t):
 if not p['enabled']:return 'Отключён'
 if 0<p['expires']<=t:return 'Срок истёк'
 return 'Активен' if p['qty'] else 'Исчерпан'
def claim(c,i,code,t):
 q=c.execute;p=promo(c,code)
 if not p:return 'Код недоступен: не найден.'
 if q('SELECT 1 FROM redeemed WHERE code=? AND uid=?',(code,i)).fetchone():return 'Код недоступен: вы уже получили награду.'
 if status(p,t)!='Активен':return 'Код недоступен: '+status(p,t).lower()+'.'
 if not q('UPDATE promo SET qty=qty-1 WHERE code=? AND qty>0',(code,)).rowcount:return 'Код недоступен: лимит исчерпан.'
 q('INSERT INTO redeemed VALUES(?,?)',(code,i));q('UPDATE players SET cash=cash+?,xp=xp+? WHERE id=?',(p['amount'],p['xp'],i));q('UPDATE ledger SET plus=plus+? WHERE uid=?',(p['amount'],i))
 return '🎁 '+code.upper()+'\n'+prize(p['amount'],p['xp'])

def number(s):return int(s) if s.isdecimal() and len(s)<=12 else -1
def resolve(c,s):
 if s.startswith('#'):
  x=c.execute('SELECT uid FROM residents WHERE num=?',(number(s[1:]),)).fetchone();return x[0] if x else 0
 return max(0,number(s))
def role(c,j):
 if j>0 and j==int(os.getenv('CITY_OWNER') or 0):return 5
 r=c.execute('SELECT role FROM member WHERE id=?',(j,)).fetchone();return min(5,r[0]) if r else 0  # 5 — хозяин игры: без этого обрезания карточка игрока отвечала «Нет прав»

def audit(c,i,t,text):c.execute('INSERT INTO audit(stamp,actor,cmd) VALUES(?,?,?)',(t,i,text))
# name, minimum rank, upper limit per operation, preset amounts
ops={
 'cash':('Наличные',3,10000000,[1000,10000,100000,1000000]),
 'bank':('На счёт',3,10000000,[1000,10000,100000,1000000]),
 'xp':('Опыт',3,100000,[50,100,500,1000]),
 'level':('Уровень',3,10000,[1,10,25,50,100]),
 'vip':('VIP',3,5,[0,1,2,3,4,5]),
 'clear':('Снять розыск',3,0,[]),
 'free':('Освободить',3,0,[]),
 'heal':('Восстановить',3,0,[]),
 'rep':('Репутация',4,10000,[10,50,100,500]),
 'shadow':('Авторитет',4,10000,[10,50,100,500])}
ops.update(energy=('Энергия',3,150,[10,30,50,100]),health=('Здоровье',3,100,[10,25,50,100]),kit=('Аптечки',3,99,[1,3,5,10]),points=('Очки навыков',4,100,[1,5,10,25]),ready=('Сброс пауз',4,0,[]))
vips=['Снять VIP','Bronze','Silver','Gold','Platinum','Diamond']
def allowed(c,i,j,op):
 a=role(c,i)
 if a<ops[op][1]:return False
 return (i==j and a==5) or (i!=j and a>role(c,j))
def target(c,j):return c.execute('SELECT num,players.id,cash,xp,heat,jail,bank,home FROM players JOIN residents ON uid=players.id JOIN life USING(id) WHERE players.id=?',(j,)).fetchone()
def desc(op,n):
 if op=='vip':return vips[n]
 if op=='level':return f'Уровень: {n}\nОпыт будет установлен на {(n-1)*100}.'
 if op=='ready':return 'Сброс пауз: смена, поездки и сон'
 if op in ('energy','health'):return ops[op][0]+f': до +{n} (не выше максимума)'
 if op=='heal':return 'Здоровье и энергия до максимума'
 return ops[op][0]+(f': +{n}'+(' ₽' if op in ('cash','bank') else '') if n else '')
def apply(c,i,j,op,n,t):
 if not allowed(c,i,j,op) or not target(c,j):return 'Нет прав или игрок не найден.'
 if not (0 if op=='vip' or not ops[op][2] else 1)<=n<=ops[op][2]:return 'Неверная сумма.'
 q=c.execute
 c.create_function('reason37',0,lambda:'админ: '+ops[op][0])
 if op=='cash':
  q('UPDATE players SET cash=cash+? WHERE id=?',(n,j));q('UPDATE ledger SET plus=plus+? WHERE uid=?',(n,j))
 elif op=='bank':q('UPDATE life SET bank=bank+? WHERE id=?',(n,j))
 elif op=='xp':q('UPDATE players SET xp=xp+? WHERE id=?',(n,j))
 elif op=='level':q('UPDATE players SET xp=? WHERE id=?',((n-1)*100,j))
 elif op=='vip':q('INSERT INTO member(id,vip) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET vip=excluded.vip',(j,n))
 elif op=='clear':q('UPDATE players SET heat=0 WHERE id=?',(j,))
 elif op=='free':q('UPDATE players SET jail=0 WHERE id=?',(j,))
 elif op=='kit':
  import play43
  if play43.kits(c,j)+n>99:return 'Лимит: 99 аптечек.'
  play43.give(c,j,n)
 elif op=='points':
  import labor
  labor.state(c,j);q('UPDATE labor39 SET points=points+?,rev=rev+1 WHERE uid=?',(n,j))
 elif op=='energy':q('UPDATE life SET energy=min(100+home*10,energy+?) WHERE id=?',(n,j))
 elif op=='health':q('UPDATE residents SET health=min(100,health+?) WHERE uid=?',(n,j))
 elif op=='ready':
  q('UPDATE players SET job=0 WHERE id=?',(j,));q('UPDATE drivers SET ready=0 WHERE id=?',(j,));q('UPDATE residents SET rest=0 WHERE uid=?',(j,))
 elif op=='heal':
  q('UPDATE residents SET health=100,stamp=? WHERE uid=?',(t,j));q('UPDATE life SET energy=100+10*home,tick=? WHERE id=?',(t,j))
 elif op in ('rep','shadow'):q('UPDATE ledger SET '+op+'='+op+'+? WHERE uid=?',(n,j))
 audit(c,i,t,f'{ops[op][0]} • VK {j} • {n}');return '✅ Готово. '+desc(op,n)

def B(label,s):return label,'@mgr '+s,''
def desk(level):
 b=[['Жалобы','Ответ','Проверить']] if level else []
 if level>=2:b.append(['Бан','Разбан'])
 if level>=3:b.insert(0,([B('Себе','person self')] if level==5 else [])+[B('Игрок','person'),('Обзор','@dash home','')])
 if level>=4:b.extend([[B('Промокоды','codes 0'),'Событие'],['Журнал','Состояние'],['Техработы вкл','Техработы выкл']])
 if level==5:b.append(['Роль'])
 return b+[['Меню']]

def wizard(c,i,t,s,finish,typed=False):
 q=c.execute;level=role(c,i);w=s.split();step=w[0] if w else 'desk'
 def show(body,buttons=None,prompt='',back='desk'):
  data=list(buttons or []);data.append([B('Отмена' if prompt else 'Назад',back),'Меню']);return finish(body,data,'админ','@mgr '+prompt if prompt else '')
 def deny():return finish('Нет прав.',[['Меню']],'меню')
 if not level:return deny()
 if step=='desk':return finish('🛡 Администрация',desk(level),'админ')
 if step in ('person','op','amount','ok'):
  if level<3:return deny()
  if len(w)==1:return show('Игровой номер с # или ID ВК',prompt='person')
  j=i if w[1]=='self' else resolve(c,w[1]);r=target(c,j)
  if not r:return show('Игрок не найден. ID ВК или #номер',prompt='person')
  if not allowed(c,i,j,'cash'):return deny()
  header=f"👤 #{r['num']} • VK {j}"+(' • Вы' if i==j else '')
  home=f'person {j}'
  if step=='person':
   import play43
   hp,en,shifts=q('SELECT health,energy,shifts FROM residents JOIN life ON uid=id WHERE id=?',(j,)).fetchone()
   header+=f'\n❤️ {hp} · ⚡ {en} · Аптечки: {play43.kits(c,j)}\n💼 Смен: {shifts}'
   bl=[B(v[0],f'op {j} {key}') for key,v in ops.items() if level>=v[1]]
   return show(header+f"\nНаличные: {r['cash']} ₽\nБанк: {r['bank']} ₽\nУровень: {1+r['xp']//100}\nОпыт всего: {r['xp']}\nРозыск: {r['heat']}/5\nАрест: {max(0,r['jail']-t)} с",[bl[k:k+2] for k in range(0,len(bl),2)])
  op=w[2]
  if op not in ops or not allowed(c,i,j,op):return deny()
  name,need,limit,presets=ops[op]
  if step=='op' and limit:
   opts=[B(vips[x] if op=='vip' else str(x),f'amount {j} {op} {x}') for x in presets]
   return show(header+f'\n{name} • до {limit}',[opts[k:k+2] for k in range(0,len(opts),2)],f'amount {j} {op}',home)
  n=number(w[3]) if len(w)==4 else (0 if not limit else -1)
  if not (0 if op=='vip' or not limit else 1)<=n<=limit:return show(f'Недопустимое значение. Максимум: {limit}',prompt=f'amount {j} {op}',back=home)
  if step=='ok' and not typed:return show(header+'\n'+apply(c,i,j,op,n,t),[[B('Карточка игрока',home)]])
  return show(header+'\n'+desc(op,n),[[B('Подтвердить',f'ok {j} {op} {n}'),B('Отмена',home)]])
 if level<4:return deny()
 def menu(body,buttons=None,prompt=''):return show(body,buttons,prompt,'codes 0')
 if step=='codes':
  page=max(0,number(w[1]));codes=q('SELECT rowid,code FROM promo ORDER BY rowid DESC LIMIT 6 OFFSET ?',(page*5,)).fetchall();buttons=[[B('Создать промокод','new')]];lines=['🎟 Промокоды']
  for n,x in codes[:5]:
   p=promo(c,x);lines.append(f"{x.upper()} — {status(p,t)} • осталось {p['qty']}");buttons.append([B(f'№{n} {x.upper()}'[:35],f'card {n}')])
  nav=[]
  if page:nav.append(B('Ранее',f'codes {page-1}'))
  if len(codes)>5:nav.append(B('Далее',f'codes {page+1}'))
  if nav:buttons.append(nav)
  return show('\n'.join(lines),buttons)
 if step in ('card','toggle'):
  n=number(w[1]);z=q('SELECT code FROM promo WHERE rowid=?',(n,)).fetchone()
  if not z:return menu('Промокод не найден.')
  x=z[0];p=promo(c,x)
  if step=='toggle' and not typed:
   flag=int(w[2]);q('INSERT INTO promo_meta(code,enabled) VALUES(?,?) ON CONFLICT(code) DO UPDATE SET enabled=excluded.enabled',(x,flag));audit(c,i,t,f'Промокод {x}: активность {flag}');p=promo(c,x)
  until=datetime.datetime.fromtimestamp(p['expires'],datetime.timezone(datetime.timedelta(hours=3))).strftime('%d.%m.%Y %H:%M МСК') if p['expires'] else 'без срока'
  btn=[[B('Отключить' if p['enabled'] else 'Включить',f"toggle {n} {1-p['enabled']}")]] if p['qty'] and (not p['expires'] or p['expires']>t) else []
  return menu(f"🎟 {x.upper()} • {status(p,t)}\n{prize(p['amount'],p['xp'])}\nАктиваций: {p['used']} из {p['qty']+p['used']}\nОсталось: {p['qty']}\nСрок: {until}",btn)
 if step=='new':return menu('Название • 2–24 символа\nБуквы, цифры, дефис или _',prompt='build')
 if step not in ('build','publish') or len(w)<2:return menu('Не хватает данных.')
 x=w[1].lower()
 if x in ('меню','старт','начать','отмена','назад') or not re.fullmatch('[а-яёa-z0-9_-]{2,24}',x) or promo(c,x):return menu('Название занято или недопустимо.',prompt='build')
 specs=[('Наличные, ₽',0,1000000,[0,500,1000,5000]),('Опыт',0,100000,[0,50,100,500]),('Лимит активаций',1,10000,[1,10,50,100]),('Срок в часах • 0 без срока',0,8760,[0,1,24,168])]
 values=[]
 for k,(title,lo,hi,options) in enumerate(specs):
  n=number(w[k+2]) if len(w)>k+2 else -1
  if k==1 and values[0]==0:lo=1
  if not lo<=n<=hi:
   prefix=' '.join(['build',x]+list(map(str,values)));btn=[B('Без срока' if k==3 and a==0 else str(a),prefix+' '+str(a)) for a in options if a>=lo]
   return menu(f'{x.upper()}\n{title} ({lo}–{hi})',[btn[j:j+2] for j in range(0,len(btn),2)],prefix)
  values.append(n)
 cash,xp,qty,hours=values
 if step=='publish' and not typed:
  q('INSERT INTO promo VALUES(?,?,?)',(x,cash,qty));q('INSERT INTO promo_meta VALUES(?,?,?,?,?,?)',(x,xp,t+hours*3600 if hours else 0,1,i,t));audit(c,i,t,f'Создан {x}: {cash} ₽, {xp} XP, {qty} шт., {hours} ч');return menu(f'✅ Создан {x.upper()}\n'+prize(cash,xp))
 return menu(f'🎟 {x.upper()}\n{prize(cash,xp)}\nЛимит: {qty}\nСрок: '+(str(hours)+' ч' if hours else 'без срока'),[[B('Создать',f'publish {x} {cash} {xp} {qty} {hours}')]])
