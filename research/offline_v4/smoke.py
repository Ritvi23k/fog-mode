"""Run notebook cells on local sample CSVs, bypassing only Colab storage and downloads."""
import json,io,zipfile
from zipfile import ZipFile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
base=Path(__file__).resolve().parents[1]
cells=json.loads((base/'Fog_Mode_Offline_v4.ipynb').read_text())['cells']
items=[dict(rfilename=str(p)) for p in sorted((base/'data').glob('[0-9]*.csv'))]
def fetch(e):return Path(e['rfilename']).read_bytes()
EXPECTED_FILES=len(items)
EXPECTED_ROWS=sum(len(fetch(e).splitlines())-1 for e in items)
rev=digest=repo='smoke'
tqdm=lambda iterable:iterable
with TemporaryDirectory() as temp:
    ROOT=Path(temp)/'drive'
    LOCAL=Path(temp)/'local'
    for c in cells:
        if c['cell_type']=='code' and int(c['id'][-2:])>3:
            code=''.join(c['source'])
            exec(code)
            if 'PREP_ID=' in code:
                shutil.rmtree(LOCAL)
                exec(code)
    assert model.predict('22436','BSB','arrival','2026-10-21T14:00','PRYJ')['station_reports']==0
    assert model.predict('22436','CNB','arrival','2026-10-21T10:08','NDLS')['station_reports']>0
    assert model.predict('12957','JP','departure','2026-10-22T02:50','AII')['station_reports']>0
    try:
        model.predict('22436','BSB','arrival','2025-01-01T14:00','PRYJ')
        raise AssertionError('Historical leakage guard did not run')
    except ValueError:
        pass
    print('Sample training, restart and export passed')
