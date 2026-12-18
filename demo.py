import bot,time
bot.DB=':memory:'
c=bot.connect();i=1;t=int(time.time())
print('Элистинские панельки • Демо без VK. Команды: город, профиль, игрок 2, время 60 (секунды), стоп. Прогресс временный.')
while True:
 s=input(f'#{i}> ').strip().lower()
 if s=='стоп':break
 if s.startswith(('игрок ','время ')) and s.split()[-1].isdigit() and len(s)<16:
  if s.startswith('игрок'):i=int(s.split()[-1])
  else:t+=int(s.split()[-1])
  continue
 with c:print(bot.game(c,i,s,t))
