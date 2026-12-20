"""Build a local, schedule-only SQLite index from the pinned training snapshot."""
import csv
import json
import math
import sqlite3
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from statistics import median

from fetch_timetables import DATA, GIT, REV, TAIL, manifest


@lru_cache(maxsize=65536)
def ordinal(day):
    return datetime.strptime(day, '%d %b %Y').toordinal()


def minutes(day, clock, start):
    h, m = map(int, clock.split(':'))
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError('clock')
    return 1440*(ordinal(day)-start) + h*60 + m


def runs(raw, number, recover=False):
    # Discard the first line (header or partial record). A partial run without
    # its origin will be rejected. No actual times are written to the index.
    groups = defaultdict(list)
    lines = raw.partition(b'\n')[2].decode('utf-8', errors='replace').splitlines()
    for row in csv.reader(lines):
        if len(row)>=19 and row[1]==number and row[6]=='1' and row[4].isdigit():
            groups[row[0]].append(row)
    for day in sorted(groups, reverse=True):
        rows = sorted(groups[day], key=lambda r:int(r[4]))
        if recover and len({(r[4],r[5]) for r in rows})>len({r[4] for r in rows}):
            # Different stations sharing a sequence can indicate merged runs.
            # Keep only the original ordered prefix before the sequence restarts.
            rows = []
            for row in groups[day]:
                if rows and int(row[4])<=int(rows[-1][4]):
                    break
                rows.append(row)
        if len(rows)<2 or rows[0][4]!='0':
            continue
        try:
            start = date.fromisoformat(day).toordinal()
            route = []
            last_seq = last_dep = -1
            seen = set()
            for r in rows:
                seq = int(r[4])
                arr = minutes(r[8],r[7],start) if seq else minutes(r[10],r[9],start)
                dep = minutes(r[10],r[9],start) if r[9] else arr
                if recover:
                    # Overlapping source rows may duplicate a sequence or a station/time.
                    if (seq,r[5]) in seen or (r[5],arr,dep) in seen:
                        continue
                    seen.update(((seq,r[5]),(r[5],arr,dep)))
                    if arr < last_dep:
                        # Retain only the coherent prefix. Never guess a replacement time.
                        break
                if (not r[5] or seq <= last_seq or arr < last_dep or arr > dep
                        or (route and route[-1][1] >= arr and (not recover or len(route)==1))
                        or (not seq and dep >= 1440)):
                    raise ValueError('invalid stop')
                km = float(r[18]) if r[18] else (0 if not seq else None)
                route.append([r[5],arr,dep,km])
                last_seq,last_dep = seq,dep
            if len(route)>=2:
                yield day,rows[0][2],route
        except ValueError:
            continue


def schedules(raw, number, recover=False):
    # Reuse a complete distance vector only from a run with the identical
    # ordered halt list. Never splice stops from different routes.
    candidates = []
    distances = {}
    weekdays = set()
    for day,name,route in runs(raw,number,recover):
        codes = tuple(s[0] for s in route)
        km = [s[3] for s in route]
        if (all(k is not None and math.isfinite(k) and k>=0 for k in km)
                and all(a<b for a,b in zip(km,km[1:]))):
            distances.setdefault(codes,km)
            weekdays.add(date.fromisoformat(day).weekday())
        else:
            km = None
        candidates.append((day,name,route,codes,km))
        if len(weekdays)==7:
            break
    # If no complete run exists, first pool measurements by identical route.
    # Only interpolate between two known distances, using travel minutes
    # (excluding dwell). Never extrapolate a missing terminal distance.
    repaired = {}
    if not distances:
        grouped = defaultdict(list)
        for _,_,route,codes,_ in candidates:
            grouped[codes].append(route)
        for codes,group in grouped.items():
            values = []
            for column in zip(*group):
                valid = [x[3] for x in column if x[3] is not None and math.isfinite(x[3]) and x[3]>=0]
                values.append(median(valid) if valid else None)
            if values[-1] is None:
                continue
            known = [i for i,v in enumerate(values) if v is not None]
            if any(values[a]>=values[b] for a,b in zip(known,known[1:])):
                continue
            mode = 2 if None in values else 1
            route = group[0]
            for a,b in zip(known,known[1:]):
                if b==a+1:
                    continue
                travel = [max(1,route[j][1]-route[j-1][2]) for j in range(a+1,b+1)]
                total = sum(travel)
                elapsed = 0
                for j in range(a+1,b):
                    elapsed += travel[j-a-1]
                    values[j] = values[a]+(values[b]-values[a])*elapsed/total
            distances[codes] = values
            repaired[codes] = mode
    found = set()
    for day,name,route,codes,km in candidates:
        weekday = date.fromisoformat(day).weekday()
        if weekday in found or codes not in distances:
            continue
        if not km:
            for stop,k in zip(route,distances[codes]):
                stop[3] = k
        found.add(weekday)
        yield (number,day,weekday,name,json.dumps(route,separators=(',',':')),repaired.get(codes,int(not km)))


def sources(entries, sample):
    if sample:
        for entry in entries:
            name = Path(entry['rfilename']).name
            for path in (DATA/name, DATA/'tails'/name):
                if path.exists():
                    yield entry, path.read_bytes()
                    break
        return
    with subprocess.Popen(GIT+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as git:
        for e in entries:
            if 'lfs' in e:
                yield e,(DATA/'tails'/Path(e['rfilename']).name).read_bytes()
                continue
            git.stdin.write((e['blobId']+'\n').encode())
            git.stdin.flush()
            oid,kind,size = git.stdout.readline().split()
            if oid.decode()!=e['blobId'] or kind!=b'blob' or int(size)!=e['size']:
                raise ValueError(e['rfilename'])
            raw = git.stdout.read(int(size))
            if git.stdout.read(1)!=b'\n':
                raise IOError('truncated Git blob')
            yield e,raw
        git.stdin.close()


def warning_for(rows):
    for row in rows:
        stops = json.loads(row[4])
        if any(x[1]==y[1] for x,y in zip(stops,stops[1:])):
            return 'Stops with identical arrival minutes share one prediction step.'
    return 'Source records conflict. Only consistent stops are shown.'


def build(sample=False):
    entries = manifest()
    target = DATA/('sample.sqlite' if sample else 'timetables.sqlite')
    tmp = target.with_suffix('.building')
    db = sqlite3.connect(tmp)
    db.executescript('''
        DROP TABLE IF EXISTS schedule;
        DROP TABLE IF EXISTS coverage;
        DROP TABLE IF EXISTS warnings;
        CREATE TABLE warnings(number TEXT PRIMARY KEY, note TEXT);
        CREATE TABLE schedule(number TEXT, day TEXT, weekday INTEGER, name TEXT,
            stops TEXT, borrowed INTEGER, PRIMARY KEY(number,day)) WITHOUT ROWID;
        CREATE TABLE coverage(number TEXT PRIMARY KEY, source TEXT, revision TEXT, templates INTEGER);
    ''')
    missed = []
    for i,(e,raw) in enumerate(sources(entries,sample),1):
        number = Path(e['rfilename']).stem
        rows = list(schedules(raw[-TAIL:],number))
        if not rows and len(raw)>TAIL:
            rows = list(schedules(raw,number))
        if not rows:
            rows = list(schedules(raw,number,recover=True))
            if rows:
                db.execute('INSERT INTO warnings VALUES(?,?)',(number,
                    warning_for(rows)))
            else:
                missed.append(number)
        db.executemany('INSERT INTO schedule VALUES(?,?,?,?,?,?)',rows)
        db.execute('INSERT INTO coverage VALUES(?,?,?,?)',(number,e['rfilename'],REV,len(rows)))
        if i%500==0:
            db.commit()
            print(i, 'processed, missing',len(missed),flush=True)
    db.commit()
    print('Files, trains with routes, templates:',db.execute(
        'SELECT count(*),sum(templates>0),sum(templates) FROM coverage').fetchone())
    print('Unavailable:',missed[:50])
    if not sample and (i!=len(entries) or db.execute('PRAGMA integrity_check').fetchone()[0]!='ok'):
        raise ValueError('Incomplete database')
    db.close()
    tmp.replace(target)


if __name__=='__main__':
    build('--sample' in sys.argv)
