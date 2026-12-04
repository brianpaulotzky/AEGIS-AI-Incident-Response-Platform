"""Local single-worker security layer. Keys supplied externally, never bundled."""
import os, re, sqlite3, secrets, hashlib, hmac, json, time
from pathlib import Path
import jwt
from fastapi import HTTPException
ROLES={'admin','investigator','analyst','auditor'}
def key():
 k=os.environ.get('AEGIS_SECRET','')
 if len(k)<32: raise HTTPException(503,'Configure AEGIS_SECRET (at least 32 characters)')
 return k

def connect(path):
 key(); Path(path).parent.mkdir(parents=True,exist_ok=True)
 db=sqlite3.connect(path);db.row_factory=sqlite3.Row
 db.executescript('''CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, role TEXT NOT NULL, salt TEXT NOT NULL, password TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1); CREATE TABLE IF NOT EXISTS security_audit(id INTEGER PRIMARY KEY, payload TEXT NOT NULL, mac TEXT NOT NULL);''')
 return db

def digest(password,salt):return hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
def create(db,name,password,role):
 if not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}',name) or name=='system' or role not in ROLES or not 12<=len(password)<=256:raise HTTPException(422,'Invalid username, role or password length')
 salt=secrets.token_hex(16)
 try:db.execute('INSERT INTO users(name,role,salt,password) VALUES(?,?,?,?)',(name,role,salt,digest(password,salt)))
 except sqlite3.IntegrityError:raise HTTPException(409,'User exists')
def login(db,name,password):
 r=db.execute('SELECT * FROM users WHERE name=?',(name,)).fetchone()
 if len(password)>256:raise HTTPException(401,'Invalid credentials')
 computed=digest(password,r['salt'] if r else '00'*16)
 if not r or not hmac.compare_digest(computed,r['password']) or not r['active']:raise HTTPException(401,'Invalid credentials')
 now=int(time.time());return jwt.encode({'sub':name,'iat':now,'exp':now+1800,'iss':'aegis','aud':'aegis-api','jti':secrets.token_hex(16)},key(),algorithm='HS256')
def identity(db,header):
 try:
  scheme,token=header.split(' ',1)
  if scheme.lower()!='bearer':raise ValueError()
  claims=jwt.decode(token,key(),algorithms=['HS256'],issuer='aegis',audience='aegis-api',options={'require':['sub','exp','iat','jti']})
 except (ValueError,jwt.InvalidTokenError):raise HTTPException(401,'Valid bearer token required')
 r=db.execute('SELECT name,role,active FROM users WHERE name=?',(claims['sub'],)).fetchone()
 if not r or not r['active']:raise HTTPException(401,'Inactive identity')
 return dict(r)
def mac(prev,payload):return hmac.new(key().encode(),(prev+'\n'+payload).encode(),hashlib.sha256).hexdigest()
def append(db,actor,action,detail):
 db.execute('BEGIN IMMEDIATE')
 r=db.execute('SELECT id,mac FROM security_audit ORDER BY id DESC LIMIT 1').fetchone();i=r['id']+1 if r else 1;prev=r['mac'] if r else '0'*64
 payload=json.dumps({'id':i,'at':time.time(),'actor':actor,'action':action,'detail':detail},sort_keys=True,separators=(',',':'))
 db.execute('INSERT INTO security_audit VALUES(?,?,?)',(i,payload,mac(prev,payload)));db.commit()
def verify(db):
 prev='0'*64;n=0
 for r in db.execute('SELECT * FROM security_audit ORDER BY id'):
  n+=1
  if r['id']!=n or not hmac.compare_digest(r['mac'],mac(prev,r['payload'])):return {'valid':False,'first_invalid':r['id']}
  prev=r['mac']
 return {'valid':True,'entries':n,'head':prev}
