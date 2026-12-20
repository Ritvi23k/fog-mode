"""Connection assessments. All instants must include their UTC offset."""
from datetime import datetime, timedelta, timezone
from math import floor

IST = timezone(timedelta(hours=5, minutes=30))
MIN = timedelta(minutes=1)
def stamp(day, clock):
    return datetime.fromisoformat(day + 'T' + clock + ':00+05:30')



def boarding(q):
    return q.get('board', q['via'])


def transfer(q):
    """Walking includes exit and platform access. Riding includes waiting and traffic."""
    walk = q['minutes']
    ride = q.get('travel', 0)
    if type(walk) is not int or not 1 <= walk <= 180:
        raise ValueError('Enter 1–180 minutes for walking and platform access.')
    if type(ride) is not int or not 0 <= ride <= 1440:
        raise ValueError('Enter a valid station-to-station duration.')
    if boarding(q) != q['via'] and not ride:
        raise ValueError('Include travel and waiting time between the two stations.')
    if boarding(q) == q['via'] and ride:
        raise ValueError('Travel between stations requires two different station codes.')
    return walk + ride


