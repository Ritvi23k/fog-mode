import os, shutil
from zipfile import ZIP_DEFLATED
BATCH = 32
signature = hashlib.sha256((rev+digest+str(BOUNDS)+str(BATCH)+PREP_ID).encode()).hexdigest()
cache = ROOT/('batches-'+signature[:12])
cache.mkdir(parents=True,exist_ok=True)
work = LOCAL/signature
work.mkdir(parents=True,exist_ok=True)

def read_meta(path, names):
    with ZipFile(path) as z:
        meta=json.loads(z.read('batch.json'))
        if meta['signature']!=signature or meta['numbers']!=names or z.testzip() is not None:
            raise ValueError('Checkpoint mismatch: '+str(path))
        return meta

def build_shard(start,group):
    path = work/f'{start:05}.zip'
    saved = cache/path.name
    names = [Path(e['rfilename']).stem for e in group]
    if saved.exists():
        if not path.exists():
            shutil.copyfile(saved,path)
        try:
            return path,read_meta(path,names)
        except (ValueError,KeyError,OSError,zipfile.BadZipFile):
            print('Rebuilding incomplete batch',start)
    meta=dict(signature=signature,numbers=names,rows=0,counts=[0,0,0],last='')
    parts=[]
    with ZipFile(path,'w',compression=ZIP_DEFLATED,compresslevel=3) as z, ThreadPoolExecutor(max_workers=4) as pool:
        # Limit raw files in RAM. The complete dataset is never unzipped to disk.
        for i in range(0,len(group),4):
            for number,raw in zip(names[i:i+4],pool.map(fetch,group[i:i+4])):
                n,counts,last,table,arr=prepare(raw,number)
                meta['rows']+=n
                meta['counts']=[a+b for a,b in zip(meta['counts'],counts)]
                meta['last']=max(last,meta['last'])
                parts.append(arr)
                z.writestr('history/'+number+'.json',json.dumps(table,separators=(',',':'),allow_nan=False))
        buf=io.BytesIO()
        np.save(buf,np.concatenate(parts),allow_pickle=False)
        z.writestr('samples.npy',buf.getvalue())
        z.writestr('batch.json',json.dumps(meta))
    read_meta(path,names)
    tmp=saved.with_suffix('.partial')
    shutil.copyfile(path,tmp)
    tmp.replace(saved)
    return path,meta

shards=[]
row_count=0
counts=np.zeros(3,dtype=np.int64)
last=''
for start in tqdm(range(0,len(items),BATCH)):
    path,meta=build_shard(start,items[start:start+BATCH])
    shards.append(path)
    row_count+=meta['rows']
    counts+=meta['counts']
    last=max(last,meta['last'])
print('Source rows',row_count,'Eligible reports',dict(zip(KINDS,counts.tolist())),'Latest',last)
assert len(items)==EXPECTED_FILES and row_count==EXPECTED_ROWS, 'Incomplete source snapshot. Check the manifest and batch totals.'
