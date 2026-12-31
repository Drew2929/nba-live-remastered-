exec(open('/home/claude/bodies/extract.py').read())
import re,unicodedata
D4='/home/claude/bodies/v/vault/common_character_vault'; D9='/home/claude/bodies/v3/vault19/gc_jumbo_vault'
out={}
# LIVE 14
v,b=open(D4+'.vlt','rb').read(),open(D4+'.bin','rb').read(); val=values(v,0xd0d7d536,4,h32); B=blocks(v); o,n=B['PtrN']
P={a:d for a,t,i,d in (struct.unpack_from('<IHHI',v,o+8+12*i) for i in range((n-8)//12)) if t==3 and d<blocks(b)['StrE'][1]}
s=lambda d:b[d:b.index(b'\0',d)].decode('latin1')
r={}; o=-1; C=struct.pack('<I',0xd0d7d536)
while 1:
    o=b.find(C,o+1)
    if o<0: break
    q=next((s(P[o+k]) for k in range(0,40,4) if o+k in P and '_Player' in s(P[o+k])),None)
    if not q: continue
    key=struct.unpack_from('<I',b,o+4)[0]; hid=struct.unpack_from('<i',b,o+44)[0]
    disp=[s(P[o+k]) for k in range(0,40,4) if o+k in P]
    r.setdefault(hid,dict(asset=q,name=disp[1] if len(disp)>1 else '',key=key,at=[],body=val.get(key))); r[hid]['at'].append(o+4)
print('14:',len(r),sum(x['body'] is None for x in r.values()), r[1133]['asset'],r[1133]['at'], len({x['key'] for x in r.values()})); out14=r
# LIVE 19
v,b=open(D9+'.vlt','rb').read(),open(D9+'.bin','rb').read(); val=values(v,0xf33d7ce11e4bf96f,8,h64); B=blocks(v)
raw=np.frombuffer(v,'<u4',(B['PtrN'][1]-8)//4,B['PtrN'][0]+8); raw=raw[:len(raw)//4*4].reshape(-1,4); m=(raw[:,1]==65539)&(raw[:,2]<blocks(b)['StrE'][1]); P=dict(zip(raw[m,0].tolist(),raw[m,2].tolist()))
s=lambda d:b[d:b.index(b'\0',d)].decode('latin1')
r={}; o=-1; C=struct.pack('<Q',0xf33d7ce11e4bf96f); c=0
while 1:
    o=b.find(C,o+1)
    if o<0: break
    c+=1
    if o+48 not in P: continue
    key=struct.unpack_from('<Q',b,o+8)[0]; hid=struct.unpack_from('<i',b,o+84)[0]; sc=struct.unpack_from('<3f',b,o+56+8)
    r.setdefault(hid,[]).append(dict(name=s(P[o+48]),key=key,scale=[round(x,3) for x in struct.unpack_from('<6f',b,o+56)],body=val.get(key)))
print('19:',c,len(r)); print({h:len(x) for h,x in list(r.items())[:8]}); print(r.get(4888)); print(r.get(1121))
json.dump({'names':NAMES,'14':out14,'19':r},open('/home/claude/bodies/bodies.json','w'))
