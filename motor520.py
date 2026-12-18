import datetime,garage as g,plates08 as plates
parts=['Масло','Шины','АКБ','Двигатель','Кузов','Подвеска'];life=[600,1200,2400,3600,3000,1800];fees=[1200,4200,2500,9000,5400,3600,3000,900];names=parts+['Полис 30 дней','Детейлинг'];cols=['oil','tyre','bat','engine','body','susp'];groups=['Россия','Германия','Япония','Корея','Китай','США','Европа','Спорт','Премиум','Избранное','Мой гараж']
def setup(c):
 with c:
  for sql in ['motor520(vin integer primary key,oil integer,tyre integer,bat integer,engine integer,body integer,susp integer,season text,policy integer,wax integer)','fav520(uid integer,m integer,primary key(uid,m))','hist520(vin integer,uid integer,ts integer)','query520(uid integer primary key,body text)']:c.execute('create table if not exists '+sql)
  c.execute('create index if not exists owners520 on hist520(vin)')
  c.execute("create trigger if not exists owner520 after update of owner on cars when old.owner<>new.owner begin insert into hist520 values(new.plate,new.owner,strftime('%s','now'));end")
  c.execute("create trigger if not exists first520 after insert on cars begin insert into hist520 values(new.plate,new.owner,strftime('%s','now'));end")
  c.execute('insert into hist520 select plate,owner,0 from cars where not exists(select 1 from hist520 where vin=plate)')
def rub(v):return f'{v:,}'.replace(',',' ')+' ₽'
def country(n):
 return 0 if n<=17 or 42<=n<=61 or n>=145 else 1 if n==18 or 33<=n<=36 or 72<=n<=100 or 135<=n<=139 else 2 if 21<=n<=24 or 62<=n<=71 or 101<=n<=121 else 3 if n in (19,20,32) or 122<=n<=134 else 4 if 25<=n<=28 else 5 if 29<=n<=31 else 6
spec={1:(1974,64,'МКПП','задний'),2:(1985,75,'МКПП','задний'),3:(2008,74,'МКПП','задний'),4:(1999,72,'МКПП','передний'),5:(2011,81,'МКПП','передний'),125:(2019,188,'АКПП','передний')}
def specs(n):
 s=spec.get(n);return f'📅 {s[0]} · {s[1]} л.с.\n⚙️ {s[2]} · {s[3]} привод\n' if s else ''
def season(t):return 'зима' if datetime.datetime.utcfromtimestamp(t+10800).month in (11,12,1,2,3) else 'лето'
def state(c,v,t):
 k=v['km'];b=v['plate'];r=c.execute('select * from motor520 where vin=?',(b,)).fetchone()
 if r is None:
  c.execute('insert or ignore into motor520 values(?,?,?,?,?,?,?,?,?,?)',(b,*([k]*6),season(t),0,0));r=c.execute('select * from motor520 where vin=?',(b,)).fetchone()
 return r,[max(0,100-max(0,k-r[col])*100//life[j]) for j,col in enumerate(cols)]
def wear(c,v,t):
 r,z=state(c,v,t);return max(0,2+sum(a<20 for a in z)+int(r['season']!=season(t))-int(r['policy']>t)),int(r['wax']>=v['km']+12)
def ui(c,i,t,r,s,finish):
 q=c.execute;w=s.split();op=w[0];B=lambda x,y:(x,'@motor '+y,'');base=[[B('Автопарк','home'),'Меню']];one=lambda sql,*p:q(sql,p).fetchone()
 def out(x,b=None,p=''):return finish(x,(b or [])+base,'motor520',p)
 if op=='home':
  ms=[a[0] for a in q('select model from garage where owner=?',(i,))];return out(f'🚘 Автопарк 08\nМашин: {len(ms)} · по прайсу {rub(sum(g.prices[n] for n in ms))}\n💵 {rub(r["cash"])}',[[B('Моя машина','active'),B('Сервис+','service')],[B('Каталог','cats'),B('Поиск','search')],[B('Избранное','list 9 0'),B('Мой гараж','list 10 0')],[B('Топ гаражей','top'),'Рынок'],['Транспорт']])
 if op=='top':
  a=q('select num,count(*) as cnt from garage join residents on uid=owner group by owner order by cnt desc,num limit 10');return out('🏆 Коллекционеры · по числу машин\n'+('\n'.join(f'{j}. #{u} · {n} авто' for j,(u,n) in enumerate(a,1)) or 'Ещё нет машин.'))
 if op=='cats':return out('🌍 Марки по странам и классам',[[B(groups[j],f'list {j} 0') for j in range(k,min(k+2,9))] for k in range(0,9,2)]+[['Автосалон']])
 if op=='search':return out('Введи часть названия: Kia, ВАЗ, BMW или номер модели.',[['Меню']],'@motor find')
 if op=='find':
  q('insert or replace into query520 values(?,?)',(i,' '.join(w[1:])[:48]));op='list';w=['list','11','0']
 if op=='list':
  k,p=map(int,w[1:]);ids=list(range(1,len(g.models)))
  if k<7:ids=[n for n in ids if country(n)==k]
  elif k==7:ids=[29,30,31,33,34,35,39,40,41,71,78,79,80,91,100,115,120,121,128]
  elif k==8:ids=[n for n in ids if g.prices[n]>=10000000]
  elif k in (9,10):ids=[x[0] for x in q('select m from fav520 where uid=? order by m' if k==9 else 'select model from garage where owner=? order by model',(i,))]
  else:
   text=(one('select body from query520 where uid=?',i) or [''])[0];ids=[n for n in ids if text in g.models[n].lower() or text==str(n)]
  p=min(p,max(0,(len(ids)-1)//6));nav=[]
  if p:nav.append(B('Ранее',f'list {k} {p-1}'))
  if p*6+6<len(ids):nav.append(B('Далее',f'list {k} {p+1}'))
  return out((groups+['Поиск'])[k]+f' · {len(ids)} авто\nСтраница {p+1}',[[B(g.models[n],f'card {n} {k} {p}')] for n in ids[p*6:p*6+6]]+([nav] if nav else [])+[[B('Каталог','cats'),B('Поиск','search')]])
 if op in ('card','fav'):
  n,k,p=map(int,w[1:]);f=one('select 1 from fav520 where uid=? and m=?',i,n)
  if op=='fav':q('delete from fav520 where uid=? and m=?' if f else 'insert into fav520 values(?,?)',(i,n));f=not f
  own=one('select 1 from garage where owner=? and model=?',i,n);return out('🚘 '+g.models[n]+' · '+groups[country(n)]+'\n'+specs(n)+f'🏷 {rub(g.prices[n])}\n💼 +{rub(g.bonus[n])}/смена',[[('Выбрать' if own else 'Купить',('выбрать ' if own else 'купить авто ')+str(n),'гараж' if own else 'автосалон')],[B('Убрать из избранного' if f else 'В избранное',f'fav {n} {k} {p}')],[B('Назад',f'list {k} {p}')]])
 n=r['car']-100;v=one('select * from cars where owner=? and m=?',i,n)
 if not v:return out('Сначала выбери машину в гараже.',[['Гараж','Автосалон']])
 b=v['plate'];m,z=state(c,v,t);locked=one('select 1 from lots where plate=?',b);head='🚘 '+g.models[n]+' · '+plates.display(c,b)+'\n';back=[[B('Сервис+','service'),B('Моя машина','active')]]
 if op=='active':
  value=g.prices[n]*max(35,95-(100-v['hp'])//3-min(35,v['km']//1200)-(600-sum(z))//30)//100
  days=max(0,(m['policy']-t+86399)//86400);return out(head+specs(n)+f"🎨 {v['color']} · {v['km']} км\n⛽ {v['fuel']}/50 л · состояние {v['hp']}%\n🧽 "+('Чистая' if v['clean'] else 'Грязная')+f" · защита {max(0,m['wax']-v['km'])} км\n🛞 {m['season']} · полис {days} дн.\n📊 Оценка: {rub(value)}\nЦена сделки на рынке задаётся продавцом.",[[B('Сервис+','service'),B('История','history')],['АЗС','Тюнинг','Гараж']])
 if op=='history':return out(head+'Владельцы с 5.2.0\n'+'\n'.join(('#'+str(num) if num else 'Игрок')+' · '+(datetime.datetime.utcfromtimestamp(ts+10800).strftime('%d.%m.%Y') if ts else 'на момент обновления') for num,ts in q('select num,ts from hist520 left join residents on residents.uid=hist520.uid where vin=? order by hist520.rowid desc limit 10',(b,))),back)
 if op=='service':return out(head+'\n'.join(f'{x}: {y}%' for x,y in zip(parts,z))+f"\nШины: {m['season']} · сезон: {season(t)}\nНиже 20% или не по сезону: +1 износа за каждый фактор. Полис: −1. Парковка сохраняет прежний эффект.",[[B(names[j],f'ask {b} {j}') for j in (k,k+1)] for k in range(0,8,2)]+[['СТО','Мойка'],[B('Моя машина','active')]])
 if op not in ('ask','pay') or int(w[1])!=b or locked or r['jail']>t:return out('Недоступно: проверь активную машину, лот и статус.',back)
 j=int(w[2]);fee=fees[j];desc='Восстановить ресурс до 100%.' if j<6 else 'На 30 дней: −1 к износу состояния за поездку.' if j==6 else 'Мойка и защита от грязи на 120 км.'
 if j==1:desc+=' Комплект: '+season(t)
 if (j<6 and v['km']==m[cols[j]] and not(j==1 and m['season']!=season(t))) or (j==6 and m['policy']>t) or (j==7 and m['wax']>v['km']):return out('Сейчас не требуется.',back)
 if op=='ask':return out(head+names[j]+' · '+rub(fee)+'\n'+desc,[[B('Подтвердить',f'pay {b} {j}'),B('Отмена','service')]])
 c.create_function('reason37',0,lambda:'Автосервис 08')
 if not q('update players set cash=cash-? where id=? and cash>=?',(fee,i,fee)).rowcount:return out('Недостаточно наличных.',back)
 q('update ledger set minus=minus+? where uid=?',(fee,i))
 if j<6:q('update motor520 set '+cols[j]+'=? where vin=?',(v['km'],b))
 if j==1:q('update motor520 set season=? where vin=?',(season(t),b))
 if j==6:q('update motor520 set policy=? where vin=?',(t+2592000,b))
 if j==7:q('update motor520 set wax=? where vin=?',(v['km']+120,b));q('update cars set clean=1 where plate=?',(b,))
 return out('✅ '+names[j]+' · списано '+rub(fee),back)
