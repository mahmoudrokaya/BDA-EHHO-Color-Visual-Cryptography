from engine import *
import csv,io,concurrent.futures,traceback
A={a['experiment_id']:a['filename'] for a in rows('dataset_manifest.csv') if a['dataset']=='BSDS500' and a['split']=='validation'}
H={(r['experiment_id'],int(r['run_index'])):r for r in rows('confirmation_raw_results.csv') if r['algorithm']=='BDA-EHHO-VC-Calibrated'}
SPECS={'base':{},'cap50':dict(archive_size=50),'cap150':dict(archive_size=150),'fixed50':dict(rho_max=.50,rho_min=.50),'wide':dict(rho_max=.90,rho_min=.10),'random_prune':{},'threshold50':dict(diversity_threshold=.5),'threshold90':dict(diversity_threshold=.9),'fraction10':dict(injection_fraction=.1),'fraction50':dict(injection_fraction=.5)}
MODES={'hybrid':(.7,.3),'BDA_only':(1.,1.),'EHHO_only':(0.,0.)}
class Observe(Fast):
 def __init__(self,*a):super().__init__(*a);self.pop=[];self.div=[];self.trace=[];self.neval=0
 def evaluate_bits24(self,b):
  f,d=super().evaluate_bits24(b)
  if self.neval<600:
   self.neval+=1;self.best=min(self.best,float(np.mean(f)))
   if (self.neval-1)%60<30:
    self.pop.append(b.copy())
    if len(self.pop)==30:self.div.append(mo.binary_diversity(np.array(self.pop)));self.pop=[]
   if self.neval%30==0:self.trace.append(self.best)
  return f,d
def check(im,run):
 h=H[im,run];orig=reference(im,run)
 seed=stable_seed(20260913,im,run)
 assert seed==int(h['master_seed'])
 assert orig['seed']==stable_seed('revision',im,run,'MO-BDA-EHHO-VC',0,'e7')
 assert orig['evaluation_seed']==e4_evaluation_seed(im,run)
 return seed,orig,h
def read(im):return load_rgb(Path('data/val')/A[im],True)
def compare_native():
 im='IMG_0001';run=1
 seed,orig,h=check(im,run);I=read(im);M=meta(I);n=I.shape[0]*I.shape[1]
 errors={}
 for mode,field,cls in [('scalar',seed,FrozenVCObjective),('multi',mo_optimization_seed(im,run),Native),('eval',orig['evaluation_seed'],Native)]:
  T=tables(I,M,field);fast=Fast(T,n,mode);o=cls.from_seed(I,field)
  dif=[]
  for levels in [[2,2,2],[17,83,71],[3,24,196],[11,56,207],[255,255,255],*np.random.default_rng(765).integers(2,256,(10,3)).tolist()]:
   a=o.evaluate_levels(levels)[0];b=fast.evaluate_levels(levels)[0];dif.append(float(abs(a-b).max()))
  errors[mode]=max(dif);assert max(dif)<1e-12
 print('15 triples, each at 3 fields',errors,flush=True)
 native=scalar(FrozenVCObjective.from_seed(I,seed),population_size=30,max_iterations=60,max_evaluations=600,seed=seed,rho_max=.7,rho_min=.3)
 assert abs(float(h['best_score'])-native.best_score)<1e-12 and native.best_levels_rgb==[int(h['level_'+j]) for j in 'RGB']
 errors['native_scalar']=native.best_score;errors['levels']=native.best_levels_rgb
 print('Native scalar replay',native.best_score,native.best_levels_rgb,flush=True)
 # Compare the original all-pairs archive with the optimized update at each insertion.
 rng=np.random.default_rng(542);a=Archive(30);o=pa.ParetoArchive(30)
 for i in range(320):
  f=rng.random(4);b=rng.integers(0,2,24,dtype=np.uint8);a.add(b,f);o.add(b,f)
  assert all(np.array_equal(x,y) for x,y in zip(a.arrays(),o.arrays()))
 errors['archive_updates']=320;Path('native_checks.json').write_text(json.dumps(errors,indent=2))
def order(names,*args):
 n=list(names);np.random.default_rng(stable_seed(*args)).shuffle(n);return n
def runblock(im,run,I,M):
 seed,orig,h=check(im,run);n=I.shape[0]*I.shape[1]
 T=tables(I,M,seed,True);so=[]
 for name in order(MODES,im,run,'scalarorder'):
  high,low=MODES[name];f=Observe(T,n,'scalar');t=time.perf_counter()
  r=scalar(f,population_size=30,max_iterations=60,max_evaluations=600,seed=seed,rho_max=high,rho_min=low);dt=time.perf_counter()-t
  assert r.evaluations==600 and r.bda_proposals+r.ehho_proposals==300 and f.trace[-1]==r.best_score
  row=dict(setting=name,seed=seed,score=r.best_score,levels=r.best_levels_rgb,evals=r.evaluations,bda=r.bda_proposals,ehho=r.ehho_proposals,search_s=dt,trace30=f.trace,diversity=f.div)
  if name=='hybrid':
   row.update(score_error=abs(r.best_score-float(h['best_score'])),levels_match=r.best_levels_rgb==[int(h['level_'+j]) for j in 'RGB'],operator_counts_match=r.bda_proposals==int(h['bda_proposals']))
  so.append(row)
 opt=mo_optimization_seed(im,run);ev=orig['evaluation_seed']
 T=tables(I,M,opt);Q=Fast(tables(I,M,ev),n);ref=separate(im,run);multi=[]
 mo.ParetoArchive=Archive
 for name in order(SPECS,im,run,'moorder'):
  Archive.policy='random' if name=='random_prune' else 'crowd'
  Archive.rand=np.random.default_rng(stable_seed(im,run,'deletion'))
  p=Fast(T,n);t=time.perf_counter();r=mo.optimize_mo_bda_ehho_vc(p,seed=orig['seed'],**SPECS[name]);dt=time.perf_counter()-t
  assert r.evaluations==600 and len(r.archive_bits)<=SPECS[name].get('archive_size',100)
  b=np.asarray(r.archive_bits,dtype=np.uint8)
  F=np.array([Q.evaluate_bits24(x)[0] for x in b]);a=assess(F,ref)
  row=dict(setting=name,seed=orig['seed'],field=opt,eval_seed=ev,evals=r.evaluations,bda=r.bda_proposals,ehho=r.ehho_proposals,search_s=dt,prunes=Archive.latest.prunes,injections=len(r.injection_iterations),archive=len(b),diversity=r.diversity_history,archive_history=r.archive_size_history,bits=[''.join(map(str,l)) for l in r.archive_bits],F=F.tolist(),**a)
  if name=='base':
   same=np.array_equal(b,np.array(orig['bits']))
   row.update(bits_match=same,eval_error=float(np.abs(F-np.array(orig['F'])).max()) if same else None)
   saved=np.asarray(orig['bits'],dtype=np.uint8)
   row['saved_field_error']=float(np.abs(np.array([Q.evaluate_bits24(x)[0] for x in saved])-np.array(orig['F'])).max())
  multi.append(row)
 return dict(image=im,filename=A[im],run=run,E11=so,E12=multi)
def process(im):
 I=read(im);M=meta(I)
 for run in range(1,6):
  path=Path('blocks')/(im+'_'+str(run)+'.json')
  if path.is_file():continue
  d=runblock(im,run,I,M)
  tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(d,separators=(',',':'),allow_nan=False));tmp.replace(path)
 return im
def pilot():
 im='IMG_0001';I=read(im);d=runblock(im,1,I,meta(I))
 a=next(x for x in d['E11'] if x['setting']=='hybrid');b=next(x for x in d['E12'] if x['setting']=='base')
 print({k:a[k] for k in ['score','score_error','levels_match','operator_counts_match']},flush=True)
 print({k:b[k] for k in ['hv','igd','eps','bits_match','eval_error','saved_field_error']},flush=True)
 assert a['score_error']<1e-12 and a['levels_match'] and a['operator_counts_match'] and b['bits_match'] and b['eval_error']<1e-12
if __name__=='__main__':
 if 'native' in sys.argv:compare_native()
 if 'pilot' in sys.argv:pilot()
 if 'run' in sys.argv:
  Path('blocks').mkdir(exist_ok=True)
  assert len(A)==100 and len(H)==500
  t=time.perf_counter()
  with concurrent.futures.ProcessPoolExecutor(max_workers=5) as pool:
   for i,k in enumerate(pool.map(process,sorted(A))):print(i+1,k,round(time.perf_counter()-t,2),flush=True)
