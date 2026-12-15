# Builds the standalone site from app.html (the shared app code).
import os,shutil,sys
root=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(root,'..','app.html'),encoding='utf-8').read()
tag='<script>'
assert src.count(tag)==1
out=src.replace(tag,'<script src="supabase.js"></script>\n<script src="sa.js"></script>\n'+tag,1)
open(os.path.join(root,'index.html'),'w',encoding='utf-8').write(out)
import json,time
core=['./','index.html','supabase.js','sa.js','offline/thailand-2027-offline.pdf']+['docs/'+f for f in sorted(os.listdir(os.path.join(root,'docs'))) if not f.startswith('.')]
sw=open(os.path.join(root,'sw.template.js'),encoding='utf-8').read().replace('__BUILD__',time.strftime('%Y%m%d%H%M%S')).replace('__CORE__',json.dumps(core))
open(os.path.join(root,'sw.js'),'w',encoding='utf-8').write(sw)
print('built',len(out),'sw',len(core))
