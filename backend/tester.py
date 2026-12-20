import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from engine import IST, MIN
from provider import instant
from v5 import forecasts

DATA = Path(__file__).resolve().parents[1] / 'research/data'


def indexed_timetable(number, origin):
    path = DATA/'timetables.sqlite'
    if not path.is_file():
        return None
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        rows = db.execute('SELECT day,weekday,name,stops,borrowed FROM schedule WHERE number=? '
                          'ORDER BY day DESC', (number,)).fetchall()
        if not rows:
            if db.execute('SELECT 1 FROM coverage WHERE number=?',(number,)).fetchone():
                raise ValueError('This train is in the archive but has no usable timetable with distances.')
            return None
        warning = db.execute('SELECT note FROM warnings WHERE number=?',(number,)).fetchone()
    prior = [r for r in rows if r[0] <= origin.isoformat()]
    # Earlier simulation dates can still use a later template. Always display its date.
    if not prior and (DATA/(number+'.csv')).is_file():
        return None
    choices = prior or rows
    latest = date.fromisoformat(choices[0][0])
    day,_,name,stops,borrowed = next((r for r in choices if r[1]==origin.weekday()
        and (latest-date.fromisoformat(r[0])).days <= 28), choices[0])
    midnight = datetime.combine(origin,datetime.min.time(),tzinfo=IST)
    route = [dict(stationCode=code, distance=km, provenance='schedule',
                  scheduledArrival=(midnight+arr*MIN).isoformat(),
                  scheduledDeparture=(midnight+dep*MIN).isoformat())
             for code,arr,dep,km in json.loads(stops)]
    return dict(trainName=name, route=route, template=day, borrowed=borrowed,
                warning=warning[0] if warning else '')


def timetable(number, origin):
    """Use scheduled data only. Read the bundled index."""
    if not re.fullmatch('[0-9]{5,6}',number):
        raise ValueError('Enter a train number from the dataset.')
    indexed = indexed_timetable(number, origin)
    if indexed:
        return indexed
    raise ValueError('No local timetable for this train number. Check leading zeros.')


def station_choices(route):
    codes = [s['stationCode'] for s in route]
    counts, visits = Counter(codes), Counter()
    for code in codes:
        visits[code] += 1
        yield code if counts[code]==1 else f'{code}#{visits[code]}'


def select(route, query):
    if '#' in query:
        for i,code in enumerate(station_choices(route)):
            if query.casefold()==code.casefold():
                return i
        raise ValueError('Choose one of the listed station visits.')
    def clean(s):
        return ' '.join(re.findall(r'\w+', s.casefold()))
    matches = [i for i,s in enumerate(route) if s['stationCode'].casefold()==query.casefold()]
    if not matches:
        matches = [i for i,s in enumerate(route) if clean(query)==clean(s.get('stationName',''))]
    if not matches:
        matches = [i for i,s in enumerate(route) if clean(s.get('stationName','')).startswith(clean(query)+' ')]
    if len(matches)!=1:
        raise ValueError('Choose a unique station code from this route. Halts include '+
                         ', '.join(list(station_choices(route))[:60]))
    return matches[0]


def lookup(q):
    number, day, station = (q[k].strip() for k in ('number','date','station'))
    origin = date.fromisoformat(day)
    data = timetable(number, origin)
    route = data['route']
    index = select(route, station)
    forecast = forecasts(number, route, index, instant, origin, include_path=True)
    if not forecast:
        raise ValueError('Forecast unavailable. Use a date after 1 September 2026.')
    return dict(name=data['trainName'], target=route[index]['stationCode'],
                source='Offline timetable from '+data['template'], replay=False,
                template=data['template'], borrowed=data.get('borrowed',False),
                warning=data.get('warning',''), v5=forecast)
