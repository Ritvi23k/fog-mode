full_model=fit(True)
weights=[[m.weight.detach().tolist(),m.bias.detach().tolist()] for m in full_model if isinstance(m,nn.Linear)]
metadata=dict(revision=rev,files=len(items),raw_rows=row_count,eligible=dict(zip(KINDS,counts.tolist())),
              last_history_day=last,folds=BOUNDS,test_start=BOUNDS[WINTER],test_end_exclusive=BOUNDS[WINTER+1],
              signature=signature,epochs=EPOCHS,seed=SEED,source='https://huggingface.co/datasets/'+repo,
              evaluation='Separate past-only fit. At most 192 winter labels per train per target.')
target=ROOT/'fog_offline_v4.zip'
local=work/target.name
with ZipFile(local,'w',compression=ZIP_DEFLATED,compresslevel=3) as out:
    for path in tqdm(shards):
        with ZipFile(path) as z:
            for name in z.namelist():
                if name.startswith('history/'):
                    out.writestr(name,z.read(name))
    for name,obj in [('metadata',metadata),('network',weights),('metrics',metrics)]:
        out.writestr(name+'.json',json.dumps(obj,allow_nan=False,indent=2))
    out.writestr('predict.py',PREDICT_SOURCE)
    out.writestr('README.txt',"""Extract predict.py beside the ZIP and install numpy. In Python:
from predict import OfflineModel
model = OfflineModel('fog_offline_v4.zip')
print(model.predict('22436','BSB','arrival','2026-10-21T14:00','PRYJ'))
Use arrival, departure (positive scheduled dwell), or origin (first departure).
Supply scheduled target date and time in IST and preceding scheduled halt code.
Outputs are signed delay minutes. Negative means early. No current-run inputs.
Zero station reports indicates fallback. Use the timetable separately to validate routes.
Winter metrics are sampled results of a separate pre-December 2025 calibration.
Source: https://huggingface.co/datasets/jananisrik/indian-railways-runs (GPL-3.0).
""")
with ZipFile(local) as z:
    assert z.testzip() is None
    assert sum(n.startswith('history/') for n in z.namelist())==EXPECTED_FILES
model=OfflineModel(local)
for number,station,kind,stamp,prev in [('22436','BSB','arrival','2026-10-21T14:00','PRYJ'),
    ('12957','JP','departure','2026-10-22T02:50','AII'),('13258','ANVT','origin','2026-10-21T13:35','')]:
    row=features(model.history(number),station,KINDS.index(kind),datetime.fromisoformat(stamp),prev)
    ref=row[5]+15*full_model(torch.from_numpy(transform([row]))).item()
    result=model.predict(number,station,kind,stamp,prev)
    assert abs(result['delay_minutes']-ref)<0.001
    print(number,station,kind,result)
tmp=target.with_suffix('.partial')
shutil.copyfile(local,tmp)
with ZipFile(tmp) as z: assert z.testzip() is None
tmp.replace(target)
print('Download this file:',target,round(target.stat().st_size/1e6,1),'MB')
