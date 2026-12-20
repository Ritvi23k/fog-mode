import csv, io, hashlib, random
from datetime import timedelta, timezone
from collections import Counter,defaultdict
from statistics import median

IST = timezone(timedelta(hours=5,minutes=30))
# Each fold uses a snapshot frozen before its first day.
BOUNDS = ['2023-01-01','2024-01-01','2025-01-01','2025-12-01','2026-03-01','2026-10-10']
WINTER = 3

@lru_cache(maxsize=100000)
def day_start(s):
    return datetime.strptime(s,'%d %b %Y')

def when(row,i):
    t = row[i]
    return day_start(row[i+1]).replace(hour=int(t[:2]),minute=int(t[3:5]))

def labels(raw,number):
    reader = csv.reader(io.StringIO(raw.decode('utf-8-sig')))
    header = next(reader)
    assert [header[i] for i in [0,1,4,5,6,7,9,11,13,21,22,23]] == [
        'date','train_no','seq','station_code','halts_here','sch_arrival','sch_departure',
        'act_arrival','act_departure','departed','reported','reported_at']
    groups = defaultdict(list)
    count = 0
    for r in reader:
        if not r: continue
        count += 1
        if r[1]==number and r[6]=='1' and r[4].isdigit() and r[0] and r[5]:
            groups[r[0]].append(r)
    out = []
    for day,rows in groups.items():
        freq = Counter(int(r[4]) for r in rows)
        previous = ''
        for r in sorted(rows,key=lambda r:int(r[4])):
            seq = int(r[4])
            if freq[seq]!=1:
                previous = ''
                continue
            prev,previous = previous,r[5]
            if r[22]!='1' or not r[23]: continue
            try:
                report = datetime.fromisoformat(r[23].replace('Z','+00:00'))
                if report.tzinfo is None: continue
                report = report.astimezone(IST).replace(tzinfo=None)
                if not seq:
                    if r[21]!='1': continue
                    sched,actual = when(r,9),when(r,13)
                    if sched.date().isoformat()!=day or actual>report: continue
                    pairs = [(2,sched,actual)]
                else:
                    arr,actual = when(r,7),when(r,11)
                    if actual>report: continue
                    pairs = [(0,arr,actual)]
                    if r[21]=='1' and r[9] and r[10] and r[13] and r[14]:
                        try:
                            dep,left = when(r,9),when(r,13)
                            if dep>arr and actual<=left<=report:
                                pairs.append((1,dep,left))
                        except ValueError: pass
                for kind,scheduled,seen in pairs:
                    out.append((day,report.date().isoformat(),r[5],kind,scheduled,prev,
                                (seen-scheduled).total_seconds()/60))
            except (ValueError,OverflowError):
                continue
    return count,out

def history(examples,bound):
    by_kind = defaultdict(list)
    by_stop = defaultdict(list)
    for day,reported,code,k,dt,prev,y in examples:
        if max(day,reported,dt.date().isoformat())>=bound: continue
        by_kind[str(k)].append(y)
        by_stop[str(k)+':'+code].append((dt,y))
    table = {k:[median(a),len(a)] for k,a in by_kind.items()}
    for key,values in by_stop.items():
        groups = [defaultdict(list) for _ in range(4)]
        for dt,y in values:
            for group,b in zip(groups,(season(dt.month),dt.month,dt.weekday(),dt.hour)):
                group[str(b)].append(y)
        table[key]=[median(y for dt,y in values),len(values)]+[
            {b:[median(a),len(a)] for b,a in g.items()} for g in groups]
    return table

def prepare(raw,number):
    n,obs = labels(raw,number)
    rng = random.Random('offline-v4-'+number)
    samples = []
    for fold,(lo,hi) in enumerate(zip(BOUNDS,BOUNDS[1:])):
        # Keep complete journeys together by origin date. No late reports in fitting.
        pool=[r for r in obs if lo<=r[0]<hi and r[1]<hi and r[4].date().isoformat()<hi]
        if not pool: continue
        table=history(obs,lo)
        # Cap the neural calibration sample per service, including sparse origins.
        for k in range(3):
            part=[r for r in pool if r[3]==k]
            limit=192 if fold==WINTER else 64
            for day,reported,station,kind,dt,prev,y in rng.sample(part,min(limit,len(part))):
                samples.append(features(table,station,kind,dt,prev)+[y,kind,fold])
    table=history(obs,BOUNDS[-1])
    counts=[table.get(str(i),[0,0])[1] for i in range(3)]
    last=max((max(x[0],x[1],x[4].date().isoformat()) for x in obs
              if max(x[0],x[1],x[4].date().isoformat())<BOUNDS[-1]),default='')
    return n,counts,last,table,np.asarray(samples,dtype='float32').reshape(-1,25)
