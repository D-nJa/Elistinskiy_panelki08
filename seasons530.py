import re,time,json,contextvars
import gallery511 as g,winter510
items='money bank business ratings streets fuel male female apartment shop hospital work meet08 dealer privategarage garage tuning449 market steppe farm hall crew phone settings'.split()
titles='Деньги|Банк|Предприятия|Рейтинги|Улицы|АЗС|Мужской профиль|Женский профиль|Жизнь|Магазин|Больница|Работа|Авто|Автосалон|Гараж|СТО|Тюнинг|Базар 08|Степь|Ферма|Администрация|Организации|Телефон|Настройки'.split('|')
routes={x:k for k,cmds in zip(items,['экономика|финансы|деньги','банк|вклады|@bank home','предприятия|мои фирмы|@zone biz 0|@zone biz 1','топ|семьи|@live top|рейтинг авто','улицы|@street home|@city home|тени|тени элисты','азс|@ask азс','male','female','жизнь|недвижимость|квартира|мой дом|@flat home','магазин','больница','карьера|работа|профессии','транспорт|авто','автосалон|@motor cats','гараж','сто|сервис|@ask сто|@motor service','тюнинг|@tune home','базар|базар 08|@bz home','степь|@zone go 14|идти 14','ферма|@zone farm','администрация|@live hall','организация|банда|банды','телефон|телефоны|@sim home','настройки|кнопки']) for x in cmds.split('|') if x not in ('male','female')}
show=contextvars.ContextVar('winter530',default='')
def setup(c):
 with c:
  c.execute('create table if not exists art530(k text primary key,v text not null)');c.execute('create table if not exists draft530(uid integer primary key,n integer,photo text,expires integer)')
def active(c,t):
 mode=(c.execute("select v from art530 where k='mode'").fetchone() or ['auto'])[0]
 return mode=='winter' or mode=='auto' and winter510.active(c,t)
def pick(c,api,i,cmd,text):
 k=routes.get(cmd)
 if cmd.startswith('@brands528 '):k='dealer'
 if cmd=='мои фирмы' and text.strip().split('\n')[0].strip().lstrip('⛽ ' )=='АЗС':k='fuel'
 if not k and cmd!='профиль':return ''
 if not active(c,time.time()):return ''
 if cmd=='профиль':
  import visual
  k=visual.profile448(api,i)
 if not k:return ''
 return (c.execute('select v from art530 where k=?',(k,)).fetchone() or [''])[0]
def ui(c,i,t,route,finish):
 show.set('');q=c.execute
 if not g.owner(i):return finish('Нет доступа.',[['Меню']],'меню')
 import cars522
 B=lambda x,y:(x,'@winterart '+y,'')
 def out(txt,rows,ask=''):return finish(txt,rows+[[B('Сезоны','home'),'Меню']],'art530','@winterart '+ask if ask else '')
 w=route.split();op=w[0];saved=dict(q('select k,v from art530'));missing=[n for n,k in enumerate(items) if not saved.get(k)]
 def clear():q('delete from draft530 where uid=?',(i,))
 if op=='mode' and w[1] in ('auto','winter','normal'):
  q("insert or replace into art530 values('mode',?)",(w[1],));saved['mode']=w[1];op='home'
 if op=='home':
  clear();m={'auto':'По сезону игры','winter':'Всегда зима','normal':'Обычные'}[saved.get('mode','auto')];state='зимние' if active(c,t) else 'обычные'
  rows=([[B('Загрузить №'+str(missing[0]+1),'ask '+str(missing[0]))]] if missing else [])+[[B('Все картинки','list 0'),B('Пропуски','missing')],[B('По сезону','mode auto'),B('Зимние','mode winter'),B('Обычные','mode normal')],[('Галерея','@gallery list 0',''),'Меню']]
  return finish(f'❄ Сезоны · {24-len(missing)}/24\n{m} · сейчас {state}\nТолько оформление разделов. Меню и события — по настройкам игры.',rows,'art530')
 if op=='missing':return out('\n'.join(f'{n+1}. {titles[n]}' for n in missing) or 'Все 24 изображения на месте.',[[B('Все картинки','list 0')]])
 n=int(w[1]);k=items[n];title=f'{n+1:02} · {titles[n]} · {k}.jpg';back=B('К списку','list '+str(n//6*6));ask=B('Заменить' if k in saved else 'Загрузить','ask '+str(n))
 if op=='list':
  clear();a=[B(('✓ ' if items[j] in saved else '')+titles[j],'open '+str(j)) for j in range(n,n+6)];nav=([B('Назад',f'list {n-6}')] if n else [])+([B('Далее',f'list {n+6}')] if n<18 else [])
  return out(f'❄ Зимние картинки · {n//6+1}/4',[a[j:j+2] for j in range(0,6,2)]+[nav])
 if op=='open':
  clear();show.set(saved.get(k,''));return out(title,[[ask,back]])
 if op=='ask':
  clear();return out(title+'\nПришли одну фотографию без подписи. После сохранения она доступна игрокам.',[[back]],'input '+str(n))
 if op=='input':
  a=cars522.incoming.get();p=a[0].get('photo') or {} if len(a)==1 and a[0].get('type')=='photo' else {};v=g.parse(str(p.get('owner_id'))+'_'+str(p.get('id')));key=p.get('access_key') or ''
  if not v or key and not re.fullmatch('[A-Za-z0-9_-]{1,256}',key):return out(title+'\nНужна одна фотография, не файл.',[[back]],route)
  v+=('_'+key if key else '');q('insert or replace into draft530 values(?,?,?,?)',(i,n,v,t+900));show.set(v)
  return out(title+'\nВидишь нужное фото? Сверка · 15 мин.',[[B('Сохранить','save '+str(n)),B('Другое фото','ask '+str(n))],[back]])
 if op=='save':
  row=q('select photo from draft530 where uid=? and n=? and expires>?',(i,n,t)).fetchone()
  if not row:return out('Сверка истекла.',[[ask,back]])
  q('insert or replace into art530 values(?,?)',(k,row[0]));clear();left=[x for x in missing if x!=n]
  return out(f'✓ {title}\nЗагружено {24-len(left)}/24',([[B('Далее · '+titles[left[0]],'ask '+str(left[0]))]] if left else [])+[[back]])
