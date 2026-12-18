import contextvars,os,re,time,json
from pathlib import Path
incoming=contextvars.ContextVar('photo511',default=None)
def owner(i):return i>0 and i==int(os.getenv('CITY_OWNER') or 0)
def setup(c):
 import album513
 album513.setup(c)
 import seasons530
 seasons530.setup(c)
 with c:
  c.execute('create table if not exists gallery511(k text primary key, photo text)')
  c.execute('create table if not exists draft511(uid integer primary key,k text,photo text,until integer)')
slots={'main':'Меню всегда','morning':'Утро','day':'День','evening':'Вечер','night':'Ночь','snowdawn':'Зима · утро','snowday':'Зима · день','snowdusk':'Зима · вечер','snownight':'Зима · ночь','yard':'Улицы','профиль':'Профиль','работа':'Работа','экономика':'Деньги','жизнь':'Жизнь','транспорт':'Авто','гараж':'Гараж','автосалон':'Автосалон','элиста':'Элиста','сообщество':'Общение','бонус':'Бонус','ещё':'Ещё','настройки':'Настройки','банк':'Банк','@snow home':'Зима','@snow news':'Газета','@city home':'Тени','админ':'Админ'}
keys=list(slots)
def parse(s):
 m=re.fullmatch(r'(?:(?:https?://)?(?:m\.)?vk\.(?:com|ru)/)?(?:photo)?(-?[0-9]{1,15}_[0-9]{1,15})(?:\?.*)?',s.strip());return 'photo'+m[1] if m else ''
def extract(m):
 a=m.get('attachments') or []
 if len(a)!=1 or a[0].get('type')!='photo':return ''
 p=a[0].get('photo',{});return parse(str(p.get('owner_id'))+'_'+str(p.get('id')))
def get(c,k):
 z=c.execute('select photo from gallery511 where k=?',(k,)).fetchone();return z[0] if z else ''
def pick(c,i,cmd):
 if cmd.startswith('@gallery ') and owner(i):
  z=c.execute('select photo from draft511 where uid=? and until>?',(i,time.time())).fetchone();return z[0] if z else ''
 if cmd=='меню':
  import city500,winter510
  k=city500.clock()[1][0]
  if winter510.active(c,time.time()):k='snow'+{'morning':'dawn','evening':'dusk'}.get(k,k)
  return get(c,k) or get(c,'main')
 if cmd in ('улицы','@street home','тени','тени элисты','@city home'):return (get(c,'@city home') if cmd in ('тени','тени элисты','@city home') else '') or get(c,'yard')
 return get(c,cmd)
def ui(c,i,t,s,finish,raw):
 q=c.execute;B=lambda x,y:(x,'@gallery '+y,'');back=[[B('К разделам','list 0')],['Админ','Меню']]
 def out(x,b=back,p=''):return finish(x,b,'gallery511',p)
 if not owner(i):return out('Нет доступа.',[['Меню']])
 w=s.split();op=w[0];n=int(w[1]) if len(w)>1 and w[1].isdigit() and len(w[1])<3 else 0
 if n>=len(keys):n=0
 k=keys[n];name=slots[k];idx=str(n);draft=q('select photo from draft511 where uid=? and k=? and until>?',(i,k,t)).fetchone()
 if op=='list':
  q('delete from draft511 where uid=?',(i,));rows=[B(('✓ ' if get(c,x) else '')+slots[x],f'open {j}') for j,x in enumerate(keys[n:n+10],n)];nav=[]
  if n:nav.append(B('Назад',f'list {n-10}'))
  if n+10<len(keys):nav.append(B('Далее',f'list {n+10}'))
  total=q('select count(*) from gallery511').fetchone()[0];cache=q("select count(*) from art500 where photo<>''").fetchone()[0]
  return out(f'🖼 Оформление · {n//10+1}/3\nСвоих: {total}/{len(keys)} · Встроенных в кеше: {cache}\n✓ — ручная замена. Выбери экран. Отдельное время суток важнее общей картинки меню.',[rows[j:j+2] for j in range(0,len(rows),2)]+[nav,[('Импорт','@batch home',''),('Фото авто','@cars home','')],[('Сезоны','@winterart home','')],['Админ','Меню']])
 prev=B('К списку',f'list {n//10*10}');cancel=[[prev,'Меню']]
 if op=='open':
  q('delete from draft511 where uid=?',(i,));return out('🖼 '+name+(' · своя картинка' if get(c,k) else ' · стандартное оформление')+'\nФото увидят игроки с графикой. Отправь одну картинку без подписи или прямую ссылку vk.com/photo-123_456. Только публичные фото для игры.',([[B('Вернуть стандарт','reset '+idx)]] if get(c,k) else [])+cancel,'@gallery input '+idx)
 if op=='input':
  ph=incoming.get() or parse(raw or '')
  if not ph:return out('Нужно одно фото как изображение или ссылка на открытое фото ВК. Не документ.',cancel,'@gallery input '+idx)
  q('insert or replace into draft511 values(?,?,?,?)',(i,k,ph,t+600));return out('Предпросмотр · '+name+'\nЕсли картинки нет, не сохраняй. Подтверждение действует 10 минут.',[[B('Сохранить','save '+idx),B('Отмена','open '+idx)]]+cancel)
 if op=='reset':return out('Убрать свою картинку: '+name+'?',[[B('Подтвердить','clear '+idx),B('Отмена','open '+idx)]]+cancel)
 if op=='save' and draft:q('insert or replace into gallery511 values(?,?)',(k,draft[0]))
 elif op=='clear':q('delete from gallery511 where k=?',(k,))
 else:return out('Предпросмотр истёк. Выбери экран снова.')
 q('delete from draft511 where uid=?',(i,));return out(('✅ Сохранено: ' if op=='save' else '↩️ Сброшено: ')+name,cancel)
