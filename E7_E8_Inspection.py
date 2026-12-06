import os, sys, csv, json, re, zipfile, hashlib, shutil, subprocess, datetime, platform
from pathlib import Path
ROOT=Path(r'D:\48\481\New Papers\BDA_To_HHO_paper\Experiments')
BASE=ROOT/'Revision_Experiments'/'E7_E8_Audit'
STAMP=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
OUT=BASE/STAMP
MAX_FILE=30*1024**2
MAX_TOTAL=400*1024**2
SKIP={'__pycache__','.git','.venv','venv','node_modules','.pytest_cache','.idea'}
CODE={'.py','.m','.ps1','.ipynb','.toml','.yaml','.yml','.ini','.cfg'}
DATA={'.csv','.tsv','.json','.jsonl','.xlsx','.txt','.md','.npz','.npy','.pkl','.parquet','.mat','.h5'}
PAT=re.compile(r'e4_|e7_|e8_|pareto|multi.?objective|archive|confirmation|calibration|fitness|adapter|seed|manifest|dataset.audit|nsga|moea|rvea|hypervolume|epsilon|igd|reference.set|normaliz|runtime|convergence|group[23]|requirements|environment',re.I)
errors=[]; inventory=[]; recovered=[]; members=[]; total=0

def writecsv(name, rows, fields):
    with (OUT/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(rows)

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def save(src, rel, size, reader=None):
    global total
    if size>MAX_FILE or total+size>MAX_TOTAL:
        recovered.append(dict(source=src,destination='',bytes=size,status='size_limit',sha256='')); return
    dst=OUT/'Evidence'/rel
    try:
        dst.parent.mkdir(parents=True,exist_ok=True)
        if reader is None: shutil.copy2(src,dst)
        else:
            with reader() as f, dst.open('wb') as g: shutil.copyfileobj(f,g)
        total+=dst.stat().st_size
        recovered.append(dict(source=str(src),destination=str(dst.relative_to(OUT)),bytes=dst.stat().st_size,status='copied',sha256=digest(dst)))
    except Exception as e: errors.append({'path':str(src),'error':str(e)})

def selected(name):
    p=Path(name); ext=p.suffix.lower()
    return ext in CODE or (ext in DATA and bool(PAT.search(name)))

def walk_error(e): errors.append({'path':str(getattr(e,'filename','')),'error':str(e)})

def cmd(args):
    try:
        r=subprocess.run(args,capture_output=True,text=True,errors='replace',timeout=60)
        return {'command':args,'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    except Exception as e: return {'command':args,'error':str(e)}

def main():
    if not ROOT.is_dir(): raise SystemExit('Experiments folder not found: '+str(ROOT))
    OUT.mkdir(parents=True,exist_ok=False)
    print('Inspecting:',ROOT,flush=True)
    for folder, dirs, files in os.walk(ROOT,followlinks=False,onerror=walk_error):
        dirs[:]=sorted(d for d in dirs if d.lower() not in SKIP and d.lower()!='revision_experiments' and not (Path(folder)/d).is_symlink())
        for name in sorted(files):
            p=Path(folder)/name; rel=p.relative_to(ROOT)
            try:
                if p.is_symlink(): continue
                st=p.stat(); ext=p.suffix.lower(); hit=selected(str(rel))
                inventory.append(dict(path=str(rel),bytes=st.st_size,extension=ext,modified=datetime.datetime.fromtimestamp(st.st_mtime).isoformat(),selected=hit))
                if hit: save(p,Path('Files')/rel,st.st_size)
                if ext=='.zip':
                    with zipfile.ZipFile(p) as z:
                        for m in z.infolist():
                            if m.is_dir(): continue
                            parts=m.filename.replace('\\','/').split('/')
                            safe=all(x not in ('','..','.') and ':' not in x for x in parts)
                            hit2=safe and selected('/'.join(parts))
                            members.append(dict(archive=str(rel),member=m.filename,bytes=m.file_size,selected=hit2))
                            if hit2: save(str(rel)+'::'+m.filename,Path('ZIP')/rel/Path(*parts),m.file_size,lambda m=m:z.open(m))
                if len(inventory)%500==0: print('Files inspected:',len(inventory),flush=True)
            except Exception as e: errors.append({'path':str(rel),'error':str(e)})
    writecsv('Inventory.csv',inventory,['path','bytes','extension','modified','selected'])
    writecsv('ZIP_Members.csv',members,['archive','member','bytes','selected'])
    writecsv('Recovered_Evidence.csv',recovered,['source','destination','bytes','status','sha256'])
    writecsv('Errors.csv',errors,['path','error'])
    env={'python':sys.executable,'version':sys.version,'platform':platform.platform(),'cpu_count':os.cpu_count(),'commands':[cmd(['where.exe','python']),cmd(['py','-0p']),cmd([sys.executable,'-m','pip','list','--format=json'])]}
    (OUT/'Environment.json').write_text(json.dumps(env,indent=2),encoding='utf-8')
    # Inspect other registered interpreters without installing anything.
    interpreters=re.findall(r'(?im)([A-Z]:\\[^\r\n]*?python(?:w)?\.exe)',env['commands'][1].get('stdout',''))
    for exe in sorted(set(interpreters)):
        if exe.lower()!=sys.executable.lower(): env['commands'].append(cmd([exe,'-m','pip','list','--format=json']))
    (OUT/'Environment.json').write_text(json.dumps(env,indent=2),encoding='utf-8')
    summary={'root':str(ROOT),'files':len(inventory),'zip_members':len(members),'copied':sum(r['status']=='copied' for r in recovered),'size_limited':sum(r['status']=='size_limit' for r in recovered),'copied_bytes':total,'errors':len(errors),'unsupported_archives':[r['path'] for r in inventory if r['extension'] in {'.rar','.7z'}]}
    (OUT/'Summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    archive=shutil.make_archive(str(OUT),'zip',root_dir=OUT)
    print(json.dumps(summary,indent=2)); print('UPLOAD THIS ZIP:',archive,flush=True)
if __name__=='__main__': main()
