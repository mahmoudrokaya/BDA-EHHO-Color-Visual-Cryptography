"""Independent Python adaptations for the three continuous optimization comparators.
The objective records every evaluation, including repeated calls and internal trials.
The reported incumbent is the best feasible decoded candidate observed by call 600.
The numerical search positions use the continuous bounds [2,255] in three coordinates.
Sources: FTO 2.0.0 (MATLAB Central 181955), GLO 1.0.3 (183736),
and the authors' OOA release at https://github.com/kaiguangnxu/OOA.
These are algorithmic reimplementations. MATLAB output equivalence has not been tested.
"""
from study import *
class Budget(Exception):pass
class Counter:
 def __init__(self,T):
  self.T=T;self.best=np.inf;self.calls=0;self.tried=set();self.tr=[]
 def __call__(self,x):
  if self.calls>=600:raise Budget
  self.calls+=1
  lv=tuple(min(255,max(2,int(round(float(q))))) for q in x);self.tried.add(lv)
  y=float(sum(self.T[i,t,0] for i,t in enumerate(lv))/3)
  if y<self.best:self.best=y;self.lv=lv
  if self.calls%30==0:self.tr.append(self.best)
  return y
def box(x):return np.clip(x,2.,255.)
def start(f,r):
 x=r.uniform(2,255,(30,3));v=np.asarray([f(a) for a in x]);j=v.argmin();return x,v,x[j].copy(),v[j]
def glo(f,r):
 # The three groups start from consecutive thirds. Use within-group ordering and
 # perform in-place updates before migration and independent, scaled Levy trials.
 x,v,best,cost=start(f,r)
 groups=[sorted([(v[i],x[i].copy()) for i in range(j,j+10)],key=lambda a:a[0]) for j in [0,10,20]]
 def accept(g,i,y):
  nonlocal best,cost
  y=box(y);q=f(y)
  if q<g[i][0]:g[i]=(q,y)
  if q<cost:cost=q;best=y
 def jump():return abs(r.normal(size=3))**(-2/3)
 for it in range(1,11):
  p=it/10;u=.1+.9*(1-p)**2
  for j,g in enumerate(groups):
   male=max(int(.3*len(g)),1) if j==1 else 1
   female=max(int(.3*len(g)),1) if j==1 else int(.4*len(g))
   for i,(_,z) in enumerate(g):
    if not i:
     if r.random()<.5:
      l=jump();y=z+r.uniform(-5,5)*u*max(.4,1-p)*253/30*l
     else:y=z+(10-p)*r.uniform(-.1,.1,3)*(z-best)
    elif j==2 or (j==1 and i<male):
     y=z+max(.4,.9*(1-p))*(z-best)+(1+r.normal())*r.normal()*253
    elif i<(female if j==0 else male+female):
     a=np.cumsum([abs(e[0]) for e in g[:male]])
     mate=g[np.searchsorted(a,r.random()*a[-1])][1]
     y=z+.8*u*r.normal(size=3)*(mate-z)
    else:
     m=r.integers(male,max(male+female,2));dad=r.integers(male);w=r.normal(size=3)*u
     y=w*g[dad][1]+(1-w)*g[m][1]+.05*u*253*r.normal(size=3)
    accept(g,i,y)
   g.sort(key=lambda a:a[0])
  for j,g in enumerate(groups):
   left=[];dest=[k for k in range(3) if k!=j]
   for i in range(len(g)):
    if r.random()<=.05 and len(g)>5:
     target=r.integers(dest[0],dest[-1]+1)
     groups[target].append(g[i]);left.append(i)
     if len(g)-len(left)<5:break
   for i in left[::-1]:g.pop(i)
  assert sum(map(len,groups))==30
  for g in groups:
   for i,(_,z) in enumerate(g):accept(g,i,z*r.random()*253*np.exp(-20*p*p)*jump()*.001)
def ooa(f,r):
 # Recoil, interactions, offspring and survivor reevaluation. All use the same counter.
 x,v,best,cost=start(f,r);pb=x.copy();pv=v.copy();speed=r.random((30,3));old=0*speed
 for it in range(1,8):
  p=it/7;a=2*(1-p);acc=5000*p**(1-np.sqrt(p));weight=.75*(1-p)**(1-np.exp(-p))
  for i in range(30):
   z=x[i];A=r.uniform(-a,a);u,h,j=r.random(3)*np.power(2.,[.5,1.,.75])
   def drift(q,s):return np.exp(-s*np.sqrt(abs(q-z)))*(q-z)
   pull=j*drift(pb[i],.5*(1-np.sqrt(p)))
   if abs(A)>1:
    if r.random()>.5:
     flow=u*drift(x[r.integers(30)],.25*p)+pull;sign=0
    else:
     l,m=r.choice(30,2,replace=False)
     flow=u*(drift(x[l],.25*p)+drift(x[m],.25*p));sign=-1
   else:
    flow=pull+h*drift(best,.75*(1-p));sign=1
   vel=np.clip(weight*speed[i]+flow,-25.3,25.3)
   y=z+vel+sign*abs(A)*(vel**2-old[i]**2)/(2*acc)
   old[i]=vel;speed[i]=np.where((y<2)|(y>255),-vel,vel);x[i]=box(y);v[i]=f(x[i])
   if v[i]<pv[i]:
    pb[i]=x[i];pv[i]=v[i]
    if pv[i]<cost:cost=pv[i];best=pb[i].copy()
  a1=r.permutation(30);a2=r.permutation(30);diff=abs(a1-a2)
  kids=np.empty_like(x);scores=np.zeros(30)
  for mode,mask in enumerate([(diff>0)&(diff<=12),diff>12,diff==0]):
   for i in np.flatnonzero(mask):
    l=x[a1[i]];m=x[a2[i]]
    if mode==0:
     w=r.normal(size=3);child=w*l+(1-w)*m
    else:child=r.random(3)*m+(l if mode==2 else 0.)
    kids[i]=box(child);scores[i]=f(kids[i])
    if scores[i]<cost:cost=scores[i];best=kids[i].copy()
  take=np.argsort(np.r_[v,scores],kind='stable')[:30]
  x=np.vstack([x,kids])[take];pb=np.vstack([pb,kids])[take];pv=np.r_[pv,scores][take]
  speed=np.vstack([speed,np.zeros_like(x)])[take];old=np.vstack([old,np.zeros_like(x)])[take]
  v=np.array([f(z) for z in x])
def fto(f,r):
 x,v,best,cost=start(f,r);elite=x[np.argsort(v,kind='stable')[:3]].copy()
 beta=1.5;sig=(math.gamma(1+beta)*math.sin(math.pi*beta/2)/(math.gamma((1+beta)/2)*beta*2**((beta-1)/2)))**(1/beta)
 def rk(b,w,delta):
  c=r.integers(1,3)*(1-r.random());l=r.random(3)*delta;h=r.random(3)*delta
  def slope(q):return .5*(r.random()*(w+h*q)-(c*b+l*q))
  k1=slope(0);k2=slope(k1/2);k3=slope(k2/2);k4=slope(k3)
  return (k1+2*k2+2*k3+k4)/6
 def orth(z):
  # Three factors at two levels have four orthogonal trial combinations.
  z=box(z)
  z2=box(z+r.random()*(cost-z))
  cols=np.array([[0,0,0],[0,1,1],[1,0,1],[1,1,0]])[:,r.permutation(3)]
  sample=np.where(cols,z2,z);vals=np.array([f(t) for t in sample]);winner=sample[vals.argmin()]
  chosen=np.where((vals@cols)<=((vals.sum()*np.ones(3))-vals@cols),z2,z)
  for q in range(3):
   if vals@cols[:,q]==vals@(1-cols[:,q]):chosen[q]=z[q]
  return chosen if f(winner)>=f(chosen) else winner
 def replace(i,y,fy):
  nonlocal best,cost
  if fy<v[i]:
   x[i]=y;v[i]=fy
   if fy<cost:best=y.copy();cost=fy
 for it in range(1,3):
  p=it/2;kc=int(3*(1-p));scale=20*math.exp(-12*p)
  def delta(z,avg):
   d=r.random()*(z-r.random(3)*253)*math.exp(-4*p)
   return 2*r.random(3)*abs(r.random(3)*(best-r.random()*avg+d))
  for i in range(30):
   z=x[i];a,b=r.choice(np.delete(np.arange(30),i),2,replace=False)
   fft=np.fft.fft(z);fft[:kc]+=.5*np.fft.fft(x[a]-x[b])[:kc]
   step=sig*r.normal(size=kc)/(abs(r.normal(size=kc))**(1/beta))
   fft[:kc]*=1+.1*step/(1+.05*it);fft[kc:]=0;fft[np.linspace(0,1,3)>.9-.8*p]=0
   y=orth(np.fft.ifft(fft).real);fft=(fft+np.fft.fft(y))/2
   sm=rk(z,best,delta(z,x.mean(0)))
   other=(z+best)/2+2*(.5-r.random())*scale*sm
   y=np.fft.ifft((fft+np.fft.fft(other))/2).real
   y=np.where(y<2,2+.8*(2-y),np.where(y>255,255-.8*(y-255),y))
   y=box(np.convolve(np.pad(y,1,mode='symmetric'),np.ones(3)/3,'valid'))
   oldf=f(z);fy=f(y)
   if fy<=oldf:replace(i,y,fy)
  ix=np.argsort(-v,kind='stable')[:3];x[ix]=elite
  for j in ix:v[j]=f(x[j])
  for j in range(3):
   y=orth(elite[j]);fy=f(y)
   if fy<cost:elite[j]=y;cost=fy;best=y.copy()
  avg=x.mean(0);sf=(1-2*r.random(30))*scale
  for i in range(30):
   local=x[v.argmin()];a,b,c=r.choice(np.delete(np.arange(30),i),3,replace=False)
   j=np.argmin(v[[a,b,c]]) # The released routine uses the rank index directly.
   l,w=(x[i],x[j]) if v[i]<v[j] else (x[j],x[i])
   k=rk(l,w,delta(x[i],avg));mask=r.random(3)<.5
   xc=np.where(mask,x[i],x[a]);xm=np.where(mask,best,local)
   gain=1+r.choice([-1.,1.],3)*sf[i]*2*r.random();mu=.5+.1*r.normal(size=3)
   y=gain*xc+sf[i]*k+mu*(xm-xc) if r.random()<.5 else gain*xm+sf[i]*k+mu*(x[a]-x[b])
   y=box(y);replace(i,y,f(y))
def work(im):
 I=read(im);M=meta(I);result=[]
 for run in range(1,6):
  seed,_,_=check(im,run);T=tables(I,M,seed,True)
  for fn in [glo,ooa,fto]:
   f=Counter(T)
   try:fn(f,np.random.default_rng(seed))
   except Budget:pass
   assert f.calls==600 and len(f.tr)==20 and f.best==f.tr[-1] and all(2<=x<=255 for x in f.lv)
   result.append([im,A[im],run,seed,fn.__name__,f.calls,len(f.tried),f.best,*f.lv,*f.tr])
 return result
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(max_workers=3) as pool,open('results/recent_runs.csv','w',newline='') as file:
  w=csv.writer(file);w.writerow('image filename run seed method evals distinct_triples score R G B'.split()+['call_'+str(i) for i in range(30,601,30)])
  for i,z in enumerate(pool.map(work,sorted(A)),1):
   w.writerows(z);file.flush()
   if i%10==0:print(i,flush=True)
