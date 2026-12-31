"""EA's animation packages (GD.STRM / GD.REFL / GD.DATA), as both games have them: b = high byte first (LIVE 14), l = low byte first (LIVE 19).
Every package brings the description of its types along."""
import struct,sys,collections
cs=lambda b,o: b[o:b.index(b'\0',o)].decode('latin1')
def cls(b,o,e):
    mn,mx,size,align,so,sl,fl,h=struct.unpack_from(e+'iiIIIIII',b,o); F=[]
    for i in range(mx-mn+1):
        t,al,off,no,cnt,arr,el,ix,ty=struct.unpack_from(e+'IIIIHHHHQ',b,o+32+32*i); F.append(dict(name=cs(b,o+so+no),off=off,cnt=cnt,arr=arr,el=el,ix=ix,ty=ty))
    return dict(o=o,name=cs(b,o+so+1),size=size,align=align,hash=h,fields=F)
def refl(b,e): n,=struct.unpack_from(e+'Q',b,0); return {o:cls(b,o,e) for o in struct.unpack_from(e+'%dQ'%n,b,8)}
def packs(d):
    p=0
    while p+16<=len(d) and d[p:p+7]==b'GD.STRM':
        e='>' if d[p+7:p+8]==b'b' else '<'; total,_=struct.unpack_from(e+'II',d,p+8); q=p+16; T={}; D=[]
        while q<p+total:
            size,used=struct.unpack_from(e+'II',d,q+8)
            if d[q:q+7]==b'GD.REFL': T=refl(d[q+16:q+size],e)
            elif d[q:q+7]==b'GD.DATA': D.append(d[q+16:q+size])
            else: raise ValueError(d[q:q+8])
            q+=size
        yield e,T,D; p+=total
def body(e,b): return struct.unpack_from(e+('Q' if e=='<' else 'Q'),b,16)[0] if 0 else b
def kinds(d):
    for e,T,D in packs(d):
        H={t['hash']:t for t in T.values()}
        for b in D:
            h=[struct.unpack_from(e+'I',b,k)[0] for k in range(0,40,4)]; t=next((H[x] for x in h if x in H and H[x]['name'][0]!='\0' and x>255),None); yield e,T,t,b
if __name__=='__main__':
    for f in sys.argv[1:]:
        d=open(f,'rb').read(); print('##',f,len(d)); c=collections.Counter(); z=collections.Counter()
        for e,T,t,b in kinds(d): k=t['name'] if t else '?'; c[k]+=1; z[k]+=len(b)
        for k,v in z.most_common(): print('   %-40s %4d %8d'%(k,c[k],v))
