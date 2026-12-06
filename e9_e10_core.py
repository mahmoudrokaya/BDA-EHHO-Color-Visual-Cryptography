import os,sys,json,hashlib,argparse,time,zipfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']: os.environ[k]='1'
import numpy as np
import pandas as pd
from scipy.special import erfc,gammaincc,ndtr
from scipy.stats import friedmanchisquare,wilcoxon
ROOT=Path(r'D:\48\481\New Papers\BDA_To_HHO_paper')
def setup(root):
 global exp,out,c,m,s,e,r,VC,load,encode,decode,mo,gen,xor,comp,nd
 exp=Path(root)/'Experiments'; out=Path(root)/'Revision/New_Results/E9_E10/Complete_v1'; out.mkdir(parents=True,exist_ok=True)
 code=exp/'Codes'; sys.dont_write_bytecode=True
 sys.path[:0]=[str(code/x) for x in ['E4_Multiobjective_Comparative_Experiment','Group2_HHO_Progression','Group3_MO_BDA_EHHO','Group1_Common_VC_Core','']]
 import e4_01_common as c,e4_04_pareto_metrics as m,g2_25_run_100image_confirmation as s,e5_01_common as e,e5_05_run_security_robustness as r
 from g3_17_multiobjective_vc_final import MultiObjectiveVCProblemFinal as VC
 from g1_02_rgb_decomposition import load_rgb as load
 from g1_05_vc_solution_encoding import encode_rgb_levels as encode,decode_rgb_solution as decode
 from g3_03_mo_bda_ehho_vc import optimize_mo_bda_ehho_vc as mo
 from g1_03_vc_share_generation import generate_rgb_shares as gen
 from g1_04_vc_reconstruction import xor_reconstruct as xor
 from e4_05_compromise_and_analysis import compromise as comp
 from g3_02_pareto_archive import nondominated_mask as nd
 for mod in [c,m,s,e,r,sys.modules[VC.__module__],sys.modules[mo.__module__]]:
  if not Path(mod.__file__).resolve().is_relative_to(code.resolve()): raise RuntimeError(mod.__file__)
def write(p,d):
 p.parent.mkdir(parents=True,exist_ok=True); t=p.with_suffix('.tmp'); t.write_text(json.dumps(d,allow_nan=False)); t.replace(p)
def read(p): return json.loads(p.read_text())
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(): return pd.read_csv(exp/'Outputs/Manifests/dataset_manifest.csv')
def solutions(): return pd.read_csv(exp/'Outputs/E5_Robustness_Security/e5_solution_table.csv')
def preflight():
 d=manifest(); z=solutions(); assert len(z)==2500 and not z.duplicated(['experiment_id','run_index','algorithm']).any(); assert set(z.algorithm)==set(c.ALL_ALGORITHMS)
 assert len(d[(d.dataset=='BSDS500')&(d.split=='validation')])==100
 write(out/'preflight.json',{'modules':{n:str(v.__file__) for n,v in sys.modules.copy().items() if getattr(v,'__file__',None) and str(v.__file__).startswith(str(exp/'Codes'))},'manifest_sha256':digest(exp/'Outputs/Manifests/dataset_manifest.csv'),'solutions_sha256':digest(exp/'Outputs/E5_Robustness_Security/e5_solution_table.csv')})
def dataset():
 d=manifest(); train=list((exp/'Data/BSR/BSDS500/data/images/train').glob('*.jpg')); assert len(train)==200
 seen=set(); pixel=set()
 def ph(p):
  a=load(p,True); return hashlib.sha256(str(a.shape).encode()+a.tobytes()).hexdigest()
 for p in train: seen.add(digest(p)); pixel.add(ph(p))
 for row in d[d.split=='validation'].itertuples():
  p=exp/'Data'/row.relative_to_data; assert digest(p)==row.sha256; seen.add(digest(p)); pixel.add(ph(p))
 test=d[(d.split=='test')|(d.split=='classical')].copy(); assert len(test[test.split=='test'])==200 and len(test[test.split=='classical'])==14
 records=[]
 for row in test.itertuples():
  p=exp/'Data'/row.relative_to_data; h=digest(p); q=ph(p); assert h==row.sha256
  eligible=h not in seen and q not in pixel; seen.add(h); pixel.add(q)
  records.append(dict(experiment_id=row.experiment_id,dataset=row.dataset,relative_to_data=row.relative_to_data,eligible=eligible,sha256=h,pixel_sha256=q))
 pd.DataFrame(records).to_csv(out/'dataset_audit.csv',index=False)
 if not all(x['eligible'] for x in records): raise RuntimeError('Duplicate detected; review dataset_audit.csv before proceeding')
def path(stage,eid,run): return out/stage/f'{eid}_r{run}.json'
def fields(image,eid,run): return tuple(np.random.default_rng(x).random(image.shape[:2]) for x in np.random.SeedSequence(e.share_seed(eid,run)).spawn(3))
def randomness(a):
 x=np.asarray(a,dtype=np.float64)/255; b=x.ravel(); n=len(b); assert np.all((b==0)|(b==1)); p=b.mean(); H=0 if p in (0,1) else -p*np.log2(p)-(1-p)*np.log2(1-p)
 def cc(u,v):
  u=u.ravel();v=v.ravel(); return None if u.std()==0 or v.std()==0 else float(abs(np.corrcoef(u,v)[0,1]))
 S=2*b-1; tests={}; tests['frequency']=float(erfc(abs(S.sum())/np.sqrt(2*n))) if n>=100 else None
 M=128; N=n//M; tests['block_frequency']=float(gammaincc(N/2,2*M*np.sum((b[:N*M].reshape(N,M).mean(1)-.5)**2))) if N>=1 and n>=100 else None
 tests['runs']=float(erfc(abs(1+np.count_nonzero(np.diff(b))-2*n*p*(1-p))/(2*np.sqrt(2*n)*p*(1-p)))) if n>=100 and 0<p<1 and abs(p-.5)<2/np.sqrt(n) else (0.0 if n>=100 else None)
 def cus(v):
  z=int(np.max(np.abs(np.cumsum(v))));
  if not z:return 1.
  t=np.sqrt(n); k=np.arange(int(np.floor((-n/z+1)/4)),int(np.floor((n/z-1)/4))+1); j=np.arange(int(np.floor((-n/z-3)/4)),int(np.floor((n/z-1)/4))+1)
  return float(np.clip(1-np.sum(ndtr((4*k+1)*z/t)-ndtr((4*k-1)*z/t))+np.sum(ndtr((4*j+3)*z/t)-ndtr((4*j+1)*z/t)),0,1))
 tests['cusum_forward']=cus(S) if n>=100 else None; tests['cusum_reverse']=cus(S[::-1]) if n>=100 else None
 def psi(k):
  v=np.zeros(n,dtype=int)
  for i in range(k):v=2*v+np.roll(b.astype(int),-i)
  return 2**k*np.sum(np.bincount(v,minlength=2**k).astype(float)**2)/n-n
 if n>=128:
  a1,a2,a3=psi(3),psi(2),psi(1); tests['serial_1']=float(gammaincc(2,max(0,a1-a2)/2));tests['serial_2']=float(gammaincc(1,max(0,a1-2*a2+a3)/2))
 else: tests.update(serial_1=None,serial_2=None)
 return dict(entropy=float(H),imbalance=float(abs(p-.5)),horizontal=cc(x[:,:-1],x[:,1:]),vertical=cc(x[:-1,:],x[1:,:]),diagonal=cc(x[:-1,:-1],x[1:,1:]),tests=tests,n=n)
def job(t):
 root,stage,row,run=t; setup(root); eid=row['experiment_id']; p=path(stage,eid,run)
 if p.exists(): return str(p)
 image=load(exp/'Data'/row['relative_to_data'],True); rec=[]
 if stage=='optimization':
  seed=s.seed_from(s.BASE_SEED,eid,run)
  for a in c.ALL_ALGORITHMS:
   start=time.perf_counter()
   if a in c.ALGORITHMS_SO:
    result=s.run_algo(a,s.FrozenVCObjective.from_seed(image,seed),seed); X=[encode(result.best_levels_rgb).tolist()]
   else:
    ms=c.mo_optimization_seed(eid,run); result=mo(VC.from_seed(image,ms),population_size=30,max_iterations=100,max_evaluations=600,seed=ms,archive_size=100,rho_max=.7,rho_min=.3,diversity_threshold=.7,injection_fraction=.3); X=np.asarray(result.archive_bits,int).tolist()
   assert int(result.evaluations)==600; rec.append(dict(algorithm=a,bits=X,evaluations=int(result.evaluations),runtime=time.perf_counter()-start))
 elif stage=='common':
  q=VC.from_seed(image,c.e4_evaluation_seed(eid,run)); raw=read(path('optimization',eid,run)); arrays=[]; bits=[]
  for a in raw:
   X=np.array(a['bits'],dtype=np.uint8); F=np.array([q.evaluate_bits24(x)[0] for x in X]); assert np.isfinite(F).all(); keep=nd(F); arrays.append(F[keep]); bits.append(X[keep])
  P=np.vstack(arrays); lo=P.min(0);hi=P.max(0); R=m.nondominated(m.normalize(P,lo,hi))
  for a,F,X in zip(raw,arrays,bits):
   A=m.normalize(F,lo,hi); i=comp(F,lo,hi); rec.append(dict(algorithm=a['algorithm'],levels=list(decode(X[i])),F=F.tolist(),bits=X.tolist(),hypervolume=m.hv_recursive(A,np.full(4,1.1)),igd=m.igd(A,R),epsilon=m.eps_add(A,R)))
 elif stage in ('robustness','randomness'):
  rf=fields(image,eid,run)
  if stage=='robustness': selected=read(path('common',eid,run)); masks=r.build_masks(image.shape,eid,run)
  else: selected=row['solutions']
  for a in selected:
   u,v,_=gen(image,tuple(a['levels']),random_fields=rf); clean=xor(u,v); base=dict(algorithm=a['algorithm'])
   if stage=='robustness':
    sec=r.evaluate_security(image,u,v); damage=[]
    for (family,rate,idx),mask in masks.items():
     d=xor(r.apply_damage(u,family,mask),v) if idx==1 else xor(u,r.apply_damage(v,family,mask)); damage.append(dict(family=family,rate=rate,share_index=idx,**r.measures(image,clean,d)))
    rec.append(dict(**base,**sec,reconstruction_nmse=float(r.sec_mse(image,clean)/255**2),damage=damage))
   else:
    for idx,share in enumerate([u,v],1):
     for ch in range(3):rec.append(dict(**base,share=idx,channel=ch,**randomness(share[:,:,ch])))
 write(p,rec);return str(p)
def runstage(root,stage,workers,pilot=False):
 if stage=='randomness':
  d=manifest().set_index('experiment_id'); jobs=[]
  for (eid,run),g in solutions().groupby(['experiment_id','run_index']):
   row=d.loc[eid].to_dict();row['experiment_id']=eid;row['solutions']=[dict(algorithm=x.algorithm,levels=[int(x.level_R),int(x.level_G),int(x.level_B)]) for x in g.itertuples()]; jobs.append((root,stage,row,int(run)))
 else: jobs=[(root,stage,row,run) for row in pd.read_csv(out/'dataset_audit.csv').to_dict('records') for run in range(1,6)]
 if pilot:
  jobs=jobs[:1]
  print("Starting sequential pilot:",stage,flush=True)
  for i,t in enumerate(jobs,1):
   p=job(t)
   print(stage,i,"/",len(jobs),Path(p).name,flush=True)
  print("Pilot completed:",stage,flush=True)
  return
 with ProcessPoolExecutor(max_workers=workers) as pool:
  for i,p in enumerate(pool.map(job,jobs),1):print(stage,i,'/',len(jobs),Path(p).name,flush=True)
def collect(stage,rows,expected):
 result=[]
 for row in rows:
  for run in range(1,6):
   rec=read(path(stage,row['experiment_id'],run));assert len(rec)==expected
   for a in rec:result.append(dict(dataset=row['dataset'],experiment_id=row['experiment_id'],run_index=run,**a))
 return pd.DataFrame(result)
def analysis():
 rows=pd.read_csv(out/'dataset_audit.csv').to_dict('records'); val=manifest();val=val[val.split=='validation'].to_dict('records')
 opt=collect('optimization',rows,5);assert (opt.evaluations==600).all(); a=collect('common',rows,5);b=collect('robustness',rows,5); z=collect('randomness',val,30)
 damage=[]
 for x in b.to_dict('records'):
  assert len(x['damage'])==40
  for y in x['damage']:damage.append(dict(dataset=x['dataset'],experiment_id=x['experiment_id'],run_index=x['run_index'],algorithm=x['algorithm'],**y))
 dmg=pd.DataFrame(damage); dmg.to_csv(out/'E9_Robustness_Results.csv',index=False); keys=['dataset','experiment_id','run_index','algorithm']; b=b.drop(columns='damage'); b=b.merge(dmg.groupby(keys).delta_nmse.mean().rename('degradation_nmse').reset_index(),on=keys,validate='one_to_one'); a=a.merge(b,on=keys,validate='one_to_one');a.to_csv(out/'E9_Pareto_Indicators.csv',index=False)
 metrics=['hypervolume','igd','epsilon','reconstruction_nmse','sec_abs_corr','degradation_nmse']; a.groupby(['dataset','algorithm'])[metrics].median().to_csv(out/'Table_15_Final.csv')
 tests=[]
 for x in z.to_dict('records'):
  for name,p in x['tests'].items():tests.append({**{k:x[k] for k in keys+['share','channel']},'test':name,'p':p,'pass':None if p is None else int(p>=.01)})
 t=pd.DataFrame(tests);t.to_csv(out/'E10_Test_Details.csv',index=False);t.groupby(['algorithm','test'])['pass'].agg(['count','mean']).to_csv(out/'E10_Test_Pass_Rates.csv'); z=z.drop(columns='tests');z.to_csv(out/'E10_Randomness_Detailed.csv',index=False)
 rm=['entropy','imbalance','horizontal','vertical','diagonal']; q=z.groupby(keys)[rm].mean().reset_index();q=q.merge(t.groupby(keys)['pass'].mean().rename('pass_rate').reset_index(),on=keys);q['pass_rate']*=100; rm+=['pass_rate'];q.groupby('algorithm')[rm].median().to_csv(out/'Table_16_Final.csv')
 omni=[]; pairs=[]
 for df,cols in [(a,metrics),(q,rm)]:
  for ds,g in df.groupby('dataset'):
   for col in cols:
    piv=g.groupby(['experiment_id','algorithm'])[col].median().unstack(); assert not piv.isna().any().any(); arr=[piv[x].values for x in c.ALL_ALGORITHMS]; tied=np.all(np.array(arr)==arr[0]); f=(None,None) if tied else friedmanchisquare(*arr);omni.append(dict(dataset=ds,metric=col,statistic=f[0],p=f[1])); pp=[]
    for alg in c.ALGORITHMS_SO:
     d=piv[alg]-piv[c.ALGORITHM_MO]; p=None if np.all(d==0) else float(wilcoxon(d,zero_method='pratt').pvalue);pp.append(dict(dataset=ds,metric=col,algorithm=alg,p=p,median_difference=float(d.median())))
    valid=sorted([x for x in pp if x['p'] is not None],key=lambda x:x['p']); prev=0
    for i,x in enumerate(valid):prev=max(prev,min(1,(len(valid)-i)*x['p']));x['holm']=prev
    pairs+=pp
 pd.DataFrame(omni).to_csv(out/'E9_E10_Friedman.csv',index=False);pd.DataFrame(pairs).to_csv(out/'E9_E10_Pairwise_Holm.csv',index=False)
 for f,n,k in [('Table_15_Final.csv',10,6),('Table_16_Final.csv',5,6)]:
  d=pd.read_csv(out/f);assert len(d)==n and np.isfinite(d.iloc[:,-k:].to_numpy(float)).all()
 write(out/'E9_E10_Validation.json',dict(optimization_runs=len(opt),robustness_rows=len(dmg),randomness_sequences=len(z),table15_rows=10,table16_rows=5,complete=True))
 with zipfile.ZipFile(out.parent/'E9_E10_Final_Evidence.zip','w',zipfile.ZIP_DEFLATED) as zz:
  for p in out.rglob('*'):
   if p.is_file():zz.write(p,p.relative_to(out))
def main(stage):
 ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=ROOT);ap.add_argument('--workers',type=int,default=4);ap.add_argument('--pilot',action='store_true');args=ap.parse_args();setup(args.root)
 if stage=='preflight':preflight()
 elif stage=='dataset':dataset()
 elif stage=='analysis':analysis()
 elif stage=='recover':
  z=solutions();assert len(z)==2500 and z[['level_R','level_G','level_B']].apply(lambda x:x.between(2,255)).all().all();z.to_csv(out/'E10_Recovered_Configurations.csv',index=False)
 else:runstage(args.root,stage,args.workers,args.pilot)
