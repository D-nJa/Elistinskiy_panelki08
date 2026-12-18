import manage378 as gm,plates08 as p,town
names=['Студия','Однушка','Двушка','Трёшка','Частный дом','Коттедж','Пентхаус','Особняк'];base=[15000,30000,65000,105000,180000,350000,700000,1500000]
items=['Ремонт','Диван','Телевизор','Душевая','Холодильник','Гараж'];cost=[1500,2000,3000,4000,5000,12000]
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS estate383(id INTEGER PRIMARY KEY AUTOINCREMENT,owner INTEGER,area INTEGER,kind INTEGER,paid INTEGER,decor INTEGER DEFAULT 0,tenant INTEGER DEFAULT 0,until383 INTEGER DEFAULT 0,mode INTEGER DEFAULT 0,price INTEGER DEFAULT 0,rev INTEGER DEFAULT 0);
 CREATE INDEX IF NOT EXISTS prop383 ON estate383(owner);
 CREATE TABLE IF NOT EXISTS guest383(h INTEGER,uid INTEGER,expires INTEGER,PRIMARY KEY(h,uid));
 CREATE TABLE IF NOT EXISTS rest383(uid INTEGER PRIMARY KEY,last INTEGER);''')
def B(x,s):return (x,'@flat '+s,'')
def pairs(a):return [a[j:j+2] for j in range(0,len(a),2)]
def ui(c,i,t,r,s,finish,sel):
 q=c.execute;w=s.split();op=w[0];rub=p.rub;role=gm.role(c,i);one=lambda sql,*a:q(sql,a).fetchone()
 def out(text,b=None,ask=''):return finish(text,(b or [])+[[B('Жильё','home'),'Жизнь','Меню']],'жизнь','@flat '+ask if ask else '')
 def confirm(text,action):return out(text,[[B('Подтвердить',action),B('Отмена','home')]])
 def cash(j,n):
  c.create_function('reason37',0,lambda:'недвижимость')
  if not q('UPDATE players SET cash=cash+? WHERE id=? AND cash+?>=0',(n,j,n)).rowcount:
   if n>0:raise RuntimeError('Нет получателя')
   return False
  k='plus' if n>0 else 'minus';q(f'UPDATE ledger SET {k}={k}+? WHERE uid=?',(abs(n),j));return True
 def num(j):return '#%d'%one('SELECT num FROM residents WHERE uid=?',j)[0]
 if r['jail']>t:return out('Недоступно во время ареста.')
 if op=='home':
  if r['area']==14:return finish('🌾 Степь · здесь продаётся только ферма.',[['Ферма',B('Мои объекты','mine 0')],['Карта','Меню']],'жизнь')
  a=r['area'] if 1<=r['area']<=10 else 1
  return finish('🏡 Недвижимость · '+rub(r['cash'])+'\n📍 Новые объекты: '+town.areas[a-1],[[B('Квартиры',f'flats {a}'),B('Дома',f'houses {a}')],[B('Мои объекты','mine 0'),B('Рынок','sale 0')],[B('Аренда','rent 0'),B('Ещё','more')],['Жизнь','Меню']],'жизнь')
 if op=='more':return out('Другие варианты\nКвартира · выкуп стартовой комнаты\nДом · повышение лимита энергии',[[('Квартира','квартира','квартира'),('Дом','дом','дом')],[B('В гости','visit 0'),B('Семья','family 0')]])
 if op in ('flats','houses','choose'):
  if r['area']==14:return out('🌾 В Степи доступна только ферма.',[['Ферма','Карта']])
  if op=='choose':return out('Район объекта · 9-й +20%, 10-й +10%',pairs([B(f'{a}-й мкр.',f'{w[1]} {a}') for a in range(1,11)]))
  a=int(w[1]);ids=(0,1,2,3,6) if op=='flats' else (4,5,7)
  text='📍 '+town.areas[a-1]+'\n'+'\n'.join(names[k]+' · '+rub(base[k]*{9:120,10:110}.get(a,100)//100) for k in ids)
  return finish(text,pairs([B(names[k],f'preview 0 {a} {k}') for k in ids])+[[B('Сменить район','choose '+op)],[B('Назад','home'),'Меню']],'жизнь')
 if op=='admin':
  if role<3:return out('Нет прав.')
  if len(w)==1:return out('Игровой #номер или ID ВК',ask='admin')
  j=gm.resolve(c,w[1]);
  if not one('SELECT 1 FROM residents WHERE uid=?',j) or not p.can(c,i,j):return out('Игрок не найден или нет прав.')
  return out('Недвижимость '+num(j),[[B('Выдать жильё',f'new {j}'),B('Объекты игрока',f'check 0 {j}')]])
 if op in ('new','area','preview','buy'):
  j=int(w[1]) if len(w)>1 else 0
  if not j and r['area']==14:return out('🌾 Недвижимость доступна в городе.',[['Карта','Ферма']])
  if j and (role<3 or not p.can(c,i,j)):return out('Нет прав.')
  if op=='new':return out('📍 Район · 9-й +20%, 10-й +10%',pairs([B(f'{a}-й мкр.',f'area {j} {a}') for a in range(1,11)]))
  a=int(w[2]);
  if not 1<=a<=10:return out('Недоступный район.')
  price=lambda k:base[k]*{9:120,10:110}.get(a,100)//100
  if op=='area':return out(town.areas[a-1]+'\n'+'\n'.join(x+' · '+rub(price(k)) for k,x in enumerate(names)),pairs([B(x,f'preview {j} {a} {k}') for k,x in enumerate(names)]))
  k=int(w[3]);desc=names[k]+' · '+town.areas[a-1]
  if op=='preview':return confirm(desc+f'\nЖКУ: {rub(300*(k+1))} в неделю'+'\n'+('Выдать '+num(j) if j else 'Покупка: '+rub(price(k)))+'\nЖКУ включены на 7 суток.',f'buy {j} {a} {k}')
  if not sel:return out('Подтверждение устарело.')
  if not j and not cash(i,-price(k)):return out('Недостаточно наличных.')
  h=q('INSERT INTO estate383(owner,area,kind,paid) VALUES(?,?,?,?)',(j or i,a,k,t+604800)).lastrowid
  if j:gm.audit(c,i,t,f'Выдача жилья №{h} игроку {j}')
  return out(f'✅ {desc} · №{h}',[[B('Открыть объект',f'view {h}')]])
 filters={'mine':('owner=? OR (tenant=? AND until383>?)',(i,i,t)),'sale':('mode=1',()),'rent':('mode=2',()),'family':('CASE WHEN until383> ? THEN tenant ELSE owner END IN (SELECT partner FROM yard WHERE id=? AND married>0)',(t,i,)),'visit':('id IN (SELECT h FROM guest383 WHERE uid=? AND expires>?)',(i,t))}
 if op=='check':
  j=int(w[2]);
  if role<3 or not p.can(c,i,j):return out('Нет прав.')
  filters[op]=('owner=?',(j,))
 if op in filters:
  cond,args=filters[op];page=int(w[1]);data=q('SELECT * FROM estate383 WHERE '+cond+' ORDER BY id DESC LIMIT 7 OFFSET ?',args+(page*6,)).fetchall();lines=[];opts=[]
  for z in data[:6]:
   h=z['id'];x=f"№{h} {names[z['kind']]}";lines.append(x+f" · {z['area']}-й мкр."+(' · '+rub(z['price'])+('/сут.' if z['mode']==2 else '') if z['mode'] else ''));opts.append(B(x,f'view {h}'))
  link=lambda n:f'{op} {n}'+(' '+w[2] if op=='check' else '');nav=([B('Ранее',link(page-1))] if page else [])+([B('Далее',link(page+1))] if len(data)>6 else [])
  return out('\n'.join(lines) or 'Пока нет объектов.',pairs(opts)+([nav] if nav else []))
 h=int(w[1]);z=one('SELECT * FROM estate383 WHERE id=?',h)
 if not z:return out('Объект не найден.')
 owner,a,k,paid,d,tenant,end,mode,n,rev=tuple(z)[1:];mine=owner==i;leased=end>t;resident=tenant if leased else owner;live=resident==i;family=one('SELECT 1 FROM yard WHERE id=? AND partner=? AND married>0',i,resident);guest=one('SELECT 1 FROM guest383 WHERE h=? AND uid=? AND expires>?',h,i,t);admin=role>=3 and p.can(c,i,owner);fee=300*(k+1);view=[[B('К объекту',f'view {h}')]];tag=f'{h} {rev}';title=f'🏡 №{h} · {names[k]}\n{town.areas[a-1]} · владелец {num(owner)}';furn=[x for j,x in enumerate(items) if d&(1<<j)]
 if op=='view':
  if not (mine or live or family or guest or admin or mode):return out('Нет доступа.')
  lines=[title,'Обстановка: '+(', '.join(furn) or 'без отделки'),f'ЖКУ: {max(0,(paid-t+3599)//3600)} ч · {rub(fee)}/нед.'] ;bb=[]
  if leased:lines.append(f'Аренда: ещё {(end-t+59)//60} мин.')
  if mode:
   lines.append(('Продажа: ' if mode==1 else 'Аренда на сутки: ')+rub(n));bb.append([B('Снять объявление',f'unlist {tag}') if mine else B('Купить объект' if mode==1 else 'Заселиться',f'offer {tag}')])
  if mine and not leased and not mode:bb.extend([[B('Обустроить',f'shop {tag}'),B('Коммуналка',f'bill {tag}')],[B('Продать',f'price {tag} 1'),B('Сдать на сутки',f'price {tag} 2')]])
  if live and not mode:bb.append([B('Пригласить',f'invite {tag}'),B('Закрыть двери',f'close {tag}')])
  if live or family or guest:
   bb.append([B('Отдохнуть',f'rest {tag}')]);
   if d&32:bb.append(['Гараж'])
  return out('\n'.join(lines),bb)
 if int(w[2])!=rev:return out('Условия изменились.',view)
 def change(sql,*args):q('UPDATE estate383 SET rev=rev+1,'+sql+' WHERE id=?',args+(h,))
 def close():q('DELETE FROM guest383 WHERE h=?',(h,))
 if op=='rest' and (live or guest or family):
  if paid<=t:return out('ЖКУ не оплачены.',view)
  if one('SELECT 1 FROM rest383 WHERE uid=? AND last>?',i,t-1800):return out('Отдых доступен раз в 30 минут.',view)
  en=10+15*bool(d&2)+sum(5 for bit in (1,4,8,16) if d&bit)
  q('UPDATE life SET energy=min(100+home*10,energy+?) WHERE id=?',(en,i));q('INSERT OR REPLACE INTO rest383 VALUES(?,?)',(i,t));return out(f'Отдых завершён · до +{en} ⚡',view)
 if op in ('invite','close') and live and not mode:
  if op=='close':close();return out('Гостевые приглашения отозваны.',view)
  if len(w)==3:return out('Гость на 24 часа · игровой #номер или ID ВК',ask='invite '+tag)
  j=gm.resolve(c,w[3]);
  if i==j or not one('SELECT 1 FROM residents WHERE uid=?',j):return out('Нужен другой игрок.',view)
  q('INSERT OR REPLACE INTO guest383 VALUES(?,?,?)',(h,j,min(end,t+86400) if leased else t+86400));return out('Гость '+num(j)+' добавлен в список доступа.',view)
 if not sel and op!='price':return out('Меню устарело.')
 if mode and not mine and not leased and op in ('offer','deal'):
  if mode==1 and (r['area']==14 or a==14):return out('🌾 Недвижимость доступна в городе.',[['Карта','Ферма']])
  if op=='offer':return confirm(title+'\n'+('Покупка: ' if mode==1 else 'Сутки аренды: ')+rub(n)+('\nЖКУ: '+rub(fee)+'/нед.' if mode==1 else '\nЖКУ включены.'),f'deal {tag}')
  if not cash(i,-n):return out('Недостаточно наличных.')
  cash(owner,n);close()
  if mode==1:change('owner=?,mode=0,price=0,tenant=0,until383=0',i)
  else:change('tenant=?,until383=?,paid=max(paid,?),mode=0,price=0',i,t+86400,t+86400)
  return out('✅ Сделка завершена. Списано: '+rub(n),view)
 if not mine or leased:return out('Управление недоступно.')
 if op=='unlist' and mode:change('mode=0,price=0');return out('Объявление снято.',view)
 if mode:return out('Сначала снимите объявление.',view)
 if op in ('price','publish'):
  typ=int(w[3]);price=gm.number(w[4]) if len(w)==5 else 0
  if not 1<=price<=100000000:return out('Цена от 1 до 100 000 000 ₽',ask=f'price {tag} {typ}')
  if op=='price':return confirm(title+'\n'+('Продать' if typ==1 else 'Сдать на сутки')+' за '+rub(price)+'?',f'publish {tag} {typ} {price}')
  change('mode=?,price=?',typ,price);return out('Объявление опубликовано.',view)
 if op=='shop':
  available=[j for j in range(6) if not d&(1<<j)];return out('🛋 Обустройство\n'+('\n'.join(items[j]+' · '+rub(cost[j]) for j in available) or 'Всё установлено.'),pairs([B(items[j],f'pick {tag} {j}') for j in available])+view)
 if op in ('pick','install'):
  j=int(w[3]);
  if d&(1<<j):return out('Уже установлено.',view)
  if op=='pick':return confirm(items[j]+' · '+rub(cost[j])+'\n'+['Энергия +5','Энергия +15','Энергия +5','Энергия +5','Энергия +5','Быстрый доступ к личным автомобилям'][j],f'install {tag} {j}')
  if not cash(i,-cost[j]):return out('Недостаточно наличных.')
  change('decor=?',d|(1<<j));return out('✅ '+items[j]+' · '+rub(cost[j]),view)
 if op=='bill':return confirm('ЖКУ на 7 суток · '+rub(fee)+'\nБез долгов и автоматического списания.',f'pay {tag}')
 if op=='pay':
  if not cash(i,-fee):return out('Недостаточно наличных.')
  change('paid=max(paid,?)+604800',t);return out('ЖКУ оплачены.',view)
 return out('Меню устарело.')

base[:]=[2300000,3100000,4400000,5700000,6900000,11500000,17500000,32000000]
cost[:]=[90000,35000,44000,58000,52000,390000]
