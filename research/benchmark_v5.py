"""Replay the frozen 18-journey comparison with the local V5 export."""
from pathlib import Path
import csv, json, sys
from statistics import mean,median
from datetime import datetime
from zipfile import ZipFile
import numpy as np

root=Path(__file__).resolve().parent
data=root/'data'/'holdout'
archive=Path(sys.argv[1]).expanduser()
with ZipFile(archive) as z:
    meta=json.loads(z.read('metadata.json'))
    assert len(set(n for n in z.namelist() if n.startswith('history/')))==meta['files']==12935
    assert len([n for n in z.namelist() if n.endswith('.cbm')])==meta['experts']
    assert z.testzip() is None
    prior=np.array(json.loads(z.read('metrics.json'))['v5']['prior'])
# Use the project's predictor sources, not Python supplied by the archive.
exec((root/'offline_v4/predict.py').read_text())
exec((root/'offline_v5/predict.py').read_text())
model=FogV5(archive)
trips=json.loads((data/'predictions.json').read_text())
rows=list(csv.DictReader((data/'scores.csv').open()))
inputs=[]
for r in rows:
    n=r['train']
    assert r['date']>meta['last_history_day']
    trip=trips[n+'_'+r['date']]
    i=int(r['halts'])
    prev='' if i==0 else trip['previous'] if i==1 else trip['steps'][i-2]['code']
    if i: assert trip['steps'][i-1]['code']==r['station']
    dt=datetime.fromisoformat(r['offline_schedule']).replace(tzinfo=None)
    pred=OfflineModel.predict(model,n,r['station'],r['kind'],dt,prev)
    r.update(minutes=pred['delay_minutes'],reports=pred['station_reports'])
    inputs.append(risk_features(model.history(n),r['station'],KINDS.index(r['kind']),dt,prev))
p=probabilities(model.models,np.asarray(inputs,dtype=np.float32),meta['temperature'])
assert np.allclose(p.sum(axis=1),1)
for r,q in zip(rows,p):
    y=float(r['actual_delay'])
    r.update(dict(zip(BANDS,q.tolist())))
    r.update(new_error=abs(y-r['minutes']),risk=float(q[2:].sum()),late=int(y>30),
        correct=int(q.argmax()==np.searchsorted([10,30,60],y)))
def summary(group):
    runs={r['train']+r['date'] for r in group}
    def avg(k):return mean(float(r[k]) for r in group)
    def weighted(k):return mean(mean(float(r[k]) for r in group if r['train']+r['date']==run) for run in runs)
    return {k:round(v,3) for k,v in dict(n=len(group),old=avg('absolute'),new=avg('new_error'),schedule=avg('on_time_error'),
        run_old=weighted('absolute'),run_new=weighted('new_error'),run_schedule=weighted('on_time_error'),
        within15=mean(r['new_error']<=15 for r in group),within30=mean(r['new_error']<=30 for r in group),
        accuracy=avg('correct'),risk=avg('risk'),actual=avg('late'),brier=mean((r['risk']-r['late'])**2 for r in group),
        baseline_brier=mean((prior[2:].sum()-r['late'])**2 for r in group),fallback=sum(r['reports']==0 for r in group)).items()}
groups={k:[r for r in rows if r['kind']==k] for k in KINDS}
a=groups['arrival']
groups['destination']=[r for r in a if r['terminal']=='True']
for n in sorted({r['train'] for r in a}):groups[n]=[r for r in a if r['train']==n]
results={k:summary(v) for k,v in groups.items()}
(root.parent/'results'/'v5_results.json').write_text(json.dumps(results,indent=2)+'\n')
with (data/'v5_comparison.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
for k,v in results.items():print(k,v if not k.isdigit() else [v['old'],v['new'],v['schedule']])
for r in groups['destination']:
    if r['train'] in ['22436','12957','13258']:print(r['train'],r['date'],round(r['minutes'],1),round(float(r['actual_delay']),1),round(r['risk'],2))
