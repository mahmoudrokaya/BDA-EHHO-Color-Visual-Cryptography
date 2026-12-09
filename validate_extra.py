from analyse import *
a=pd.read_csv('results/E12_active_fraction.csv')
assert len(a)==1500 and a.groupby(['image','fraction']).size().eq(5).all() and a.evals.eq(600).all()
s=a.groupby(['image','fraction'])[['hv','igd','eps','unique','injections']].median().groupby('fraction').median()
s['activated']=a.injections.gt(0).groupby(a.fraction).sum();save(s,'E12_active_summary',True);print(s)
c=pd.read_csv('results/Replay.csv')
assert len(c)==500 and c[['levels_match','bits_match','operator_counts_match']].all().all() and c[['score_error','eval_error','saved_field_error','hv_error']].max().max()<1e-12
print('Replays passed')
u=pd.read_csv('results/E12_runs.csv')
assert len(u)==5000
for name in ('fraction10','fraction50','threshold50'):
 idx=['image','run'];cols=['hv','igd','eps','prunes','unique','injections']
 def sel(k):return u[u.setting==k].set_index(idx)[cols].sort_index()
 assert sel(name).equals(sel('base'))
for k in ['E11','E12','E13','recent']:
 f=pd.read_csv('results/'+k+'_runs.csv');assert f.evals.eq(600).all() and np.isfinite(f.select_dtypes('number').dropna(axis=1)).all().all()
print('All comparison counts and inactive settings validated')
