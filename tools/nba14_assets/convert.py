"""NBA LIVE 19 -> NBA LIVE 14 player heads.

Both games keep a player as <name>_head_lod<n>_model.mcd, _head_col/_norm/_spec.gnf and so on, and
their heads share one layout: the same places in the face picture. The new head keeps the skeleton,
the skin weights and the expressions of LIVE 14's own model; only its shape and its pictures change.
Nothing of either game is written to: the result is a loose file for the mods folder.
"""
import struct,zlib,sys,os,numpy as np,etcpak
from scipy.spatial import cKDTree
from PIL import Image
from ea import entries,unchunk
from mcd import Model
import gnf
def chunk(u):
    out=bytearray(); parts=[u[i:i+0x20000] for i in range(0,len(u),0x20000)]
    out+=b'chunkzip'+struct.pack('>IIIII',2,len(u),0x20000,len(parts),16)+b'\0'*12
    assert len(out)==40
    for i,p in enumerate(parts):
        c=zlib.compressobj(9,zlib.DEFLATED,-15); z=c.compress(p)+c.flush()
        while (len(out)+8)%16: out+=b'\0'
        out+=struct.pack('>II',len(z),1)+z
    return bytes(out)
def pack(big,new):
    """The archive with some of its files changed; names, order of the table and hashes stay."""
    n,fl=struct.unpack('>IH',big[4:10]); sh=big[10]; assert not fl&1
    ent=[]; 
    for (nm,o,s),k in zip(entries(big),range(n)): ent.append([k,nm,o,s])
    first=min(e[2] for e in ent); out=bytearray(big[:first])
    for k,nm,o,s in sorted(ent,key=lambda e:e[2]):
        d=new.get(nm,big[o:o+s])
        while len(out)%16: out+=b'\0'
        struct.pack_into('>III',out,48+k*16,len(out)>>sh,0,len(d)); out+=d
    while len(out)%16: out+=b'\0'
    struct.pack_into('>Q',out,24,len(out))
    return bytes(out)
def tile(blocks,bw,bh,bs):
    """Rows of blocks -> the PS4's 8 x 8 tiles."""
    W,H=(bw+7)//8*8,(bh+7)//8*8; a=np.zeros((H,W,bs),'u1'); a[:bh,:bw]=np.frombuffer(blocks,'u1').reshape(bh,bw,bs)
    o=np.zeros((H//8,W//8,64,bs),'u1')
    for k,(x,y) in enumerate(gnf.M): o[:,:,k]=a[y::8,x::8]
    return o.tobytes()
def texture(im,like,kind):
    """A picture (RGBA) in the format and size of the texture `like`, all its smaller copies too."""
    fmt,nf,W,H,mips,t,pitch=gnf.info(like); assert im.shape[:2]==(H,W),(im.shape,W,H)
    bs=8 if fmt==35 else 16; f={35:etcpak.compress_bc1,37:etcpak.compress_bc3}[fmt]
    out=bytearray(like[:256]); cur=im.astype('f4'); w,h=W,H
    for m in range(mips):
        q=np.clip(cur+.5,0,255).astype('u1'); ph,pw=max((h+3)//4*4,4),max((w+3)//4*4,4)
        q=np.pad(q,((0,ph-h),(0,pw-w),(0,0)),'edge')
        out+=tile(f(q.tobytes(),pw,ph),pw//4,ph//4,bs)
        nw,nh=max(w//2,1),max(h//2,1)
        if h>1 and w>1: cur=(cur[:nh*2:2,:nw*2:2]+cur[1:nh*2:2,:nw*2:2]+cur[:nh*2:2,1:nw*2:2]+cur[1:nh*2:2,1:nw*2:2])/4
        elif w>1: cur=(cur[:,:nw*2:2]+cur[:,1:nw*2:2])/2
        elif h>1: cur=(cur[:nh*2:2]+cur[1:nh*2:2])/2
        w,h=nw,nh
    assert len(out)<=len(like),(len(out),len(like)); out+=like[len(out):]
    return bytes(out)
if __name__=='__main__':
    d=open('b14/x','rb') if 0 else None
    # The encoder's layout must be the game's: a texture of the game's decoded and written again.
    for k in ('head_col','head_norm','head_spec','haircap_col'):
        o=open(f'c14/jameslebron_{k}.gnf','rb').read(); im,i=gnf.load(f'c14/jameslebron_{k}.gnf')
        n=texture(im,o,k); open('t.gnf','wb').write(n); back,_=gnf.load('t.gnf')
        a=np.frombuffer(o[256:],'u1');b=np.frombuffer(n[256:],'u1')
        print(k,len(o),len(n),'top error',np.abs(back.astype(int)-im).mean((0,1)).round(2))
        # smaller copies: decode mip 3 from the file at the place we write it
        fmt,_,W,H,m,_,_=i; bs=8 if fmt==35 else 16; off=256
        for s in range(3): off+=max(W>>s,1)//4*(max(H>>s,1)//4)*bs
        import texture2ddecoder as td
        def dec(x):
            w,h=W>>3,H>>3; bw,bh=w//4,h//4; q=np.frombuffer(x[off:off+bw*bh*bs],'u1').reshape(bh//8,bw//8,64,bs); r=np.zeros((bh,bw,bs),'u1')
            for kk,(xx,yy) in enumerate(gnf.M): r[yy::8,xx::8]=q[:,:,kk]
            return np.frombuffer({35:td.decode_bc1,37:td.decode_bc3}[fmt](r.tobytes(),w,h),'u1').reshape(h,w,4).astype(int)
        print('   mip 3: game vs ours',np.abs(dec(o)-dec(n)).mean((0,1)).round(2))
