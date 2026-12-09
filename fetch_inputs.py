"""Materialize pinned upstream files in a fresh directory. Run from the folder containing this file.
Dependencies are listed in requirements.txt. The dataset is also available from the Berkeley resource page."""
import hashlib,io,urllib.request,zipfile,json
from pathlib import Path
root='https://raw.githubusercontent.com/mahmoudrokaya/BDA-EHHO-Color-Visual-Cryptography/'
def download(url,p,digest):
 p=Path(p);p.parent.mkdir(exist_ok=True,parents=True)
 if not p.exists():
  print('Reading',url,flush=True)
  with urllib.request.urlopen(url,timeout=240) as resp:data=resp.read()
  if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Unexpected SHA-256 from '+url)
  p.write_bytes(data)
 if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Input checksum mismatch for '+str(p))
 return p
def get():
 listing=json.loads(Path('inputs.json').read_text())
 for name,row in listing.items():
  p=download(row['url'],name,row['sha256'])
  if name.startswith('upstream/') and name.endswith('.zip'):
   with zipfile.ZipFile(p) as z:
    for member in z.namelist():
     if member.endswith('.py') and '__pycache__' not in member:
      dest=p.with_suffix('')/Path(member).name
      dest.parent.mkdir(exist_ok=True)
      content=z.read(member)
      if dest.exists() and dest.read_bytes()!=content:raise ValueError('Existing source differs: '+str(dest))
      dest.write_bytes(content)
if __name__=='__main__':get()
