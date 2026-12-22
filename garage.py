import plates08 as plates
import cars90
models,prices,bonus=cars90.build()
legacy=[0,3,8,12]
def install(c):
 c.execute('CREATE TABLE IF NOT EXISTS garage(owner INTEGER, model INTEGER, PRIMARY KEY(owner,model))')
 import roads; roads.install(c)
 c.executescript('''CREATE TRIGGER IF NOT EXISTS new_plate379 AFTER INSERT ON garage
 WHEN NOT EXISTS(SELECT 1 FROM cars WHERE owner=NEW.owner AND m=NEW.model)
 BEGIN INSERT INTO cars(owner,m) VALUES(NEW.owner,NEW.model); END;
 INSERT INTO cars(owner,m) SELECT owner,model FROM garage g WHERE NOT EXISTS(SELECT 1 FROM cars v WHERE v.owner=g.owner AND v.m=g.model);''')
 plates.install(c)
 import tuning; tuning.install(c)
def init(c,i,a):
 if a<4:
  a=legacy[a];c.execute('UPDATE life SET car=? WHERE id=?',(100+a,i))
  if a:c.execute('INSERT OR IGNORE INTO garage VALUES(?,?)',(i,a));plates.assign(c,i,a)
  return a
 n=a-100
 if n>=len(models):
  # The save remembers a car that the catalogue no longer has: give the cheapest one.
  n=1;c.execute('UPDATE life SET car=? WHERE id=?',(100+n,i))
  c.execute('INSERT OR IGNORE INTO garage VALUES(?,?)',(i,n));plates.assign(c,i,n)
 return n
def label(n):return models[n] if n<len(models) else models[-1]
def drive(c,i,s,r,a,locked):
 if s not in ('авто','лада','автосалон','купить авто','гараж') and not s.startswith(('купить авто ','выбрать ','продать авто ')):return None
 w=s.split();own=[x[0] for x in c.execute('SELECT model FROM garage WHERE owner=? ORDER BY model',(i,))]
 def line(n):return f'{n}. {models[n]} • {prices[n]} ₽ • +{bonus[n]} ₽'+(' ✓' if n in own else '')
 if s in ('авто','лада','автосалон','купить авто'):
  return '🚘 АВТОРЫНОК • цена / премия за смену\n'+'\n'.join(map(line,range(1,15 if s=='лада' else len(models))))+'\nКупить авто 3 — купить и выбрать. Гараж — твои машины. Цены игровые.'
 if s=='гараж':return '🔑 Сейчас: '+label(a)+'\n'+'\n'.join(map(line,own))+'\nВыбрать 3 • Продать авто 3 (70% цены). Премия только за выбранную машину.'
 op=' '.join(w[:-1]);
 if op not in ('купить авто','выбрать','продать авто'):return None
 if locked:return '🔒 Дождись освобождения.'
 if w[-1] not in map(str,range(1,len(models))):return 'Укажи номер из автосалона.'
 n=int(w[-1]);p=prices[n]
 if op=='купить авто':
  if n in own:return 'Уже в гараже.'
  if r['cash']<p:return f"Не хватает {p-r['cash']} ₽."
  c.execute('INSERT INTO garage VALUES(?,?)',(i,n));c.execute('UPDATE players SET cash=cash-? WHERE id=?',(p,i))
 elif n not in own:return 'В гараже нет этой машины.'
 elif op=='продать авто':
  c.execute('DELETE FROM garage WHERE owner=? AND model=?',(i,n));c.execute('UPDATE players SET cash=cash+? WHERE id=?',(p*7//10,i))
  if n==a:c.execute('UPDATE life SET car=100 WHERE id=?',(i,))
  return f'{label(n)} продана за {p*7//10} ₽.'
 c.execute('UPDATE life SET car=? WHERE id=?',(100+n,i));plates.assign(c,i,n);return f'🔑 {label(n)}\n+{bonus[n]} ₽ за смену.'
