import contextvars,json,re
import gallery511 as g
incoming=contextvars.ContextVar('incoming522',default=[])
show=contextvars.ContextVar('show522',default='')
def ui(c,i,t,route,finish,raw):
 if not g.owner(i):return finish('Нет доступа.',[['Меню']],'меню')
 show.set('')
 import garage
 q=c.execute;B=lambda x,y:(x,'@cars '+y,'');w=route.split();op=w[0];keys=['car'+str(x) for x in range(1,len(garage.models))]
 def out(text,rows=[],prompt=''):return finish(text,rows+[[B('Отмена','cancel') if prompt or op not in ('home','cancel') else ('Галерея','@gallery list 0',''),'Меню']],'cars522','@cars '+prompt if prompt else '')
 q('create table if not exists drafts522(uid integer primary key,expires integer,body text)');q('delete from drafts522 where expires<=?',(t,))
 q('create table if not exists marks525(uid integer primary key,mask integer)')
 mask=(q('select mask from marks525 where uid=?',(i,)).fetchone() or [0])[0]
 def mark(x):
  nonlocal mask
  mask=x;q('insert or replace into marks525 values(?,?)',(i,x))
 def clear():mark(0);q('delete from drafts522 where uid=?',(i,))
 def save():q('insert or replace into drafts522 values(?,?,?)',(i,t+900,json.dumps([n,photos])))
 existing={k:v for k,v in q("select k,photo from gallery511 where k like 'car%' and photo<>''") if k in keys}
 def title(j):return f'{j:03} · '+garage.models[j]
 def ask(j):
  limit=min(10,151-j);opts=[B(str(x),f'count {j} {x}') for x in range(1,limit+1)]
  return out('📷 С '+title(j)+' · сколько фото в партии?', [opts[x:x+3] for x in range(0,limit,3)])
 if op=='count':
  n,total=map(int,w[1:]);clear();return out(f'📷 {title(n)} · жду {total} фото без подписи. Можно частями. После сохранения фото увидят игроки.',[],f'photos {n} {total}')
 if op=='rollback':
  row=q('select body from undo522 where uid=?',(i,)).fetchone()
  if not row:return out('Уже отменено.')
  records=json.loads(row[0])
  if any(existing.get(k)!=v for k,old,v in records):return out('Привязки изменились. Откат отменён.')
  for k,old,v in records:
   if old is None:q('delete from gallery511 where k=?',(k,))
   else:q('update gallery511 set photo=? where k=?',(old,k))
  q('delete from undo522 where uid=?',(i,));return out('Последняя партия отменена.',[[B('К загрузке','home')]])
 if op=='home':
  last=q('select cmd from vk_last where uid=?',(i,)).fetchone()
  draft=q('select body from drafts522 where uid=?',(i,)).fetchone()
  if draft and last and last[0]=='@cars checked':
   start,items=json.loads(draft[0]);return out(f'Есть несохранённая партия №{start}–{start+len(items)-1}.',[[B('Продолжить сверку','review')],[B('Сбросить черновик','cancel')]])
 if op in ('home'  ,'cancel','list','start','next'):
  clear();missing=[j for j in range(1,151) if keys[j-1] not in existing]
  if op=='list':return out('Нет фото: '+(', '.join(map(str,missing)) or 'все на месте'),[[B('К загрузке','home')]])
  if op=='next':return ask(int(w[1]))
  if op=='start':return out('Номер первой модели · 1–150',[],'number')
  return out(f'🚘 Фото машин · {len(existing)}/150',[[B('Загрузить фото','start'),B('Пропуски','list')]]+([[B('С №'+str(missing[0]),'next '+str(missing[0]))]] if missing else []))
 if op=='number':
  if not re.fullmatch('[0-9]{1,3}',raw.strip()) or not 1<=int(raw)<=150:return out('Нужен номер от 1 до 150.',[],'number')
  return ask(int(raw))
 if op=='photos':
  n=int(w[1]);photos=[];a=incoming.get()
  if len(w)!=3:return ask(n)
  total=int(w[2]);row=q('select body from drafts522 where uid=?',(i,)).fetchone()
  if row:
   start,photos=json.loads(row[0])
   if start!=n or len(photos)>=total:clear();return ask(n)
  before=len(photos)
  def wait(msg):return out(f'{msg}\nПринято {before}/{total}. Жду с №{n+before}.',[[B('Начать заново',f'count {n} {total}')]],f'photos {n} {total}')
  if raw.strip() or not 1<=len(a)<=total-before:return wait('Сообщение не принято. Проверь количество фото и подпись.')
  for obj in a:
   p=obj.get('photo') or {};v=g.parse(str(p.get('owner_id'))+'_'+str(p.get('id')))
   if obj.get('type')!='photo' or not v or v in photos:return wait('Нужны разные фотографии, не документы. Повтори отправку.')
   suffix=p.get('access_key') or ''
   if suffix and not re.fullmatch(r'[A-Za-z0-9_-]{1,256}',suffix):return wait('Неизвестный формат фото ВК. Пришли фото заново.')
   if any(z.split('_',2)[:2]==v.split('_') for z in photos):return wait('Повтор фото. Отправь партию заново.')
   photos.append(v+('_'+suffix if suffix else ''))
  mark(0);save()
  if len(photos)<total:
   before=len(photos);return wait('Партия неполная. В галерею не записано. Дождись остальных или дошли недостающие фото.')
 else:
  row=q('select body from drafts522 where uid=?',(i,)).fetchone()
  if not row:return out('Нет активной партии. Начни заново.',[[B('Загрузить фото','start')]])
  n,photos=json.loads(row[0])
 if op=='missing':return out('Не сохранено. Попробуй отправить оригинал из галереи телефона, не пересылкой. Если снова нет фото — используй ссылку на фото из открытого альбома.',[[B('Повторить','next '+str(n))]])
 size=len(photos)
 def label(j):return ('✓ ' if mask & (1<<j) else '')+title(n+j)
 def choose(text,act,skip=-1):
  keys2=[B(label(j)[:36],act+' '+str(j)) for j in range(size) if j!=skip]
  return out(text,[keys2[k:k+2] for k in range(0,len(keys2),2)]+[[B('К сверке','review')]])
 if op=='edit':return choose('Какое фото заменить?','fix')
 if op=='swap':return choose('Выбери первую машину','other')
 if op in ('other','exchange','fix','one','mark','view'):
  j=int(w[1])
  if not 0<=j<size:return out('Открой сверку заново.',[[B('Сверка','review')]])
  if op=='other':return choose('Поменять '+title(n+j)+' с…','exchange '+str(j),j)
  if op=='exchange':
   k=int(w[2]);photos[j],photos[k]=photos[k],photos[j];mark(mask & ~((1<<j)|(1<<k)));save()
  if op in ('fix','one'):
   def request(msg):return out(title(n+j)+'\n'+msg,[[B('Без изменений','review')]],'one '+str(j))
   if op=='fix':return request('Пришли одно новое фото без подписи.')
   a=incoming.get()
   if raw.strip() or len(a)!=1 or a[0].get('type')!='photo':return request('Нужно ровно одно фото без подписи.')
   p=a[0].get('photo') or {};v=g.parse(str(p.get('owner_id'))+'_'+str(p.get('id')));suffix=p.get('access_key') or ''
   if not v or (suffix and not re.fullmatch(r'[A-Za-z0-9_-]{1,256}',suffix)):return request('Не удалось прочитать фото. Пришли другое.')
   if any(k!=j and z.split('_',2)[:2]==v.split('_') for k,z in enumerate(photos)):return request('Это фото уже в партии. Используй обмен или пришли другое.')
   photos[j]=v+('_'+suffix if suffix else '');mark(mask & ~(1<<j));save();op='view'
  if op=='mark':
   mark(mask|(1<<j));save();left=[k%size for k in range(j+1,j+size+1) if not mask&(1<<(k%size))]
   if left:j=left[0];op='view'
 if op=='reverse':photos.reverse();mark(0);save()
 pairs=list(zip(keys[n-1:],photos));end=n+len(photos);changes=[k for k,v in pairs if k in existing and existing[k]!=v]
 if op=='replace':return out(f'Заменить {len(changes)} и добавить новые?',[[B('Подтвердить','apply'),B('Назад','review')]])
 if op in ('new','apply'):
  targets=[(k,v) for k,v in pairs if k not in existing or op=='apply' and existing[k]!=v]
  q('create table if not exists undo522(uid integer primary key,body text)')
  if targets:q('insert or replace into undo522 values(?,?)',(i,json.dumps([(k,existing.get(k),v) for k,v in targets])))
  c.executemany('insert or replace into gallery511 values(?,?)',targets)
  if targets:show.set(targets[0][1])
  clear();return out(f'Записано: {len(targets)} · пропущено: {len(pairs)-len(targets)}',([[B('Далее с №'+str(end),'next '+str(end))]] if end<=150 else [])+[[B('К загрузке','home')]]+([[B('Откатить партию','rollback')]] if targets else []))
 if op=='view':
  show.set(photos[j]);nav=([B('Назад','view '+str(j-1))] if j else [])+([B('Вперёд','view '+str(j+1))] if j+1<size else [])
  return out(label(j)+f' · {j+1}/{size}',([nav] if nav else [])+[[B('Заменить','fix '+str(j)),B('Верно','mark '+str(j))],[B('Сверка','review')]])
 rows=[[B('По одной','view 0'),B('Заменить фото','edit')]]
 if size>1:rows.append([B('Поменять местами','swap'),B('Обратный порядок','reverse')])
 if op!='checked':
  show.set(','.join(photos));return out(f'Сверка · отмечено {bin(mask).count("1")}/{size}\n'+'\n'.join(label(k) for k in range(size))+'\nВсе фото видны и на своих местах?',rows+[[B('Всё верно','checked'),B('Нет фото','missing')]])
 save()
 rows=[[B('К сверке','review')]]
 rows.append([B('Только новые','new')]+([B('С заменой','replace')] if changes else []))
 return out(f'Сверка · {len(photos)} фото · 15 мин.\n'+'\n'.join(('↻ ' if k in changes else '= ' if k in existing else '+ ')+title(n+j) for j,(k,v) in enumerate(pairs))+'\nПроверь порядок перед сохранением.',rows)

def full524(c,api,m,i):
 a=m.get('attachments') or []
 if not g.owner(i) or (m.get('text') or '').strip():return a
 row=c.execute('select state from vk_controls where uid=?',(i,)).fetchone()
 if not row or not (json.loads(row[0]).get('prompt') or '').startswith(('@cars photos ','@cars one ','@winterart input ')):return a
 cm=m.get('conversation_message_id')
 if not cm or len(a)>=10:return a
 try:
  x=api('messages.getByConversationMessageId',peer_id=i,conversation_message_ids=str(cm),_timeout=4)['items'][0]
  if x.get('from_id')!=i or x.get('peer_id')!=i or x.get('conversation_message_id')!=cm:return a
  b=x.get('attachments') or []
  if len(b)>len(a):return b
  if len(b)==len(a):
   for old,full in zip(a,b):
    u=old.get('photo') or {};v=full.get('photo') or {}
    if u.get('id') and (u.get('owner_id'),u.get('id'))==(v.get('owner_id'),v.get('id')) and not u.get('access_key') and v.get('access_key'):u['access_key']=v['access_key']
 except Exception:pass
 return a
