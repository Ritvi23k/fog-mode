import os,shutil,zipfile
from zipfile import ZIP_DEFLATED
from concurrent.futures import ThreadPoolExecutor

# Only historical station coordinates and kilometre readings are used.
def locations(raw,number):
    by_code=defaultdict(list)
    for row in csv.reader(io.StringIO(raw.decode('utf-8-sig'))):
        if len(row)<24 or row[1]!=number or row[6]!='1' or not row[5] or not row[23]:
            continue
        try:
            dt=datetime.fromisoformat(row[23].replace('Z','+00:00'))
            if dt.tzinfo is None: continue
            day=max(row[0],dt.astimezone(IST).date().isoformat())
            lat,lon,km=[float(row[i] or -1) for i in (19,20,18)]
            if not (6<=lat<=38 and 67<=lon<=98): lat=lon=-1
            if not (0<=km<=6000): km=-1
            if lat!=-1 or km!=-1: by_code[row[5]].append((day,lat,lon,km))
        except ValueError:
            continue
    return by_code

def snapshot(obs,geo,cut):
    table=history(obs,cut)
    out={}
    for code,records in geo.items():
        past=[r for r in records if r[0]<cut]
        if not past: continue
        out[code]=[median(col) if col else -1 for col in
                   ([r[i] for r in past if r[i]!=-1] for i in (1,2,3))]
    table['geo']=out
    return table

# Columns 0:22 are exactly V4. Next four are historical location and distance.
# Last five columns: signed label, event, fold, V4 sample flag, split.
# Split 0 = fit, 1 = calibration, 2 = winter, 3 = final only.
def make_train(raw,number):
    count,obs=labels(raw,number)
    geo=locations(raw,number)
    rng=random.Random('offline-v4-'+number)
    data=np.empty((len(obs),31),dtype=np.float32)
    cursor=0
    latest=''
    for fold,lo,hi in [(-1,'0001-01-01',BOUNDS[0])]+[
            (i,a,b) for i,(a,b) in enumerate(zip(BOUNDS,BOUNDS[1:]))]:
        pool=[r for r in obs if lo<=r[0]<hi and max(r[1],r[4].date().isoformat())<BOUNDS[-1]]
        if not pool: continue
        table=snapshot(obs,geo,lo)
        for k in range(3):
            events=[r for r in pool if r[3]==k]
            eligible=[j for j,r in enumerate(events) if r[1]<hi and r[4].date().isoformat()<hi]
            limit=192 if fold==WINTER else 64
            selected=set(rng.sample(eligible,min(limit,len(eligible)))) if fold>=0 else set()
            for j,(day,reported,code,kind,dt,prev,y) in enumerate(events):
                available=max(day,reported,dt.date().isoformat())
                latest=max(latest,available)
                split=3
                if available<'2025-09-01': split=0
                elif '2025-09-01'<=day and available<BOUNDS[WINTER]: split=1
                elif BOUNDS[WINTER]<=day and available<BOUNDS[WINTER+1]: split=2
                data[cursor]=risk_features(table,code,k,dt,prev)+[y,k,fold,j in selected,split]
                cursor+=1
    final=snapshot(obs,geo,BOUNDS[-1])
    assert cursor==sum(final.get(str(k),[0,0])[1] for k in range(3))
    assert np.isfinite(data[:cursor]).all()
    return count,latest,final,data[:cursor]

def checked(path,names):
    with ZipFile(path) as z:
        m=json.loads(z.read('batch.json'))
        if m['names']!=names or m['run']!=run_id or z.testzip() is not None:
            raise ValueError('Bad batch')
        return m

def save_copy(src,dst):
    tmp=dst.with_suffix(dst.suffix+'.partial')
    shutil.copyfile(src,tmp)
    tmp.replace(dst)

def batch(start,group):
    path=work/f'{start:05}.zip'
    saved=cache/path.name
    names=[Path(e['rfilename']).stem for e in group]
    if saved.exists():
        if not path.exists(): shutil.copyfile(saved,path)
        try: return path,checked(path,names)
        except (ValueError,KeyError,OSError,zipfile.BadZipFile):
            print('Rebuilding damaged batch',start)
    meta=dict(names=names,run=run_id,rows=0,last='',counts=[0]*4)
    with ZipFile(path,'w',compression=ZIP_DEFLATED,compresslevel=3) as z, ThreadPoolExecutor(4) as pool:
        for i in range(0,len(group),4):
            for n,raw in zip(names[i:i+4],pool.map(fetch,group[i:i+4])):
                num,last,table,a=make_train(raw,n)
                meta['rows']+=num
                meta['last']=max(meta['last'],last)
                meta['counts']=(np.asarray(meta['counts'])+np.bincount(a[:,-1].astype(int),minlength=4)).tolist()
                z.writestr('history/'+n+'.json',json.dumps(table,allow_nan=False,separators=(',',':')))
                buf=io.BytesIO()
                np.save(buf,a,allow_pickle=False)
                z.writestr('rows/'+n+'.npy',buf.getvalue())
    with ZipFile(path,'a') as z: z.writestr('batch.json',json.dumps(meta))
    checked(path,names)
    save_copy(path,saved)
    return path,meta

def arrays(path):
    with ZipFile(path) as z:
        for name in z.namelist():
            if name.startswith('rows/'):
                yield np.load(io.BytesIO(z.read(name)),allow_pickle=False)

def prepare_all():
    files=[]
    for i in tqdm(range(0,len(items),32)):
        files.append(batch(i,items[i:i+32]))
    assert sum(m['rows'] for _,m in files)==EXPECTED_ROWS
    assert sum(len(m['names']) for _,m in files)==EXPECTED_FILES
    counts=np.sum([m['counts'] for _,m in files],axis=0)
    print('Files',EXPECTED_FILES,'raw rows',EXPECTED_ROWS,'eligible events',int(counts.sum()))
    print('Fit / calibration / winter / remaining',counts.tolist())
    return files,counts,max(m['last'] for _,m in files)

run_id=hashlib.sha256((rev+digest+PREP_ID).encode()).hexdigest()[:20]
cache=ROOT/('checkpoints-'+run_id)
work=LOCAL/run_id
for directory in (cache,work): directory.mkdir(parents=True,exist_ok=True)
files,split_counts,last=prepare_all()
