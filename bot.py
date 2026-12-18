import sys
import release450 as rel
import visual
import controls
import panel,safety,hashlib
import social
import money
import town
import os, sqlite3, time, random, logging, secrets, json, requests
from pathlib import Path
DB=Path(__file__).with_name('city.db')
def connect():
 c=sqlite3.connect(DB,timeout=15,cached_statements=384); c.row_factory=sqlite3.Row
 c.executescript('''CREATE TABLE IF NOT EXISTS players(id INTEGER PRIMARY KEY,cash INTEGER DEFAULT 500,xp INTEGER DEFAULT 0,heat INTEGER DEFAULT 0,shop INTEGER DEFAULT 0,job INTEGER DEFAULT 0,risk INTEGER DEFAULT 0,daily INTEGER DEFAULT 0,income INTEGER DEFAULT 0,jail INTEGER DEFAULT 0);
 CREATE TABLE IF NOT EXISTS events(k TEXT PRIMARY KEY,answer TEXT);'''); migrate(c); town.install(c); money.install(c); social.install(c); panel.install(c); import bazar; bazar.install(c); import streets; streets.install(c); import live394; live394.install(c); visual.install(c); import core401; core401.install(c); import bank42; bank42.install(c); import play43; play43.install(c); import region44; region44.install(c); rel.setup(c); return c
buttons=[['Профиль','Топ'],['Работа','Дело'],['Бизнес','Доход'],['Бонус','Откуп'],['Город','Банк'],['Автосалон','Гараж'],['Транспорт','Паспорт','Рынок'],['Карта','Магазин','Жизнь'],['Задания','Экономика','Помощь'],['Меню','Сообщество']]
keyboard=json.dumps(dict(one_time=False,buttons=[[dict(action=dict(type='text',label=s),color='primary' if s in ['Работа','Дело'] else 'secondary') for s in row] for row in buttons]),ensure_ascii=False)
helptext='''🌃 Элистинские панельки • Правила
Профиль — деньги, уровень и розыск.
Работа — каждые 60 секунд, +10 опыта.
Дело — каждые 2 минуты, +25 опыта при успехе. Шанс успеха 80% минус 10 пунктов за звезду. Провал: штраф до 2500 ₽ и арест на 3 минуты. Любое дело даёт звезду (максимум 5).
Откуп — снять весь розыск за 150 ₽ за звезду. Во время ареста доступен только просмотр.
Бизнес — купить или улучшить клуб. Доход — забрать прибыль (450 ₽ за уровень клуба в час, накопление до 24 часов). Перед улучшением забери прибыль.
Бонус — 1500 ₽ каждые 24 часа.
Топ — 10 богатейших по наличным.
Каждые 100 опыта повышают уровень и заработок.'''
def classic(c,uid,cmd,now):
 c.execute('INSERT OR IGNORE INTO players(id,cash) VALUES(?,5000)',(uid,)); p=c.execute('SELECT * FROM players WHERE id=?',(uid,)).fetchone()
 def update(**kw):
  c.execute('UPDATE players SET '+','.join(k+'=?' for k in kw)+' WHERE id=?',(*kw.values(),uid))
 money,h,b,x=p['cash'],p['heat'],p['shop'],p['xp']; lvl=1+x//100; price=150000*(b+1); hours=min(24,(now-p['income'])//3600) if b else 0
 if cmd in ('начать','меню','помощь','старт'): return helptext
 if cmd=='профиль': return f"🌃 Игрок №{uid}\n💵 {money} ₽\nУровень {lvl} • опыт {x%100}/100\nРозыск: {'★'*h+'☆'*(5-h)}\nКлуб: ур. {b} • доступно {hours*b*450} ₽\nЦена следующего уровня: {price} ₽\nАрест: {max(0,p['jail']-now)} сек."
 if cmd=='топ': return '🏆 Богатейшие города\n'+'\n'.join(f"{i}. [id{r['id']}|Игрок {r['id']}] — {r['cash']} ₽" for i,r in enumerate(c.execute('SELECT * FROM players ORDER BY cash DESC,id LIMIT 10'),1))
 if p['jail']>now:return f"🔒 До освобождения {p['jail']-now} сек."
 for name,key in [('работа','job'),('дело','risk'),('бонус','daily')]:
  if cmd==name and p[key]>now:return f"⏳ Осталось {p[key]-now} сек."
 if cmd=='работа':
  n=random.randint(3200,3600)+min(1000,30*(lvl-1)); update(cash=money+n,xp=x+10,job=now+8); return f'📦 Смена в порту закончена. +{n} ₽, +10 опыта. Следующая смена через 8 секунд.'
 if cmd=='дело':
  update(risk=now+15,heat=min(5,h+1))
  if random.randrange(100)<80-h*10:
   n=random.randint(5400,8200)+min(1200,40*lvl); update(cash=money+n,xp=x+25); return f'🌙 Теневая сделка прошла удачно. +{n} ₽, +25 опыта.'
  n=min(2500,money); update(cash=money-n,jail=now+30); return f'🚨 Облава! Штраф {n} ₽ и арест на 30 секунд.'
 if cmd=='откуп':
  if not h:return 'Тебя не ищут.'
  if money<h*150:return f'Нужно {150*h} ₽.'
  update(cash=money-h*150,heat=0);return f'Розыск снят. −{150*h} ₽.'
 if cmd=='бонус':update(cash=money+1500,daily=now+300);return '🎁 +1500 ₽! Следующий бонус через 5 минут.'
 if cmd=='бизнес':
  if hours:return 'Сначала забери доход.'
  if money<price:return f'Нужно {price} ₽.'
  update(cash=money-price,shop=b+1,income=now);return f'🏙 Клуб уровня {b+1}! −{price} ₽. Новый час начался.'
 if cmd=='доход':
  if not b:return 'Сначала купи клуб: Бизнес.'
  if not hours:return f"До выплаты {3600-now+p['income']} сек."
  n=hours*b*450;update(cash=money+n,income=now-(now-p['income'])%3600);return f'💰 Прибыль: +{n} ₽.'
 return 'Команда не найдена. Напиши «Помощь».'
_vk381=requests.Session()
_poll381=requests.Session()
import threading as _th5292
from collections import deque as _deque5292
_stats5292=_deque5292(maxlen=60)
_clock5292=_th5292.local()
def api(method,_timeout=40,**args):
 start=time.monotonic()
 try:return _call5292(method,_timeout,**args)
 finally:
  elapsed=time.monotonic()-start
  _clock5292.vk=getattr(_clock5292,'vk',0)+elapsed
  if elapsed>=1:print('VK ≥1с:',method,int(elapsed*1000),'мс',flush=True)
def _timed5292(c,e):
 if e.get('type') not in ('message_new','message_event'):return handle(c,e)
 _clock5292.vk=0;start=time.monotonic()
 try:return handle(c,e)
 finally:
  total=time.monotonic()-start;vk=_clock5292.vk
  _stats5292.append((total,vk))
  if total>=1:print('Медленно:',e.get('type'),'всего %d мс, VK %d мс, остальное %d мс'%(total*1000,vk*1000,max(0,total-vk)*1000),flush=True)
  if len(_stats5292)==60:
   ts=sorted(x for x,y in _stats5292);print('60 событий: медиана %d мс, p95 %d мс, максимум %d мс, среднее VK %d мс'%((ts[29]+ts[30])*500,ts[56]*1000,ts[-1]*1000,sum(y for x,y in _stats5292)*1000/60),flush=True);_stats5292.clear()
def _call5292(method,_timeout=40,**args):
 if method=='users.get':_timeout=(2,2)
 data=_vk381.post('https://api.vk.com/method/'+method,data=dict(args,access_token=os.environ['VK_TOKEN'],v='5.199'),timeout=_timeout).json()
 if 'error' in data:raise RuntimeError(data['error']['error_code'])
 return data['response']
recent={}
def too_fast(uid):
 now=time.monotonic()
 if len(recent)>5000:
  for key in list(recent):
   if recent[key][-1]<now-5:recent.pop(key)
 times=recent[uid]=[x for x in recent.get(uid,[]) if now-x<5]
 if len(times)>=6:return True
 times.append(now);return False
categories372={'меню','транспорт','жизнь','экономика','элиста','сообщество','двор'}
def bottom_keyboard(cmd,answer):
 data=json.loads(social.keyboard(cmd,answer,keyboard))
 data.update(inline=False,one_time=False)
 for row in data['buttons']:
  for b in row:
   a=b['action'];label=a['label'].lower()
   if label in categories372:a['payload']=json.dumps({'section':label},ensure_ascii=False)
 return json.dumps(data,ensure_ascii=False)
def short372(cmd,m,answer):
 payload=m.get('payload')
 if isinstance(payload,str):
  try:payload=json.loads(payload)
  except ValueError:payload=None
 if cmd in categories372 and (cmd=='меню' or payload=={'section':cmd}) and not answer.startswith(('🔧','Доступ ограничен','🔒','Не больше')):
  return 'Выберите действие.'
 return answer
def clean373(cmd,answer):
 if answer.startswith(('🔧','Доступ ограничен','🔒','Не больше','Нет прав')):return answer
 if cmd in ('меню','транспорт','жизнь','экономика','элиста','сообщество','двор'):return 'Выберите действие.'
 if cmd=='погода':return answer.splitlines()[0]
 if cmd=='профиль':return '\n'.join(line for line in answer.splitlines() if not line.startswith('Баланс и движение денег'))
 return answer

_name_cache={}
def clean374(uid,answer):
 if not answer.startswith('🏢 ЭЛИСТИНСКИЕ ПАНЕЛЬКИ'):return answer
 now=time.monotonic();until,name=_name_cache.get(uid,(0,''))
 if now>=until:
  try:
   u=api('users.get',user_ids=str(uid),lang=0,_timeout=5)[0]
   if int(u['id'])!=uid or u.get('deactivated'):raise ValueError()
   value=' '.join((u['first_name']+' '+u['last_name']).split())
   if not value:raise ValueError()
   name=value[:160];until=now+600
  except (requests.RequestException,RuntimeError,ValueError,TypeError,KeyError,IndexError):until=now+30
  if len(_name_cache)>=5000:_name_cache.pop(next(iter(_name_cache)))
  _name_cache[uid]=(until,name)
 if not name:return answer
 return '\n'.join('👤 '+name if x.startswith('👤 ') else x for x in answer.splitlines())

import re
cache375={}
def clean375(c,uid,cmd,text):
 q=c.execute;fields=cmd.split();op=fields[0] if fields else '';edits=[]
 def add(a,b,j,mode='full'):edits.append((a,b,int(j),mode))
 def scan(pattern):
  for m in re.finditer(pattern,text,re.M):
   for k,x in enumerate(m.groups(),1):add(*m.span(k),x)
 def target():
  x=fields[1] if len(fields)>1 else ''
  if x.startswith('#') and x[1:].isdecimal() and len(x)<14:return (q('SELECT uid FROM residents WHERE num=?',(int(x[1:]),)).fetchone() or [0])[0]
  return int(x) if x.isdecimal() and len(x)<=12 else 0
 if cmd=='профиль' and text.startswith('🏢'):
  line=re.search(r'^👤 ([^\n]+)',text,re.M)
  if not line:return text
  add(*line.span(1),uid,'name')
  p=q('SELECT partner FROM yard WHERE id=?',(uid,)).fetchone()
  if p and p[0]:text+='\n💞 ';add(len(text),len(text),p[0])
 elif cmd=='топ':
  for m in re.finditer(r'\[id(\d+)\|Игрок \d+\]',text):add(*m.span(),m[1])
 elif cmd=='предприниматели' and text.startswith('🏆'):
  rows=q('SELECT f.uid,sum(CASE k '+''.join(f'WHEN {j} THEN {x} ' for j,x in enumerate(money.cost))+'END) total FROM firms f JOIN residents r ON r.uid=f.uid GROUP BY f.uid ORDER BY total DESC LIMIT 10')
  text=text.split('\n')[0]
  for j,total in rows:text+='\n';add(len(text),len(text),j);text+=f': {total} ₽'
 elif cmd=='организация':scan(r'^Лидер: (\d+)');text=text.replace(' (ID ВК)','')
 elif cmd=='банда' and re.fullmatch(r'\w+: \d+(?:, \d+)*',text):
  text=text.replace(': ',':\n').replace(', ','\n');scan(r'^(\d+)$')
 elif cmd=='семьи':scan(r'^(\d+) \+ (\d+) •')
 elif cmd=='семья':scan(r'^💍 (?:Брак|Встречаемся) • (\d+)')
 elif cmd=='паспорт':scan(r'владелец (\d+)$')
 elif op=='перевод':scan(r'игроку (\d+)\.$')
 elif cmd=='почта':scan(r'^(\d+): ')
 elif cmd=='жалобы':scan(r'^№\d+ • (\d+): ')
 elif cmd=='журнал':scan(r'^\d+ (\d+): ')
 elif op=='проверить' and text.startswith('👤'):
  j=target();b=text.find(' • №');
  if j and b>0:add(2,b,j,'name');text=text.replace(f'🌃 Игрок №{j}\n','')
 elif cmd=='инвентарь' and text.startswith('👤'):
  line=re.match(r'👤 (.+?)(?: • |\n)№',text)
  if line:add(*line.span(1),uid,'name')
 elif (op=='письмо' and text=='Отправлено.') or (op in ('роль','бан','разбан','выдать','вип','уровень') and text.startswith('Готово.')):
  j=target()
  if j:text+='\n';add(len(text),len(text),j)
 if not edits:return text
 ids={x[2] for x in edits};records={j:(num,name) for j,num,name in q('SELECT uid,num,name FROM residents WHERE uid IN ('+','.join('?' for _ in ids)+')',tuple(ids))}
 now=time.monotonic();need=[j for j in records if cache375.get(j,(0,''))[0]<=now]
 if need:
  found={}
  try:
   for u in api('users.get',user_ids=','.join(map(str,need)),lang=0,_timeout=5,**({'fields':'sex'} if cmd=='профиль' and visual.enabled(c,uid) else {})):
    if cmd=='профиль' and u.get('id')==uid and 'sex' in u:visual.remember448(uid,u)
    if u.get('deactivated') or u.get('id') not in need:continue
    name=' '.join((u['first_name']+' '+u['last_name']).split())
    if name:found[u['id']]=name[:48]
  except (requests.RequestException,RuntimeError,ValueError,KeyError,TypeError,AttributeError):pass
  for j in need:
   if len(cache375)>=5000:cache375.pop(next(iter(cache375)))
   cache375[j]=(now+(1200 if j in found else 60),found.get(j) or cache375.get(j,(0,''))[1])
 for a,b,j,mode in sorted(edits,reverse=True):
  if j not in records:continue
  num,fallback=records[j];name=cache375[j][1] or fallback or 'Житель'
  text=text[:a]+name+('' if mode=='name' else f' [#{num}]')+text[b:]
 return text
def interactive527(link):
 return bool(link and (link[1].startswith(('@brands528 ','@brand ','@all528','@garage528','@panel527 ','@cars view ','@cars mark ')) or (link[1].startswith('@cat ') and link[0].endswith(('◀ пред.','след. ▶')))))
def card526(board,links):
 if not board:return board,False
 obj=json.loads(board);found=False
 for row in obj['buttons']:
  for btn in row:
   a=btn['action'];link=links.get(json.loads(a['payload'])['ui'])
   if interactive527(link):found=True;a['type']='callback';btn['color']='primary'
 if not found or len(obj['buttons'])>6 or sum(map(len,obj['buttons']))>10:return board,False
 return json.dumps(dict(inline=True,buttons=obj['buttons']),ensure_ascii=False,separators=(',',':')),True

def handle(c,e):
 target526=None
 if e.get('type')=='message_event':
  obj=e['object'];i=obj.get('user_id');peer=obj.get('peer_id');cm=obj.get('conversation_message_id');payload=obj.get('payload');ev=obj.get('event_id')
  if not i or i!=peer or peer>=2000000000 or not cm or not ev or not isinstance(payload,dict) or not isinstance(payload.get('ui'),str):return
  row=c.execute('SELECT state FROM vk_controls WHERE uid=?',(i,)).fetchone();link=json.loads(row[0])['buttons'].get(payload['ui']) if row else None
  valid=interactive527(link)
  if valid and too_fast(i):
   try:api('messages.sendMessageEventAnswer',event_id=ev,user_id=i,peer_id=i,_timeout=3,event_data=json.dumps(dict(type='show_snackbar',text='Не больше 6 команд за 5 секунд.')))
   except (requests.RequestException,RuntimeError):pass
   return
  try:api('messages.sendMessageEventAnswer',event_id=ev,user_id=i,peer_id=i,_timeout=3,**({} if valid else {'event_data':json.dumps(dict(type='show_snackbar',text='Открой актуальную карточку'))}))
  except (requests.RequestException,RuntimeError):pass
  if not valid:return
  target526=cm;e=dict(type='message_new',object=dict(message=dict(from_id=i,peer_id=i,text=link[0],payload=payload,id='flip526:'+str(ev))))
 if e.get('type')!='message_new':return
 m=e['object']['message'];uid=m['from_id'];peer=m['peer_id']
 if uid<=0 or peer>=2000000000 or uid!=peer or m.get('out') or m.get('action'):return
 text=(m.get('text') or '').strip().lower()
 cmd=' '.join(text.lstrip('!/').split()); k=f"{peer}:{m.get('conversation_message_id') or m['id']}"
 if cmd=='скрыть клавиатуру':
  return api('messages.send',peer_id=peer,random_id=secrets.randbelow(2147483646)+1,message='Напишите «Меню», чтобы открыть панель.',keyboard=json.dumps({'buttons':[],'one_time':True}))
 import cars522
 import seasons530
 seasons530.show.set('')
 cars522.show.set('');cars522.incoming.set(cars522.full524(c,api,m,uid))
 import album513
 album513.preview.set(None)
 if album513.g.owner(uid) and 'album' in cmd:
  state=c.execute('select state from vk_controls where uid=?',(uid,)).fetchone()
  if state and json.loads(state[0]).get('prompt')=='@batch input':album513.fetch(api,uid,text)
 with c:
  c.execute('BEGIN IMMEDIATE')
  old=c.execute('SELECT answer FROM events WHERE k=?',(k,)).fetchone()
  if old:
   cached=c.execute('SELECT cmd,board,body FROM vk_last LEFT JOIN response401 USING(uid) WHERE k=?',(k,)).fetchone()
   if not cached:return
   cmd,board,body=cached;answer=old[0] if body is None else body
  elif not target526 and too_fast(uid):
   answer='Не больше 6 команд за 5 секунд.';board=None
  else:
   import gallery511
   gallery511.incoming.set(gallery511.extract(m) if gallery511.owner(uid) else '')
   now=int(time.time());cmd,answer,board=controls.dispatch(c,uid,cmd,m.get('payload'),now,lambda x:game(c,uid,x,now),raw=m.get('text',''))
  if not old:
   c.execute("INSERT INTO events VALUES(?,'')",(k,));c.execute('INSERT OR REPLACE INTO response401 VALUES(?,?)',(uid,answer))
   c.execute('INSERT OR REPLACE INTO vk_last VALUES(?,?,?,?)',(uid,k,cmd,board))
   c.execute('INSERT OR IGNORE INTO delivery450(k,uid,body,due) VALUES(?,?,?,?)',(k,uid,answer,int(time.time())+180))
 original5291=answer
 import view442
 answer,board=view442.render(c,api,cache375,uid,cmd,answer,board)
 answer=clean373(cmd,answer)
 if 'clean375' in globals():answer=clean375(c,uid,cmd,answer)
 elif cmd=='профиль' and 'clean374' in globals():answer=clean374(uid,answer)
 args={'keyboard':board} if board else {}
 if answer!=original5291:
  with c:c.execute('UPDATE delivery450 SET body=? WHERE k=?',(answer,k))
 inline526=False
 if board and cmd.startswith(('@car513 ','@cars ','@brands528 ','@garage528')):
  links527=json.loads(c.execute('select state from vk_controls where uid=?',(uid,)).fetchone()[0])['buttons']
  kb526,inline526=card526(board,links527)
  if inline526:args['keyboard']=kb526
 def send526(method,**params):
  if method!='messages.send' or not inline526:return api(method,**params)
  if not target526 and cmd.startswith(('@car513 ','@brands528 ')):
   first=dict(params,keyboard=json.dumps({'one_time':True,'buttons':[]}));first['peer_ids']=first.pop('peer_id')
   try:sent=api(method,**first)
   except RuntimeError:return api(method,**params)
   entry=sent[0] if isinstance(sent,list) and sent else {}
   if entry.get('error'):return api(method,**params)
   edit=dict(params);edit.pop('random_id',None);cm=entry.get('conversation_message_id');mid=entry.get('message_id')
   if cm or mid:
    edit['conversation_message_id' if cm else 'message_id']=cm or mid
    try:
     if api('messages.edit',_timeout=5,**edit):return cm or mid
    except (requests.RequestException,RuntimeError):pass
   params['random_id']=rel.rid(k+':fallback528')
  if target526:
   edit=dict(params);edit.pop('random_id',None);edit['conversation_message_id']=target526
   edit.setdefault('attachment','');edit['keep_forward_messages']=1
   try:
    if api('messages.edit',_timeout=5,**edit):return 1
   except (requests.RequestException,RuntimeError) as err:
    print('Автосалон: редактирование недоступно',err.args[0] if err.args and type(err.args[0])==int else '',flush=True)
  try:return api(method,**params)
  except RuntimeError as err:
   if err.args and err.args[0] in (100,911):
    params['keyboard']=board;return api(method,**params)
   raise
 result=visual.send(c,send526,uid,cmd,answer,peer_id=peer,random_id=rel.rid(k),**args)
 with c:c.execute('DELETE FROM delivery450 WHERE k=?',(k,))
 return result
def main():
 lock=open(DB.with_name('.instance'),'a')
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:raise SystemExit('Бот уже запущен.')
 c=connect()
 if not c.execute("SELECT 1 FROM sqlite_master WHERE name='reform41'").fetchone():sys.exit("Пересчёт 4.1 не завершён")
 safety.background(DB);rel.worker(DB,api);gid=int(os.environ['VK_GROUP_ID']);server=None;print('Элистинские панельки • 5.3.0 • запуск',flush=True)
 while True:
  try:
   if not server:server=api('groups.getLongPollServer',group_id=gid);print('VK Long Poll подключён. Напиши боту «Начать».',flush=True)
   d=_poll381.get(server['server'],params=dict(act='a_check',key=server['key'],ts=server['ts'],wait=25),timeout=40).json()
   if d.get('failed',0)>1:server=None;continue
   server['ts']=d['ts']
   for e in d.get('updates',[]):
    try:
     _timed5292(c,e)
    except Exception as ex:logging.error('Сообщение: %s',ex if isinstance(ex,RuntimeError) else type(ex).__name__)
  except Exception as ex:
   logging.error('Long Poll: %s',ex if isinstance(ex,RuntimeError) else type(ex).__name__);time.sleep(5)
from expansion import migrate, engine
def game(c,uid,cmd,now):return panel.play(c,uid,cmd,now,lambda cmd:social.run(c,uid,cmd,now,lambda s,j=uid:money.game(c,j,s,now,classic,engine)))
if __name__=='__main__':main()
