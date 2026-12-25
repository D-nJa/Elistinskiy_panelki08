import plates08 as reg
parts=[('Диски','Колпаки','Литьё с разборки','Ковка',2500,12),('Подвеска','Проставки','Пружины от «Волги»','Занижение',4200,16),('Кузов','Мухобойка','Кенгурятник','Обвес по месту',3500,16),('Салон','Чехлы','Велюр','Карпет',3000,14),('Свет','Противотуманки','Люстра','Ксенон',1500,9),('Наклейки','Полосы','Аэрография','Дракон на капоте',1800,10),('Тонировка','Лёгкая','Глухая','Зеркальная',1200,7),('Спойлер','Накладка на багажник','Прямой','Двойной',2000,10),('Магнитола','Кассетник','Съёмная панель','CD-плеер',1800,10),('Усилитель','Усилитель','Два канала','Мост',3200,15),('Сабвуфер','Корпус','Фазоинвертор','Два динамика',4500,18),('Проводка','Штатная','Медь','Конденсатор',2500,12),('Выхлоп','Резонатор','Прямоток','Двойной выхлоп',8000,25),('Мотор','Солекс','Расточка','Турбина с разборки',5500,20)]
groups={'Стиль':range(8),'Автозвук':range(8,12),'Динамика':range(12,14)}
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS tune381(vin INTEGER,slot INTEGER,lvl INTEGER NOT NULL CHECK(lvl BETWEEN 1 AND 3),PRIMARY KEY(vin,slot));
 CREATE TRIGGER IF NOT EXISTS tune381_clear AFTER DELETE ON cars BEGIN DELETE FROM tune381 WHERE vin=OLD.plate; END;''')
def levels(c,v):return dict(c.execute('SELECT slot,lvl FROM tune381 WHERE vin=? ORDER BY slot',(v,)))
def stats(a):return sum(parts[k][-1]*n for k,n in a.items()),sum(a.get(k,0) for k in groups['Автозвук']),sum(a.get(k,0) for k in groups['Динамика'])*35
def extra(c,v):return stats(levels(c,v))[2]
def details(c,v,full=False):
 a=levels(c,v)
 if not a:return ''
 p,s,b=stats(a);lines=[f'💎 Престиж: {p} · Звук: {s}/12',f'🏁 Бонус заезда: +{b} ₽']
 if full:lines.extend(f'{parts[k][0]}: {parts[k][n]} ({n}/3)' for k,n in a.items())
 return '\n'+'\n'.join(lines)
def btn(x,s):return (x,'@tune '+s,'')
def rows(x):return [x[j:j+2] for j in range(0,len(x),2)]
def ui(c,i,t,r,s,finish,selected):
 import garage as g
 q=c.execute;w=s.split();op=w[0];m=r['car']-100
 def out(text,b):return finish(text,b+[['Транспорт','Меню']],'транспорт')
 home=btn('В ателье','home')
 if op=='top':
  weights='CASE slot '+ ' '.join(f'WHEN {idx} THEN {v[-1]}' for idx,v in enumerate(parts))+' ELSE 0 END'
  sort='sound DESC,prestige DESC,num' if len(w)>1 else 'prestige DESC,num'
  sql=f"SELECT SUM(lvl*({weights})) prestige,SUM(CASE WHEN slot BETWEEN 8 AND 11 THEN lvl ELSE 0 END) sound,m,vin,num FROM tune381 JOIN cars ON plate=vin JOIN residents ON uid=owner GROUP BY vin ORDER BY {sort} LIMIT 10"
  ranks=[(pt,au,g.label(m),vin,num) for pt,au,m,vin,num in q(sql)]
  sound=len(w)>1;lines=['🔊 Топ автозвука' if sound else '💎 Топ престижа']
  for j,(p,a,name,vin,num) in enumerate(sorted((x for x in ranks if not sound or x[1]),key=lambda x:(-x[int(sound)],-x[0],x[3]))[:10],1):lines.append(f'{j}. {name} · #{num}\n'+(f'{a}/12' if sound else f'{p} очк.'))
  return out('\n\n'.join(lines) if len(lines)>1 else lines[0]+'\nПока нет участников.',[[btn('Топ престижа','top'),btn('Топ звука','top audio')],[home]])
 v=reg.car(c,i,m)
 if not v:return out('В ателье нужна активная машина.',[['Гараж','Автосалон'],[btn('Рейтинг авто','top')]])
 vin=v['plate'];a=levels(c,vin);p,sound,b=stats(a);title='🚘 '+g.label(m);cash='Наличные: '+reg.rub(r['cash'])
 if op=='home':return out(f'{title}\n💎 Престиж: {p}\n🔊 Автозвук: {sound}/12\n🏁 Бонус заезда: +{b} ₽\n{cash}',[[btn(x,'group '+str(j)) for j,x in enumerate(groups)],[btn('Моя сборка','list'),btn('Рейтинг авто','top')],['Паспорт','Гараж']])
 if op=='list':return out(title+(details(c,vin,True) or '\nЗаводская комплектация.'),[[home]])
 if v['lot'] or r['jail']>t:return out('Машина выставлена на продажу.' if v['lot'] else 'Во время ареста установка недоступна.',[[home]])
 def cost(k):return parts[k][-2]*(1,2,4)[a.get(k,0)]
 if op=='group':
  group=list(groups)[int(w[1])];lines=[title,group+' · '+cash];opts=[]
  for k in groups[group]:
   n=a.get(k,0);part=parts[k];lines.append(f'{part[0]} · '+(part[n]+' · максимум' if n==3 else part[n+1]+' · '+reg.rub(cost(k))));opts.append(btn(part[0],f'preview {k} {vin} {n}'))
  return out('\n'.join(lines),rows(opts)+[[home]])
 k,expected,n=map(int,w[1:]);part=parts[k];back=btn('Назад','group '+str(next(j for j,x in enumerate(groups.values()) if k in x)))
 if vin!=expected or a.get(k,0)!=n:return out('Машина или сборка изменилась. Покупка отменена.',[[home]])
 if n==3:return out(title+'\n'+part[0]+': '+part[n]+' · максимум',[[back,home]])
 price=cost(k);desc=f'{title}\n{part[0]} · {n+1}/3\n'+(part[n] if n else 'Сток')+' → '+part[n+1]+f'\nПрестиж: +{part[-1]}'+ ('\nЗаезд: +35 ₽' if k>=12 else '\nЗвук: +1' if k>=8 else '')+'\nЦена: '+reg.rub(price)+'\n'+cash
 if r['cash']<price:return out(desc+'\nНе хватает '+reg.rub(price-r['cash']),[[back,home]])
 if op!='buy' or not selected:return out(desc,[[btn('Установить',f'buy {k} {vin} {n}'),btn('Отмена',back[1][6:])],[home]])
 c.create_function('reason37',0,lambda:'тюнинг: '+part[0]);assertion=q('UPDATE players SET cash=cash-? WHERE id=? AND cash>=?',(price,i,price))
 if not assertion.rowcount:return out('Недостаточно денег.',[[home]])
 q('UPDATE ledger SET minus=minus+? WHERE uid=?',(price,i));q('INSERT OR REPLACE INTO tune381 VALUES(?,?,?)',(vin,k,n+1))
 return out(f'✅ {part[0]}: {part[n+1]} · {n+1}/3\nСписано: {reg.rub(price)}\nОстаток: {reg.rub(r["cash"]-price)}'+details(c,vin),[[back,home],['Паспорт']])
