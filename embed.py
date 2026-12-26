# Builds emb2.json, the index of the smart photo search: every photo of every product (cover, extra, colours),
# read by DINOv2-small (smart/v1/model.onnx). Run by split.py; only new or changed photos are computed.
import json,os,base64,hashlib,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
try: import cv2,numpy as np,onnxruntime as ort
except ImportError:
    subprocess.run([sys.executable,'-m','pip','install','-q','--break-system-packages','numpy','onnxruntime','opencv-python-headless'],check=True)
    import cv2,numpy as np,onnxruntime as ort
CACHE=os.environ.get('EMB_CACHE','/tmp/im');S=127
md=lambda b:hashlib.md5(b).hexdigest()[:16]
def dec(b):
    im=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED)
    if im is None:return None
    if im.ndim==2: im=cv2.cvtColor(im,cv2.COLOR_GRAY2BGR)
    if im.shape[2]==4:
        a=im[...,3:].astype(np.float32)/255;im=(im[...,:3]*a+255*(1-a)).astype(np.uint8)
    s=800/max(im.shape[:2])
    return cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA) if s<1 else im
def tight(im):
    """crop to the product, without the store logo in the top-right corner"""
    h,w=im.shape[:2];dark=im.min(2)<238;n,l,st,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(dark.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((7,7),np.uint8)))
    m=np.zeros((h,w),bool)
    for i in range(1,n):
        x,y,ww,hh,a=st[i]
        if a>=h*w*.0004 and not(x>w*.5 and y+hh<h*.2 and hh<h*.17): m|=l==i
    ys,xs=np.where(m)
    if len(xs)<h*w*.01:return im
    x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max();p=int(.06*max(x1-x0,y1-y0))+2
    lg=dark&~m;lg[int(h*.2):]=False;lg[:,:int(w*.5)]=False;im=im.copy();im[cv2.dilate(lg.astype(np.uint8),np.ones((5,5),np.uint8))>0]=255
    return im[max(0,y0-p):y1+p,max(0,x0-p):x1+p]
def sq(im,n=224):
    h,w=im.shape[:2];s=n/max(h,w);r=cv2.resize(im,(max(1,round(w*s)),max(1,round(h*s))),interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR)
    o=np.full((n,n,3),255,np.uint8);y,x=(n-r.shape[0])//2,(n-r.shape[1])//2;o[y:y+r.shape[0],x:x+r.shape[1]]=r;return o
def build(API,photos,thumbs):
    """photos: {id:[url,...]} from the public API; thumbs: ids that have t/<id>.webp"""
    want=[]
    for i,us in photos.items(): want+=[(int(i),md(u.encode()),u) for u in dict.fromkeys(us)]
    for i in thumbs:
        if int(i) not in photos and str(i) not in photos: want.append((int(i),md(open(f't/{i}.webp','rb').read()),None))
    want.sort(key=lambda x:(-x[0],x[1]));old={}
    if os.path.exists('emb2.json'):
        j=json.load(open('emb2.json'));V=np.frombuffer(base64.b64decode(j['b64']),np.int8).reshape(-1,384);old={(i,k):v for i,k,v in zip(j['ids'],j['k'],V)}
    new=[w for w in want if w[:2] not in old];os.makedirs(CACHE,exist_ok=True)
    def get(w):
        i,k,u=w
        if not u:return open(f't/{i}.webp','rb').read()
        f=f'{CACHE}/{k}'
        if not os.path.exists(f):
            r=subprocess.run(['curl','-sf','-m','60','--retry','2','-o',f+'.t',u if u.startswith('http') else API+u])
            if r.returncode:return None
            os.replace(f+'.t',f)
        return open(f,'rb').read()
    if new:
        s=ort.InferenceSession('smart/v1/model.onnx');inp=s.get_inputs()[0].name;M=np.array([.485,.456,.406],np.float32);D=np.array([.229,.224,.225],np.float32)
        with ThreadPoolExecutor(8) as e: raw=e.map(get,new)
        for w,b in zip(new,raw):
            im=dec(b) if b else None
            if im is None: print('no photo',w[0]);continue
            x=((sq(tight(im))[...,::-1]/np.float32(255)-M)/D).transpose(2,0,1)[None].astype(np.float32)
            v=s.run(None,{inp:x})[0][0,0];v=v/np.linalg.norm(v);old[w[:2]]=np.round(v/np.abs(v).max()*S).astype(np.int8)
    keep=[w for w in want if w[:2] in old]
    B=np.stack([old[w[:2]] for w in keep]);json.dump({'ids':[w[0] for w in keep],'k':[w[1] for w in keep],'b64':base64.b64encode(B.tobytes()).decode()},open('emb2.json','w'),separators=(',',':'))
    print('smart search photos',len(keep),'new',len(new),'products',len({w[0] for w in keep}))
