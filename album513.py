import re,json,os,contextvars
import gallery511 as g
preview=contextvars.ContextVar('album',default=None)
def setup(c):
 with c:c.execute('create table if not exists batch513(uid integer primary key,until integer,body text)')
def tag(x):
 x=x.strip().lower().lstrip('#');m=re.fullmatch(r'car[_ -]?(\d{1,3})',x)
 import garage
 if m:return 'car'+str(int(m[1])) if 1<=int(m[1])<len(garage.models) else None
 return next((k for k,v in g.slots.items() if x in (k,v.lower())),None)
def title(k):
 if k in g.slots:return g.slots[k]
 import garage
 return k+' '+garage.models[int(k[3:])]
def fetch(api,i,s):
 preview.set(None)
 if not g.owner(i):return
 s=s.strip();m=re.fullmatch(r'(?:(?:https?://)?(?:m\.)?vk\.(?:ru|com)/)?album(-\d{1,15})_(\d{1,15})(?:\?[^\s]*)?',s,re.I)
 if not m:return
 if abs(int(m[1]))!=abs(int(os.getenv('VK_GROUP_ID') or 0)):
  preview.set('Нужен публичный альбом этого сообщества.');return
 try:
  r=api('photos.get',owner_id=int(m[1]),album_id=int(m[2]),count=1000,_timeout=8);items=r['items']
  if r['count']>len(items):preview.set('Альбом получен не полностью. Используй меньший альбом или список.');return
  preview.set([(str(p.get('text','')).split('\n')[0],f"photo{int(p['owner_id'])}_{int(p['id'])}") for p in items if int(p['owner_id'])==int(m[1])])
 except Exception as e:
  code=e.args[0] if isinstance(e,RuntimeError) and e.args and type(e.args[0])==int else type(e).__name__;preview.set(f'Альбом не прочитан ({code}). Отправь список ссылок. Ничего не изменено.')
def ui(c,i,t,s,finish,raw):
 q=c.execute;B=lambda l,x:(l,'@batch '+x,'');back=[[B('Импорт','home'),('Галерея','@gallery list 0','')],['Меню']]
 def out(x,b=back,p=''):return finish(x,b,'batch513',p)
 if not g.owner(i):return out('Нет доступа.',[['Меню']])
 def clear():q('delete from batch513 where uid=?',(i,))
 if s=='home':
  clear();n=q("select count(*) from gallery511 where k glob 'car[0-9]*'").fetchone()[0]
  return out(f'🖼 Импорт · авто {n}/150\nОтправь ссылку на открытый альбом сообщества. Первая строка описания каждого фото — метка: snowdusk, Работа или car001.\nИли пришли список, через пробелы или с новой строки:\ncar001 https://vk.ru/photo-123_457244095\nПодряд с модели 1: авто 1 457244095 457244094\nДо подтверждения изменений нет.',[[B('Отмена','cancel'),'Меню']],'@batch input')
 if s=='cancel':clear();return out('Изменений нет.')
 if s.startswith('input'):
  clear();pairs=preview.get();data={};bad=0;dups=set()
  if isinstance(pairs,str):return out(pairs,back,'@batch input')
  if pairs is None:
   import smart521
   try:pairs=smart521.parse(raw,tag)
   except ValueError as err:return out(str(err)+' Ничего не сохранено. Пришли список заново.',back,'@batch input')
  for x,y in pairs:
   k=tag(x);v=g.parse(y)
   if not k or not v:bad+=1;continue
   if k in data:dups.add(k)
   data[k]=v
  for k in dups:data.pop(k)
  if not data:return out(f'Нет совпадений. Пропуски: {bad}, повторных меток: {len(dups)}. Проверь описания или пришли список.',back,'@batch input')
  q('insert or replace into batch513 values(?,?,?)',(i,t+900,json.dumps([data,bad,len(dups)])));s='page 0'
 row=q('select body from batch513 where uid=? and until>?',(i,t)).fetchone()
 if not row:return out('Предпросмотр истёк. Начни импорт заново.')
 data,bad,dups=json.loads(row[0]);keys=list(data);saved=dict(q('select k,photo from gallery511 where k in ('+','.join('?' for _ in keys)+')',keys));fresh=[k for k in keys if not saved.get(k)];changed=[k for k in keys if saved.get(k) and saved[k]!=data[k]]
 if s in ('new','apply'):
  targets=fresh+(changed if s=='apply' else [])
  c.executemany('insert or replace into gallery511 values(?,?)',[(k,data[k]) for k in targets])
  clear();return out(f'✅ Записано: {len(targets)}. Другие привязки сохранены.')
 if s=='replace':return out(f'Заменить {len(changed)} и добавить {len(fresh)}? Остальные не изменятся.',[[B('Подтвердить','apply'),B('Отмена','cancel')]])
 a=int(s.split()[1]);nav=[]
 if a:nav.append(B('Назад','page '+str(a-10)))
 if a+10<len(keys):nav.append(B('Далее','page '+str(a+10)))
 lines=[('＋' if k in fresh else '↻' if k in changed else '=')+title(k)+' · '+data[k].split('_')[-1] for k in keys[a:a+10]]
 return out(f'Сверка · {a//10+1}/{(len(keys)+9)//10}\nНовых {len(fresh)} · замен {len(changed)}\nПропусков {bad} · дублей меток {dups}\n'+ '\n'.join(lines)+'\nРешение для всех страниц · 15 мин.',([nav] if nav else [])+[[B('Только новые','new')]]+([[B('С заменой','replace')]] if changed else [])+[[B('Отмена','cancel'),'Меню']])
