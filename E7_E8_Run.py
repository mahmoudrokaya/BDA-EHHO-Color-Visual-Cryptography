"""Revision controller. Imports original VC, optimizers and metrics; never runs original main functions."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
import argparse, sys, json, time, hashlib, shutil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
ROOT=Path(r'D:\48\481\New Papers\BDA_To_HHO_paper')
LO=np.array([0,0,0,2/255]); HI=np.ones(4)
EXTRA=['NSGA-II','NSGA-III','MOEA/D','RVEA','AGE-MOEA-II']

def setup(root):
    global c,m,VC,load_rgb,encode,scalar,mo,exp,old
    exp=Path(root)/'Experiments'; code=exp/'Codes'; old=exp/'Outputs'/'E4_Multiobjective_Comparison'
    sys.dont_write_bytecode=True
    sys.path[:0]=[str(code/x) for x in ['','Group1_Common_VC_Core','Group2_HHO_Progression','Group3_MO_BDA_EHHO','E4_Multiobjective_Comparative_Experiment']]
    import e4_01_common as c
    import e4_04_pareto_metrics as m
    from g3_17_multiobjective_vc_final import MultiObjectiveVCProblemFinal as VC
    from g1_02_rgb_decomposition import load_rgb
    from g1_05_vc_solution_encoding import encode_rgb_levels as encode
    import g2_25_run_100image_confirmation as scalar
    from g3_03_mo_bda_ehho_vc import optimize_mo_bda_ehho_vc as mo
    for mod in (c,m,scalar,sys.modules[VC.__module__],sys.modules[mo.__module__]):
        if not Path(mod.__file__).resolve().is_relative_to(code.resolve()): raise RuntimeError('Unexpected module '+mod.__file__)

class Adapter:
    def __init__(self,p): self.p=p
    def clip_level(self,x): return self.p.clip_level(x)
    def evaluate_levels(self,x):
        f,d=self.p.evaluate_levels(x); return (f-LO)/(HI-LO),d
    def evaluate_bits24(self,x):
        f,d=self.p.evaluate_bits24(x); return (f-LO)/(HI-LO),d

def external(name,p,seed,budget):
    from pymoo.core.problem import Problem
    from pymoo.optimize import minimize
    from pymoo.operators.sampling.rnd import BinaryRandomSampling
    from pymoo.operators.crossover.pntx import TwoPointCrossover
    from pymoo.operators.mutation.bitflip import BitflipMutation
    from pymoo.util.ref_dirs import get_reference_directions
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.algorithms.moo.nsga3 import NSGA3
    from pymoo.algorithms.moo.moead import MOEAD
    from pymoo.algorithms.moo.rvea import RVEA
    from pymoo.algorithms.moo.age2 import AGEMOEA2
    class P(Problem):
        def __init__(self): super().__init__(n_var=24,n_obj=4,xl=0,xu=1,vtype=bool)
        def _evaluate(self,X,out,*a,**kw): out['F']=np.array([p.evaluate_bits24(x.astype(np.uint8))[0] for x in X])
    kw=dict(sampling=BinaryRandomSampling(),crossover=TwoPointCrossover(),mutation=BitflipMutation(prob=1.0,prob_var=1/24))
    dirs=get_reference_directions('energy',4,30,seed=42)
    if name=='NSGA-II': a=NSGA2(pop_size=30,eliminate_duplicates=False,**kw)
    elif name=='NSGA-III': a=NSGA3(dirs,pop_size=30,eliminate_duplicates=False,**kw)
    elif name=='MOEA/D': a=MOEAD(dirs,n_neighbors=15,**kw)
    elif name=='RVEA': a=RVEA(dirs,pop_size=30,eliminate_duplicates=False,**kw)
    elif name=='AGE-MOEA-II': a=AGEMOEA2(pop_size=30,eliminate_duplicates=False,**kw)
    else: raise ValueError(name)
    # RVEA requires generation-based termination; population batches are 30.
    r=minimize(P(),a,('n_gen',budget//30),seed=seed,verbose=False)
    n=int(r.algorithm.evaluator.n_eval)
    if n!=budget: raise RuntimeError(f'{name}: invalid evaluation count {n}')
    X=np.asarray(r.pop.get('X'),dtype=np.uint8).reshape(-1,24)
    return X,n

def atomic(path,obj):
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(obj,allow_nan=False)); tmp.replace(path)

def task(t):
    root,out,stage,im,rel,run,name,rep=t; setup(root)
    path=Path(out)/stage/f'{im}_r{run}_{name.replace("/","_")}_{rep}.json'
    if path.exists():
        saved=json.loads(path.read_text()); assert saved['algorithm']==name and saved['image']==im and saved['run']==run
        return str(path)
    image=load_rgb(exp/'Data'/rel,True)
    seed=c.stable_seed('revision',im,run,name,rep,stage)
    evseed=c.e4_evaluation_seed(im,run)
    p=VC.from_seed(image,evseed if stage=='reference' else c.mo_optimization_seed(im,run))
    start=time.perf_counter()
    if stage=='calibration':
        rng=np.random.default_rng(seed); X=np.array([encode(x) for x in rng.integers(2,256,size=(600,3))]); n=600
    elif name in c.ALGORITHMS_SO:
        r=scalar.run_algo(name,Adapter(p),seed); X=np.array([encode(r.best_levels_rgb)]); n=int(r.evaluations)
    elif name==c.ALGORITHM_MO:
        r=mo(p,population_size=30,max_iterations=100,max_evaluations=600,seed=seed,archive_size=100,rho_max=.70,rho_min=.30,diversity_threshold=.70,injection_fraction=.30); X=np.asarray(r.archive_bits); n=int(r.evaluations)
    else: X,n=external(name,p,seed,3000 if stage=='reference' else 600)
    dt=time.perf_counter()-start
    if not 0<n<=(3000 if stage=='reference' else 600): raise RuntimeError('Budget exceeded')
    q=p if stage in ('reference','calibration') else VC.from_seed(image,evseed)
    F=np.array([q.evaluate_bits24(x)[0] for x in X]);
    if not np.isfinite(F).all() or np.any(F<LO-1e-10) or np.any(F>HI+1e-10): raise RuntimeError('Invalid objective values')
    atomic(path,dict(image=im,run=run,algorithm=name,rep=rep,seed=seed,evaluation_seed=evseed,evaluations=n,runtime_s=dt,bits=X.astype(int).tolist(),F=F.tolist())); return str(path)

def raw_original(im,run,block):
    raw={a:block.loc[block.algorithm==a,m.COLS].to_numpy(float) for a in c.ALGORITHMS_SO}
    raw[c.ALGORITHM_MO]=pd.read_csv(old/'mo_archives_common_eval'/f'{im}_r{run}_mo_archive_common_eval.csv')[m.COLS].to_numpy(float); return raw

def indicators(rows,condition,im,run,raw,lo,hi,reference,hvref):
    R=m.nondominated(m.normalize(reference,lo,hi))
    if condition in ('Expanded common reference set','Independent reference set','E7'): R=np.unique(R,axis=0)
    for a,F in raw.items():
        A=m.nondominated(m.normalize(F,lo,hi)); rows.append(dict(condition=condition,experiment_id=im,run_index=run,algorithm=a,hypervolume=m.hv_recursive(A,hvref),igd=m.igd(A,R),epsilon_additive=m.eps_add(A,R),set_size=len(A)))

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('stage',choices=['pilot','calibration','e7','reference','analysis']); ap.add_argument('--root',type=Path,default=ROOT); ap.add_argument('--workers',type=int,default=4); args=ap.parse_args(); setup(args.root)
    out=args.root/'Revision'/'New_Results'/'E7_E8'/'Complete_v1'; out.mkdir(parents=True,exist_ok=True)
    manifest=pd.read_csv(exp/'Outputs'/'Manifests'/'dataset_manifest.csv'); val=manifest[(manifest.dataset=='BSDS500')&(manifest.split=='validation')].sort_values('experiment_id'); train=pd.DataFrame([dict(experiment_id='CAL_'+p.stem,relative_to_data=str(p.relative_to(exp/'Data'))) for p in sorted((exp/'Data'/'BSR'/'BSDS500'/'data'/'images'/'train').glob('*.jpg'))])
    if len(val)!=100 or len(train)!=200: raise RuntimeError(f'Unexpected partitions {len(val)}/{len(train)}')
    names=c.ALL_ALGORITHMS+EXTRA; stage=args.stage
    if stage!='analysis':
        jobs=[]
        if stage=='calibration':
            for r in train.sample(30,random_state=20261201).itertuples(): jobs.append((str(args.root),str(out),stage,r.experiment_id,r.relative_to_data,1,'sample',0))
        else:
            for r in (val.head(1) if stage=='pilot' else val).itertuples():
                for run in (range(1,2) if stage=='pilot' else range(1,6)):
                    for name in (['NSGA-II','MOEA/D','RVEA'] if stage=='reference' else names):
                        for rep in (range(3) if stage=='reference' else range(1)): jobs.append((str(args.root),str(out),stage,r.experiment_id,r.relative_to_data,run,name,rep))
        (out/stage).mkdir(exist_ok=True)
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for i,result in enumerate(pool.map(task,jobs),1): print(f'{stage} {i}/{len(jobs)} {Path(result).name}',flush=True)
        return
    def read(stage,im,run,name,rep=0): return json.loads((out/stage/f'{im}_r{run}_{name.replace("/","_")}_{rep}.json').read_text())
    cal=[json.loads(p.read_text()) for p in (out/'calibration').glob('*.json')]; assert len(cal)==30
    C=np.vstack([x['F'] for x in cal]); lo=C.min(0); hi=C.max(0); assert np.all(hi>lo)
    so=pd.read_csv(old/'e4_singleobjective_common_eval.csv'); groups=list(so.groupby(['experiment_id','run_index'])); assert len(groups)==500
    # Fixed global HV reference for calibration, including all original points outside calibration range.
    mx=np.max(np.vstack([np.vstack(list(raw_original(im,int(run),b).values())) for (im,run),b in groups]),axis=0)
    hvcal=np.maximum(1.1,(mx-lo)/(hi-lo)+.1); atomic(out/'E8_Calibration_Bounds.json',dict(lo=lo.tolist(),hi=hi.tolist(),hv_reference=hvcal.tolist(),clipping=False))
    rows=[]; runtime=[]
    for i,((im,run),b) in enumerate(groups,1):
        run=int(run); orig=raw_original(im,run,b); pool=np.vstack(list(orig.values())); records=[read('e7',im,run,a) for a in names]; new={x['algorithm']:np.asarray(x['F']) for x in records}; expanded=np.vstack([pool,*new.values()]); independent=np.vstack([read('reference',im,run,a,r)['F'] for a in ['NSGA-II','MOEA/D','RVEA'] for r in range(3)])
        for condition,l,h,ref,hvr in [('Original E4 condition',pool.min(0),pool.max(0),pool,np.full(4,1.1)),('Fixed theoretical normalization',LO,HI,pool,np.full(4,1.1)),('Calibration-based normalization',lo,hi,pool,hvcal),('Expanded common reference set',LO,HI,expanded,np.full(4,1.1)),('Independent reference set',LO,HI,independent,np.full(4,1.1))]: indicators(rows,condition,im,run,orig,l,h,ref,hvr)
        indicators(rows,'E7',im,run,new,LO,HI,np.vstack(list(new.values())),np.full(4,1.1))
        runtime.extend(dict(experiment_id=im,run_index=run,algorithm=x['algorithm'],runtime_s=x['runtime_s'],evaluations=x['evaluations']) for x in records)
        print(f'analysis {i}/500',flush=True)
    df=pd.DataFrame(rows); df.to_csv(out/'All_Indicators.csv',index=False); cols=['hypervolume','igd','epsilon_additive','set_size']; summary=df.groupby(['condition','algorithm'])[cols].median().reset_index(); summary.to_csv(out/'All_Medians.csv',index=False)
    table=[]
    for condition,b in summary[summary.condition!='E7'].groupby('condition'):
        x=b[b.algorithm==c.ALGORITHM_MO].iloc[0]; table.append(dict(condition=condition,median_HV=x.hypervolume,median_IGD=x.igd,median_epsilon=x.epsilon_additive,rank='/'.join(str(int(b[k].rank(ascending=k!='hypervolume',method='min').loc[x.name])) for k in cols[:3]),comparator_count=5))
    original=pd.read_csv(old/'e4_pareto_metrics.csv'); base=df[df.condition=='Original E4 condition'].merge(original,on=['experiment_id','run_index','algorithm'],suffixes=('_new','_old'),validate='one_to_one'); assert len(base)==2500
    for k in cols: assert np.allclose(base[k+'_new'],base[k+'_old'],atol=1e-10,rtol=1e-9),k
    pd.DataFrame(table).to_csv(out/'Table_12_Final.csv',index=False)
    rt=pd.DataFrame(runtime); rt.to_csv(out/'E7_Runtime.csv',index=False); summary[summary.condition=='E7'].merge(rt.groupby('algorithm').runtime_s.median().reset_index(),on='algorithm').to_csv(out/'Table_11_Final.csv',index=False)
    from scipy.stats import friedmanchisquare,wilcoxon,rankdata
    stats=[]; pairs=[]; e7=df[df.condition=='E7'].groupby(['experiment_id','algorithm'])[cols].median().reset_index()
    for metric in cols[:3]:
        w=e7.pivot(index='experiment_id',columns='algorithm',values=metric)
        for label,algs in [('all',names),('pareto',[c.ALGORITHM_MO]+EXTRA),('scalar',c.ALGORITHMS_SO)]:
            s,p=friedmanchisquare(*[w[a] for a in algs]); stats.append(dict(metric=metric,group=label,statistic=s,p=p)); tests=[]
            from itertools import combinations
            for a,b in combinations(algs,2):
                d=(w[a]-w[b]).to_numpy(); nz=d[d!=0]; ranks=rankdata(abs(nz)); effect=float(np.sum(np.sign(nz)*ranks)/sum(ranks)) if len(nz) else 0.; p=float(wilcoxon(d).pvalue) if len(nz) else 1.; tests.append(dict(metric=metric,group=label,a=a,b=b,p=p,rank_biserial=effect))
            prev=0
            for j,x in enumerate(sorted(tests,key=lambda x:x['p'])): prev=max(prev,min(1,x['p']*(len(tests)-j))); x['holm_p']=prev; pairs.append(x)
    pd.DataFrame(stats).to_csv(out/'Friedman.csv',index=False); pd.DataFrame(pairs).to_csv(out/'Pairwise_Holm.csv',index=False)
    atomic(out/'Validation.json',dict(original_regression=True,blocks=500,table12_rows=len(table),table11_methods=len(names),calibration_images=30,reference_runs=4500))
    print('UPLOAD:',shutil.make_archive(str(out),'zip',root_dir=out))
if __name__=='__main__': main()
