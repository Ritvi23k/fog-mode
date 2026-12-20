"""Fetch the pinned public CSV snapshot. Only the latest runs of large files are needed."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess

DATA = Path(__file__).resolve().parent / 'data'
REV = '3db278dd078a1d1f9965bcadd830d72c76f7f8dc'
REPO = 'jananisrik/indian-railways-runs'
MANIFEST = DATA/'manifest.json'
GIT = ['git', '--git-dir='+str(DATA/'runs.git')]
URL = 'https://huggingface.co/datasets/'+REPO
TAIL = 131072


def fetch(e):
    path = e['rfilename']
    dest = DATA/'tails'/Path(path).name
    size = min(TAIL, e['size'])
    if dest.exists() and dest.stat().st_size in (size, e['size']):
        return
    tmp = dest.with_suffix('.part')
    cmd = ['curl','-fsSL','--retry','3','--max-time','90','--range',
           f"{e['size']-size}-{e['size']-1}",f'{URL}/resolve/{REV}/{path}','-o',str(tmp)]
    if subprocess.run(cmd).returncode == 0 and tmp.stat().st_size in (size,e['size']):
        tmp.replace(dest)
    else:
        print('Retry needed', path, flush=True)


def manifest():
    data = json.loads(MANIFEST.read_text())
    assert data['sha']==REV and data['id']==REPO
    return [e for e in data['siblings'] if e['rfilename'].endswith('.csv')]


if __name__ == '__main__':
    import sys
    DATA.mkdir(exist_ok=True)
    if not MANIFEST.exists():
        subprocess.run(['curl','-fsSL',f'https://huggingface.co/api/datasets/{REPO}/revision/{REV}?blobs=true','-o',str(MANIFEST)],check=True)
    (DATA/'tails').mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [pool.submit(fetch,e) for e in manifest() if 'lfs' in e]
        if '--tails-only' not in sys.argv:
            if not (DATA/'runs.git').exists():
                subprocess.run(['git','init','-q','--bare',str(DATA/'runs.git')],check=True)
            if subprocess.run(GIT+['cat-file','-e',REV],stderr=subprocess.DEVNULL).returncode:
                subprocess.run(GIT+['fetch','--depth=1','--no-tags',URL,REV],check=True)
            subprocess.run(GIT+['update-ref','refs/heads/snapshot',REV],check=True)
        for job in jobs:
            job.result()
