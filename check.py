import json
import os
from urllib.request import Request, urlopen
from urllib.error import HTTPError

base = os.environ.get('FOG_URL', 'http://127.0.0.1:8765').rstrip('/') + '/'
def call(path, **data):
    body = json.dumps(data).encode() if data else None
    request = Request(base+'api/'+path, body, {'Content-Type':'application/json'})
    with urlopen(request) as response:
        return json.load(response)

assert b'id="root"' in urlopen(base).read()
assert call('config') == dict(v5=True,live=False)
print(call('forecast',number='12957',date='2026-12-15',station='NDLS')['v5']['events'][0]['station'])
r = call('assess', mode='offline', numbers=['12957','13258'], dates=['2026-12-15','2026-12-16'],
         origin='JP', via='NDLS', board='ANVT', to='LKO', minutes=15, travel=45)
assert len(r['legs']) == 2 and 0 <= r['missProbability'] <= 1
print('Miss estimate', r['missProbability'])
for path, q in [('assess',dict(mode='live')), ('forecast',dict(number='12957',date='2026-09-01',station='NDLS'))]:
    try:
        call(path, **q)
    except HTTPError as e:
        assert e.code == 400
    else:
        raise AssertionError('Expected rejection')
print('V5 checks passed')
