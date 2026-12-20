import base64,json
from pathlib import Path
from app import assess
from tester import lookup
root=Path(__file__).parent/'dist'
files={'/'+p.relative_to(root).as_posix():p for p in root.rglob('*') if p.is_file()}
files['/']=root/'index.html'
types={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'application/javascript','.woff2':'font/woff2'}
def serve(event,context):
    path=event['rawPath']
    method=event['requestContext']['http']['method']
    headers={'Content-Type':'application/json','X-Content-Type-Options':'nosniff','Cache-Control':'no-store'}
    def reply(data,code=200):
        return dict(statusCode=code,headers=headers,body=json.dumps(data,default=lambda t:t.isoformat()))
    if method in ('GET','HEAD') and path in files:
        p=files[path]
        headers['Content-Type']=types[p.suffix]
        if path.startswith('/assets/'):
            headers['Cache-Control']='public,max-age=31536000,immutable'
        return dict(statusCode=200,headers=headers,isBase64Encoded=True,body=base64.b64encode(p.read_bytes()).decode())
    if method=='GET' and path=='/api/config':
        return reply(dict(v5=True,live=False))
    if method!='POST' or path not in ('/api/assess','/api/forecast'):
        return reply(dict(error='Unknown route'),404)
    try:
        body=event.get('body') or ''
        if len(body)>4096 or event.get('isBase64Encoded'):
            return reply(dict(error='Invalid request'),400)
        q=json.loads(body)
        return reply(assess(q) if path=='/api/assess' else lookup(q))
    except ValueError as e:
        return reply(dict(error=str(e)),400)
    except (KeyError,TypeError,AttributeError,IndexError,OverflowError,RecursionError):
        return reply(dict(error='Check journey details.'),400)
