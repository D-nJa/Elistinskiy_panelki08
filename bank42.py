import time,os,datetime
DAY=86400
terms=[0,3,7,14,30,60,90];rates=[10,15,20,25,35,45,50];mins=[1000,10000,50000,100000,500000,1000000,5000000];names=['Накопительный','Быстрый','Выгодный','Стабильный','Капитал','Премиальный','Инвестор']
def rub(x):return f'{x:,}'.replace(',',' ')+' ₽'
def pct(x):return f'{x/100:.2f}%'.replace('.',',')
def date(t):return datetime.datetime.fromtimestamp(t,datetime.timezone(datetime.timedelta(hours=3))).strftime('%d.%m.%y %H:%M')
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS dep42(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER,k INTEGER,rate INTEGER,base INTEGER,bal INTEGER,started INTEGER,paid INTEGER DEFAULT 0,cap INTEGER,auto INTEGER DEFAULT 0,rev INTEGER DEFAULT 0);
 CREATE INDEX IF NOT EXISTS own42 ON dep42(uid);
 CREATE TABLE IF NOT EXISTS hist42(uid INTEGER,ts INTEGER,h INTEGER,event TEXT,x INTEGER);
 CREATE INDEX IF NOT EXISTS hx42 ON hist42(uid,ts DESC);
 CREATE TABLE IF NOT EXISTS profit42(uid INTEGER PRIMARY KEY,net INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS config42(k INTEGER PRIMARY KEY,x INTEGER);''')
 with c:
  q=c.execute;t=int(time.time());q('BEGIN IMMEDIATE')
  for k,x in enumerate(rates+[20000000,1]):q('INSERT OR IGNORE INTO config42 VALUES(?,?)',(k,x))
  for i,x,start in q('SELECT uid,dep,start FROM ledger WHERE dep>0').fetchall():
   d=max(0,min(30,(t-start)//DAY));v=x+x*d//1000
   h=q('INSERT INTO dep42(uid,k,rate,base,bal,started,cap) VALUES(?,0,10,?,?,?,0)',(i,v,v,t)).lastrowid
   log(c,i,t,h,'Перенос',v);q('UPDATE ledger SET dep=0,start=0 WHERE uid=?',(i,))
def log(c,i,t,h,s,x):c.execute('INSERT INTO hist42 VALUES(?,?,?,?,?)',(i,t,h,s,x))
def profit(c,i,x):
 if x:c.execute('INSERT INTO profit42 VALUES(?,?) ON CONFLICT(uid) DO UPDATE SET net=net+excluded.net',(i,x))
def account(c,i,t,x):
 c.create_function('clock37',0,lambda:t);c.create_function('reason37',0,lambda:'Вклады 4.2')
 if not c.execute('UPDATE life SET bank=bank+? WHERE id=? AND bank+?>=0',(x,i,x)).rowcount:raise ValueError('Счёт недоступен')
def calc(x,b,d,cap):
 if not cap:return x*b*d//10000
 v=x
 for j in range(d):v+=v*b//10000
 return v-x
def settle(c,i,t):
 q=c.execute
 for z in q('SELECT * FROM dep42 WHERE uid=? AND started+86400<=?',(i,t)).fetchall():
  h,k,b,x,s,n,cap,auto=[z[key] for key in 'id k rate base started paid cap auto'.split()];term=terms[k];delta=0
  while True:
   d=(t-s)//DAY
   if term:d=min(d,term)
   if d<=n:break
   v=calc(x,b,d,cap);inc=v-calc(x,b,n,cap);n=d
   profit(c,i,inc)
   if not cap:delta+=inc
   bal=x+v*cap
   if d==term:
    s+=term*DAY
    if not auto or bal>q('SELECT x FROM config42 WHERE k=7').fetchone()[0] or q('SELECT x FROM config42 WHERE k=8').fetchone()[0]==0:
     delta+=bal;log(c,i,s,h,'Срок истёк',bal);q('DELETE FROM dep42 WHERE id=?',(h,));break
    log(c,i,s,h,'Продление',bal);x=bal;n=0
   q('UPDATE dep42 SET base=?,bal=?,paid=?,started=?,rev=rev+1 WHERE id=?',(x,bal,n,s,h))
   if d!=term:break
  if delta:account(c,i,t,delta);log(c,i,t,h,'На счёт',delta)
def ui(c,i,t,r,s,finish,sel):
 q=c.execute;one=lambda sql,*a:q(sql,a).fetchone();w=s.split();op=w[0];cfg=dict(q('SELECT k,x FROM config42'));ds=list(q('SELECT * FROM dep42 WHERE uid=? ORDER BY id',(i,)));total=sum(z['bal'] for z in ds);bank=r['bank'];owner=i==int(os.getenv('CITY_OWNER') or 0);limit=cfg[7]
 def B(a,b):return (a,'@bank '+b,'банк')
 def rows(a):return [a[j:j+2] for j in range(0,len(a),2)]
 def out(a,keys=None,ask=''):return finish(a,(keys or [])+([['Отмена','Меню']] if ask else [[B('Вклады','home'),'Банк','Меню']]),'банк','@bank '+ask if ask else '')
 def confirm(a,b):return out(a,[[B('Подтвердить',b),B('Отмена','home')]])
 def num(v):
  v=''.join(v.split());return int(v) if v.isdecimal() and len(v)<=10 else 0
 def mine():return [[B('Мои вклады','mine')]]
 if op=='home':
  keys=[[B('Открыть','pick'),B('Мои вклады','mine')],[B('Калькулятор','pick'),B('История','hist 0')]]
  if owner:keys.append([B('Управление','admin')])
  return finish('🏦 Панель Банк\n💳 На счёте: '+rub(bank)+'\n💰 Во вкладах: '+rub(total)+f'\n📂 Открыто: {len(ds)}/3\nЛимит взносов: '+rub(limit)+'\n📉 Долг: '+rub(r['debt'])+'\nДоход с 4.2: '+rub((one('SELECT net FROM profit42 WHERE uid=?',i) or [0])[0]),keys+[['Банк','Меню']],'банк')
 if op=='mine':return out('📂 Мои вклады\n'+('\n'.join(f"№{z['id']} · {names[z['k']]} · {rub(z['bal'])}" for z in ds) or 'Нет открытых вкладов.'),[[B('Вклад №'+str(z['id']),'view '+str(z['id']))] for z in ds])
 if op=='hist':
  page=int(w[1]);a=q('SELECT ts,h,event,x FROM hist42 WHERE uid=? ORDER BY ts DESC,rowid DESC LIMIT 7 OFFSET ?',(i,page*6)).fetchall();return out('📜 История · МСК\n'+('\n'.join(f'{date(ts)} · №{h}\n{e}: {rub(x)}' for ts,h,e,x in a[:6]) or 'Нет операций.'),[([B('Ранее',f'hist {page-1}')] if page else [])+([B('Далее',f'hist {page+1}')] if len(a)>6 else [])])
 if op=='pick':return out('🧮 Выберите срок для расчёта\nСтавка за полные 24 часа.\n'+ '\n'.join(f'{names[k]} · {terms[k] or "∞"} д. · {pct(cfg[k])}' for k in range(7)),rows([B(str(d)+' д.' if d else 'Бессрочно',f'plan {k}') for k,d in enumerate(terms)]))
 if op in ('plan','input','sum','quote','open'):
  k=int(w[1]);b=cfg[k];term=terms[k];title='🏦 '+names[k]+' · '+pct(b)+'/сутки\n'+(str(term)+' суток' if term else 'Без срока')+' · от '+rub(mins[k])
  if op=='plan':return out(title+'\n💳 На счёте: '+rub(bank),rows([B(rub(x),f'sum {k} {x}') for x in sorted({mins[k],max(500000,mins[k]*2),max(1000000,mins[k]*3),max(5000000,mins[k]*4)}) if x<=limit])+[[B('Своя сумма',f'input {k}'),B('Всё со счёта',f'sum {k} {bank}')]])
  if op=='input':return out(title+'\nСумма в рублях:',ask=f'sum {k}')
  x=num(''.join(w[2:])) if op=='sum' else int(w[2]);cap=0 if op=='sum' else int(w[3]);d=term or 30
  if not mins[k]<=x<=limit:return out('Сумма от '+rub(mins[k])+' до '+rub(limit),[[B('Изменить',f'input {k}')]])
  if cap and not term:return out('Для накопительного — выплата на счёт.')
  if op!='open':
   v=calc(x,b,d,cap);msg=title+'\nВзнос со счёта: '+rub(x)+'\n'+('Капитализация ежедневно' if cap else 'Проценты на счёт')+f'\nДоход за {d} д.: '+rub(v)+'\nВсего с доходом: '+rub(x+v)+'\n'+('Досрочно: 0,05% в сутки. Уже выплаченное вычтем из возврата. Без пополнения.' if term else 'Пополнение и снятие доступны. Проценты за полные сутки.')
   keys=[[B('Открыть',f'open {k} {x} {cap} {b}')],[B('Другая сумма',f'input {k}')]]
   if term:keys.insert(1,[B('На счёт' if cap else 'Капитализация',f'quote {k} {x} {1-cap}')])
   return out(msg,keys)
  if not sel or int(w[4])!=b or not cfg[8]:return out('Открытие недоступно или ставка изменилась.')
  if len(ds)>=3 or total+x>limit or r['debt'] or bank<x:return out('Проверьте баланс счёта, долг и лимиты: 3 вклада, всего '+rub(limit)+'.')
  account(c,i,t,-x);h=q('INSERT INTO dep42(uid,k,rate,base,bal,started,cap) VALUES(?,?,?,?,?,?,?)',(i,k,b,x,x,t,cap)).lastrowid;log(c,i,t,h,'Открытие',x);return out(f'✅ Вклад №{h} открыт на '+rub(x),mine())
 if owner and op in ('admin','edit','set','apply'):
  if op=='admin':
   n,v=one('SELECT count(*),coalesce(sum(bal),0) FROM dep42');return out(f'🏦 Активно: {n} · '+rub(v)+'\nЧистые начисления: '+rub(one('SELECT coalesce(sum(net),0) FROM profit42')[0])+'\nСтавки новых вкладов в сотых долях процента: 35 = 0,35%.',rows([B(f'{d or "∞"} д. · {pct(cfg[k])}',f'edit {k}') for k,d in enumerate(terms)])+[[B('Лимит','edit 7'),B('Приостановить' if cfg[8] else 'Возобновить',f'set 8 {1-cfg[8]}')]])
  k=int(w[1]);title=names[k] if k<7 else 'Лимит взносов' if k==7 else 'Открытие и продление'
  if op=='edit':return out(title+(' · 1–50 сотых %' if k<7 else ' · 5–20 млн ₽ (целое число рублей)'),ask=f'set {k}')
  x=num(''.join(w[2:]));
  if not (1<=x<=50 if k<7 else 5000000<=x<=20000000 if k==7 else x in (0,1)):return out('Недопустимое значение.')
  if op=='set':return confirm(title+': '+(pct(x) if k<7 else rub(x) if k==7 else 'да' if x else 'нет'),f'apply {k} {x}')
  if sel:q('UPDATE config42 SET x=? WHERE k=?',(x,k));log(c,i,t,0,title,x);return out('✅ Изменено.',[[B('Управление','admin')]])
 if len(w)<2:return out('Недоступно.')
 h=int(w[1]);z=next((v for v in ds if v['id']==h),None)
 if not z:return out('Вклад закрыт или срок истёк.',mine())
 x,b,k,n,s0,cap,rev=[z[j] for j in 'base rate k paid started cap rev'.split()];term=terms[k];v=calc(x,b,n,cap);tag=f'{h} {rev}';back=[[B('К вкладу',f'view {h}')]]
 if op=='view':
  a=f'🏦 №{h} · {names[k]}\n{pct(b)}/сутки · '+('капитализация' if cap else 'на счёт')+'\nСумма: '+rub(z['bal'])+'\nДоход текущего периода: '+rub(v)+'\nС '+date(s0)+' МСК';keys=[]
  if term:a+='\nДо '+date(s0+term*DAY)+' МСК\nПродление: '+('да' if z['auto'] else 'нет');keys=[[B('Не продлевать' if z['auto'] else 'Продлевать','auto '+tag)]]
  else:keys=[[B('Пополнить','add '+tag),B('Снять часть','take '+tag)]]
  return out(a,keys+[[B('Закрыть вклад','close '+tag),B('К списку','mine')]])
 if len(w)<3 or int(w[2])!=rev:return out('Данные обновлены. Проверьте сумму.',back)
 if op=='auto' and term and sel:
  q('UPDATE dep42 SET auto=1-auto,rev=rev+1 WHERE id=?',(h,));return out('Продление отключено.' if z['auto'] else 'Продление включено на тех же условиях. При паузе банка или превышении лимита на один вклад вклад завершится.',back)
 if op in ('close','end'):
  earned=calc(x,5,n,0) if term else v;ret=x+earned-(0 if cap else v)
  if op=='close':return confirm(('Досрочное закрытие · 0,05%/сутки' if term else 'Закрыть накопительный вклад?')+'\nУже выплачено: '+rub(0 if cap else v)+'\nПотеря процентов: '+rub(v-earned)+'\nВернётся на счёт: '+rub(ret),'end '+tag)
  if sel:profit(c,i,earned-v);account(c,i,t,ret);q('DELETE FROM dep42 WHERE id=?',(h,));log(c,i,t,h,'Закрытие',ret);return out('✅ Возвращено '+rub(ret),mine())
 if not term and op in ('add','take','plus','minus'):
  plus=op in ('add','plus');title='Пополнить' if plus else 'Снять часть'
  if len(w)==3:return out(title+' · сумма в рублях:',ask=s)
  y=num(''.join(w[3:]));new=x+(y if plus else -y)
  if y<=0 or (plus and (not cfg[8] or y>bank or total+y>limit or r['debt'])) or (not plus and new<1000):return out('Проверьте сумму, долг и лимит. Минимальный остаток 1 000 ₽.',back)
  if op in ('add','take'):return confirm(title+': '+rub(y)+'\nНовый остаток: '+rub(new)+'\nНеполные сутки сбросятся.',('plus ' if plus else 'minus ')+tag+' '+str(y))
  if sel:account(c,i,t,x-new);q('UPDATE dep42 SET base=?,bal=?,started=?,paid=0,rev=rev+1 WHERE id=?',(new,new,t,h));log(c,i,t,h,title,y);return out('✅ Остаток: '+rub(new),back)
 return out('Недоступно.')
