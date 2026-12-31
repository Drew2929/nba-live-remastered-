"""LIVE 19's courts (2018-19) for LIVE 14: the pictures of floor, paint, lines and signs, and where the signs lie. -> <out>/<name>, served by the port's <mods>/loose.
courtmake.py OUT SECONDS"""
import sys,os,re,struct,time,json; H_=os.path.expanduser('~/'); sys.path[:0]=[H_+'w19/conv',H_+'w19']
import numpy as np
def quads(d):
    """parts of a sign model of either game: name -> (points x y z w u v, triangles, tail, stream kind, box, point format)"""
    st=[]
    for m in re.finditer(b'MRTS\0\2\0\0\0',d): p=m.start(); st.append((p+21,)+struct.unpack('<III',d[p+9:p+21]))
    ix=[]
    for m in re.finditer(rb'XDNI\0\0\0\0\0(....)61DI',d,re.S): n,=struct.unpack('<I',m[1]); ix.append(np.frombuffer(d,'<u2',n,m.end()))
    me=[(m.start(),struct.unpack_from('<6I',d,m.end())) for m in re.finditer(rb'HSEM\0\0\0\0TSLT',d)]
    sg=[(m.start(),m.end(),m[1].decode()) for m in re.finditer(rb'MOEG3OEG.{4}([\w]+?)\0',d,re.S)]; assert len(sg)==len(me),(len(sg),len(me)); r={}
    for (a,b,name),(at,w) in zip(sg,me):
        ns=w[5]; v=struct.unpack_from(f'<{ns+1}I',d,at+12+24); q=np.concatenate([np.frombuffer(d,'<f2',st[k][1]*st[k][2]//2,st[k][0]).reshape(st[k][1],-1) for k in v[:ns]],1).astype('f4')
        r[name]=(q,ix[v[ns]].reshape(-1,3).copy(),d[b+24:b+41],st[v[0]][2:4],d[b:b+24],w[3]) # tail: 1, mesh, material
    return r
def model(d14,parts):
    """LIVE 14's sign model with other quads: parts name -> (points, triangles); a part without any lies hidden under the floor.
    With its own parts it must come out byte for byte (same())."""
    old=quads(d14); s0=d14.index(b'MRTS\0\2'); g=d14.index(b'MOEG'); size,=struct.unpack_from('<I',d14,g+8); n=len(old); U=lambda *x: struct.pack('<%dI'%len(x),*x)
    F=next((v[3][1] for v in old.values() if v[3][0]==12),0); hid=(np.array([[0,-9,0,1,0,0]]*4,'f4'),np.array([[0,1,2],[1,0,3]])); tail=d14[g+size:] # the material orders
    P=[tuple(parts[k][:2])+(12,F) if k in parts and v[3][0]==12 else hid+(12,F) if v[3][0]==12 else tuple(v[:2])+v[3] for k,v in old.items()] # a part with more pictures' places than one stays as it is
    I=[]; at=[]
    for _,x,_,_ in P:
        q=np.asarray(x,'<u2').tobytes()
        if q not in I: I.append(q)
        at.append(I.index(q))
    o=bytearray(d14[:s0-4])+U(n)
    for v,_,z,f in P: o+=b'MRTS\0'+U(2,len(v),z,f)+np.asarray(v,'<f2').tobytes()
    o+=U(len(I))
    for q in I: o+=b'XDNI\0\0\0\0\0'+U(len(q)//2)+b'61DI'+q
    o+=U(n)
    for i,(_,x,_,_) in enumerate(P): o+=b'HSEM\0\0\0\0TSLT'+U(0,0,len(x),old[list(old)[i]][5],1,1,i,at[i])
    o+=U(n)
    for i,(k,(v,_,_,_)) in enumerate(zip(old,P)):
        w=old[k][2]; assert w[0]==0 and struct.unpack('<2I',w[1:9])==(0,1) and struct.unpack('<I',w[9:13])[0]==i,w # one byte, then 0, 1, mesh, material
        v=np.asarray(v,'<f2').astype('f4'); same_=k not in parts or len(v)==len(old[k][0]) and np.array_equal(v,old[k][0]); o+=b'MOEG3OEG'+U(len(k))+k.encode()+b'\0'+(old[k][4] if same_ and k in parts else struct.pack('<6f',*v[:,:3].min(0),*v[:,:3].max(0)))+w
    o+=b"\0"*(-(len(o)-g)%16); struct.pack_into('<I',o,g+8,len(o)-g); o+=tail; r=quads(bytes(o)); assert list(r)==list(old) and all(np.allclose(r[k][0],np.asarray(p[0],'<f2').astype('f4')) and (r[k][1]==p[1]).all() for k,p in zip(old,P)); return bytes(o)
KNOT=np.array([[0,0],[.1,.07],[.157,.115],[.235,.28],[.392,.5],[.557,.69],[.88,.965],[1,1]]) # LIVE 19 keeps darker colours for its lights: measured on paint that both games share
def paint(a): # signs, lines, lanes
    o=a.astype('f4').copy(); o[...,:3]=np.interp(a[...,:3]/255.,KNOT[:,0],KNOT[:,1])*255; return o
def wood(a19,a14): # the boards: LIVE 19's grain and stain, in LIVE 14's measure; the shine (alpha) is LIVE 14's
    o=a19.astype('f4').copy(); o[...,:3]=np.clip(o[...,:3]*np.array([222/188,187/148,145/104]),0,255); l=np.array([.3,.59,.11]); m=(o[...,:3]@l).mean(); t=(a14[...,:3].astype('f4')@l).mean(); o[...,:3]*=min(1,max(.80,.93*t/m)); o[...,3]=a14[...,3].mean(); return o # never paler than the floor LIVE 14 had there
TEAM={'neworleans_hornets':[(r'^hornets_court_',r'pelicans_court_'),(r'^court_wood_hornets_color',r'court_wood_pelicans_color')],'charlotte_bobcats':[(r'^bobcats_court_logos',r'hornets_court_logos'),(r'^bobcats_adboards',r'hornets_adboards')],'goldenstate_warriors':[(r'^golden_court_logos_model',r'warriors_court_logos_model')],'phoenix_suns':[(r'^court_wood_phoenix',r'court_wood_suns')]}
SIGN={'neworleans_hornets':{},'denver_nuggets':{'ThreePointLogosSG':'Nuggets_ThreePointLogosSG'}}
if __name__=='__main__':
    import get; from outfit import *; from uniform import pic7; from convert import texture; import gnf
    OUT,T0=sys.argv[1],time.time(); os.makedirs(OUT,exist_ok=True); S14=get.index('l14.tsv',r'gameexplorer/stadium_(\w+)_bigfile\.big$'); I19=get.index('l19.tsv',r'gameexplorer/([\w\-\. ]+\.(?:gnf|mcd))$')
    g19=lambda k: unchunk(get.read(get.G19,max(I19[k],key=lambda e:get.R19.get(e[0],-1))))
    for t,e in S14.items():
        if t in('front_end','tutorial','allstar_west','allstar_east','super_star','default'): continue
        if time.time()-T0>float(sys.argv[2]): print('time'); break
        if os.path.exists(f'{OUT}/.{t}'): continue
        big=get.read(get.G14,e[0]); note=[]
        for n,o,s in entries(big):
            k=n.lower()
            if not re.search(r'court',k) or re.search(r'^lm_|cube|scratch|_norm|adboard|wall|vip|_court\.mcd|court_(finals|playoffs|conference)',k): continue
            q=k
            for a,b in TEAM.get(t,[]): q=re.sub(a,b,q)
            if q not in I19: note.append('- '+k); continue
            x=unchunk(big[o:o+s]); y=g19(q)
            if k.endswith('.mcd'):
                A,B=quads(x),quads(y); P={}; assert model(x,{c:v[:2] for c,v in A.items()})==x,k # written again as it was
                for c in A:
                    d=c if c in B else SIGN.get(t,{}).get(c)
                    if d is None or d not in B: d=next((z for z in B if z.split('_',1)[-1]==c or c.split('_',1)[-1]==z or z.split('_',1)[-1]==c.split('_',1)[-1]),None)
                    if d: P[c]=B[d][:2]
                    else: note.append('hidden '+c)
                note+=['not shown '+z for z in B if not any(B[z][0] is p[0] for p in P.values())]; r=model(x,P)
            else:
                a=gnf.load(y)[0]; f=wood(a,gnf.load(x)[0]) if 'wood' in k else paint(a); r=pic7(f)
            open(f'{OUT}/{k}','wb').write(r)
        open(f'{OUT}/.{t}','w').write('\n'.join(note)); print(t,note,flush=True)
