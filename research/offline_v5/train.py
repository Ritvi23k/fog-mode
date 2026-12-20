import gc,catboost,torch
from catboost import CatBoostClassifier
SEED=517
ITERATIONS=110
# Bound memory by partitioning the shuffled train files. Each eligible row goes
# to exactly one expert per fit. No row cap or class rebalancing for CatBoost.
MAX_EVENTS=2_000_000
GPU=torch.cuda.is_available()
print('CatBoost',catboost.__version__,'GPU requested',GPU)

def buckets(a):
    return np.searchsorted([10,30,60],a,side='left').astype(np.int32)

def partitions(final):
    current=[]
    size=0
    for path,m in files:
        n=sum(m['counts']) if final else m['counts'][0]
        if n==0: continue
        if size>=MAX_EVENTS:
            yield current,size
            current=[]
            size=0
        current.append(path)
        size+=n
    if current: yield current,size

def fit_experts(final):
    global GPU
    models=[]
    used=0
    for i,(paths,n) in enumerate(tqdm(list(partitions(final)))):
        label='all' if final else 'past'
        target=cache/f'{TRAIN_ID}-{label}-{i}.cbm'
        local=work/target.name
        model=CatBoostClassifier()
        if target.exists():
            shutil.copyfile(target,local)
            model.load_model(str(local))
        else:
            x=np.empty((n,26),dtype=np.float32)
            y=np.empty(n,dtype=np.int32)
            pos=0
            for path in paths:
                for a in arrays(path):
                    if not final: a=a[a[:,-1]==0]
                    end=pos+len(a)
                    x[pos:end]=a[:,:26]
                    y[pos:end]=buckets(a[:,26])
                    pos=end
            assert pos==n and np.array_equal(np.unique(y),np.arange(4))
            config=dict(loss_function='MultiClass',iterations=ITERATIONS,depth=6,learning_rate=0.12,
                random_seed=SEED+i,border_count=64,allow_writing_files=False,verbose=False,thread_count=2)
            if GPU:
                try:
                    model=CatBoostClassifier(**config,task_type='GPU',devices='0',gpu_ram_part=0.75)
                    model.fit(x,y)
                except catboost.CatBoostError as exc:
                    print('GPU failed, using CPU',str(exc)[:200])
                    GPU=False
            if not GPU:
                model=CatBoostClassifier(**config,task_type='CPU')
                model.fit(x,y)
            model.save_model(str(local))
            save_copy(local,target)
            del x,y
            gc.collect()
        assert list(model.classes_)==[0,1,2,3]
        models.append(model)
        used+=n
    assert used==int(split_counts.sum() if final else split_counts[0])
    print('Training events',used,'experts',len(models))
    return models

def evaluation_rows():
    # Fixed uniform reservoir by random priority, independent of delay and train.
    rng=np.random.default_rng(521)
    reservoirs={}
    prior=np.zeros(4)
    for path,_ in tqdm(files):
        for a in arrays(path):
            prior+=np.bincount(buckets(a[a[:,-1]==0,26]),minlength=4)
            for split,cap in [(1,65000),(2,150000)]:
                rows=a[a[:,-1]==split]
                if not len(rows): continue
                parts=reservoirs.setdefault(split,[])
                parts.append((rng.random(len(rows)),rows))
                if len(parts)>=256:
                    keys=np.concatenate([k for k,_ in parts])
                    idx=np.argsort(keys)[:cap]
                    reservoirs[split]=[(keys[idx],np.concatenate([v for _,v in parts])[idx])]
    out=[]
    for s,cap in [(1,65000),(2,150000)]:
        pieces=reservoirs[s]
        ix=np.argsort(np.concatenate([k for k,_ in pieces]))[:cap]
        out.append(np.concatenate([v for _,v in pieces])[ix])
    return out[0],out[1],prior/prior.sum()

def logloss(p,y):
    return float(-np.log(np.clip(p[np.arange(len(y)),y],1e-12,1)).mean())

def assess(models):
    cal,test,prior=evaluation_rows()
    assert np.all(cal[:,-1]==1) and np.all(test[:,-1]==2)
    raw=probabilities(models,cal[:,:26])
    yc=buckets(cal[:,26])
    def scale(p,t):
        q=p**(1/t)
        return q/q.sum(axis=1,keepdims=True)
    temp=float(min(np.linspace(.6,1.8,49),key=lambda t:logloss(scale(raw,t),yc)))
    p0=probabilities(models,test[:,:26])
    p=scale(p0,temp)
    y=buckets(test[:,26])
    assert np.allclose(p.sum(axis=1),1) and np.isfinite(p).all()
    report=dict(temperature=temp,calibration_rows=len(cal),winter_rows=len(test),
                prior=prior.tolist(),by_target={})
    for name,mask in [('overall',np.ones(len(test),dtype=bool))]+[
            (name,test[:,27]==k) for k,name in enumerate(KINDS)]:
        if not mask.any(): continue
        q,t=p[mask],y[mask]
        actual=(t>=2)
        risk=q[:,2:].sum(axis=1)
        report['by_target'][name]=dict(rows=len(t),accuracy=float((q.argmax(1)==t).mean()),
            log_loss=logloss(q,t),uncalibrated_loss=logloss(p0[mask],t),
            baseline_loss=logloss(np.broadcast_to(prior,q.shape),t),
            brier_over30=float(np.mean((risk-actual)**2)),
            baseline_brier_over30=float(np.mean((prior[2:].sum()-actual)**2)),
            predicted_over30=float(risk.mean()),observed_over30=float(actual.mean()),
            confusion_matrix=np.bincount(4*t+q.argmax(1),minlength=16).reshape(4,4).tolist())
    print('Calibration temperature',temp)
    for k,v in report['by_target'].items():
        print(k,'rows',v['rows'],'accuracy',round(100*v['accuracy'],2),'%',
              'log loss vs baseline',round(v['log_loss'],4),round(v['baseline_loss'],4),
              'Brier >30 vs baseline',round(v['brier_over30'],4),round(v['baseline_brier_over30'],4))
    return report

evaluation=fit_experts(False)
report=assess(evaluation)
del evaluation
gc.collect()
