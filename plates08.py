import vault
import re,secrets,sqlite3
import manage378 as gm
LETTERS='АВЕКМНОРСТУХ'
LATIN=str.maketrans('ABEKMHOPCTYX',LETTERS)
OFFERS=[('М008КЕ',500000),('Е100КХ',600000),('В123ОР',700000),('Т808ТТ',850000),('Х001АМ',950000),('А008АА',1000000),('М555ММ',1500000),('К007КК',1750000),('Р111РР',2000000),('В222ВВ',2200000),('С333СС',2400000),('Т444ТТ',2600000),('Е555ЕЕ',2800000),('Х666ХХ',3000000),('А777АА',5000000),('М777ММ',5500000),('О888ОО',7000000),('А999АА',7500000),('О008ОО',8000000),('А001АА',10000000)]
PRICES=dict(OFFERS)
def fmt(code):return code+' 08'
def rub(x):return f'{x:,}'.replace(',',' ')+' ₽'
def parse(text):
 s=''.join(text.upper().split()).translate(LATIN)
 if len(s)==8 and s.endswith('08'):s=s[:-2]
 return s if re.fullmatch(f'[{LETTERS}][0-9]{{3}}[{LETTERS}]{{2}}',s) and s[1:4]!='000' else None
def issue(c,vin):
 for _ in range(200):
  a,b,d=[secrets.choice(LETTERS) for _ in range(3)];n=secrets.randbelow(999)+1
  if a==b==d or n%111==0 or n in (1,7,8,123,777):continue
  code=f'{a}{n:03}{b}{d}'
  if code not in PRICES and code not in vault.elite and c.execute('INSERT OR IGNORE INTO reg08(vin,code) VALUES(?,?)',(vin,code)).rowcount:return code
 raise RuntimeError('Нет свободного случайного номера')
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS reg08(vin INTEGER PRIMARY KEY,code TEXT UNIQUE NOT NULL);
 CREATE TRIGGER IF NOT EXISTS reg08_release AFTER DELETE ON cars BEGIN DELETE FROM reg08 WHERE vin=OLD.plate; END;
 CREATE TABLE IF NOT EXISTS reg08_changes(stamp INTEGER,actor INTEGER,owner INTEGER,vin INTEGER,oldcode TEXT,newcode TEXT,price INTEGER);''')
 with c:
  c.execute('BEGIN IMMEDIATE')
  # Preserve every number that the old bot actually displayed.
  for vin, in c.execute('SELECT plate FROM cars LEFT JOIN reg08 ON vin=plate WHERE vin IS NULL').fetchall():
   code=f'А{vin:03}АА'
   if not c.execute('INSERT OR IGNORE INTO reg08 VALUES(?,?)',(vin,code)).rowcount:issue(c,vin)
  for i,m in c.execute('SELECT owner,model FROM garage g WHERE NOT EXISTS(SELECT 1 FROM cars WHERE owner=g.owner AND m=g.model)').fetchall():assign(c,i,m)
 vault.install(c)
 import estate;estate.install(c)
def assign(c,i,m):
 v=c.execute('SELECT plate FROM cars WHERE owner=? AND m=?',(i,m)).fetchone()
 vin=v[0] if v else c.execute('INSERT INTO cars(owner,m) VALUES(?,?)',(i,m)).lastrowid
 x=c.execute('SELECT code FROM reg08 WHERE vin=?',(vin,)).fetchone()
 return fmt(x[0] if x else issue(c,vin))
def display(c,vin):
 v=c.execute('SELECT code FROM reg08 WHERE vin=?',(vin,)).fetchone();return fmt(v[0] if v else issue(c,vin))
def car(c,j,m):return c.execute('SELECT plate,code,id AS lot FROM cars JOIN reg08 ON vin=plate LEFT JOIN lots USING(plate) WHERE owner=? AND m=?',(j,m)).fetchone()
def can(c,i,j):return gm.role(c,i)>=3 and gm.allowed(c,i,j,'cash')
def B(x,s):return (x,'@reg '+s,'')
def ui(c,i,t,r,cmd,finish,selected):
 import garage as g
 q=c.execute;w=cmd.split();step=w[0] if w else '';admin=step in ('admin','target','fleet','input','manual','set');screen='админ' if admin else 'транспорт'
 def show(a,bb=None,prompt=''):
  buttons=list(bb or []);buttons.append(['Админ' if admin else 'Транспорт','Меню']);return finish(a,buttons,screen,'@reg '+prompt if prompt else '')
 def pairs(x):return [x[j:j+2] for j in range(0,len(x),2)]
 if admin and gm.role(c,i)<3:return show('Нет прав.')
 if step=='admin':return show('🔢 Установка номера • регион 08',([[B('Себе',f'fleet {i} 0')]] if gm.role(c,i)==5 else [])+[[B('Выбрать игрока','target')],[vault.B('Управление номерами','admin')]])
 if step=='target':
  if len(w)==1:return show('ID ВК или игровой #номер',prompt='target')
  j=gm.resolve(c,w[1]);step='fleet';w=['fleet',str(j),'0']
 if not admin and r['jail']>t:return show('🔒 Покупка недоступна во время ареста.')
 if step=='fleet':
  j=int(w[1]);page=int(w[2]);z=q('SELECT num FROM residents WHERE uid=?',(j,)).fetchone()
  if not z:return show('Игрок не найден.',[[B('Выбрать игрока','target')],[vault.B('Управление номерами','admin')]])
  if not can(c,i,j):return show('Нет прав на изменение этого игрока.')
  fleet=q('SELECT m,plate,code FROM cars JOIN reg08 ON vin=plate WHERE owner=? ORDER BY m',(j,)).fetchall()
  if not fleet:return show('В гараже пока нет машин.')
  last=(len(fleet)-1)//6;page=min(page,last);lines=[f'Гараж #{z[0]} • {page+1}/{last+1}'];opts=[]
  for m,v,x in fleet[page*6:page*6+6]:
   lines.append(g.label(m)+' — '+fmt(x));opts.append(B(g.models[m],f'input {j} {m} {v} {x}'))
  nav=([B('Ранее',f'fleet {j} {page-1}')] if page else [])+([B('Далее',f'fleet {j} {page+1}')] if page<last else [])
  return show('\n'.join(lines),pairs(opts)+([nav] if nav else []))
 if step in ('home','shop'):
  m=r['car']-100;v=car(c,i,m)
  if not v:return show('Нет активной машины.',[['Гараж','Автосалон']])
  if v['lot']:return show('Сначала снимите машину с продажи.',[['Рынок']])
  page=int(w[1]) if step=='shop' else 0
  free=[(x,p) for x,p in OFFERS if not q('SELECT 1 FROM reg08 WHERE code=?',(x,)).fetchone()]
  if not free:return show('Все красивые номера заняты.')
  last=(len(free)-1)//6;page=min(page,last);lines=[f'🔢 Номера 08 • {page+1}/{last+1}',g.label(m)+' • '+fmt(v['code']),'Наличные: '+rub(r['cash']),''];opts=[]
  for x,p in free[page*6:page*6+6]:
   lines.append(fmt(x)+' — '+rub(p));opts.append(B(fmt(x),f"offer {i} {m} {v['plate']} {v['code']} {x}"))
  nav=([B('Ранее',f'shop {page-1}')] if page else [])+([B('Далее',f'shop {page+1}')] if page<last else [])
  return show('\n'.join(lines),pairs(opts)+([nav] if nav else [])+[['Гараж','Паспорт']])
 if step not in ('input','manual','offer','buy','set') or len(w)<5:return show('Меню устарело.')
 j,m,vin=map(int,w[1:4]);old=w[4];v=car(c,j,m)
 if admin and not can(c,i,j):return show('Нет прав.')
 if not admin and (j!=i or m!=r['car']-100):return show('Изменилась активная машина.')
 if not v or v['plate']!=vin or v['code']!=old:return show('Данные машины изменились.')
 if v['lot']:return show('Машина выставлена на продажу.')
 title=f'{g.label(m)}\nВладелец: #{q("SELECT num FROM residents WHERE uid=?",(j,)).fetchone()[0]}\nСейчас: {fmt(old)}';prompt=f'manual {j} {m} {vin} {old}'
 if step=='input':return show(title+'\n\nНовый номер • пример М123КЕ 08',[[B('Отмена','admin')]],prompt)
 code=parse(''.join(w[5:]))
 if not code:return show('Неверный формат. Пример: М123КЕ 08',prompt=prompt if admin else '')
 if q('SELECT 1 FROM reg08 WHERE code=?',(code,)).fetchone():return show('Этот номер уже занят.',[[B('Другой номер',f'input {j} {m} {vin} {old}')] if admin else [B('К списку','home')]])
 price=0 if admin else PRICES.get(code)
 if price is None:return show('Предложение недоступно.')
 if price>r['cash']:return show('Не хватает '+rub(price-r['cash'])+'.',[[B('К списку','home')]])
 if step in ('manual','offer'):
  action='set' if admin else 'buy';label='Установить' if admin else 'Купить'
  return show(title+'\nНовый: '+fmt(code)+'\nЦена: '+rub(price)+'\n\nПрежний номер перейдёт в хранилище. При продаже номер уйдёт вместе с машиной.',[[B(label,f'{action} {j} {m} {vin} {old} {code}'),B('Отмена','admin' if admin else 'home')]])
 if not selected:return show('Нужно новое подтверждение.')
 if price:
  c.create_function('reason37',0,lambda:'госномер')
  if not q('UPDATE players SET cash=cash-? WHERE id=? AND cash>=?',(price,i,price)).rowcount:return show('Недостаточно наличных.')
  q('UPDATE ledger SET minus=minus+? WHERE uid=?',(price,i))
 q('UPDATE reg08 SET code=? WHERE vin=?',(code,vin));q('INSERT INTO reg08_changes VALUES(?,?,?,?,?,?,?)',(t,i,j,vin,old,code,price))
 vault.store(c,t,j,old,'Замена');vault.log(c,t,code,j,'Установка',price)
 if admin:gm.audit(c,i,t,f'Госномер VK {j} • {g.label(m)} {old} → {code}')
 return show('✅ '+g.label(m)+'\nНомер: '+fmt(code)+('\nСписано: '+rub(price) if price else ''),[[B('Гараж игрока',f'fleet {j} 0')] if admin else ['Паспорт','Гараж']])
