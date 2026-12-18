import plates08 as plates
models=['Пешком','ВАЗ-2101','ВАЗ-2106','ВАЗ-2107','Самара 2109','Самара 2114','Калина','Приора','Гранта','Нива Легенд','Ларгус','Нива Тревел','Веста','Веста SW Cross','Веста Спорт']
prices=[0,900,1300,2000,3000,4000,5500,7000,8500,10000,12000,14500,18000,22000,28000]
bonus=[0,25,35,50,60,70,80,90,100,110,120,135,150,170,200]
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
 return a-100
def label(n):return 'Лада '+models[n] if 0<n<15 else models[n]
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
 c.execute('UPDATE life SET car=? WHERE id=?',(100+n,i));return f'🔑 {label(n)}\n🔢 {plates.assign(c,i,n)}\n+{bonus[n]} ₽ за смену.'
for k,name in enumerate('ГАЗ Волга|УАЗ Патриот|Москвич 3|Volkswagen Polo|Kia Rio|Hyundai Solaris|Honda Civic|Nissan Skyline|Toyota Camry|Mitsubishi Lancer|Geely Atlas|Haval Jolion|Chery Tiggo|Exeed RX|Ford Mustang|Chevrolet Camaro|Dodge Challenger|Genesis G80|BMW M5|Audi RS6|Mercedes-Benz E63|Mercedes-Maybach S680|Bentley Continental|Rolls-Royce Ghost|Lamborghini Huracán|Ferrari Roma|Bugatti Chiron'.split('|')):
 models.append(name);prices.append(30000+1000*k*(k+1));bonus.append(210+15*k)

import fleet
fleet.extend(models,prices,bonus)

from prices41 import cars as _cars41
assert len(_cars41)==len(models)==151
prices[:]=[x*1000 for x in _cars41]
bonus[:]=[min(650, int(x**0.5)*5) for x in _cars41]
