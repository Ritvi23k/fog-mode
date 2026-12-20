import json,io,zipfile
from zipfile import ZipFile
from pathlib import Path
from tempfile import TemporaryDirectory
base=Path(__file__).resolve().parents[1]
cells=json.loads((base/'Fog_Mode_Offline_v5.ipynb').read_text())['cells']
items=[dict(rfilename=str(p)) for p in sorted((base/'data').glob('[0-9]*.csv'))]
def fetch(e):return Path(e['rfilename']).read_bytes()
EXPECTED_FILES=len(items)
EXPECTED_ROWS=sum(len(fetch(e).splitlines())-1 for e in items)
rev=digest=repo='smoke'
tqdm=lambda x:x
with TemporaryDirectory() as temp:
    ROOT=Path(temp)/'drive'
    LOCAL=Path(temp)/'local'
    V4_PATH=Path(temp)/'fog_offline_v4.zip'
    for cell in cells:
        if cell['cell_type']!='code' or int(cell['id'][-2:])<=4:continue
        code=''.join(cell['source']).replace('MAX_EVENTS=2_000_000','MAX_EVENTS=100_000')
        exec(code)
        if 'PREP_ID=' in code:
            shutil.rmtree(LOCAL)
            exec(code)
    assert buckets([-2,0,10,11,30,31,60,61]).tolist()==[0,0,0,1,1,2,2,3]
    with ZipFile(bundle) as z,ZipFile(V4_PATH,'w') as out:
        meta=json.loads(z.read('metadata.json'))
        assert meta['experts']>=2
        meta.update(folds=BOUNDS,signature=V4_SIGNATURE)
        out.writestr('metadata.json',json.dumps(meta))
        out.writestr('metrics.json',json.dumps(json.loads(z.read('metrics.json'))['v4']))
        for name in z.namelist():
            if name.startswith('history/') or name=='network.json':out.writestr(name,z.read(name))
    bundle=write_bundle()
    assert FogV5(bundle).meta['v4_source']=='existing V4'
    print('V5 round trip and both V4 paths passed')
