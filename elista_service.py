# Termux • Elіsta background manager. No bot database or configuration changes.
import os,sys,shutil,time,signal,fcntl,subprocess as sp,shlex,tempfile
from pathlib import Path
root=(Path.home()/'elista37').resolve()
if not all((root/x).is_file() for x in ('bot.py','start.sh','city.db')):sys.exit('Не найдена установленная игра в ~/elista37')
os.chdir(root);os.umask(0o077)
paused=root/'.bg-paused';manager=root/'elista_service.py';session='elista-managed';app=root/'.instance';worker=root/'.bg-supervisor'
def acquire(path):
 f=path.open('a')
 try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);return f
 except BlockingIOError:f.close();return None
def busy(path):
 f=acquire(path)
 if f is None:return True
 f.close();return False
def tm(*args):return sp.run(['tmux',*args],text=True,stdout=sp.PIPE,stderr=sp.PIPE)
def wake(on):
 exe=shutil.which('termux-wake-lock' if on else 'termux-wake-unlock')
 if exe:sp.run([exe],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
def wait_for(fn,seconds):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  if fn():return True
  time.sleep(.2)
 return fn()
def halt(p):
 if p.poll() is not None:return
 for sig in [signal.SIGINT,signal.SIGTERM]:
  try:os.killpg(p.pid,sig)
  except ProcessLookupError:return
  try:p.wait(timeout=4);return
  except sp.TimeoutExpired:pass
 print('Процесс не завершился. Проверь status.',flush=True)
def run():
 guard=acquire(worker)
 if guard is None or paused.exists() or busy(app):return
 def stop_signal(*_):paused.touch()
 for sig in [signal.SIGINT,signal.SIGTERM,signal.SIGHUP]:signal.signal(sig,stop_signal)
 while not paused.exists():
  if busy(app) or not (root/'city.db').stat().st_size:return
  p=sp.Popen(['bash','start.sh'],stdin=sp.DEVNULL,start_new_session=True)
  try:
   while p.poll() is None and not paused.exists():time.sleep(.3)
  finally:halt(p)
  if paused.exists():return
  print('Повторный запуск через 15 секунд.',flush=True)
  if wait_for(paused.exists,15):return

def legacy():
 # Only previously distributed dedicated single-pane background launchers.
 for name in ('elista-bg','elista-auto'):
  out=tm('list-panes','-a','-F','#{session_name}|#{pane_id}|#{pane_current_path}|#{pane_start_command}').stdout.splitlines()
  panes=[x.split('|',3) for x in out if x.startswith(name+'|')]
  if not panes:continue
  expected='background.sh' if name=='elista-bg' else 'auto.sh'
  if len(panes)!=1 or len(panes[0])!=4:sys.exit('Несколько окон в '+name+'. Останови старый запуск вручную.')
  _,pane,cwd,cmd=panes[0]
  if expected not in cmd or ' run' not in cmd or (str(root) not in cmd and '$HOME/elista37/' not in cmd and Path(cwd).resolve()!=root):sys.exit('Сессия '+name+' не опознана. Чужие процессы не остановлены.')
  if name=='elista-auto':(root/'.auto-paused').touch()
  tm('send-keys','-t',pane,'C-c');time.sleep(.6)
  if tm('has-session','-t','='+name).returncode==0:tm('kill-pane','-t',pane)

def is_game(d):
 try:
  if (d/'cwd').resolve(strict=True)!=root:return False
  a=(d/'cmdline').read_bytes().split(b'\0')
  if not Path(os.fsdecode(a[0])).name.startswith('python') or os.fsdecode(a[1]) not in ('bot.py','./bot.py',str(root/'bot.py')):return False
  for f in (d/'fd').iterdir():
   try:
    if f.samefile(app):return True
   except OSError:pass
 except (OSError,IndexError):pass
 return False

def stop():
 paused.touch()
 legacy()
 if not wait_for(lambda:not busy(worker),11):sys.exit('Фоновый процесс не завершился. Не устанавливай обновление.')
 if not wait_for(lambda:not busy(app),2):
  found=[p for p in Path('/proc').glob('[0-9]*') if is_game(p)]
  if len(found)==1 and is_game(found[0]):
   print('Обнаружен отдельный bot.py из ~/elista37, PID',found[0].name)
   try:os.kill(int(found[0].name),signal.SIGINT)
   except ProcessLookupError:pass
   if not wait_for(lambda:not busy(app),4) and is_game(found[0]):
    try:os.kill(int(found[0].name),signal.SIGTERM)
    except ProcessLookupError:pass
  if not wait_for(lambda:not busy(app),6):sys.exit('Блокировка .instance занята. Останови ручной запуск Ctrl+C в его окне. Не удаляй .instance. Если окно потеряно — перезагрузи телефон и повтори остановку.')
 time.sleep(1)
 if busy(app) or busy(worker):sys.exit('Обнаружен повторный запуск. Обновление пока не запускай.')
 wake(False);print('Бот остановлен. Блокировка .instance свободна. Можно обновлять.')

def start():
 if busy(worker) or busy(app):sys.exit('Бот или фоновый процесс уже запущен. Проверь status.')
 if not (Path.home()/'.config/elista-vk/settings').is_file() or 'elista-vk' not in (root/'start.sh').read_text():sys.exit('Отсутствует настроенный запуск с сохранёнными параметрами.')
 if tm('has-session','-t','='+session).returncode==0:sys.exit('Сессия ещё завершается. Повтори через пару секунд.')
 paused.unlink(missing_ok=True)
 cmd='exec '+shlex.join([sys.executable,str(manager),'run'])
 res=tm('new-session','-d','-s',session,'-c',str(root),cmd)
 if res.returncode:sys.exit('Ошибка tmux: '+res.stderr.strip())
 wake(True)
 if wait_for(lambda:busy(worker) and busy(app),8):print('Процесс бота запущен. Соединение с VK проверь через botstatus.')
 else:sys.exit('Запуск пока не подтверждён. Проверь botstatus.')

def status():
 print('Бот (.instance):','занято' if busy(app) else 'свободно')
 print('Диспетчер:','работает' if busy(worker) else 'не работает')
 print('Автоперезапуск:','приостановлен' if paused.exists() else 'разрешён')
 lines=tm('capture-pane','-pt',session,'-S','-30').stdout.splitlines()
 for line in [x for x in lines if x.strip()][-6:]:print(line)

def replace(path,data):
 with tempfile.NamedTemporaryFile(dir=root,delete=False) as f:
  f.write(data);os.chmod(f.name,0o700)
 os.replace(f.name,path)
def install():
 stop()
 bg=root/'background.sh';old=root/'background.before-stopfix.sh'
 if bg.exists() and not old.exists():shutil.copy2(bg,old)
 replace(manager,Path(__file__).read_bytes())
 replace(bg,b'#!/data/data/com.termux/files/usr/bin/bash\nexec python "$HOME/elista37/elista_service.py" "${1:-start}"\n')
 print('Управление обновлено. Бот оставлен выключенным.')
if not shutil.which('tmux'):sys.exit('Нужен tmux: pkg install tmux')
action=sys.argv[1] if len(sys.argv)>1 else ('install' if Path(__file__).resolve()!=manager else 'status')
if action=='run':run()
else:
 control=acquire(root/'.bg-control')
 if control is None:sys.exit('Другая команда ещё выполняется.')
 if action=='install':install()
 elif action=='stop':stop()
 elif action=='status':status()
 elif action=='start':start()
 else:sys.exit('start | stop | status')
