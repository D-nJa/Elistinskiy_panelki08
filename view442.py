import json,re,time
# Профиль и сообщество идут без картинки: фото игрока показывает аватарка сверху.
scenes={'city':'@art on|графика|элиста|город|карта|@zone go 15|@live home|@live hall|@live top|@live votes 0|администрация|меню','service':'автосалон|гараж|транспорт|сервис|сто','apartment':'жизнь|квартира|недвижимость|@flat home|мой дом'}
scene={x:k for k,v in scenes.items() for x in v.split('|')}
pattern=re.compile(r'(?m)(?:^|(?<=Вчера: )|(?<=Мэр: )|(?<=голос за )|(?<=Продавец: )|(?<=Владелец: )|(?<=Арендатор: )|(?<= · ))#(\d{1,10})\b')
def render(c,api,cache,i,cmd,text,board):
 if not board or not cmd.startswith(('@live ','@bz ','@flat ','@street ','@box ','@dash ','заявки','@sim ')) or '#' not in text+board:return text,board
 grid=json.loads(board);acts=[b['action'] for row in grid['buttons'] for b in row];nums={int(m[1]) for s in [text]+[a['label'] for a in acts] for m in pattern.finditer(s)}
 if not nums or len(nums)>50:return text,board
 ids=dict(c.execute('SELECT uid,num FROM residents WHERE num IN ('+','.join('?'*len(nums))+')',tuple(nums)));now=time.monotonic();need=[j for j in ids if cache.get(j,(0,''))[0]<=now];found={}
 if need:
  try:
   for u in api('users.get',user_ids=','.join(map(str,need)),lang=0):
    if u['id'] in ids and not u.get('deactivated'):found[u['id']]=' '.join((u['first_name']+' '+u['last_name']).split())[:48]
  except Exception:pass
  for j in need:
   if len(cache)>=5000:cache.pop(next(iter(cache)))
   cache[j]=(now+(1200 if j in found else 60),found.get(j) or cache.get(j,(0,''))[1])
 names={n:re.sub(r'[\[\]|@*]','',cache.get(j,(0,''))[1]).strip() for j,n in ids.items()}
 def sub(m):return names.get(int(m[1])) or m[0]
 state=json.loads(c.execute('SELECT state FROM vk_controls WHERE uid=?',(i,)).fetchone()[0]);changed=False;seen=set()
 for a in acts:
  old=a['label'];new=pattern.sub(sub,old)[:38];key=json.loads(a['payload'])['ui'];entry=state['buttons'].get(key)
  if new!=old and entry and entry[0] in (old.lower(),new.lower()):
   if new.lower() in seen:new=new[:24]+' '+old.split()[0]
   a['label']=new;entry[0]=new.lower();changed=True
  seen.add(new.lower())
 if changed:
  board=json.dumps(grid,ensure_ascii=False,separators=(',',':'))
  with c:
   c.execute('UPDATE vk_controls SET state=? WHERE uid=?',(json.dumps(state,ensure_ascii=False),i))
 return pattern.sub(sub,text),board

# album444
scene.update({'банк': 'bank', 'вклады': 'bank', '@bank home': 'bank', 'работа': 'work', 'карьера': 'work', 'профессии': 'work', 'больница': 'hospital', 'магазин': 'shop'})

# album445
scene.update({'@zone go 14': 'steppe', 'идти 14': 'steppe', 'степь': 'steppe', 'ферма': 'farm', '@zone farm': 'farm', 'администрация': 'hall', '@live hall': 'hall', 'предприятия': 'business', '@zone biz 0': 'business', '@zone biz 1': 'business', 'мои фирмы': 'business'})

# album446
scene.update({'автосалон': 'dealer', 'лада': 'dealer', 'сервис': 'garage', 'сто': 'garage', 'организация': 'crew', 'бригада': 'crew', 'банда': 'crew', 'банды': 'crew', 'улицы': 'streets', '@street home': 'streets', 'базар': 'market', 'базар 08': 'market', 'барахолка': 'market', '@bz home': 'market'})

# album447
scene.update({'топ': 'ratings', '@live top': 'ratings', 'семьи': 'ratings', 'рейтинг авто': 'ratings', 'телефон': 'phone', 'телефоны': 'phone', '@sim home': 'phone', 'экономика': 'money', 'деньги': 'money', 'финансы': 'money', 'настройки': 'settings', 'кнопки': 'settings', 'азс': 'fuel', 'заправка': 'fuel', 'продукты': 'shop', 'марки': 'dealer', 'бренды': 'dealer'})
