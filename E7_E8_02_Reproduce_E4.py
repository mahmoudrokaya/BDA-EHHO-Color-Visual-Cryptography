#!/usr/bin/env python3
"""Read-only E4 regression and preliminary E8 analysis; imports original metrics."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from datetime import datetime
import shutil
import zipfile
import numpy as np
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(r'D:\48\481\New Papers\BDA_To_HHO_paper'))
    parser.add_argument('--limit', type=int, default=0, help='Diagnostic pilot only; 0 = all 500 blocks')
    args = parser.parse_args()
    root = args.root.resolve()
    exp = root / 'Experiments'
    code = exp / 'Codes'
    original = exp / 'Outputs' / 'E4_Multiobjective_Comparison'
    out = root / 'Revision' / 'New_Results' / 'E7_E8' / '02_E4_Reproduction' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    out.mkdir(parents=True, exist_ok=False)
    # Import existing implementations; never execute their main() or write to original OUT.
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(code / 'E4_Multiobjective_Comparative_Experiment'), str(code / 'Group3_MO_BDA_EHHO')]
    import e4_04_pareto_metrics as m
    import e4_01_common as c
    import g3_02_pareto_archive as a
    provenance = {}
    for module in (m,c,a):
        path = Path(module.__file__).resolve()
        if not path.is_relative_to(code.resolve()):
            raise RuntimeError(f'Unexpected imported module: {path}')
        provenance[module.__name__] = {'path':str(path), 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (out/'Provenance.json').write_text(json.dumps(provenance,indent=2))
    keys = ['experiment_id','run_index','algorithm']
    so = pd.read_csv(original/'e4_singleobjective_common_eval.csv')
    old = pd.read_csv(original/'e4_pareto_metrics.csv')
    groups = list(so.groupby(keys[:2],sort=True))
    if len(groups)!=500 or len(so)!=2000 or len(old)!=2500 or old.duplicated(keys).any():
        raise RuntimeError('Unexpected E4 record counts or duplicate keys')
    if so.experiment_id.nunique()!=100 or not (so.groupby('experiment_id').run_index.nunique()==5).all():
        raise RuntimeError('Unexpected image/run design')
    if args.limit<0: raise ValueError('limit must be nonnegative')
    groups = groups[:args.limit] if args.limit else groups
    rows = []; representative = None
    lo = np.array([0,0,0,2/255]); hi = np.ones(4)
    for i,((image,run),block) in enumerate(groups,1):
        raw = {}
        for alg in c.ALGORITHMS_SO:
            f = block.loc[block.algorithm==alg,m.COLS].to_numpy(float)
            if f.shape!=(1,4): raise RuntimeError(f'Invalid singleton {image}/{run}/{alg}')
            raw[alg]=f
        archive = original/'mo_archives_common_eval'/f'{image}_r{int(run)}_mo_archive_common_eval.csv'
        raw[c.ALGORITHM_MO] = pd.read_csv(archive)[m.COLS].to_numpy(float)
        pooled = np.vstack(list(raw.values()))
        if not len(raw[c.ALGORITHM_MO]) or not np.isfinite(pooled).all(): raise RuntimeError(f'Invalid archive {archive}')
        if np.any(pooled<lo-1e-10) or np.any(pooled>hi+1e-10): raise RuntimeError(f'Theoretical bounds violated: {image}/{run}')
        for condition,ideal,nadir in [('Original E4 condition',pooled.min(0),pooled.max(0)),('Fixed theoretical normalization',lo,hi)]:
            ref=m.nondominated(m.normalize(pooled,ideal,nadir))
            for alg,F in raw.items():
                nd=m.nondominated(m.normalize(F,ideal,nadir))
                rows.append(dict(condition=condition,experiment_id=image,run_index=int(run),algorithm=alg,set_size=len(nd),hypervolume=m.hv_recursive(nd,np.full(4,1.10)),igd=m.igd(nd,ref),epsilon_additive=m.eps_add(nd,ref),mean_nn_distance=m.mean_nn(nd),reference_front_size=len(ref)))
            if representative is None and condition=='Original E4 condition':
                representative=(image,run,{alg:m.nondominated(m.normalize(F,ideal,nadir)) for alg,F in raw.items()})
        if i%10==0 or i==len(groups):
            pd.DataFrame(rows).to_csv(out/'Checkpoint.csv',index=False)
            print(f'{i}/{len(groups)} blocks completed',flush=True)
    data=pd.DataFrame(rows); data.to_csv(out/'All_Indicators.csv',index=False)
    baseline=data[data.condition=='Original E4 condition'].drop(columns='condition')
    comparison=baseline.merge(old,on=keys,suffixes=('_new','_old'),validate='one_to_one')
    if len(comparison)!=len(baseline): raise RuntimeError('Missing original comparison keys')
    metrics=['set_size','hypervolume','igd','epsilon_additive','mean_nn_distance','reference_front_size']
    checks={}
    for col in metrics:
        diff=np.abs(comparison[col+'_new']-comparison[col+'_old'])
        comparison[col+'_abs_diff']=diff
        checks[col]={'max_abs_difference':float(diff.max()),'passed':bool(np.allclose(comparison[col+'_new'],comparison[col+'_old'],rtol=1e-9,atol=1e-10))}
    comparison.to_csv(out/'Regression_Comparison.csv',index=False)
    passed=all(x['passed'] for x in checks.values())
    (out/'Validation.json').write_text(json.dumps({'passed':passed,'blocks':len(groups),'full_run':len(groups)==500,'checks':checks},indent=2))
    if not passed: raise RuntimeError(f'E4 regression failed; inspect {out}')
    summary=data.groupby(['condition','algorithm'])[metrics].median().reset_index()
    summary.to_csv(out/'Run_Level_Medians.csv',index=False)
    image=data.groupby(['condition','algorithm','experiment_id'])[metrics].median().reset_index()
    image.to_csv(out/'Image_Level_Indicators.csv',index=False)
    image.groupby(['condition','algorithm'])[metrics].median().to_csv(out/'Image_Level_Medians.csv')
    if len(groups)==500:
        table=[]
        for condition,block in summary.groupby('condition',sort=False):
            mo=block.loc[block.algorithm==c.ALGORITHM_MO].iloc[0]
            ranks=[int(block[col].rank(ascending=col!='hypervolume',method='min').loc[mo.name]) for col in ['hypervolume','igd','epsilon_additive']]
            table.append(dict(condition=condition,median_HV=mo.hypervolume,median_IGD=mo.igd,median_epsilon=mo.epsilon_additive,rank='/'.join(map(str,ranks)),comparators=5))
        pd.DataFrame(table).to_csv(out/'Table_12_Preliminary.csv',index=False)
    # New plotting only: original indicator functions remain untouched.
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig=plt.figure(figsize=(13,8)); gs=fig.add_gridspec(2,6)
        labels=['HHO','EHHO','BEHHO','BDA–EHHO','MO-BDA–EHHO']
        for j,(col,title) in enumerate([('hypervolume','Hypervolume ↑'),('igd','IGD ↓'),('epsilon_additive','Additive epsilon ↓')]):
            ax=fig.add_subplot(gs[0,2*j:2*j+2]); ax.boxplot([baseline.loc[baseline.algorithm==alg,col] for alg in c.ALL_ALGORITHMS]); ax.set_xticks(range(1,6),labels,rotation=30,ha='right'); ax.set_title(f'{chr(65+j)}. {title}'); ax.grid(axis='y',alpha=.2)
        im,run,sets=representative
        ax=fig.add_subplot(gs[1,:3],projection='3d'); ax2=fig.add_subplot(gs[1,3:])
        for alg,label in zip(c.ALL_ALGORITHMS,labels):
            f=sets[alg]; ax.scatter(f[:,0],f[:,1],f[:,2],label=label,s=15); ax2.scatter(f[:,0],f[:,2],label=label,s=15)
        ax.set(xlabel='Reconstruction error ↓',ylabel='Statistical leakage ↓',zlabel='Robustness loss ↓',title=f'D. Archive projection ({im}, run {run})')
        ax2.set(xlabel='Reconstruction error ↓',ylabel='Robustness loss ↓',title='E. Two-objective projection'); ax2.legend(fontsize=8)
        fig.tight_layout(); fig.savefig(out/'Figure_4_Data_Based.png',dpi=600); fig.savefig(out/'Figure_4_Data_Based.svg'); plt.close(fig)
    except ImportError as exc:
        (out/'Plot_Warning.txt').write_text(str(exc))
    (out/'README.txt').write_text('Original metrics imported without modification. Original E4 pooled normalization and fixed theoretical normalization use HV reference (1.10,)*4. Reference points are pooled nondominated vectors; no independent reference generated. Figure uses run-level boxplots and first sorted block, not necessarily original representative block. Ranks use medians across runs. Pilot outputs are not manuscript results.\n')
    archive=shutil.make_archive(str(out),'zip',root_dir=out)
    print('UPLOAD:',archive,flush=True)

if __name__=='__main__': main()
