# Splits thumbs.json into one small file per product (t/<id>.webp). Run after every change of thumbs.json.
import json,base64,os
os.makedirs('t',exist_ok=True);T=json.load(open('thumbs.json'));n=0
for i,u in T.items():
    b=base64.b64decode(u.split(',',1)[1]);f='t/%d.webp'%int(i)
    if not os.path.exists(f) or open(f,'rb').read()!=b: open(f,'wb').write(b);n+=1
for f in os.listdir('t'):
    if f.split('.')[0] not in T: os.remove('t/'+f)
print('images',len(T),'written',n)
