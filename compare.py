from analyse import *
from study import A,check,read
def run():
 d=pd.read_csv('results/recent_runs.csv');assert len(d)==1500 and d.evals.eq(600).all()
 assert d.groupby(['image','method']).size().eq(5).all()
 assert np.allclose(d.score,d.call_600,rtol=0,atol=1e-13)
 assert np.all(np.diff(d.filter(regex='^call_').values,axis=1)<=0)
 # Recompute all published incumbents with the native fitness function on four images.
 gaps=[]
 for im in ['IMG_0001','IMG_0025','IMG_0050','IMG_0100']:
  I=read(im)
  for k,z in d[d.image.eq(im)].groupby('run'):
   o=FrozenVCObjective.from_seed(I,check(im,k)[0])
   for row in z.itertuples():
    a=o.evaluate_levels([row.R,row.G,row.B])[0].mean();gaps.append(abs(row.score-a))
 assert len(gaps)==60 and max(gaps)<1e-12
 print('60 direct checks',max(gaps))
 by=d.groupby(['image','method']).score.median().unstack()
 s=pd.read_csv('results/E11_images.csv');by['hybrid']=s[s.setting.eq('hybrid')].set_index('image').score
 save(by,'recent_images',True)
 print(by.median(),d.groupby('method').distinct_triples.median())
 tests=pd.DataFrame([dict(method=m,**pair(by[m]-by.hybrid,stable_seed('recent',m))) for m in by if m!='hybrid'])
 tests['holm']=holm(tests.p);save(tests,'recent_paired');print(tests.to_string(index=False))
 chi,p=stats.friedmanchisquare(*by.T.to_numpy());print(chi,p);save(pd.DataFrame([dict(chi2=chi,p=p,n=100,check_n=len(gaps),max_error=max(gaps))]),'recent_check')
if __name__=='__main__':run()
