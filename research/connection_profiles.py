"""Estimate minute distributions inside V5's four bands from archived reports."""
import json
import random
from collections import Counter
from pathlib import Path
from build_timetables import sources
from fetch_timetables import manifest, REV
from functools import lru_cache
from datetime import datetime
from runpy import run_path

# Supply the imports normally provided by the earlier notebook cells.
labels=run_path(str(Path(__file__).parent/'offline_v4/prepare.py'),
                init_globals={'lru_cache':lru_cache,'datetime':datetime})['labels']

def build():
    entries=random.Random(517).sample([e for e in manifest() if 'lfs' not in e],256)
    profiles=[[Counter() for _ in range(4)] for _ in range(3)]
    for entry,raw in sources(entries,False):
        _,events=labels(raw,Path(entry['rfilename']).stem)
        for day,report,_,kind,dt,_,delay in events:
            if max(day,report,dt.date().isoformat())>'2026-09-01': continue
            band=sum(delay>limit for limit in (10,30,60))
            profiles[kind][band][int(delay)]+=1
    print([[sum(c.values()) for c in row] for row in profiles])
    assert all(c for group in profiles for c in group)
    path=Path(__file__).resolve().parents[1]/'backend'/'connection_profiles.json'
    path.write_text(json.dumps(dict(revision=REV,files=len(entries),profiles=profiles)))

if __name__=='__main__':
    build()
