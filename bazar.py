import datetime,manage378 as gm,plates08 as p,yard,money
cats=['Телефоны','Одежда','Бизнес']
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS ad392(id INTEGER PRIMARY KEY AUTOINCREMENT,seller INTEGER,cat INTEGER,item INTEGER,price INTEGER,body TEXT,UNIQUE(seller,cat,item));
 CREATE INDEX IF NOT EXISTS price392 ON ad392(cat,price);
 CREATE TABLE IF NOT EXISTS fav392(uid INTEGER,ad INTEGER,PRIMARY KEY(uid,ad));
 CREATE TABLE IF NOT EXISTS bid392(id INTEGER PRIMARY KEY AUTOINCREMENT,ad INTEGER,buyer INTEGER,price INTEGER,UNIQUE(ad,buyer));
 CREATE TABLE IF NOT EXISTS deal392(id INTEGER PRIMARY KEY,seller INTEGER,buyer INTEGER,title TEXT,price INTEGER,ts INTEGER,stars INTEGER DEFAULT 0);
 CREATE INDEX IF NOT EXISTS seller392 ON deal392(seller,id);
 CREATE INDEX IF NOT EXISTS buyer392 ON deal392(buyer,id);
 CREATE TABLE IF NOT EXISTS note392(id INTEGER PRIMARY KEY,uid INTEGER,body TEXT,seen INTEGER DEFAULT 0);
 CREATE INDEX IF NOT EXISTS notice392 ON note392(uid,seen,id);
 CREATE TABLE IF NOT EXISTS draft392(uid INTEGER PRIMARY KEY,cat INTEGER,item INTEGER,price INTEGER,body TEXT);
 CREATE TRIGGER IF NOT EXISTS clean392 AFTER DELETE ON ad392 BEGIN DELETE FROM bid392 WHERE ad=OLD.id;DELETE FROM fav392 WHERE ad=OLD.id;END;
 CREATE TRIGGER IF NOT EXISTS firm392 AFTER DELETE ON firms BEGIN DELETE FROM ad392 WHERE seller=OLD.uid AND cat=2 AND item=OLD.k;END;
 CREATE TRIGGER IF NOT EXISTS wear392 AFTER DELETE ON outfits BEGIN DELETE FROM ad392 WHERE seller=OLD.uid AND cat<>2 AND item=OLD.item;END;''')
def B(x,s):return (x,'@bz '+s,'')
def rows(a):return [a[n:n+2] for n in range(0,len(a),2)]
def label(k,j):return (money.names if k==2 else yard.items)[j]
def ui(c,i,t,r,s,finish,sel,raw):
 q=c.execute;one=lambda sql,*a:q(sql,a).fetchone();w=s.split();op=w[0];rub=p.rub;admin=gm.role(c,i)>=3
 def out(text,b=None,ask=''):return finish(text,(b or [])+[[B('Базар 08','home'),'Меню']],'экономика','@bz '+ask if ask else '')
 def ok(text,act):return out(text,[[B('Подтвердить',act),B('Отмена','home')]])
 def num(j):return '#%d'%one('SELECT num FROM residents WHERE uid=?',j)[0]
 def notify(j,text):q('INSERT INTO note392(uid,body) VALUES(?,?)',(j,text))
 def rate(j):
  n,a=one('SELECT count(*),avg(stars) FROM deal392 WHERE seller=? AND stars>0',j);return f'⭐ {a:.1f}/5 · {n} оценок' if n else 'Нет оценок'
 def owned(j,k,x):return one('SELECT 1 FROM firms WHERE uid=? AND k=?' if k==2 else 'SELECT 1 FROM outfits WHERE uid=? AND item=?',j,x)
 def page(sql,args,n,cmd):
  data=q(sql+' LIMIT 7 OFFSET ?',(*args,6*n)).fetchall();nav=([B('Ранее',f'{cmd} {n-1}')] if n else [])+([B('Далее',f'{cmd} {n+1}')] if len(data)>6 else []);return data[:6],([nav] if nav else [])
 if op=='home':
  unread=one('SELECT count(*) FROM note392 WHERE uid=? AND seen=0',i)[0]
  return finish('🛍 Базар 08\nНаличные: '+rub(r['cash'])+f'\nУведомления: {unread}',[[('Авто','рынок',''),('Запчасти','@box market 0',''),('Жильё','@flat sale 0','')],[B(x,f'cat {j} 0 0') for j,x in enumerate(cats)],[('Аукционы','@box auction 0',''),B('Избранное','fav 0'),B('Мой базар','my')],['Деньги','Меню']],'экономика')
 if op=='my':return out('Мой базар · '+rate(i)+'\nТелефоны, одежда и предприятия',[[B('Разместить','create'),B('Мои лоты','mine 0')],[B('Предложения','bids 0'),B('Уведомления','notes 0')],[B('История','history 0'),B('Продавцы','top')],['Предприниматели']])
 if op=='create':return out('Что продаём?',rows([B(x,f'pick {k} 0') for k,x in enumerate(cats)]))
 if op=='pick':
  k=int(w[1]);sql='SELECT k FROM firms WHERE uid=?' if k==2 else 'SELECT item FROM outfits WHERE uid=? AND item'+('>=11' if not k else '<11');data,nav=page(sql+' ORDER BY 1',(i,),int(w[2]),f'pick {k}');return out('Ваше имущество' if data else 'Нет имущества этой категории.',rows([B(label(k,x),f'price {k} {x}') for x, in data])+nav)
 if op=='top':return out('🏆 Продавцы\n'+('\n'.join(num(j)+' · '+rate(j) for j, in q('SELECT seller FROM deal392 WHERE stars>0 GROUP BY seller ORDER BY avg(stars) DESC,count(*) DESC LIMIT 10')) or 'Пока нет оценок.'))
 if op in ('notes','history','bids'):
  n=int(w[1]);lines=[];opts=[]
  if op=='notes':
   data,nav=page('SELECT id,body FROM note392 WHERE uid=? ORDER BY id DESC',(i,),n,op)
   for uid,text in data:lines.append(text);q('UPDATE note392 SET seen=1 WHERE id=?',(uid,))
  if op=='history':
   data,nav=page('SELECT * FROM deal392 WHERE seller=? OR buyer=? ORDER BY id DESC',(i,i),n,op)
   for a,j,b,x,v,ts,stars in data:
    lines.append(datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).strftime('%d.%m')+f' №{a} · {x}\n'+('Продажа ' if j==i else 'Покупка ')+rub(v))
    if b==i and not stars:opts.append(B(f'Оценить №{a}',f'rate {a}'))
  if op=='bids':
   data,nav=page('SELECT b.id,seller,buyer,cat,item,b.price FROM bid392 b JOIN ad392 a ON a.id=b.ad WHERE seller=? OR buyer=? ORDER BY b.id DESC',(i,i),n,op)
   for a,j,b,k,x,v in data:lines.append(f'№{a} · '+label(k,x)+' · '+rub(v)+(' · входящее' if j==i else ' · моё'));opts.append(B('Торг №'+str(a),f'bid {a}'))
  return out('\n'.join(lines) or 'Пока пусто.',rows(opts)+nav+[[B('Мой базар','my')]])
 if op=='rate':return out('Оценка продавца',[[B(str(x)+' ★',f'stars {w[1]} {x}') for x in (1,2,3)],[B(str(x)+' ★',f'stars {w[1]} {x}') for x in (4,5)]])
 if op=='stars' and sel:
  if q('UPDATE deal392 SET stars=? WHERE id=? AND buyer=? AND stars=0',(int(w[2]),int(w[1]),i)).rowcount:return out('Спасибо за оценку!')
  return out('Оценка недоступна.')
 if op=='limit':
  if len(w)!=3 or not 1<=gm.number(w[2])<=100000000:return out('Максимальная цена, ₽',ask='limit '+w[1])
  op='cat';w.append('0')
 if op in ('cat','mine','fav','mod'):
  if op=='mod' and not admin:return out('Нет прав.')
  bb=[];args=();cond='1';cmd=op
  if op=='cat':
   k,v=map(int,w[1:3]);cond='cat=? AND price<=?';args=(k,v or 100000000);cmd=f'cat {k} {v}';bb=[[B('До суммы',f'limit {k}'),B('Сбросить',f'cat {k} 0 0')],[B('Разместить',f'pick {k} 0'),B('Мои лоты','mine 0')]]
  if op=='mine':cond='seller=?';args=(i,);bb=[[B('Разместить','create')]]
  if op=='fav':cond='id IN (SELECT ad FROM fav392 WHERE uid=?)';args=(i,)
  data,nav=page('SELECT id,cat,item,price FROM ad392 WHERE '+cond+' ORDER BY price,id',args,int(w[-1]),cmd);return out('\n'.join(f'№{a} · {label(k,x)} · {rub(v)}' for a,k,x,v in data) or 'Нет объявлений.',rows([B(f'№{a} {label(k,x)}',f'view {a}') for a,k,x,v in data])+nav+bb)
 if r['jail']>t:return out('Сделки недоступны во время ареста.')
 if op in ('price','desc','publish'):
  k,x=map(int,w[1:3]);name=label(k,x)
  if not owned(i,k,x) or one('SELECT 1 FROM ad392 WHERE seller=? AND cat=? AND item=?',i,k,x):return out('Объект уже выставлен или недоступен.')
  if len(w)<4 or not 1<=gm.number(w[3])<=100000000:return out(name+' · цена от 1 до 100 000 000 ₽',ask=f'price {k} {x}')
  price=int(w[3]);tag=f'{k} {x} {price}'
  if op=='price':return out('Описание до 180 символов. Не указывайте личные данные.',[[B('Без описания','desc '+tag)]],ask='desc '+tag)
  if op=='desc':
   body='' if sel else raw
   if len(body)>180:return out('Не более 180 символов.',ask='desc '+tag)
   q('INSERT OR REPLACE INTO draft392 VALUES(?,?,?,?,?)',(i,k,x,price,body));return ok(name+' · '+rub(price)+'\n'+body+('\nНесобранная прибыль перейдёт покупателю.' if k==2 else '\nПосле продажи предмет снимается.'),'publish '+tag)
  draft=one('SELECT body FROM draft392 WHERE uid=? AND cat=? AND item=? AND price=?',i,k,x,price)
  if not draft or not sel:return out('Черновик устарел.')
  a=q('INSERT INTO ad392(seller,cat,item,price,body) VALUES(?,?,?,?,?)',(i,k,x,price,draft[0])).lastrowid;q('DELETE FROM draft392 WHERE uid=?',(i,));return out(f'✅ Опубликовано №{a}',[[B('Мои лоты','mine 0')]])
 a=int(w[1]);bid=None
 if op in ('bid','reject','agree'):
  bid=one('SELECT * FROM bid392 WHERE id=?',a)
  if not bid:return out('Предложение закрыто.')
  a=bid['ad']
 ad=one('SELECT * FROM ad392 WHERE id=?',a)
 if not ad:return out('Объявление закрыто.')
 _,j,k,x,v,body=ad;name=label(k,x);text=f'№{a} · {name}\nЦена: {rub(v)}\nПродавец: {num(j)} · {rate(j)}\n{body}';buyer=i
 if op=='view':
  bb=[[B('Снять лот',f'remove {a}'),B('Предложения','bids 0')]] if j==i else [[B('Купить',f'buy {a}'),B('Своя цена',f'offer {a}')],[B('Из избранного' if one('SELECT 1 FROM fav392 WHERE uid=? AND ad=?',i,a) else 'В избранное',f'save {a}'),('Написать','@sim chat '+str(j),'')]]
  if admin and j!=i:bb.append([B('Модерация',f'remove {a}')])
  return out(text,bb+[[B('К списку',f'cat {k} 0 0')]])
 if op=='save' and sel:
  if not q('DELETE FROM fav392 WHERE uid=? AND ad=?',(i,a)).rowcount:q('INSERT INTO fav392 VALUES(?,?)',(i,a))
  return out('Избранное обновлено.',[[B('Избранное','fav 0')]])
 if op in ('remove','del') and (i==j or admin):
  if op=='remove':return ok('Снять объявление?\n'+text,f'del {a}')
  if sel:
   q('DELETE FROM ad392 WHERE id=?',(a,))
   if j!=i:gm.audit(c,i,t,f'Снято объявление №{a} продавца {j}');notify(j,f'Объявление №{a} снято администрацией.')
   return out('Объявление снято.')
 if op in ('offer','submit') and j!=i:
  if v<=1:return out('Это минимальная цена. Торг недоступен.')
  if len(w)!=3 or not 0<gm.number(w[2])<v:return out('Предложение ниже цены продавца, ₽',ask=f'offer {a}')
  n=int(w[2]);
  if op=='offer':return ok(name+' · '+rub(n)+'\nЕсли продавец согласится, покупка произойдёт автоматически. Деньги не резервируются.',f'submit {a} {n}')
  if not sel or r['cash']<n or owned(i,k,x):return out('Проверьте баланс и наличие такого имущества.')
  q('INSERT OR REPLACE INTO bid392(ad,buyer,price) VALUES(?,?,?)',(a,i,n));notify(j,f'Торг №{a}: {name} · {rub(n)}');return out('Предложение отправлено.',[[B('Предложения','bids 0')]])
 if bid:
  b,_,buyer,v=bid
  if i not in (j,buyer) or not sel:return out('Нет доступа.')
  if op=='reject':q('DELETE FROM bid392 WHERE id=?',(b,));notify(j if i==buyer else buyer,'Предложение закрыто: '+name);return out('Предложение закрыто.')
  if op=='bid':return out(text+'\nПокупатель: '+num(buyer)+'\nПредложено: '+rub(v),[[B('Принять цену',f'agree {b}'),B('Отклонить',f'reject {b}')] if i==j else [B('Отозвать',f'reject {b}')]])
  if i!=j:return out('Только продавец.')
 elif op=='buy' and i!=j:return ok(text,f'pay {a}')
 elif op!='pay':return out('Меню устарело.')
 if k==2 and one('SELECT 1 FROM residents WHERE uid=? AND area=14',buyer):return out('Покупатель в Степи. Сделка доступна в городе.')
 if not sel or buyer==j or owned(buyer,k,x) or not owned(j,k,x):return out('Сделка недоступна: проверьте имущество.')
 if not one('SELECT 1 FROM players JOIN member USING(id) WHERE id=? AND jail<=? AND ban<=?',buyer,t,t):return out('Покупатель недоступен.')
 c.create_function('reason37',0,lambda:'Базар 08')
 if not q('UPDATE players SET cash=cash-? WHERE id=? AND cash>=?',(v,buyer,v)).rowcount:return out('Недостаточно наличных у покупателя.')
 q('UPDATE players SET cash=cash+? WHERE id=?',(v,j));q('UPDATE ledger SET minus=minus+? WHERE uid=?',(v,buyer));q('UPDATE ledger SET plus=plus+? WHERE uid=?',(v,j))
 if k==2:q('UPDATE firms SET uid=? WHERE uid=? AND k=?',(buyer,j,x))
 else:q('UPDATE outfits SET uid=?,worn=0 WHERE uid=? AND item=?',(buyer,j,x))
 q('DELETE FROM ad392 WHERE id=?',(a,));q('INSERT INTO deal392(seller,buyer,title,price,ts) VALUES(?,?,?,?,?)',(j,buyer,name,v,t));notify(j,'Продано: '+name+' · '+rub(v));notify(buyer,'Куплено: '+name+' · '+rub(v));return out('✅ Сделка завершена\n'+name+' · '+rub(v),[[B('История','history 0')]])
