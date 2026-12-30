# Builds the standalone trip site (no Claude account needed) from app.html into site/.
# Usage: python3 build.py     Needs only Python 3. See README.md.
import hashlib, html, json, os, re, secrets, shutil, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(ROOT, 'src'), os.path.join(ROOT, 'site')


def path(*p):
    return os.path.join(ROOT, *p)


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(s)


def once(s, old, new):
    if s.count(old) != 1:
        sys.exit(f'build: expected exactly one {old!r} in app.html, found {s.count(old)}')
    return s.replace(old, new)


cfg = json.loads(read(path('config.json')))
missing = [k for k in ('name', 'shortName', 'supabaseUrl', 'supabaseKey') if not str(cfg.get(k, '')).strip()]
if missing:
    sys.exit('build: fill in config.json: ' + ', '.join(missing))
url = cfg['supabaseUrl'].strip().rstrip('/')
if not re.fullmatch(r'https://[a-z0-9]+\.supabase\.co', url) and not cfg.get('allowAnyUrl'):
    sys.exit('build: supabaseUrl should look like https://xxxxxxxx.supabase.co')
key = cfg['supabaseKey'].strip()
if key.startswith('sb_secret_') or 'service_role' in key:
    sys.exit('build: this is a secret key. Use the publishable key (sb_publishable_...)')

# The space separates this trip from the others in the same Supabase project.
# It is created once. Changing it later would disconnect the site from its data.
if not cfg.get('space'):
    cfg['space'] = secrets.token_hex(16)
    write(path('config.json'), json.dumps(cfg, ensure_ascii=False, indent=1) + '\n')
    print('build: new space created and saved in config.json')
space = cfg['space']
if not re.fullmatch(r'[0-9a-f]{32}', space):
    sys.exit('build: space in config.json must stay the 32 character value that was created')
fold = hashlib.sha256(space.encode()).hexdigest()[:16]

app = read(path('app.html'))
m = re.search(r"\bkey:'([^']*)'", app)
if not m or m.group(1) in ('', 'trip'):
    sys.exit("build: set a unique TRIP.key in app.html (TRIP DATA), for example 'greece30'")

name, short = html.escape(cfg['name'].strip()), html.escape(cfg['shortName'].strip())
head = f'''<link rel="manifest" href="manifest.webmanifest">
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#0b1226">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="{short}">
<link rel="apple-touch-icon" href="icon-192.png">
<link rel="icon" href="icon-192.png">
'''
page = once(app, '<script>', '<script src="supabase.js"></script>\n<script src="sa.js"></script>\n<script>')
page = once(page, '<head>', '<head>\n' + head)
page, n = re.subn(r'<title>[^<]*</title>', lambda _: f'<title>{name}</title>', page, count=1)
if n != 1:
    sys.exit('build: <title> not found in app.html')

# messages that make sense only inside Claude
for old, new in (
    ('צריך להיות מחוברים לחשבון Claude.', 'צריך חיבור לאינטרנט.'),
    ('פתוחה למי שקיבל ממנהל הטיול הרשאת עריכה לאפליקציה, כשהוא מחובר לחשבון Claude.', 'אפשרית כשיש חיבור לאינטרנט.'),
    ('הגדרות מנהל נשמרות רק מהחשבון של בעל האפליקציה ב־Claude.', 'בודקים את החיבור לאינטרנט, ושנכנסתם עם קוד המנהל.'),
    ('אין לך עדיין הרשאה לשמור באפליקציה. צריך שמנהל הטיול ישתף איתך את האפליקציה עם הרשאת עריכה (לפי כתובת המייל שלך ב־Claude).',
     'השמירה נדחתה. בודקים את החיבור לאינטרנט ומנסים שוב.'),
):
    if old not in page:
        print('build: note, this message was not found and may have changed:', old[:50])
    page = page.replace(old, new)

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
write(path('site', 'index.html'), page)
write(path('site', 'sa.js'), read(os.path.join(SRC, 'sa.js')).replace(
    '__CFG__;', json.dumps({'url': url, 'key': key, 'space': space, 'fold': fold}) + ';'))
write(path('site', 'manifest.webmanifest'), json.dumps({
    'name': cfg['name'].strip(), 'short_name': cfg['shortName'].strip(), 'lang': 'he', 'dir': 'rtl',
    'start_url': './', 'scope': './', 'display': 'standalone', 'orientation': 'portrait',
    'background_color': '#0b1226', 'theme_color': '#0b1226',
    'icons': [{'src': 'icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
              {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
              {'src': 'icon-maskable.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}]},
    ensure_ascii=False, indent=1))
write(path('site', 'robots.txt'), 'User-agent: *\nDisallow: /\n')
write(path('site', '_headers'), '/*\n  X-Robots-Tag: noindex, nofollow\n  Referrer-Policy: no-referrer\n')
write(path('site', '.nojekyll'), '')
shutil.copy(os.path.join(SRC, 'supabase.js'), OUT)
shutil.copytree(os.path.join(SRC, 'ocr'), path('site', 'ocr'))
for f in sorted(os.listdir(os.path.join(SRC, 'icons'))):
    shutil.copy(os.path.join(SRC, 'icons', f), OUT)

# trip files: docs/ (images of the bookings) and offline/ (PDF), when there are any
extra = []
for d in ('docs', 'offline'):
    if os.path.isdir(path(d)):
        shutil.copytree(path(d), path('site', d))
        extra += [f'{d}/{f}' for f in sorted(os.listdir(path(d))) if not f.startswith('.')]

core = ['./', 'index.html', 'supabase.js', 'sa.js', 'manifest.webmanifest',
        'icon-192.png', 'icon-512.png', 'icon-maskable.png'] + extra
write(path('site', 'sw.js'), read(os.path.join(SRC, 'sw.template.js'))
      .replace('__FOLD__', fold).replace('__BUILD__', time.strftime('%Y%m%d%H%M%S')).replace('__CORE__', json.dumps(core)))
big = [f for r, _, fs in os.walk(OUT) for f in fs if os.path.getsize(os.path.join(r, f)) > 25 * 1048576]
if big:
    sys.exit('build: files over 25 MB cannot be hosted: ' + ', '.join(big))
print('build: site/ is ready,', len(extra), 'trip files')
