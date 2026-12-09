from engine import *
import pandas as pd
from scipy import stats
import io
out=Path('results');out.mkdir(exist_ok=True)
def save(df,name,index=False):df.to_csv(out/(name+'.csv'),index=index)
def holm(p):
 vals=np.asarray(p);idx=np.argsort(vals);adj=np.zeros_like(vals,dtype=float)
 adj[idx]=np.minimum(1,np.maximum.accumulate((len(vals)-np.arange(len(vals)))*vals[idx]))
 return adj
def pair(v,seed):
 x=np.round(np.asarray(v,float),13);n=len(x);rank=stats.rankdata(abs(x));den=rank[x!=0].sum()
 effect=float((rank*np.sign(x)).sum()/den) if den else 0
 pv=float(stats.wilcoxon(x,zero_method='pratt',method='asymptotic',alternative='two-sided').pvalue) if den else 1.
 sample=np.random.default_rng(seed).choice(x,(10000,n),replace=True)
 lo,hi=np.quantile(np.median(sample,axis=1),[.025,.975])
 return dict(median_delta=float(np.median(x)),low=lo,high=hi,p=pv,rbc=effect,negative=sum(x<0),equal=sum(x==0),positive=sum(x>0))
def spread(x,k):
 if len(x)==k:return x
 selected=[int(np.linalg.norm(x,axis=1).argmin())]
 distance=((x[:,None]-x[None])**2).sum(2)
 best=distance[:,selected[0]].copy()
 while len(selected)<k:
  j=int(best.argmax());selected.append(j);np.minimum(best,distance[:,j],out=best)
 return x[selected]
def reduceF(a):
 x=norm(a['F']);return np.unique(x[nd(x)],axis=0)
def dist(x,r):return float(np.linalg.norm(x[:,None]-r,axis=2).min(0).mean())
def paper():
 A=[];B=[];checks=[];C=[]
 orig=pd.read_csv(io.BytesIO(Z.read('All_Indicators.csv')))
 orig=orig[(orig.condition=='E7') & (orig.algorithm=='MO-BDA-EHHO-VC')].set_index(['experiment_id','run_index'])
 files=sorted(Path('blocks').glob('*.json'));assert len(files)==500,len(files)
 for path in files:
  b=json.loads(path.read_text());im=b['image'];run=b['run'];key=dict(image=im,filename=b['filename'],run=run)
  assert len(b['E11'])==3 and len(b['E12'])==10
  h=next(r for r in b['E11'] if r['setting']=='hybrid');m=next(r for r in b['E12'] if r['setting']=='base')
  checks.append(dict(**key,**{k:h[k] for k in ['score_error','levels_match','operator_counts_match']},**{k:m[k] for k in ['bits_match','eval_error','saved_field_error']},hv_error=abs(m['hv']-orig.loc[(im,run),'hypervolume'])))
  for v in b['E11']:
   tr=np.array(v['trace30']);q=tr[0]-.95*(tr[0]-tr[-1]);idx=np.flatnonzero(tr<=q+1e-14)[0]
   A.append(dict(**key,**{k:x for k,x in v.items() if not isinstance(x,list)},mean_div=np.mean(v['diversity']),last_observed_div=v['diversity'][-1],calls95=(idx+1)*30,level_R=v['levels'][0],level_G=v['levels'][1],level_B=v['levels'][2]))
  r=separate(im,run);base=reduceF(m)
  for v in b['E12']:
   B.append(dict(**key,**{k:x for k,x in v.items() if not isinstance(x,list)},mean_div=np.mean(v['diversity']),last_observed_div=v['diversity'][-1],pruned=int(v['prunes']>0),injected=int(v['injections']>0)))
   if v['setting']!='base':
    x=reduceF(v);k=min(len(x),len(base))
    C.append(dict(**key,setting=v['setting'],k=k,base_igd=dist(spread(base,k),r),variant_igd=dist(spread(x,k),r)))
 ck=pd.DataFrame(checks);save(ck,'Replay')
 print('Replay results',ck.iloc[:,3:].describe(include='all').to_string(),flush=True)
 for j,X,settings,anchor,metrics in [('E11',A,['score','calls95','mean_div','last_observed_div','search_s','bda','ehho'],'hybrid',['score']),('E12',B,['hv','igd','eps','archive','unique','injections','prunes','mean_div','search_s'],'base',['hv','igd','eps'])]:
  d=pd.DataFrame(X);save(d,j+'_runs')
  assert d.evals.eq(600).all() and d.groupby(['image','setting']).size().eq(5).all()
  g=d.groupby(['image','setting'])[settings].median().reset_index();save(g,j+'_images')
  tab=g.groupby('setting')[settings].median()
  if j=='E12':
   tab=tab.join(d.groupby('setting')[['pruned','injected']].sum())
  save(tab,j+'_summary',True);print(tab.to_string())
  res=[]
  for metric in metrics:
   w=g.pivot(index='image',columns='setting',values=metric)
   for s in w.columns:
    if s==anchor:continue
    res.append(dict(setting=s,metric=metric,**pair(w[s]-w[anchor],stable_seed('paired',j,s,metric))))
  p=pd.DataFrame(res);p['holm']=holm(p.p);save(p,j+'_paired')
  print(p[['setting','metric','median_delta','low','high','holm']].to_string(index=False))
  if j=='E11':
   w=g.pivot(index='image',columns='setting',values='score')
   chi,p=stats.friedmanchisquare(*w.T.to_numpy());print('Friedman',chi,p);save(pd.DataFrame([dict(chi2=chi,p=p)]),'E11_Friedman')
 c=pd.DataFrame(C);save(c,'E12_size_control')
 cm=c.groupby(['image','setting'])[['base_igd','variant_igd','k']].median()
 cm['difference']=cm.variant_igd-cm.base_igd;save(cm.groupby('setting').median(),'E12_size_summary',True)
 print('Matched outputs',cm.groupby('setting').median().to_string())
def numerical():
 t=pd.concat([pd.read_csv(p) for p in Path('bench').glob('*.csv')],ignore_index=True)
 assert len(t)==2160 and t.evals.eq(600).all() and t.groupby(['function','dimension','setting']).size().eq(30).all()
 t=t.sort_values(['function','dimension','run','setting']);save(t,'E13_runs')
 s=t.groupby(['function','dimension','setting'])[['score','final_div','unique','search_s']].median().reset_index();save(s,'E13_summary')
 pairs=[];tests=[];ds=[]
 for name,b in t.groupby('function'):
  for d,df in b.groupby('dimension'):
   w=df.pivot(index='run',columns='setting',values='score')
   for a in ['BDA_only','EHHO_only']:
    pairs.append(dict(function=name,dimension=d,setting=a,**pair(w[a]-w.hybrid,stable_seed(name,d,a))))
  for metric,bucket in [('score',tests),('final_div',ds)]:
   w=b[b.setting=='hybrid'].pivot(index='run',columns='dimension',values=metric)
   stat,p=stats.friedmanchisquare(*w.T.to_numpy())
   bucket.append(dict(function=name,metric=metric,chi2=stat,p=p,kendall_w=stat/60))
 for x,k in [(pairs,'paired'),(tests,'dimension'),(ds,'diversity')]:
  u=pd.DataFrame(x);u['holm']=holm(u.p);save(u,'E13_'+k)
  if k!='paired':print(u.to_string(index=False))
  else:print(u[u.holm<.05].groupby(['setting',u.median_delta.gt(0)]).size())
 print(s[s.setting=='hybrid'].to_string(index=False))
if __name__=='__main__':
 if 'paper' in sys.argv:paper()
 if 'bench' in sys.argv:numerical()
