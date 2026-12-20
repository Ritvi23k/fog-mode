import re
from datetime import date
from engine import boarding, transfer
from connection import plan

def assess(q):
    if not isinstance(q, dict) or q.get('mode') != 'offline':
        raise ValueError('Choose a journey mode.')
    for key in ('numbers', 'dates'):
        if not isinstance(q[key], list) or len(q[key]) != 2:
            raise ValueError('Enter both trains and dates.')
    if not all(re.fullmatch(r'[0-9]{5}', n) for n in q['numbers']) or q['numbers'][0] == q['numbers'][1]:
        raise ValueError('Enter two different five-digit train numbers.')
    if not all(re.fullmatch('[A-Z]{1,5}', code) for code in (q['via'], boarding(q), q['to'])) or boarding(q) == q['to']:
        raise ValueError('Enter different interchange and destination station codes.')
    for d in q['dates']:
        date.fromisoformat(d)
    if q.get('origin') and not re.fullmatch('[A-Z]{1,5}', q['origin']):
        raise ValueError('Check the origin station code.')
    transfer(q)
    return plan(q)
