"""E13 for comments 2.12 and 2.13. Execute from this directory.
Four documented four-objective DTLZ cases and four scalar landscapes. The dimension
and the terminal diversity observation are the only edits to the two optimizer loops."""
from engine import *
import itertools,inspect,csv,concurrent.futures
from study import MODES
S=['Sphere','SumSquares','Rastrigin','Mixed']
M=['DTLZ1','DTLZ2','DTLZ3','DTLZ4']
DIMS=[5,10,20]
grid=np.asarray([a for a in itertools.product(range(13),repeat=4) if sum(a)==12],float)/12
front=grid/np.linalg.norm(grid,axis=1)[:,None]
assert grid.shape==(455,4)
class Flex(Archive):
 def __init__(self,cap):
  super().__init__(cap);self.B=np.empty((cap+1,self.nbits),np.uint8)
def adapt(func,dim):
 # Only audited, local functions from the checked source archives are instrumented.
 src=inspect.getsource(func)
 if func==scalar:
  old='n, dim = population_size, 24';obs='    _, detail = objective.evaluate_bits24(best_b)';target='objective'
 else:
  old='n,dim=population_size,24';obs='    AB,AF=archive.arrays()';target='problem'
 assert src.count(old)==1 and src.count(obs)==1
 src=src.replace(old,old.replace('24',str(8*dim))).replace(obs,'    '+target+'.final_div=bdiv(B)\n'+obs)
 env=dict(func.__globals__,ParetoArchive=Flex,bdiv=mo.binary_diversity)
 exec(compile(src,'dimension_only_'+func.__name__,'exec'),env)
 return env[func.__name__]
class Numeric:
 def __init__(self,name,d):self.name=name;self.d=d;self.calls=0
 def decode_bits24(self,b):return np.packbits(b).astype(np.float64)/255.
 def evaluate_bits24(self,b):
  self.calls+=1
  x=self.decode_bits24(b)
  return self.value(x),{'levels_rgb':x.tolist()}
 def value(self,x):
  name=self.name
  if name in S:
   y=(x-.5)*10.24;v=y*y
   if name=='Sphere':score=v.sum()
   elif name=='SumSquares':score=v@np.arange(1,self.d+1)
   elif name=='Rastrigin':score=(v+10*(1-np.cos(2*np.pi*y))).sum()
   else:
    k=self.d//2;score=v.sum()+10*(1-np.cos(2*np.pi*y[k:])).sum()
   return np.array([score])
  tail=x[3:]-.5
  if name in ('DTLZ1','DTLZ3'):g=100*(len(tail)+np.sum(tail*tail-np.cos(20*np.pi*tail)))
  else:g=float(tail@tail)
  if name=='DTLZ1':
   a,b,c=x[:3];return .5*(1+g)*np.array([a*b*c,a*b*(1-c),a*(1-b),1-a])
  t=(x[:3]**(100 if name=='DTLZ4' else 1))*(math.pi/2)
  a,b,c=np.cos(t);u,v,w=np.sin(t)
  return (1+g)*np.array([a*b*c,a*b*w,a*v,u])
def runjob(job):
 name,d=job;is_mo=name in M
 Flex.nbits=8*d; Flex.policy='crowd'
 f=adapt(mo.optimize_mo_bda_ehho_vc if is_mo else scalar,d)
 zz=Numeric(name,d).value(np.full(d,.5));assert np.isclose((zz.sum() if name=='DTLZ1' else np.linalg.norm(zz)),.5 if name=='DTLZ1' else 1. if is_mo else 0.)
 out=[]
 for run in range(1,31):
  seed=stable_seed('E13',name,run)
  for label,(hi,lo) in MODES.items():
   p=Numeric(name,d);t=time.perf_counter()
   r=f(p,seed=seed,rho_max=hi,rho_min=lo,population_size=30,max_evaluations=600,max_iterations=100 if is_mo else 60)
   dt=time.perf_counter()-t
   assert r.evaluations==600 and p.calls==(600 if is_mo else 601)
   if is_mo:
    F=np.unique(np.asarray(r.archive_objectives),axis=0)
    ref=grid/2 if name=='DTLZ1' else front
    score=np.linalg.norm(F[:,None,:]-ref[None,:,:],axis=2).min(0).mean()
   else:score=r.best_score
   out.append([name,d,run,seed,label,r.evaluations,score,p.final_div,len(F) if is_mo else 1,r.bda_proposals,r.ehho_proposals,dt])
 file=Path('bench')/f'{name}_{d}.csv'
 with file.open('w',newline='') as h:
  w=csv.writer(h);w.writerow('function dimension run seed setting evals score final_div unique bda ehho search_s'.split());w.writerows(out)
 return str(file)
if __name__=='__main__':
 Path('bench').mkdir(exist_ok=True)
 jobs=[(a,b) for a in S+M for b in DIMS if not (Path('bench')/f'{a}_{b}.csv').exists()]
 with concurrent.futures.ProcessPoolExecutor(max_workers=3) as pool:
  for name in pool.map(runjob,jobs):print(name,flush=True)
