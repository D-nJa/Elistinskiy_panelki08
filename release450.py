import re,time,sqlite3,threading,hashlib,logging
import city500
VERSION=city500.VERSION
def duration(n):
 h,r=divmod(int(n),3600);m,s=divmod(r,60)
 return ' '.join(f'{v} {u}' for v,u in [(h,'ч.'),(m,'мин.'),(s,'сек.')] if v) or '0 сек.'
def pretty(c,i,cmd,msg):
 if cmd.startswith(('почта','письмо','жалоб','ответ','@sim','@bz')):return msg
 msg=re.sub(r'(Осталось |До освобождения |Следующая смена через |Подтверждение действительно )(\d+) (?:сек\.|сек\b|с\b)',lambda m:m[1]+duration(m[2]),msg)
 if cmd in ('бонус','ежедневный бонус') and 'Осталось ' in msg:
  v=dict((u,int(n)) for n,u in re.findall(r'(\d+) (ч|мин|сек)\.',msg));return '🎁 Ежедневный бонус\n✅ Уже получен\n⏳ До следующего: %02d:%02d:%02d'%(v.get('ч',0),v.get('мин',0),v.get('сек',0))
 if cmd=='профиль':return msg.replace('\n💵 Наличные:', '\n\n💵 Наличные:').replace('\n💼 ', '\n\n💼 ')
 if not msg.endswith('Выберите действие.'):return msg
 row=c.execute('SELECT cash,bank,health,energy,shifts FROM players JOIN life USING(id) JOIN residents ON uid=id WHERE id=?',(i,)).fetchone()
 if not row:return msg
 x,y,h,e,n=row;rub=lambda a:format(a,',').replace(',',' ')+' ₽'
 if cmd=='меню':return city500.home(c,i,rub(x),h,e)
 return {'жизнь':f'🏡 Жизнь в Элисте\n❤️ Здоровье: {h}%\n⚡ Энергия: {e}\n💼 Смен отработано: {n}','экономика':f'💰 Мои деньги\n💵 Наличные: {rub(x)}\n💳 На счёте: {rub(y)}\n\n📊 Всего без вкладов:\n{rub(x+y)}','ещё':'📁 Ещё · Задания и награды\n🌆 В разделе «Улицы» — истории двора и карта влияния.\nВерсия игры: '+VERSION,'элиста':'🌇 Элиста · Регион 08\nОткрой карту, чтобы выбрать район для поездки.','сообщество':'💬 Общение\nПисьма и ответы поддержки — в почте.','транспорт':'🚘 Автомобили\nМои машины — в гараже. Новые — в автосалоне.'}.get(cmd,msg)
def setup(c):
 city500.setup(c)
 with c:c.execute('CREATE TABLE IF NOT EXISTS delivery450(k TEXT PRIMARY KEY,uid INTEGER,body TEXT,due INTEGER,tries INTEGER DEFAULT 0)')
def rid(k):return int(hashlib.sha256(k.encode()).hexdigest()[:8],16)%2147483646+1
def retry(c,api):
 now=int(time.time());z=c.execute('SELECT k,uid,body,tries FROM delivery450 WHERE due<=? ORDER BY due,rowid LIMIT 1',(now,)).fetchone()
 if not z:return
 k,i,text,n=z
 if n>=5:
  with c:c.execute('DELETE FROM delivery450 WHERE k=?',(k,))
  logging.warning('Доставка: исчерпаны повторы');return
 with c:
  if not c.execute('UPDATE delivery450 SET tries=tries+1,due=? WHERE k=? AND due<=?',(now+60*2**n,k,now)).rowcount:return
 try:api('messages.send',peer_id=i,message='📨 Ответ на более раннее действие:\n'+text[:1700],random_id=rid(k),_timeout=10)
 except Exception as ex:logging.warning('Повтор доставки: %s',type(ex).__name__);return
 with c:c.execute('DELETE FROM delivery450 WHERE k=?',(k,))
def worker(db,api):
 def loop():
  with sqlite3.connect(db,timeout=8) as c:
   while True:
    time.sleep(3)
    try:retry(c,api)
    except Exception as ex:logging.warning('Очередь: %s',type(ex).__name__)
 threading.Thread(target=loop,daemon=True).start()
