"""Exploratory E12 follow-up for R3.1. At threshold .70 there were no injections,
so inspect injection fractions at threshold .90 separately. The anchor at .90
was already computed in study.py. This is descriptive, outside the 27 tests."""
from study import *
def extra(im):
 I=read(im);M=meta(I);n=I.shape[0]*I.shape[1]
 mo.ParetoArchive=Archive;Archive.policy='crowd';out=[]
 for run in range(1,6):
  saved=json.loads((Path('blocks')/f'{im}_{run}.json').read_text())
  b=next(x for x in saved['E12'] if x['setting']=='threshold90')
  T=tables(I,M,b['field']);Q=Fast(tables(I,M,b['eval_seed']),n);ref=separate(im,run)
  for frac in [.1,.3,.5]:
   if frac==.3:row=b
   else:
    res=mo.optimize_mo_bda_ehho_vc(Fast(T,n),seed=b['seed'],diversity_threshold=.9,injection_fraction=frac)
    F=np.array([Q.evaluate_bits24(np.array(x,np.uint8))[0] for x in res.archive_bits])
    row=dict(evals=res.evaluations,injections=len(res.injection_iterations),**assess(F,ref))
    if b['injections']==0:assert res.archive_bits==[[int(i) for i in bits] for bits in b['bits']]
   assert row['evals']==600
   out.append([im,run,b['seed'],frac]+[row[k] for k in ['evals','injections','hv','igd','eps','unique']])
 return out
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(max_workers=3) as pool,open('results/E12_active_fraction.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow('image run seed fraction evals injections hv igd eps unique'.split())
  for i,r in enumerate(pool.map(extra,sorted(A)),1):
   w.writerows(r)
   if i%20==0:print(i,flush=True)
