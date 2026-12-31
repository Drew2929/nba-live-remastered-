"""common.cba with a signature slot for every man of league.pk: new BBallPlayerSignatureMovesAsset records and a longer AssetMap; the clips' records stay byte for byte."""
import struct,pickle,hashlib,json,sys; from gd import *; from show import *
T_,_=pickle.load(open('league.pk','rb')); src=open('b2/common.cba','rb').read(); X=84696365^0x32; P=16777619
def key(n):
    s=str(n); h=X^ord(s[0])
    for c in s[1:]: h=(h*P&0xffffffff)^ord(c)
    return h
tot,room=struct.unpack('>II',src[8:16]); assert tot==len(src); body=bytearray(src[16:]); amare=mp=None
for e,T,t,b in kinds(src):
    if not t: continue
    if t['name']=='BBallPlayerSignatureMovesAsset':
        v=val(e,T,t,b,32)
        if v['__name'].endswith('Amare Stoudemire'): amare=(b,t)
    if t['name']=='AssetMapAsset' and len(b)==3436: mp=(b,t,T,e)
b,t=amare; F={f['name']:f['off'] for f in t['fields']}; new=[]; pairs=[]
strings={}
for k,v in sorted(T_.items(),key=lambda x:x[1]['code']):
    if not v['bank'].startswith('n') or not v['bank'][1:].isdigit():
        if v['bank'] in('mikeConley','lanceStephenson','darrenCollison'): strings[v['bank']]=v
        continue
    r=bytearray(b); g=hashlib.md5(b'sig14 '+str(v['code']).encode()).digest(); r[32+F['__guid']:48+F['__guid']]=g
    for f,txt in(('__name','Signature Moves '+v['name'].encode('ascii','ignore').decode()),('ShotsProxyBankName','proxyBank_shot_'+v['bank'])):
        n,_,p=struct.unpack_from('>IIQ',r,32+F[f]); q=txt.encode()[:n-1]; r[p:p+n]=q+b'\0'*(n-len(q)); struct.pack_into('>II',r,32+F[f],len(q)+1,len(q)+1)
    u=len(b); i=src.find(b)-16; new.append(src[i:i+16]+bytes(r)); pairs.append((key(v['code']),g))
b,t,T,e=mp; i=src.find(b)-16; F={f['name']:f['off'] for f in t['fields']}; used=struct.unpack('>I',src[i+12:i+16])[0]-16
K=list(struct.unpack_from('>164I',b,struct.unpack_from('>Q',b,32+F['Keys']+8)[0])); ap=struct.unpack_from('>Q',b,32+F['Assets']+8)[0]; G=[b[ap+16*j:ap+16*j+16] for j in range(164)]; assert len(set(K)&{p[0] for p in pairs})==0,'key there already'
np_=struct.unpack_from('>IIQ',b,32+F['__name']); name=b[np_[2]:np_[2]+np_[0]]; kp=struct.unpack_from('>Q',b,32+F['Keys']+8)[0]
print('map: keys at',kp,'assets at',ap,'name at',np_,'used',used,'tail',b[used:].hex())
K+=[p[0] for p in pairs]; G+=[p[1] for p in pairs]; r=bytearray(b[:kp]); r+=struct.pack('>%dI'%len(K),*K)
while len(r)%8: r.append(0)
a2=len(r); r+=b''.join(G); n2=len(r); r+=name
while len(r)%4: r.append(0)
struct.pack_into('>IIQ',r,32+F['Keys'],len(K),len(K),kp); struct.pack_into('>IIQ',r,32+F['Assets'],len(K),len(K),a2); struct.pack_into('>IIQ',r,32+F['__name'],np_[0],np_[1],n2)
u2=len(r); r+=b[used:]
while len(r)%4: r.append(0)
rec=src[i:i+8]+struct.pack('>II',len(r)+16,u2+16)+bytes(r)
out=src[:i]+b''.join(new)+rec+src[i+16+len(b):]; out=out[:8]+struct.pack('>II',len(out),room)+out[16:]
out=bytearray(out)
for nm,own in(('mikeConley','Mike Conley'),('lanceStephenson','Lance Stephenson'),('darrenCollison','Darren Collison')):
    if nm not in strings: continue
    for e,T,t,b in kinds(bytes(out)):
        if t and t['name']=='BBallPlayerSignatureMovesAsset' and val(e,T,t,b,32)['__name']=='Signature Moves '+own:
            p=bytes(out).find(b); f=[f for f in t['fields'] if f['name']=='ShotsProxyBankName'][0]['off']; n,_,q=struct.unpack_from('>IIQ',b,32+f); x=('proxyBank_shot_'+nm).encode(); out[p+q:p+q+n]=x+b'\0'*(n-len(x)); struct.pack_into('>II',out,p+32+f,len(x)+1,len(x)+1); print(own,'done')
open('b2/common_l.cba','wb').write(out)
# read back
n=0; M=None; S={}
for e,T,t,b in kinds(bytes(out)):
    n+=1
    if t and t['name']=='BBallPlayerSignatureMovesAsset': v=val(e,T,t,b,32); g=v['__guid']; S[(g['Data1'],g['Data2'],g['Data3'],tuple(g['Data4']))]=v
    if t and t['name']=='AssetMapAsset':
        v=val(e,T,t,b,32)
        if isinstance(v['Assets'],list) and len(v['Assets'])>=164 and len(v['Assets'])<=400: M=v if any((g['Data1'],g['Data2'],g['Data3'],tuple(g['Data4'])) in S or True for g in v['Assets'][:1]) and len(v['Keys'])==len(K) else M
R={k:S.get((g['Data1'],g['Data2'],g['Data3'],tuple(g['Data4']))) for k,g in zip(M['Keys'],M['Assets'])}
print(n,'records',len(S),'slots',len(R),'in the map, without a record:',sum(x is None for x in R.values())); print([(c,R[key(c)]['__name'],R[key(c)]['ShotsProxyBankName']) for c in(64,75,168,182,282,92) if key(c) in R])
json.dump({v['name']:v['code'] for v in T_.values()},open('leaguecodes.json','w')); json.dump({str(r):v['code'] for v in T_.values() for r in v['rows']},open('leaguerows.json','w')); print(len(new),'new slots',len(out)-len(src),'bytes more; room',room)
