"""Direct offline event forecasts for the local tester and connection cards."""
from datetime import date
from functools import lru_cache
import logging
import math
from pathlib import Path
from threading import Lock
from engine import IST, MIN

ARCHIVE = Path(__file__).with_name('models')/'fog_offline_v5.zip'
_lock = Lock()


@lru_cache(maxsize=1)
def _load():
    from models.predict_v5 import FogV5
    return FogV5(ARCHIVE)


def forecasts(number, route, index, instant, day, include_path=False):
    if not ARCHIVE.is_file():
        return None
    try:
        # Share one ensemble and batch all events for this request.
        with _lock:
            return _forecast(number, route, index, instant, day, include_path)
    except Exception:
        logging.exception('V5 forecast unavailable')
        return None


def _forecast(number, route, index, instant, day, include_path):
    from models.predict_v5 import KINDS, OfflineModel, probabilities, risk_features
    import numpy as np
    model = _load()
    if day <= date.fromisoformat(model.meta['last_history_day']):
        return None
    table = model.history(number)
    rows, events = [], []
    def add(j,kind,planned):
        previous = route[j-1]['stationCode'] if j else ''
        code = route[j]['stationCode']
        dt = planned.astimezone(IST).replace(tzinfo=None)
        row = risk_features(table,code,KINDS.index(kind),dt,previous)
        pred = OfflineModel.predict(model,number,code,kind,dt,previous)
        delay = round(pred['delay_minutes'])
        rows.append(row)
        events.append(dict(station=code,kind=kind,scheduled=planned.isoformat(),
                           time=(planned+delay*MIN).isoformat(),delay=delay,
                           reports=pred['station_reports']))
    for j in range(0 if include_path else index,index+1):
        s = route[j]
        if s.get('status') in ('cancelled','skipped'): continue
        if j==0:
            add(j,'origin',instant(s['scheduledDeparture']))
        else:
            arr=instant(s['scheduledArrival'])
            add(j,'arrival',arr)
            if j==index and j<len(route)-1 and s.get('scheduledDeparture'):
                dep=instant(s['scheduledDeparture'])
                if dep>arr: add(j,'departure',dep)
    if not rows: return None
    probs=probabilities(model.models,np.asarray(rows,dtype=np.float32),model.meta['temperature'])
    if not np.isfinite(probs).all(): raise ValueError('Invalid probability')
    for event,p in zip(events,probs):
        # Largest remainder rounding keeps displayed whole percentages at 100.
        scaled=p*100
        values=np.floor(scaled).astype(int)
        values[np.argsort(values-scaled)[:100-int(values.sum())]]+=1
        event['percent']=values.tolist()
        event['probabilities']=p.tolist()
    target=events[-2:] if events[-1]['kind']=='departure' else events[-1:]
    if len(target)==2 and target[1]['time']<target[0]['time']:
        # Independent estimates can conflict. Suppress the impossible time.
        target[1]['time']=None
        target[1]['delay']=None
    return dict(events=target, path=events[:-len(target)] if include_path else [])
