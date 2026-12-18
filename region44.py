from bank42 import rub
import town
STEP=14
CENTER=15
NOTICE='🌾 В Степи можно купить только ферму. Для покупки городской недвижимости или бизнеса вернитесь в город.'
# Label, price for breeding pair, feed per pair, price per head, hours
STOCK=[('Овцы',30000,1800,7000,12),('Коровы',140000,5000,20000,24)]
PRICE=650000

def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS farm44(uid INTEGER PRIMARY KEY,created INTEGER NOT NULL);
 CREATE TABLE IF NOT EXISTS stock44(uid INTEGER,k INTEGER,n INTEGER NOT NULL CHECK(n BETWEEN 2 AND 12),ready INTEGER DEFAULT 0,litter INTEGER DEFAULT 0,rev INTEGER DEFAULT 0,PRIMARY KEY(uid,k));
 CREATE INDEX IF NOT EXISTS tenant44 ON estate383(tenant,until383) WHERE tenant>0;
 ''')

def B(x,s):return (x,'@zone '+s,'')
def pairs(a):return [a[j:j+2] for j in range(0,len(a),2)]
def mapui(c,i,t,r,s,finish,sel,game):
 q=c.execute;w=s.split();op=w[0];a=r['area'];cash=r['cash']
 def out(text,rows):return finish(text,rows+[['Карта','Меню']],'элиста')
 if op=='map':
  return finish('🗺 Элиста\n📍 '+town.areas[a-1]+('\n🎯 '+town.areas[r['goal']-1] if r['goal'] else ''),[[B('Пагода','go 15'),B('Степь','go 14')],[B('Микрорайоны','districts')],[B('Сити-Чесс','go 11'),B('Парк','go 12')],[B('Площадь','go 13'),B('Я здесь','here')]]+([[B('К поручению',f"go {r['goal']}")]] if r['goal'] else [])+[['Элиста','Меню']],'элиста')
 if op=='districts':return out('📍 Микрорайоны',pairs([B(f'{n}-й · '+town.services[n-1].split(' • ')[0],f'go {n}') for n in range(1,11)]))
 if r['jail']>t:return out('🔒 Дождись освобождения.',[['Суд']])
 if op in ('go','here'):
  if op=='go':
   j=int(w[1]);
   if not sel or not 1<=j<=len(town.areas):return out('Карта обновлена.',[])
   if j!=a:q('UPDATE residents SET area=? WHERE uid=?',(j,i))
   a=j
  spots={1:['Больница','Квартира'],2:['Магазин'],3:['Соседи'],4:['Работа','Клуб'],5:['Кухня'],6:['Прогулка'],7:['Родник'],8:[('Авто','транспорт','')],9:['Недвижимость','Дом'],10:['Недвижимость'],11:['Шахматы'],12:['Прогулка'],13:['Праздник'],14:['Ферма',('Прогулка','@walk44','элиста')],15:['Администрация',('Новости','@live news','') ]}
  return out('📍 '+town.areas[a-1]+'\n'+town.services[a-1],( [[('Сдать поручение','сдать','репутация')]] if a==r['goal'] else [])+[spots[a]]+([['Недвижимость','Предприятия']] if a==15 else []))
 if op=='biz':
  import money
  if a==STEP:return out(NOTICE,[['Ферма','Мои фирмы']])
  page=int(w[1]);own={v[0] for v in q('SELECT k FROM firms WHERE uid=?',(i,))};line=['🏢 Бизнес · '+rub(cash)];buttons=[]
  for k in range(page*5,page*5+5):
   label=money.names[k];line.append(('✓ ' if k in own else '')+label+' · '+rub(money.cost[k]));buttons.append(('Автосервис' if k==4 else 'Продукты' if k==2 else label,'мои фирмы' if k in own else 'открыть '+str(k+1),'предприятия'))
  return finish('\n'.join(line),pairs(buttons)+[[B('Ранее' if page else 'Далее',f'biz {1-page}'),'Мои фирмы'],['Деньги','Меню']],'экономика')
 if a!=STEP:return out('🌾 Ферма находится в Степи.',[[B('В Степь','go 14')]])
 def pay(x):
  c.create_function('reason37',0,lambda:'Ферма')
  if not q('UPDATE players SET cash=cash+? WHERE id=? AND cash+?>=0',(x,i,x)).rowcount:return False
  q('UPDATE ledger SET plus=plus+?,minus=minus+? WHERE uid=?',(max(x,0),max(-x,0),i));return True
 def farm(msg=''):
  if not q('SELECT 1 FROM farm44 WHERE uid=?',(i,)).fetchone():return out('🌾 Степная ферма · '+rub(PRICE)+'\nВключена пара овец. До 12 голов каждого вида.\n💵 '+rub(cash),[[B('Купить ферму','ask')]])
  data={x['k']:x for x in q('SELECT * FROM stock44 WHERE uid=?',(i,))};lines=['🌾 Моя ферма']
  for k,(name,price,feed,sale,hours) in enumerate(STOCK):
   z=data.get(k);lines.append(name+(': пара за '+rub(price) if not z else f": {z['n']}/12"+(' · готово' if 0<z['ready']<=t else ' · рост' if z['ready'] else '')))
  return out((msg+'\n' if msg else '')+'\n'.join(lines),[[B('Овцы','stock 0'),B('Коровы','stock 1')]])
 def confirm(text,act):return out(text,[[B('Подтвердить',act),B('Отмена','farm')]])
 if op=='farm':return farm()
 if op=='ask':return confirm('🌾 Ферма и 2 овцы · '+rub(PRICE),'buy')
 if not sel:return out('Меню устарело.',[['Ферма']])
 if op=='buy':
  if q('SELECT 1 FROM farm44 WHERE uid=?',(i,)).fetchone():return farm()
  if not pay(-PRICE):return out('Недостаточно наличных.',[['Ферма']])
  q('INSERT INTO farm44 VALUES(?,?)',(i,t));q('INSERT INTO stock44(uid,k,n) VALUES(?,0,2)',(i,));return farm('✅ Ферма куплена.')
 if not q('SELECT 1 FROM farm44 WHERE uid=?',(i,)).fetchone():return farm()
 k=int(w[1]);name,price,feed,sale,hours=STOCK[k];z=q('SELECT * FROM stock44 WHERE uid=? AND k=?',(i,k)).fetchone()
 if not z:
  if op=='stock':return confirm(name+' · 2 головы за '+rub(price),f'pair {k}')
  if op!='pair':return farm()
  if not pay(-price):return farm('Недостаточно наличных.')
  q('INSERT INTO stock44(uid,k,n) VALUES(?,?,2)',(i,k));return farm('✅ Пара куплена.')
 n,ready,rev=z['n'],z['ready'],z['rev'];count=min(n//2,3,12-n);cost=count*feed;tag=f'{k} {rev}'
 if op=='stock':
  lines=[name+f' · {n}/12',f'Продажа: {rub(sale)} за голову'];rows=[]
  if ready:
   if t>=ready:rows.append([B('Забрать приплод','claim '+tag)])
   else:lines.append(f'Осталось: {(ready-t+59)//60} мин.')
  else:
   if count:lines.append(f'Корм: {rub(cost)} · +{count} за {hours} ч');rows.append([B('Разводить','start '+tag)])
   if n>2:rows.append([B('Продать 1',f'sell {tag} 1')]+([B('Все лишние',f'sell {tag} {n-2}')] if n>3 else []))
  return out('\n'.join(lines),rows+[['Ферма']])
 if len(w)<3 or int(w[2])!=rev:return farm('Стадо изменилось.')
 if op=='claim' and 0<ready<=t:
  q('UPDATE stock44 SET n=n+litter,litter=0,ready=0,rev=rev+1 WHERE uid=? AND k=?',(i,k));return farm(f"✅ {name}: +{z['litter']}")
 if ready:return farm('Дождитесь окончания цикла.')
 if op=='start' and count:return confirm(f'{name}: +{count} через {hours} ч\nКорм: '+rub(cost),'feed '+tag)
 if op=='feed' and count:
  if not pay(-cost):return farm('Не хватает денег на корм.')
  q('UPDATE stock44 SET ready=?,litter=?,rev=rev+1 WHERE uid=? AND k=?',(t+3600*hours,count,i,k));return farm('Цикл начат.')
 if op in ('sell','sold') and 1<=int(w[3])<=n-2:
  qty=int(w[3]);v=qty*sale
  if op=='sell':return confirm(f'{name} · продать {qty} за '+rub(v),f'sold {tag} {qty}')
  q('UPDATE stock44 SET n=n-?,rev=rev+1 WHERE uid=? AND k=?',(qty,i,k));pay(v);return farm('✅ +'+rub(v))
 return farm('Недоступно.')
