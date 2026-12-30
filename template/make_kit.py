# Packs the standalone-site kit for new trips: site-kit/ + the clean app.html + the shared libraries from site/.
# Usage: python3 template/make_kit.py <output.zip>     Run make_template.py first.
import os, sys, zipfile

T = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(T, '..', 'site')
files = {'app.html': os.path.join(T, 'app.html'), 'src/supabase.js': os.path.join(SITE, 'supabase.js')}
for base, prefix in ((os.path.join(T, 'site-kit'), ''), (os.path.join(SITE, 'ocr'), 'src/ocr/')):
    for r, ds, fs in os.walk(base):
        ds[:] = [d for d in ds if d not in ('site', '__pycache__')]
        for f in fs:
            p = os.path.join(r, f)
            files[prefix + os.path.relpath(p, base).replace(os.sep, '/')] = p
bad = [n for n, p in files.items() if not n.startswith(('src/ocr/', 'src/supabase.js')) and n.endswith(('.js', '.py', '.sql', '.html', '.json', '.yml'))
       and any(w in open(p, encoding='utf-8').read().lower() for w in ('soktldpdt', 'rhez_oxnu', 'ronen', 'רונן'))]
if bad:
    sys.exit('kit: details of the current trip found in ' + ', '.join(bad))
with zipfile.ZipFile(sys.argv[1], 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for n in sorted(files):
        z.write(files[n], 'trip-site/' + n)
print('kit:', len(files), 'files,', os.path.getsize(sys.argv[1]) // 1024, 'KB')
