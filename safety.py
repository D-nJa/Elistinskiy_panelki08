from pathlib import Path
import os,sqlite3,time,logging,threading,datetime
root=Path(__file__).resolve().parent
def files():return sorted((root/'backups').glob('auto-*.db'),key=lambda p:p.stat().st_mtime)
def latest():return max((p.stat().st_mtime for p in files()),default=0)
def snapshot(db,kind='manual'):
 folder=root/'backups';folder.mkdir(exist_ok=True);dst=folder/(kind+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.db');tmp=dst.with_suffix('.partial')
 a=sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True);b=sqlite3.connect(tmp)
 try:
  a.backup(b,pages=256)
  if b.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise RuntimeError('Копия не прошла проверку')
 finally:a.close();b.close()
 tmp.replace(dst)
 if kind=='auto':
  for p in files()[:-12]:p.unlink()
 return dst
def background(db):
 def run():
  while True:
   try:
    if time.time()-latest()>=21600:snapshot(db,'auto')
   except Exception:logging.exception('Сбой автокопии')
   time.sleep(60)
 threading.Thread(target=run,daemon=True).start()
