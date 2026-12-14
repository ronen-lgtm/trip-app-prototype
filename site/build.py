# Builds the standalone site from app.html (the shared app code).
import os,shutil,sys
root=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(root,'..','app.html'),encoding='utf-8').read()
tag='<script>'
assert src.count(tag)==1
out=src.replace(tag,'<script src="supabase.js"></script>\n<script src="sa.js"></script>\n'+tag,1)
open(os.path.join(root,'index.html'),'w',encoding='utf-8').write(out)
print('built',len(out))
