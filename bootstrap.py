import os,getpass
from pathlib import Path
from security import connect,create,append
p=os.environ.get('AEGIS_SECURITY_DB',str(Path(__file__).parent/'security.db'))
with connect(p) as db:
 if db.execute('SELECT 1 FROM users LIMIT 1').fetchone():raise SystemExit('Already initialized; use administrator API')
 name=input('Administrator username: ');password=getpass.getpass('Password (12+ characters): ')
 if password!=getpass.getpass('Confirm: '):raise SystemExit('Passwords differ')
 create(db,name,password,'admin');db.commit();append(db,name,'bootstrap',{})
print('Administrator created')
