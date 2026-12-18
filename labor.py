from contextvars import ContextVar
quick=ContextVar('quick',default=False)
# job name, professional bonus, diploma, licence, main skill
sectors=['Без опыта','Сервис','Транспорт','Строительство','Офис и ИТ','Городские службы']
skills=['Сила','Выносливость','Вождение','Общение','Интеллект','Точность']
edu=['Школа','Колледж','Университет'];ranks=['Стажёр','Сотрудник','Специалист','Мастер','Наставник'];steps=[0,5,15,35,70]
jobs=[('Рабочий порта',0,0,'',0),('Дворник',20,0,'',1),('Грузчик',45,0,'',0),('Уборщик',20,0,'',5),('Фасовщик',30,0,'',5),('Промоутер',35,0,'',3),('Продавец',55,0,'',3),('Бариста',65,0,'',5),('Официант',70,0,'',3),('Повар',160,1,'',5),('Парикмахер',135,1,'',3),('Автомеханик',185,1,'',5),('Велокурьер',60,0,'',1),('Таксист',110,0,'B',2),('Экспедитор',140,0,'B',2),('Водитель автобуса',245,1,'D',2),('Дальнобойщик',280,1,'C',2),('Водитель доставки',160,0,'B',2),('Подсобник',65,0,'',0),('Маляр',115,1,'',5),('Каменщик',140,1,'',0),('Сварщик',190,1,'',5),('Прораб',320,2,'',3),('Архитектор',420,2,'',4),('Оператор',65,0,'',3),('Дизайнер',180,1,'',5),('Бухгалтер',220,1,'',4),('Программист',440,2,'',4),('Юрист',410,2,'',3),('Экономист',385,2,'',4),('Садовник',60,0,'',1),('Почтальон',70,0,'',1),('Библиотекарь',150,1,'',4),('Фельдшер',215,1,'',5),('Учитель',350,2,'',3),('Врач',460,2,'',4)]
courses=[('Колледж',3500),('Университет',12000),('Категория B',2000),('Категория C',4500),('Категория D',6000)]
courses[:]=[(name,price) for (name,_),price in zip(courses,[45000,145000,38000,55000,72000])]
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS labor39(uid INTEGER PRIMARY KEY,prof INTEGER DEFAULT 0,diploma INTEGER DEFAULT 0,lic TEXT DEFAULT '',points INTEGER DEFAULT 0,vac INTEGER DEFAULT 0,rev INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS record39(uid INTEGER,k INTEGER,n INTEGER,earned INTEGER DEFAULT 0,PRIMARY KEY(uid,k));
 CREATE TABLE IF NOT EXISTS stat39(uid INTEGER,k INTEGER,n INTEGER,PRIMARY KEY(uid,k));
 CREATE TABLE IF NOT EXISTS vk_controls(uid INTEGER PRIMARY KEY,state TEXT);
 CREATE TABLE IF NOT EXISTS vk_last(uid INTEGER PRIMARY KEY,k TEXT UNIQUE,cmd TEXT,board TEXT);
 CREATE INDEX IF NOT EXISTS homes_guest39 ON guest383(uid,expires);
 CREATE INDEX IF NOT EXISTS homes_rent39 ON estate383(tenant,until383);
 CREATE INDEX IF NOT EXISTS storage39 ON box382(uid,id);
 CREATE INDEX IF NOT EXISTS sale_due39 ON sale382(ends) WHERE ends>0;
 INSERT OR IGNORE INTO record39(uid,k,n) SELECT id,0,shifts FROM life WHERE shifts>0 AND NOT EXISTS(SELECT 1 FROM labor39 WHERE uid=life.id);
 INSERT OR IGNORE INTO labor39(uid,points) SELECT id,shifts/3 FROM life;''')
def state(c,i):
 z=c.execute('SELECT * FROM labor39 WHERE uid=?',(i,)).fetchone()
 if not z:
  c.execute('INSERT OR IGNORE INTO labor39(uid) VALUES(?)',(i,));z=c.execute('SELECT * FROM labor39 WHERE uid=?',(i,)).fetchone()
 return z
def rank(n):return sum(n>=s for s in steps)-1
def count(c,i,k):return (c.execute('SELECT n FROM record39 WHERE uid=? AND k=?',(i,k)).fetchone() or [0])[0]
def skill(c,i,k):return (c.execute('SELECT n FROM stat39 WHERE uid=? AND k=?',(i,k)).fetchone() or [0])[0]
def bonus(c,i,k,n):return jobs[k][1]*4+rank(n)*350+skill(c,i,jobs[k][4])*15
def allowed(z,k):return z['diploma']>=jobs[k][2] and jobs[k][3] in z['lic']
def profile(c,i):
 k=state(c,i)['prof'];return '💼 '+(jobs[k][0]+' · '+ranks[rank(count(c,i,k))] if k>=0 else 'В поиске работы')
def shift(c,i,k,j,car,base):
 n=count(c,i,k);extra=bonus(c,i,k,n)+car+min(3,j//5)*100;award=2500 if (n+1)%10==0 else 0;extra+=award
 c.execute('INSERT INTO record39 VALUES(?,?,1,?) ON CONFLICT(uid,k) DO UPDATE SET n=n+1,earned=earned+excluded.earned',(i,k,base+extra));c.execute('UPDATE labor39 SET rev=rev+1,points=points+? WHERE uid=?',(int((j+1)%3==0),i))
 msg=f'💼 {jobs[k][0]} · смена {n+1}\nОклад: {base} ₽ · +10 опыта\nНадбавки: {extra-award} ₽'
 if award:msg+='\n🏅 Премия за 10 смен: 2500 ₽'
 if (j+1)%3==0:msg+='\n⚡ +1 очко навыков'
 if rank(n+1)>rank(n):msg+='\n📈 Повышение: '+ranks[rank(n+1)]
 return extra,msg+'\n'
def B(label,act):return (label,'@job '+act,'')
def pairs(a):return [a[n:n+2] for n in range(0,len(a),2)]
def ui(c,i,t,r,s,finish,selected):
 q=c.execute;z=state(c,i);k=z['prof'];rev=z['rev'];w=s.split();op=w[0];n=count(c,i,k);j=r['shifts'];lic=z['lic'];d=z['diploma'];points=z['points']
 def out(a,b=None):return finish(a,(b or [])+[[B('Карьера','home'),'Меню']],'профиль')
 def ok(text,action):return out(text,[[B('Подтвердить',action+' '+str(rev)),B('Отмена','home')]])
 def main(msg=''):
  a=profile(c,i)+f'\nОбщий стаж: {j} смен\n🎓 {edu[d]} · Права: {lic or "нет"}\nОчки навыков: {points}'
  if k>=0:
   a+=f'\nПо профессии: {n} смен\nНадбавка профессии: +{bonus(c,i,k,n)} ₽'
   if rank(n)<4:a+='\nДо повышения: '+str(steps[rank(n)+1]-n)+' смен'
   a+='\n'+('🔒 До освобождения '+str(r['jail']-t)+' сек.' if r['jail']>t else 'Отпуск: ещё '+str((z['vac']-t+59)//60)+' мин.' if z['vac']>t else 'Следующая смена через '+str(r['job']-t)+' с' if r['job']>t else 'Можно выйти на смену')
  b=([[B('На смену','work')]] if k>=0 and z['vac']<=t and r['jail']<=t else [])+[[B('Центр занятости','jobs'),B('Трудовая книжка','book 0')],[B('Образование','school'),B('Автошкола','drive')],[B('Характеристики','stats')]]
  if k>=0:b.append([B('Из отпуска' if z['vac']>t else 'Отпуск','leave'),B('Уволиться','quit')])
  return finish(msg or a,b+[['Профиль','Меню']],'профиль')
 if op=='home':return main()
 if op=='jobs':return out('Центр занятости · 36 профессий',pairs([B(x,f'sector {a}') for a,x in enumerate(sectors)]))
 if op=='sector':
  a=int(w[1]);idx=range(a*6,a*6+6);return out(sectors[a]+' · надбавка за смену\n'+'\n'.join(jobs[u][0]+f' +{jobs[u][1]} ₽'+(' 🔒' if not allowed(z,u) else '') for u in idx),pairs([B(jobs[u][0],f'view {u}') for u in idx])+[[B('Все отрасли','jobs')]])
 if op=='book':
  page=int(w[1]);records=q('SELECT k,n,earned FROM record39 WHERE uid=? ORDER BY n DESC,k LIMIT 7 OFFSET ?',(i,6*page)).fetchall();nav=([B('Ранее',f'book {page-1}')] if page else [])+([B('Далее',f'book {page+1}')] if len(records)>6 else [])
  return out(f'📒 Общий стаж: {j}\nОклад и надбавки с 3.9, без внешних бонусов\n'+('\n'.join(f'{jobs[a][0]} · {b} смен · {v} ₽' for a,b,v in records[:6]) or 'Пока нет смен.'),[nav] if nav else [])
 if op=='stats':return out(f'Очки: {points} · +1 за 3 смены\nКаждый уровень: +15 ₽ в своей профессии\n'+'\n'.join(f'{x}: {skill(c,i,a)}/100' for a,x in enumerate(skills)),pairs([B(x,f'point {a}') for a,x in enumerate(skills)]))
 if r['jail']>t:return out('Недоступно во время ареста.')
 if op in ('school','drive'):
  ids=range(2) if op=='school' else range(2,5);return out(f'🎓 {edu[d]} · Права: {lic or "нет"}\nНаличные: {r["cash"]} ₽\n'+ '\n'.join(f'{courses[a][0]} · {courses[a][1]} ₽' for a in ids),pairs([B(courses[a][0],f'learn {a}') for a in ids]))
 if op=='quit':return ok('Уволиться? Стаж и навыки сохранятся.','fire')
 if op=='leave':
  if z['vac']>t:return ok('Завершить отпуск досрочно?','return')
  if j<10:return out('Для отпуска нужно 10 смен общего стажа.')
  if z['vac'] and t<abs(z['vac'])+82800:return out('Отпуск доступен раз в сутки.')
  return ok('Отпуск на час: +40 энергии сразу. Смены можно возобновить досрочно.','vac')
 if op in ('view','hire','point','train','learn','study'):a=int(w[1])
 if op in ('view','hire'):
  name,amount,deg,need,stat=jobs[a];text=f'{name}\nОбразование: {edu[deg]}\nПрава: {need or "не нужны"}\nНавык: {skills[stat]}\nНадбавка: +{bonus(c,i,a,count(c,i,a))} ₽'
  if k==a:return out(text+'\nТекущая профессия.')
  if not allowed(z,a):return out(text+'\nНе хватает квалификации.',[[B('Образование','school'),B('Автошкола','drive')]])
  if op=='view':return ok(text+'\nСменить место работы?',f'hire {a}')
 if op in ('point','train'):
  if not points or skill(c,i,a)>=100:return out('Нет свободных очков или достигнут максимум.')
  if op=='point':return ok(skills[a]+' +1 · стоимость 1 очко',f'train {a}')
 if op in ('learn','study'):
  name,cost=courses[a];letter='BCD'[a-2] if a>=2 else ''
  if (a<2 and d>a) or (letter and letter in lic):return out('Курс уже пройден.')
  if a==1 and not d:return out('Сначала нужен колледж.')
  if a>2 and 'B' not in lic:return out('Сначала нужна категория B.')
  if op=='learn':return ok(f'{name} · {cost} ₽\nКвалификация сразу после оплаты.',f'study {a}')
 if not selected or not w[-1].isdigit() or int(w[-1])!=rev:return out('Меню устарело.')
 def change(sql,*args):q('UPDATE labor39 SET rev=rev+1,'+sql+' WHERE uid=?',args+(i,))
 if op=='study':
  c.create_function('reason37',0,lambda:'обучение')
  if not q('UPDATE players SET cash=cash-? WHERE id=? AND cash>=?',(cost,i,cost)).rowcount:return out('Недостаточно наличных.')
  q('UPDATE ledger SET minus=minus+? WHERE uid=?',(cost,i));change('lic=lic||?',letter) if letter else change('diploma=?',a+1);return out('🎓 '+name+f' · списано {cost} ₽')
 if op=='hire':change('prof=?',a);return out('Принят на работу: '+name)
 if op=='fire':change('prof=-1');return out('Увольнение оформлено.',[[B('Центр занятости','jobs')]])
 if op=='train':
  q('INSERT INTO stat39 VALUES(?,?,1) ON CONFLICT(uid,k) DO UPDATE SET n=n+1',(i,a));change('points=points-1');return out(skills[a]+' +1',[[B('Характеристики','stats')]])
 if op=='vac' and j>=10 and (not z['vac'] or t>=abs(z['vac'])+82800):
  change('vac=?',t+3600);q('UPDATE life SET energy=min(100+home*10,energy+40) WHERE id=?',(i,));return out('Отпуск начался. Энергия восстановлена в пределах максимума.')
 if op=='return' and z['vac']>t:change('vac=-vac');return out('Отпуск завершён.')
 return out('Меню устарело.')
