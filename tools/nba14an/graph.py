"""All assets of a game's common packages by their id; seq(name) shows a clip's sequence with every tag and its time."""
import struct,pickle,sys,os; from show import *
U='/mnt/user-data/uploads/nba-live-14/lab14/an/'
def gk(b,e,o): 
    if e=='>': return b[o:o+16]
    return b[o:o+8]
class G:
    def __init__(s,paths,e):
        s.R={}; s.e=e; s.by={}
        for p in paths:
            for i,(e_,T,t,b) in enumerate(kinds(open(p,'rb').read())):
                if not t or t['name'].startswith('Vbr'): continue
                F={f['name']:f for f in t['fields']}; f=F.get('__guid') or F.get('__key')
                if not f: continue
                k=gk(b,e,32+f['off']); s.R[k]=(T,t,b,p); 
                if t['name'] in('ClipControllerAsset','SequenceContainerAsset'): s.by.setdefault((t['name'],s.nm(b,F)),k)
    def nm(s,b,F):
        n,_,p=struct.unpack_from(s.e+'IIQ',b,32+F['__name']['off']); return b[p:p+n].split(b'\0')[0].decode('latin1')
    def v(s,k):
        T,t,b,p=s.R[k]; r=val(s.e,T,t,b,32); cur=t; o=32; names=[t['name']]
        for _ in range(8):
            F=[f for f in cur['fields'] if f['name']=='__base']
            if not F: break
            q,=struct.unpack_from(s.e+'Q',b,o+F[0]['off'])
            if not 0<q<len(b)-32: break
            hs=struct.unpack_from(s.e+'8I',b,q); u=next((x for x in T.values() if x['hash'] in hs and x['hash']>255),None)
            if not u: break
            r2=val(s.e,T,u,b,q+32); names.append(u['name']); r={**r2,**{a:c for a,c in r.items() if c not in(None,'') or a not in r2}}; cur=u;o=q+32
        r['_types']=names; return r
    def key(s,g):
        if len(g)==1: return struct.pack(s.e+'q',g['Data1'])
        return struct.pack('>IHH',g['Data1'],g['Data2'],g['Data3'])+bytes(g['Data4'])
