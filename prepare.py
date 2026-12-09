"""Verify the exact upstream snapshots and extract the BSDS500 images without running archive contents."""
from pathlib import Path
from hashlib import sha1,sha256
import json,csv,tarfile,zipfile
D=Path('upstream')
def rows(n):
 with (D/n).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def verifycode():
 for f in Path('.').glob('tree-*.json'):
  for r in json.loads(f.read_text())['tree']:
   p=D/r['path']
   if not p.is_file():continue
   b=p.read_bytes()
   assert sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['sha'],p
 for p in D.glob('*.zip'):
  with zipfile.ZipFile(p) as z:
   for n in z.namelist():
    if n.endswith('.py'):assert z.read(n)==(D/p.stem/Path(n).name).read_bytes()
def prepare():
 verifycode()
 tg=Path('BSR_bsds500.tgz');assert tg.stat().st_size==70763455
 inv={a['relative_path'].replace(chr(92),'/'):a for a in rows('image_inventory.csv')}
 val={a['filename']:a for a in rows('dataset_manifest.csv') if a['split']=='validation' and a['dataset']=='BSDS500'}
 out=[]
 with tarfile.open(tg,'r:gz') as t:
  for m in t:
   p=Path(m.name)
   if not m.isfile() or p.parent.as_posix() not in ['BSR/BSDS500/data/images/'+s for s in ['val','train','test']] or p.suffix!='.jpg':continue
   data=t.extractfile(m).read()
   h=sha256(data).hexdigest();assert h==inv[p.as_posix()]['sha256'],p
   if p.parent.name=='val':
    assert h==val[p.name]['sha256']
    dest=Path('data/val')/p.name;dest.parent.mkdir(exist_ok=True,parents=True);dest.write_bytes(data)
   out.append([p.parent.name,p.name,h,len(data)])
 assert [sum(a[0]==s for a in out) for s in ['train','val','test']]==[200,100,200]
 with open('verified_images.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['split','filename','sha256','bytes']);w.writerows(sorted(out))
 print('All 500 file hashes verified, 100 validation files extracted. Archive SHA256',sha256(tg.read_bytes()).hexdigest())
if __name__=='__main__':prepare()
