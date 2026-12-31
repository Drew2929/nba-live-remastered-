"""Contact sheets of every converted face picture (front of the head_col) with names, plus skin numbers."""
import sys,os,json,numpy as np
sys.path[:0]=[os.path.expanduser('~/w19/conv')]; sys.path.append(os.path.expanduser('~/w19'))
from ea import entries,unchunk
import gnf,texture2ddecoder as td
from PIL import Image,ImageDraw
D=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/'); P=json.load(open(D+'season18/plan.json')); P=[m for m in P if m['src']]
def pic(d):
    fmt,nf,W,H,m,t,pi=gnf.info(d); bs=16; bw,bh=max(pi//4,1),(H+3)//4; a=np.frombuffer(d[256:256+bw*bh*bs],np.uint8).reshape(bh//8,bw//8,64,bs); o=np.zeros((bh,bw,bs),np.uint8)
    for k,(x,y) in enumerate(gnf.M): o[y::8,x::8]=a[:,:,k]
    return np.frombuffer(td.decode_bc7(o.tobytes(),W,H),np.uint8).reshape(H,W,4)[:,:,[2,1,0]]
from multiprocessing import Pool
def one(m):
    f=D+f"season18/gameexplorer/player_{m['host']}_bigfile.big"
    if not os.path.exists(f): return None
    b=open(f,'rb').read(); E={n.lower():(o,s) for n,o,s in entries(b)}; r=[]
    for q in ('head_col','head_tencol','body_col'):
        o,s=E[f"{m['host']}_{q}.gnf"]; r.append(Image.fromarray(pic(unchunk(b[o:o+s])).copy()).resize((512,256),Image.BOX))
    return m['name'],r
if __name__=='__main__':
    a,b=int(sys.argv[1]),int(sys.argv[2])
    with Pool(4) as p: R=[x for x in p.map(one,P[a:b]) if x]
    C=8; w,h=200,220; o=Image.new('RGB',(C*w,((len(R)+C-1)//C)*h)); d=ImageDraw.Draw(o)
    for i,(n,(hd,tn,bd)) in enumerate(R):
        x,y=i%C*w,i//C*h; o.paste(hd.resize((400,200))  .crop((100,0,300,200)),(x,y)); o.paste(tn.resize((100,50)),(x,y+150)); o.paste(bd.resize((100,50)),(x+100,y+150)); d.text((x+4,y+203),n,fill='white')
    o.save(D+f's/faces_{a}.jpg',quality=85); print(len(R),o.size)
