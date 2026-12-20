from datetime import datetime
from engine import IST

def instant(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('Missing railway time zone.')
    return dt.astimezone(IST)


