import re,os
import gallery511 as g
def parse(raw,tag):
 w=raw.split();pairs=[]
 if w and w[0].lower()=='авто':
  if len(w)<3 or not re.fullmatch('[0-9]{1,3}',w[1]):raise ValueError('Пример: авто 1 457244095 457244094')
  n=int(w[1]);gid=os.getenv('VK_GROUP_ID','').lstrip('-')
  if not gid.isdigit() or not int(gid):raise ValueError('Нет номера сообщества. Используй метки и ссылки.')
  if n<1 or n+len(w)-3>150:raise ValueError('Нужны номера моделей от 1 до 150.')
  for j,v in enumerate(w[2:]):
   if not re.fullmatch('[0-9]{8,15}',v):raise ValueError(f'car{n+j}: проверь ID фото (8–15 цифр).')
   pairs.append(('car'+str(n+j),f'photo-{gid}_{v}'))
 else:
  buf=[]
  for tok in w:
   v=g.parse(tok.lower())
   if not v:buf.append(tok);continue
   label=' '.join(buf);buf=[];k=tag(label)
   if not k:raise ValueError('Проверь метку или ссылку в записи '+str(len(pairs)+1)+': '+label[:45])
   if len(v.split('_')[-1])<8:raise ValueError(k+': короткий ID фото. Проверь последние цифры.')
   pairs.append((k,v))
  if buf or not pairs:raise ValueError('Нет корректной ссылки после метки: '+' '.join(buf)[:45])
 return pairs
