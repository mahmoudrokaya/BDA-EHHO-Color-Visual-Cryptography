"""Use the archived optimizers with deterministic per-channel sufficient statistics.
All measurements use the full native RGB arrays. Search calls are counted by the original loops."""
import sys,os,math,time,json,hashlib,zipfile
from pathlib import Path
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[key]='1'
import numpy as np
D=Path(__file__).resolve().parent/'upstream'
sys.dont_write_bytecode=True
sys.path[:0]=[str(D/f) for f in ('Group1_Common_VC_Core','Group2_VC_Fitness_Cache_Acceleration','Group2_HHO_Progression','Group2_Mechanism_Calibration','Group3_MO_BDA_EHHO','Group3_Final_Objective_Freeze','E4_Multiobjective_Comparative_Experiment')]
from g1_02_rgb_decomposition import load_rgb
from g1_03_vc_share_generation import equal_population_boundaries
from g2_01_common_vc_adapter import FrozenVCObjective
from g2_14_calibrated_bda_ehho_vc import optimize_calibrated_bda_ehho_vc as scalar
from g3_17_multiobjective_vc_final import MultiObjectiveVCProblemFinal as Native,central_block_mask,ROBUSTNESS_RATES
import g3_02_pareto_archive as pa
import g3_03_mo_bda_ehho_vc as mo
from e4_01_common import stable_seed,mo_optimization_seed,e4_evaluation_seed
from prepare import rows
ZPATH=Path('E7_E8_v1.zip')
assert hashlib.sha256(ZPATH.read_bytes()).hexdigest()=='1ddc35f3c2bc0915540c64201848caa19163313d0759a3382e32f2b22f71f7d2'
Z=zipfile.ZipFile(ZPATH)
LOW=np.array([0.,0.,0.,2/255])
def norm(a):return (np.asarray(a)-LOW)/(1-LOW)
def meta(image):
 X=np.arange(256)
 ret=[]
 for i in range(3):
  v=image[...,i].ravel().astype(np.int64);freq=np.bincount(v,minlength=256);cdf=freq.cumsum();n=len(v)
  P=np.zeros((254,256))
  for l in range(2,256):
   bounds=np.unique(np.searchsorted(cdf,np.arange(1,l,dtype=float)*n/l,side='left'))
   P[l-2]=np.searchsorted(bounds,X,side='right')/len(bounds)
  ret.append((v,freq,P))
 return ret
def tables(image,meta_data,seed,scalar_only=False):
 # Sort the random field within each intensity stratum. For every group count,
 # cumulative counts at p/2, p and p+(1-p)/2 determine both binary shares exactly.
 fields=Native.from_seed(image,seed)
 n=image.shape[0]*image.shape[1]; x=np.arange(256,dtype=np.int64)
 T=np.empty((3,256,8))
 for k,(v,freq,P) in enumerate(meta_data):
  r=fields.random_fields[k].ravel()
  # Integral intensity offsets make 256 disjoint ordered intervals. Resolve roundoff
  # on the boundaries by comparing the original, unshifted draws where needed.
  packed=v+r; ix=np.argsort(packed,kind='stable');key=packed[ix]
  base=freq.cumsum()-freq;ends=base+freq
  def cum(p):
   th=x+p; pos=np.searchsorted(key,th)
   pos=np.maximum(base,np.minimum(ends,pos))
   # Floating addition can merge adjacent values. Fewer than one hit is typical.
   c=np.minimum(pos,n-1)
   hits=(pos<ends)&(key[c]==th)
   if np.any(hits):
    for a,b in np.argwhere(hits):
     while pos[a,b]<ends[b] and r[ix[pos[a,b]]]<p[a,b]:pos[a,b]+=1
   return pos
  z=cum(P/2);same=cum(P);sp=cum(P+(1-P)/2)
  count=(same-z+ends-sp,sp-z)
  sm=int(freq@x);sq=int(freq@(x*x));var=n*sq-sm*sm
  scores=[];ccs=[]
  for count1 in count:
   bits=count1.sum(1);joint=count1@x
   den=np.sqrt(float(var)*(bits*(n-bits)).astype(float))
   corr=np.divide(abs(n*joint-sm*bits),den,out=np.zeros(len(bits)),where=den>0)
   ccs.append(corr)
   err=sq+65025*bits-510*joint
   scores.append(np.array([10*math.log10(65025./(float(e)/n)) if e else np.inf for e in err])+corr)
  table=T[k,2:];table[:,0]=(scores[0]+scores[1])/2
  table[:,1]=sq+(ends-same)@(65025-510*x)
  table[:,2]=ccs[0];table[:,3]=ccs[1]
  if not scalar_only:
   for h,rate in enumerate(ROBUSTNESS_RATES):
    mask=fields.robustness_masks[rate][...,0].ravel()[ix]
    pref=np.empty(n+1,np.int32);pref[0]=0;np.cumsum(mask,dtype=np.int32,out=pref[1:])
    table[:,4+h]=(pref[same]-pref[z]+pref[ends]-pref[sp]).sum(1)
  else:table[:,4:7]=0
  table[:,7]=np.arange(2,256)
 T[:,:2]=T[:,2:3]
 return T
class Fast:
 def __init__(self,T,n,mode='multi'):
  self.T=T;self.n=n;self.mode=mode;self.cache={};self.history=[];self.best=np.inf
 @staticmethod
 def decode_bits24(b):return tuple(max(2,t) for t in np.packbits(b).tolist())
 def evaluate_levels(self,l):
  k=tuple(max(2,min(255,round(x))) for x in l)
  if k not in self.cache:
   r,g,b=[self.T[i,t] for i,t in enumerate(k)]
   if self.mode=='scalar':F=np.array([r[0],g[0],b[0]])
   else:
    s=r+g+b
    F=np.array([s[1]/(3*self.n)/65025,(r[2]+g[2]+b[2]+r[3]+g[3]+b[3])/6, np.mean(s[4:7]*65025/(3*self.n)/65025),s[7]/3/255])
   self.cache[k]=(F,{'levels_rgb':k})
  return self.cache[k]
 def evaluate_bits24(self,b):return self.evaluate_levels(self.decode_bits24(b))
def nd(F):
 F=np.asarray(F);d=F[:,None,:]-F[None,:,:]
 return ~((d.max(2)<=1.e-12)&(d.min(2)<-1.e-12)).any(0)
class Archive(pa.ParetoArchive):
 # Existing members are mutually nondominated. Only the comparisons against
 # the newly appended member can remove a point. Membership stays in insertion order.
 policy='crowd'
 def __init__(self,max_size):
  super().__init__(max_size);self.prunes=0;self.n=0
  self.B=np.empty((max_size+1,24),np.uint8);self.F=np.empty((max_size+1,4));self.seen=set();Archive.latest=self
 def __len__(self):return self.n
 def arrays(self):return self.B[:self.n],self.F[:self.n]
 def add(self,b,f):
  code=b.tobytes()
  if code in self.seen:return
  B,F=self.arrays()
  if len(F):
   bad=np.all(F<=f+1e-12,axis=1)&np.any(F<f-1e-12,axis=1)
   lose=np.all(f<=F+1e-12,axis=1)&np.any(f<F-1e-12,axis=1)
   if lose.any():
    for old in B[lose]:self.seen.remove(old.tobytes())
    self.n-=int(lose.sum());self.B[:self.n]=B[~lose];self.F[:self.n]=F[~lose]
   if bad.any():return
  self.B[self.n]=b;self.F[self.n]=f;self.n+=1;self.seen.add(code)
  if self.n>self.max_size:
   self.prunes+=1;B,F=self.arrays()
   if self.policy=='random':j=int(self.rand.integers(self.n))
   else:
    cd=pa.crowding_distance(F);ix=np.flatnonzero(np.isfinite(cd));j=int(ix[cd[ix].argmin()]) if len(ix) else self.n//2
   self.seen.remove(B[j].tobytes());self.B[j:self.n-1]=B[j+1:];self.F[j:self.n-1]=F[j+1:];self.n-=1
def reference(im,run):
 return json.loads(Z.read('e7/%s_r%s_MO-BDA-EHHO-VC_0.json'%(im,run)))
def separate(im,run):
 p=np.unique(norm(np.vstack([json.loads(Z.read('reference/%s_r%s_%s_%s.json'%(im,run,a,i)))['F'] for a in ['NSGA-II','MOEA_D','RVEA'] for i in range(3)])),axis=0)
 return p[nd(p)]
def assess(F,R):
 X=norm(F);a=X[nd(X)];u=np.unique(a,axis=0)
 d=u[:,None]-R[None,:]
 return dict(hv=volume(u),igd=float(np.linalg.norm(d,axis=2).min(0).mean()),eps=float(d.max(2).min(0).max()),unique=len(u),nd_rows=len(a))
def volume(p):
 from hv import hv4
 return float(hv4(np.ascontiguousarray(p),1.1))
