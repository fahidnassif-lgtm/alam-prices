# Splits thumbs.json into one small file per product (t/<id>.webp). Run after every change of thumbs.json.
import json,base64,os
os.makedirs('t',exist_ok=True);T=json.load(open('thumbs.json'));n=0
for i,u in T.items():
    b=base64.b64decode(u.split(',',1)[1]);f='t/%d.webp'%int(i)
    if not os.path.exists(f) or open(f,'rb').read()!=b: open(f,'wb').write(b);n+=1
for f in os.listdir('t'):
    if f.split('.')[0] not in T: os.remove('t/'+f)
print('images',len(T),'written',n)

# big.json: where each product's full-size photo is on the store server (public products only; others open their small photo).
import subprocess
API='https://alam-elshekelbackend-production.up.railway.app';L={};pg=1
try:
    while True:
        j=json.loads(subprocess.run(['curl','-sf','-m','120','-H','x-client-version: 2',f'{API}/api/products?limit=100&page={pg}'],capture_output=True,check=True).stdout)
        for p in j['data']:
            u=p.get('primaryImage') or p.get('thumbnailImage')
            if u and not u.startswith('data:'): L[p['id']]=u
        if pg>=j['meta']['totalPages'] or not j['data']: break
        pg+=1
    json.dump({'b':API,'p':L},open('big.json','w'),separators=(',',':'),ensure_ascii=False);print('big photos',len(L))
except Exception as e: print('big.json NOT updated:',e)
