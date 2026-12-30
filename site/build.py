# Builds the standalone site from app.html (the shared app code).
import os,shutil,sys
root=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(root,'..','app.html'),encoding='utf-8').read()
tag='<script>'
assert src.count(tag)==1
out=src.replace(tag,'<script src="supabase.js"></script>\n<script src="sa.js"></script>\n'+tag,1)
head='<link rel="manifest" href="manifest.webmanifest">\n<meta name="theme-color" content="#0b1226">\n<meta name="mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n<meta name="apple-mobile-web-app-title" content="תאילנד 2027">\n<link rel="apple-touch-icon" href="icon-192.png">\n<link rel="icon" href="icon-192.png">\n'
assert out.count('<head>')==1
out=out.replace('<head>','<head>\n'+head,1)
# Every update must set a new UPD.ts (the update line and the confirm banner). NO_BANNER=1 skips the check.
import re
upd=lambda t:(re.search(r"const UPD=\{ts:Date\.parse\('([^']+)'",t) or [0,''])[1]
old=open(os.path.join(root,'index.html'),encoding='utf-8').read()
if old!=out and upd(old)==upd(out) and not os.environ.get('NO_BANNER'):sys.exit('app.html changed but UPD.ts did not: set UPD.ts and UPD.tx, or run with NO_BANNER=1')
open(os.path.join(root,'index.html'),'w',encoding='utf-8').write(out)
import json,time
core=['./','index.html','supabase.js','sa.js','offline/thailand-2027-offline.pdf','manifest.webmanifest','icon-192.png','icon-512.png','icon-maskable.png']+['docs/'+f for f in sorted(os.listdir(os.path.join(root,'docs'))) if not f.startswith('.')]
sw=open(os.path.join(root,'sw.template.js'),encoding='utf-8').read().replace('__BUILD__',time.strftime('%Y%m%d%H%M%S')).replace('__CORE__',json.dumps(core))
open(os.path.join(root,'sw.js'),'w',encoding='utf-8').write(sw)
print('built',len(out),'sw',len(core))
