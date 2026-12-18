import plates08 as plates
import os,time,datetime,garage,town,expansion,money
ZONE=datetime.timezone(datetime.timedelta(hours=3))
def date(t):return datetime.datetime.fromtimestamp(t,ZONE)
def install(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS presence(uid INTEGER PRIMARY KEY,joined INTEGER,last INTEGER DEFAULT 0,hits INTEGER DEFAULT 0);
 INSERT OR IGNORE INTO presence(uid) SELECT id FROM players;
 CREATE TABLE IF NOT EXISTS switches(id INTEGER PRIMARY KEY,maintenance INTEGER DEFAULT 0);
 INSERT OR IGNORE INTO switches(id) VALUES(1);
 CREATE TABLE IF NOT EXISTS operations(seq INTEGER PRIMARY KEY,uid INTEGER,stamp INTEGER,kind TEXT,delta INTEGER,balance INTEGER,reason TEXT);
 CREATE INDEX IF NOT EXISTS op_user ON operations(uid,seq);
 CREATE INDEX IF NOT EXISTS seen_idx ON presence(last);''')
 for tab,col,kind in [('players','cash','Нал.'),('life','bank','Банк')]:
  c.executescript(f'''CREATE TEMP TRIGGER IF NOT EXISTS changes_{col} AFTER UPDATE OF {col} ON {tab} WHEN NEW.{col}!=OLD.{col} BEGIN
  INSERT INTO operations(uid,stamp,kind,delta,balance,reason) VALUES(NEW.id,clock37(),'{kind}',NEW.{col}-OLD.{col},NEW.{col},reason37()); END;''')
 c.create_function('clock37',0,lambda:int(time.time()));c.create_function('reason37',0,lambda:'система')
def duration379(days):
 if days==0:return 'меньше суток'
 word='дней' if 11<=days%100<=14 else 'день' if days%10==1 else 'дня' if 2<=days%10<=4 else 'дней'
 return f'{days} {word}'

def profile(c,i,t,level,tag):
 import labor
 if labor.quick.get():return 'OK'
 q=c.execute
 r=q('SELECT * FROM players JOIN life USING(id) JOIN residents ON residents.uid=players.id JOIN presence ON presence.uid=players.id WHERE id=?',(i,)).fetchone()
 car=garage.init(c,i,r['car']);family=q('SELECT married,partner FROM yard WHERE id=?',(i,)).fetchone()
 status='В браке' if family and family[0] else 'В паре' if family and family[1] else 'Свободен'
 role,_,vip=level.partition(' • VIP ')
 lines=['🏢 ЭЛИСТИНСКИЕ ПАНЕЛЬКИ',f"🆔 #{r['num']}",f"👤 {r['name'] or 'Житель'}",('👑 ' if role=='Владелец' else '🛡 ' if role!='Игрок' else '🎮 ')+role]
 if vip and vip!='—':lines.append('💎 VIP: '+vip)
 if r['joined'] is None:lines.append('🏅 Первопроходец')
 else:
  days=max(0,t-r['joined'])//86400
  lines.extend([f"📅 Регистрация: {date(r['joined']):%d.%m.%Y}",'⏳ В игре: '+duration379(days)])
 lines.extend(['🎖 '+tag,'📍 '+town.areas[r['area']-1],''])
 for label,key in [('❤️ Здоровье','health'),('⚡ Энергия','energy')]:
  lines.append(f"{label}: {r[key]}/{100+10*r['home'] if key=='energy' else 100}")
 def rub(n):return f'{n:,}'.replace(',',' ')+' ₽'
 lines.extend(['',f"💵 Наличные: {rub(r['cash'])}",f"💳 Банк: {rub(r['bank'])}",f"📈 Уровень: {1+r['xp']//100}",f"✨ Опыт: {r['xp']%100}/100",f"💼 Отработано смен: {r['shifts']}",'','⭐ Розыск: '+'★'*r['heat']+'☆'*(5-r['heat'])])
 if r['jail']>t:lines.append(f"🔒 Арест: {r['jail']-t} с")
 lines.append('🏠 Жильё: '+expansion.homes[r['home']])
 if r['shop']:lines.append(f"🏙 Клуб: уровень {r['shop']}")
 if car:
  lines.append('🚘 '+garage.label(car))
  plate=q('SELECT plate FROM cars WHERE owner=? AND m=?',(i,car)).fetchone()
  if plate:lines.append(f'🔢 {plates.display(c,plate[0])}')
 lines.extend(['👥 Организация: '+(r['crew'] or 'Нет'),'💍 Семейное положение: '+status])
 return '\n'.join(lines)
ids=set('перевод письмо друг знакомство принять отклонить подарок проверить бан разбан выдать уровень роль вип'.split())
def play(c,i,s,t,old):
 q=c.execute;w=s.split();op=w[0] if w else '';owner=i==int(os.getenv('CITY_OWNER') or 0) and i>0
 m=q('SELECT role,ban FROM member WHERE id=?',(i,)).fetchone();role=5 if owner else m[0] if m else 0
 if m and m[1]>t and not owner:return old(s)
 maint=q('SELECT maintenance FROM switches').fetchone()[0]
 if s in ('техработы вкл','техработы выкл'):
  if role<4:return 'Нет прав.'
  q('UPDATE switches SET maintenance=?',(int(s.endswith('вкл')),));q('INSERT INTO audit(stamp,actor,cmd) VALUES(?,?,?)',(t,i,s));return 'Техработы: '+w[-1]
 if maint and role<4:return '🔧 Технические работы. Попробуй позже.'
 if len(w)>1 and w[1].startswith('#') and op in ids:
  n=w[1][1:];dest=q('SELECT uid FROM residents WHERE num=?',(int(n),)).fetchone() if n.isdecimal() and len(n)<=12 else None
  if not dest:return 'Игровой ID не найден.'
  w[1]=str(dest[0]);s=' '.join(w)
 q('INSERT INTO presence(uid,joined,last,hits) VALUES(?,?,?,1) ON CONFLICT(uid) DO UPDATE SET last=excluded.last,hits=hits+1',(i,t,t))
 c.create_function('clock37',0,lambda:t);c.create_function('reason37',0,lambda:op[:25] if op.isalpha() else 'операция')
 if not m:old('профиль')
 if s=='статистика':
  midnight=(t+10800)//86400*86400-10800
  total,online,new,active=q('SELECT count(*),sum(last>=?),sum(joined>=?),sum(last>=?) FROM presence',(t-300,midnight,midnight)).fetchone()
  return f'📊 Элиста • {date(t):%d.%m %H:%M} МСК\nИгроков: {total}\nАктивны за 5 мин: {online or 0}\nСегодня: {active or 0} • Новых: {new or 0}\nУчёт активности с 3.7.'
 if s=='выписка':return '🧾 Последние 10 изменений • МСК\n'+'\n'.join(f'{date(ts):%d.%m %H:%M} {kind} {amount:+} → {bal} ₽ • {reason}' for ts,kind,amount,bal,reason in q('SELECT stamp,kind,delta,balance,reason FROM operations WHERE uid=? ORDER BY seq DESC LIMIT 10',(i,)))+'\nС версии 3.7. Начальные 500 ₽ не записываются.'
 if s=='состояние':
  if role<4:return 'Нет прав.'
  import safety
  from release450 import VERSION
  last=safety.latest();return f'{VERSION} • SQLite отвечает • техработы: {"да" if maint else "нет"}\nАвтокопия: '+(date(last).strftime('%d.%m %H:%M МСК') if last else 'ещё нет')
 if s=='меню':return '🏘 Элистинские панельки   /   '+__import__('release450').VERSION+'\nПрофиль • Выписка • Статистика\nВыбери раздел или напиши «Помощь». Для команд с игроком: #000001 — игровой номер, без # — ID ВК.'
 answer=old(s)
 if s=='админ' and role>=4:answer+='\nСостояние • Техработы вкл / выкл'
 if s=='помощь':answer='Статистика • Выписка • Меню • Игровые номера через # (Письмо #000002 Привет).\n'+answer
 return answer
