"""Standalone direct forecast API. Only NumPy and the Python standard library."""
from datetime import date, datetime
from math import log1p, sin, cos, tau
from zipfile import ZipFile
from functools import lru_cache
import json
import numpy as np

KINDS = ('arrival','departure','origin')

def season(month):
    return (month%12)//3

def features(table, station, kind, scheduled, previous):
    # Statistics always come from earlier runs, never an observation on this journey.
    k = str(kind)
    base = table.get(k, [0,0])
    stat = table.get(k+':'+station)
    med,count = stat[:2] if stat else base[:1]+[0]
    month = scheduled.month
    weekday = scheduled.weekday()
    hour = scheduled.hour
    z = [float(kind==1),float(kind==2),log1p(base[1]),base[0],log1p(count),med]
    for i,bucket in enumerate((season(month),month,weekday,hour)):
        sub,n = stat[2+i].get(str(bucket),[med,0]) if stat else (med,0)
        z.extend((sub,log1p(n)))
    prev = table.get('0:'+previous) if previous and kind!=2 else None
    z.extend([prev[0] if prev else 0, log1p(prev[1]) if prev else 0])
    for v,p in ((month-1,12),(weekday,7),(hour+scheduled.minute/60,24)):
        z.extend((sin(tau*v/p),cos(tau*v/p)))
    return z

def transform(x):
    x = np.array(x,dtype=np.float32,copy=True)
    cols = [3,5,6,8,10,12,14]
    x[:,cols] = np.arcsinh(x[:,cols]/15)
    x[:,[2,4,7,9,11,13,15]] /= 6
    return x

class OfflineModel:
    def __init__(self, archive):
        self.path = archive
        with ZipFile(archive) as z:
            self.net = json.loads(z.read('network.json'))
            self.meta = json.loads(z.read('metadata.json'))

    @lru_cache(maxsize=16)
    def history(self, number):
        with ZipFile(self.path) as z:
            return json.loads(z.read('history/'+number+'.json'))

    def predict(self, number, station, kind, scheduled_ist, previous=''):
        """Use the target stop's planned local date and time. Preserve leading zeros."""
        number = str(number).zfill(5)
        if not number.isdigit() or len(number)>6:
            raise ValueError('Expected a train number')
        if isinstance(scheduled_ist,str):
            scheduled_ist = datetime.fromisoformat(scheduled_ist)
        if scheduled_ist.tzinfo is not None:
            raise ValueError('Use local IST without an offset')
        if scheduled_ist.date()<=date.fromisoformat(self.meta['last_history_day']):
            raise ValueError('Use a date after the history snapshot for a prospective forecast')
        k = KINDS.index(kind)
        row = features(self.history(number),station.upper(),k,scheduled_ist,previous.upper())
        h = transform([row])
        for i,(w,b) in enumerate(self.net):
            h = h @ np.asarray(w,dtype=np.float32).T + np.asarray(b,dtype=np.float32)
            if i+1<len(self.net):
                h = np.maximum(0,h)
        return dict(delay_minutes=float(row[5]+15*h[0,0]),station_reports=round(np.expm1(row[4])),
                    historical_median=row[5])
