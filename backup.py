"""Offline paired SQLite backup; stop writers first. No secret is copied."""
import argparse, hashlib, json, sqlite3
from pathlib import Path

def backup(runtime,security,dest):
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);manifest={}
 for source,name in [(runtime,'runtime.db'),(security,'security.db')]:
  source=Path(source).resolve();target=dest/name
  with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(target) as dst:
   src.backup(dst)
   if dst.execute('pragma integrity_check').fetchone()[0]!='ok':raise ValueError('integrity check failed')
  manifest[name]=hashlib.sha256(target.read_bytes()).hexdigest()
 (dest/'manifest.json').write_text(json.dumps(manifest,indent=2));return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runtime');p.add_argument('security');p.add_argument('destination');a=p.parse_args();print(backup(a.runtime,a.security,a.destination))
