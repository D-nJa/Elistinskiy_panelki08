import time,sqlite3

def install(c):
 c.executescript('''
 CREATE INDEX IF NOT EXISTS i401_rich ON players(cash DESC,id);
 CREATE INDEX IF NOT EXISTS i401_crew ON life(crew,id);
 CREATE INDEX IF NOT EXISTS i401_zone ON zones(area,score DESC,name);
 CREATE INDEX IF NOT EXISTS i401_daily ON work394(d,n DESC,uid);
 CREATE INDEX IF NOT EXISTS i401_owner ON estate383(owner,id);
 CREATE INDEX IF NOT EXISTS i401_estate ON estate383(mode,id) WHERE mode>0;
 CREATE INDEX IF NOT EXISTS i401_fav ON fav392(ad);
 CREATE INDEX IF NOT EXISTS i401_bids ON bid392(buyer,id);
 CREATE INDEX IF NOT EXISTS i401_story ON hist382(amount DESC) WHERE action IN ('Аукцион','Рынок');
 CREATE INDEX IF NOT EXISTS i401_jail ON jail393(uid,ts);
 CREATE TABLE IF NOT EXISTS response401(uid INTEGER PRIMARY KEY,body TEXT);
 ''');c.execute('PRAGMA optimize')

def quick(c,i,t,cmd):
 # Fall back to the original refresh for first access, timers and access restrictions.
 if cmd=='профиль':return None
 q=c.execute
 r=q('''SELECT *, (SELECT maintenance FROM switches LIMIT 1) AS maint401 FROM players JOIN life USING(id) JOIN residents ON players.id=residents.uid JOIN ledger ON players.id=ledger.uid JOIN member ON players.id=member.id WHERE players.id=?''',(i,)).fetchone()
 if not r or r['maint401'] or r['ban']>t or r['jail']>t or r['car']<100 or r['week']!=(t+270000)//604800 or r['tick'] is None or (t-r['tick']>=60 and r['energy']<100+10*r['home']):return None
 if r['energy']==100+10*r['home'] and t!=r['tick']:q('UPDATE life SET tick=? WHERE id=?',(t,i))
 q('INSERT INTO presence(uid,joined,last,hits) VALUES(?,?,?,1) ON CONFLICT(uid) DO UPDATE SET last=excluded.last,hits=hits+1',(i,t,t))
 c.create_function('clock37',0,lambda:t);c.create_function('reason37',0,lambda:'профиль')
 return r
