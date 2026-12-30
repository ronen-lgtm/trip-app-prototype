# Checks that the storage works and that trips are separated from each other.
# Writes one test row and one test file in this trip's space and removes them. Usage: python3 check.py
import hashlib, json, os, secrets, sys, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(ROOT, 'config.json'), encoding='utf-8') as f:
    cfg = json.load(f)
if not (cfg.get('supabaseUrl') and cfg.get('supabaseKey') and cfg.get('space')):
    print('config.json is not filled yet (run build.py first). Nothing to check.')
    sys.exit(0)
URL, KEY, SPACE = cfg['supabaseUrl'].rstrip('/'), cfg['supabaseKey'], cfg['space']
OTHER = secrets.token_hex(16)
FOLD = hashlib.sha256(SPACE.encode()).hexdigest()[:16]
TID = 'check-' + secrets.token_hex(6)
failed = []


def call(method, path, body=None, space=SPACE, ctype='application/json', extra=None):
    data = None if body is None else body if isinstance(body, bytes) else json.dumps(body).encode()
    h = {'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'x-space': space, 'User-Agent': 'trip-site-check'}
    if data is not None:
        h['Content-Type'] = ctype
    h.update(extra or {})
    try:
        with urllib.request.urlopen(urllib.request.Request(URL + path, data, h, method=method), timeout=30) as r:
            t = r.read().decode('utf-8', 'replace')
            return r.status, json.loads(t) if t[:1] in '[{' and t else t
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:300]


def want(name, ok, got):
    print(('ok      ' if ok else 'FAILED  ') + name + ('' if ok else f'   got: {got}'))
    if not ok:
        failed.append(name)


row = f'/rest/v1/docs?col=eq.{SPACE}/check&id=eq.{TID}&select=id'
r = call('POST', '/rest/v1/docs', {'col': SPACE + '/check', 'id': TID, 'data': {'t': 1}})
want('data: save', r[0] in (200, 201), r)
r = call('GET', row)
want('data: read', r[0] == 200 and len(r[1]) == 1, r)
r = call('GET', row, space=OTHER)
want('data: another trip cannot read it', r[0] == 200 and not r[1], r)
call('DELETE', row, space=OTHER)
r = call('GET', row)
want('data: another trip cannot delete it', r[0] == 200 and len(r[1]) == 1, r)
call('DELETE', row)
r = call('GET', row)
want('data: delete', r[0] == 200 and not r[1], r)

obj, lst = f'/storage/v1/object/assets/{FOLD}/{TID}', '/storage/v1/object/list/assets'
q = {'prefix': FOLD, 'limit': 1000, 'offset': 0, 'search': TID}
names = lambda r: [x.get('name') for x in r[1]] if r[0] == 200 and isinstance(r[1], list) else None
r = call('POST', obj, b'test', ctype='text/plain')
want('files: upload', r[0] == 200, r)
r = call('POST', lst, q)
want('files: list', names(r) == [TID], r)
r = call('POST', lst, q, space=OTHER)
want('files: another trip cannot list them', names(r) == [], r)
call('DELETE', '/storage/v1/object/assets', {'prefixes': [f'{FOLD}/{TID}']}, space=OTHER)
r = call('POST', lst, q)
want('files: another trip cannot delete them', names(r) == [TID], r)
call('DELETE', '/storage/v1/object/assets', {'prefixes': [f'{FOLD}/{TID}']})
r = call('POST', lst, q)
want('files: delete', names(r) == [], r)

print('\nAll good.' if not failed else f'\n{len(failed)} checks failed. See README.md, "check.py failed".')
sys.exit(bool(failed))
