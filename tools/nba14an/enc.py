"""Write a movement clip in LIVE 14's own form (VbrAnimationAsset, high byte first)."""
import numpy as np, struct
from vbr import C, scales, widths, decode
from show import *
D=np.linalg.inv(C)           # 8 pictures -> 8 coefficients
def fix_signs(q):            # one side of the sphere from picture to picture
    q=q.copy()
    for i in range(1,len(q)):
        s=np.sum(q[i]*q[i-1],axis=-1)<0; q[i][s]*=-1
    return q
def encode(q,V,f,dct=4.0,quality=0):
    """q (F,nq,4) V (F,nv,3) f (F,nf) -> dict of the fields"""
    F=len(q); nq,nv,nf=q.shape[1],V.shape[1],f.shape[1]; q=fix_signs(q/np.linalg.norm(q,axis=2,keepdims=True))
    r=dict(QuatMin=q.min(),QuatMax=q.max(),TrajMin=V[:,0].min(),TrajMax=V[:,0].max(),Vec3Min=V[:,1:].min(),Vec3Max=V[:,1:].max(),FloatMin=f.min(),FloatMax=f.max())
    for k in('Quat','Traj','Vec3','Float'):
        if r[k+'Max']-r[k+'Min']<1e-6: r[k+'Max']=r[k+'Min']+1e-6
    n=lambda x,k:(x-r[k+'Min'])/(r[k+'Max']-r[k+'Min'])
    X=np.hstack([n(q,'Quat').reshape(F,-1),n(V[:,0],'Traj'),n(V[:,1:],'Vec3').reshape(F,-1),n(f,'Float')])-.5
    nb=(F+7)//8; S=scales(quality,dct); co=[]
    for b in range(nb):
        s=b*8
        if s+8>F: s=max(0,F-8)
        Y=X[s:s+8]
        if len(Y)<8: Y=np.vstack([Y,np.repeat(Y[-1:],8-len(Y),0)])
        co.append(np.rint((D@Y).T/S).astype(int))
    co=np.clip(np.array(co),-32767,32767)                                # block, channel, k
    W=np.array([[int(x).bit_length() for x in row] for row in abs(co).max(0)])
    head=b''.join(struct.pack('<I',sum(int(w)<<4*k for k,w in enumerate(row))) for row in W); blocks=[]
    for c in co:
        x=0;p=0
        for i,row in enumerate(c):
            nz=[k for k in range(8) if W[i,k]]; pres=[k for k in nz if row[k]]
            for k in nz: x|=(1 if row[k] else 0)<<p; p+=1
            for k in pres: x|=(1 if row[k]>0 else 0)<<p; p+=1
            for k in pres: x|=abs(int(row[k]))<<p; p+=int(W[i,k])
        m=(p+7)//8; blocks.append(bytes([quality]*3)+x.to_bytes(m,'big'))
    r.update(QuaternionCount=nq,Vector3Count=nv,FloatCount=nf,NumKeys=F,Dct=dct,FrameBlockSizes=[len(b) for b in blocks],Data=head+b''.join(blocks),VectorOffsetSize=0,FloatOffsetSize=0,VectorOffsetScale=0.0,FloatOffsetScale=0.0,KeyTimeSize=0,ConstQuaternionCount=0,ConstVector3Count=0,ConstFloatCount=0,ConstChanMapSize=0,ConstPaletteSize=0,Flags=14)
    return r
def repack(rec,T,t,new):
    """rec: one GD.DATA record (all of it) of a clip in LIVE 14's order; new: from encode()"""
    e='>'; b=rec[16:]; used,=struct.unpack_from(e+'I',rec,12); used-=16
    o={f['name']:32+f['off'] for f in t['fields']}; end=32+t['size']
    get=lambda k: struct.unpack_from(e+'IIQ',b,o[k])
    base,=struct.unpack_from(e+'Q',b,o['__base']); nn,_,np_=get('__name'); name=b[np_:np_+nn]; struct.pack_into(e+'IIQ',b:=bytearray(b),o['ConstantPalette'],0,0,0)
    h=bytearray(b[:end]); out=bytearray(h)
    def arr(k,blob,cnt,al):
        while len(out)%al: out.append(0)
        struct.pack_into(e+'IIQ',out,o[k],cnt,cnt,len(out)); out.extend(blob)
    arr('Data',new['Data'],len(new['Data']),1); arr('FrameBlockSizes',struct.pack(e+'%dH'%len(new['FrameBlockSizes']),*new['FrameBlockSizes']),len(new['FrameBlockSizes']),2); arr('__name',name,nn,4)
    while len(out)%16: out.append(0)
    nb=len(out); struct.pack_into(e+'Q',out,o['__base'],nb); br=bytearray(b[base:used])
    A=[x for x in T.values() if x['name']=='AnimationAsset'][0]; oe=[f for f in A['fields'] if f['name']=='EndFrame'][0]['off']; struct.pack_into(e+'H',br,32+oe,new['NumKeys']-1); assert len(new['Data'])<4<<20; out+=br
    for k in('QuatMin','TrajMin','Vec3Min','FloatMin','QuatMax','TrajMax','Vec3Max','FloatMax','VectorOffsetScale','FloatOffsetScale','Dct'): struct.pack_into(e+'f',out,o[k],float(new[k]))
    for k in('QuaternionCount','Vector3Count','FloatCount','NumKeys','VectorOffsetSize','FloatOffsetSize','KeyTimeSize','ConstQuaternionCount','ConstVector3Count','ConstFloatCount','ConstChanMapSize','ConstPaletteSize','Flags'): struct.pack_into(e+'H',out,o[k],new[k])
    u=len(out); tab=b[used:]; out+=tab
    while len(out)%4: out.append(0)
    return rec[:8]+struct.pack(e+'II',len(out)+16,u+16)+bytes(out)
def rewrite(d,change):
    """walk a whole package; change(T,t,record values) -> new clip or None"""
    out=b'';p=0
    while p<len(d) and d[p:p+7]==b'GD.STRM':
        e='>' if d[p+7:p+8]==b'b' else '<'; tot,x=struct.unpack_from(e+'II',d,p+8); q=p+16; S=b''; T={}; B_=[]
        while q<p+tot:
            s,_=struct.unpack_from(e+'II',d,q+8); rec=d[q:q+s]; q+=s
            if rec[:7]==b'GD.REFL': T=refl(rec[16:],e); H={t['hash']:t for t in T.values()}
            else:
                b=rec[16:]; h=[struct.unpack_from(e+'I',b,k)[0] for k in range(0,40,4)]; t=next((H[y] for y in h if y in H and y>255),None)
                if t and t['name']=='VbrAnimationAsset':
                    v=val(e,T,t,b,32); w=change(v)
                    if w: rec=repack(rec,T,t,w)
            S+=rec
            if rec[:7]==b'GD.DATA': B_.append(len(rec))
        big=max([0]+B_); x=max(x,big+big//9+160)     # room for the largest record while it is turned round
        out+=d[p:p+8]+struct.pack(e+'II',len(S)+16,x)+S; p+=tot
    return out+d[p:]
