"""Offline estimates for two trains with a fixed transfer duration."""
from bisect import bisect_right
from datetime import date
from functools import lru_cache
from itertools import accumulate
import json
from pathlib import Path

from engine import boarding, transfer, MIN
from provider import instant
from tester import timetable, select
from v5 import forecasts


@lru_cache(maxsize=1)
def profiles():
    data = json.loads(Path(__file__).with_name('connection_profiles.json').read_text())
    return dict(zip(('arrival', 'departure', 'origin'), data['profiles']))


def distribution(event):
    # Keep V5's full precision band weights. Historical counts only determine
    # how the mass inside each band is distributed over signed minutes.
    delays = {}
    for weight, counts in zip(event['probabilities'], profiles()[event['kind']]):
        total = sum(counts.values())
        for minute, count in counts.items():
            delays[int(minute)] = weight * count / total
    return delays


def miss_probability(arrival, departure, slack):
    # Ready at the departure minute counts as missed. Include early trains.
    inbound = distribution(arrival)
    outbound = distribution(departure)
    minutes = sorted(outbound)
    cumulative = list(accumulate(outbound[m] for m in minutes))
    risk = 0.
    for delay, prob in inbound.items():
        i = bisect_right(minutes, delay - slack)
        if i:
            risk += prob * cumulative[i-1]
    return min(1.,max(0.,risk))


def leg(q,i):
    number = q['numbers'][i]
    day = date.fromisoformat(q['dates'][i])
    if day <= date(2026,9,1):
        raise ValueError('Use origin dates after 1 September 2026.')
    data = timetable(number,day)
    route = data['route']
    start = boarding(q) if i else q.get('origin') or route[0]['stationCode']
    end = q['to'] if i else q['via']
    a,b = select(route,start),select(route,end)
    if a >= b:
        raise ValueError(f'Check station order on train {number}.')
    index = a if i else b
    forecast = forecasts(number,route,index,instant,day)
    if not forecast:
        raise ValueError(f'Forecast unavailable for {number}.')
    kind = ('origin' if a==0 else 'departure') if i else 'arrival'
    event = next((e for e in forecast['events'] if e['kind']==kind),None)
    if not event or not event['time']:
        raise ValueError(f'No usable {kind} estimate for {number} at {route[index]["stationCode"]}.')
    planned = instant(event['scheduled'])
    return dict(number=number,name=data['trainName'],origin=start,dest=end,
                start=instant(route[a]['scheduledDeparture']),end=instant(route[b]['scheduledArrival']),
                age=None,platform='?',scheduled=planned,delay=event['delay'],
                v5=[event],template=data['template'],warning=data.get('warning',''))


def plan(q):
    needed = transfer(q)
    first,second = leg(q,0),leg(q,1)
    gap = int((second['scheduled']-first['scheduled'])/MIN)
    if gap<=0:
        raise ValueError('Choose a departure after the scheduled arrival. Check both origin dates.')
    arrival,departure = first['v5'][0],second['v5'][0]
    slack = gap-needed
    chance = miss_probability(arrival,departure,slack)
    ready = instant(arrival['time'])+needed*MIN
    return dict(mode='offline',legs=[first,second],alternatives=[],confidence='Offline',
                state='Offline estimate',available=gap,walking=q['minutes'],travel=q.get('travel',0),
                required=needed,margin=slack,ready=ready,missProbability=chance,
                predictedMargin=int((instant(departure['time'])-ready)/MIN),
                extraTen=miss_probability(arrival,departure,slack-10))
