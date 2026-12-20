def v4_component():
    # Only the minute network is reused. Histories in this run have the same
    # V4 format plus a new geo section that the V4 network ignores.
    if V4_PATH.is_file():
        with ZipFile(V4_PATH) as old:
            meta=json.loads(old.read('metadata.json'))
            if (meta.get('revision')==rev and meta.get('files')==EXPECTED_FILES
                    and meta.get('raw_rows')==row_count and meta.get('folds')==BOUNDS
                    and meta.get('last_history_day')==last and meta.get('signature')==V4_SIGNATURE):
                print('Reusing matching V4 minute model')
                return json.loads(old.read('network.json')),json.loads(old.read('metrics.json')),'existing V4'
            print('Different V4 metadata. Rebuilding locally.')
    print('Building the V4 minute model from the same source pass')
    net=fit(False)
    results=evaluate(net)
    net=fit(True)
    weights=[[m.weight.detach().tolist(),m.bias.detach().tolist()] for m in net if isinstance(m,nn.Linear)]
    return weights,results,'rebuilt V4'

def write_bundle():
    weights,v4metrics,source=v4_component()
    models=fit_experts(True)
    metadata=dict(revision=rev,files=EXPECTED_FILES,raw_rows=row_count,
        eligible_events=int(split_counts.sum()),counts=split_counts.tolist(),last_history_day=last,
        bands=BANDS,experts=len(models),temperature=report['temperature'],catboost=catboost.__version__,
        v4_source=source,signature=run_id,seed=SEED,iterations=ITERATIONS,train_id=TRAIN_ID,
        source='https://huggingface.co/datasets/'+repo)
    target=ROOT/'fog_offline_v5.zip'
    local=work/target.name
    with ZipFile(local,'w',compression=ZIP_DEFLATED,compresslevel=3) as out:
        for path,_ in tqdm(files):
            with ZipFile(path) as z:
                for name in z.namelist():
                    if name.startswith('history/'): out.writestr(name,z.read(name))
        for name,obj in [('metadata',metadata),('metrics',dict(v4=v4metrics,v5=report)),('network',weights)]:
            out.writestr(name+'.json',json.dumps(obj,indent=2,allow_nan=False))
        out.writestr('predict_v5.py',PREDICT_SOURCE)
        out.writestr('requirements.txt','numpy\ncatboost=='+catboost.__version__+'\n')
        out.writestr('README.txt',"""Extract predict_v5.py and requirements.txt beside the ZIP.
Install requirements, then use:
from predict_v5 import FogV5
m = FogV5('fog_offline_v5.zip')
print(m.predict('22436','BSB','arrival','2026-10-21T14:00','PRYJ'))
Supply local scheduled IST date and time at the target, and previous scheduled station.
Kinds: arrival, departure (positive dwell), origin (first departure).
V4 returns signed delay minutes. CatBoost estimates four probabilities summing to 1.
Bounds: <=10 including early, (10,30], (30,60], >60 minutes.
Zero station_reports means fallback. These are not missed-connection probabilities.
Evaluation uses separate chronological fits. Production was refitted on all eligible events.
Source: https://huggingface.co/datasets/jananisrik/indian-railways-runs (GPL-3.0).
""")
        for i,m in enumerate(models):
            file=work/f'export-{i}.cbm'
            m.save_model(str(file))
            out.write(file,f'catboost/{i}.cbm')
    with ZipFile(local) as z:
        assert z.testzip() is None and sum(n.startswith('history/') for n in z.namelist())==EXPECTED_FILES
    combined=FogV5(local)
    for n,s,k,dt,prev in [('22436','BSB','arrival','2026-10-21T14:00','PRYJ'),
                          ('12957','JP','departure','2026-10-22T02:50','AII'),
                          ('13258','ANVT','origin','2026-10-21T13:35','')]:
        result=combined.predict(n,s,k,dt,prev)
        x=risk_features(combined.history(n),s,KINDS.index(k),datetime.fromisoformat(dt),prev)
        expected=probabilities(models,np.asarray([x],dtype=np.float32),report['temperature'])[0]
        np.testing.assert_allclose(list(result['probabilities'].values()),expected,atol=1e-6)
        assert abs(sum(result['probabilities'].values())-1)<1e-6 and np.isfinite(result['delay_minutes'])
        if source=='existing V4':
            old=OfflineModel(V4_PATH).predict(n,s,k,dt,prev)
            assert abs(result['delay_minutes']-old['delay_minutes'])<.001
        print(n,s,k,result)
    pending=target.with_suffix('.pending')
    shutil.copyfile(local,pending)
    with ZipFile(pending) as z: assert z.testzip() is None
    pending.replace(target)
    print('Download this combined export:',target,round(target.stat().st_size/1e6,1),'MB')
    return target

bundle=write_bundle()
