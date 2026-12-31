"""offence's power in a jostle = ball handling x (1 + speed x K); from the bigger expression of the player's size, same bytes otherwise"""
import struct,sys
from expr import *
K=float(sys.argv[1]); src=open('b3/common.cba','rb').read(); G={}
for k in X.R:
    n=X.v(k).get('__name') if X.R[k][1]['name'].startswith('Expression') else ''
    if n in('expr_float_jostle_player_size','expr_float_jostle_power_offense'): G[n]=k
big=X.R[G['expr_float_jostle_player_size']][2]; old=X.R[G['expr_float_jostle_power_offense']][2]; vel=bytes.fromhex('2a8be51428b7437088bc241cf8a2bfb2'); bh=bytes.fromhex('f23283cf283741b0a27102479ae954d7')
b=bytearray(big); v=X.v(G['expr_float_jostle_player_size']); q=lambda a:X.key(a); wt=q(v['thisAsset'][0]); st=q(v['thisAsset'][2])
print('used?',[u for u in v['identifierType']],v['floatValue']); assert b.count(wt)==1 and b.count(st)==1
b=b.replace(wt,bh).replace(st,vel); b=b.replace(G['expr_float_jostle_player_size'],G['expr_float_jostle_power_offense'])
base=struct.unpack_from('>Q',b,32+16)[0]
# arrays of the base part: find identifierType (17,18,18,18) and floatValue (0,1,0,1)
i=b.find(struct.pack('>4i',17,18,18,18)); assert i>0 and b.count(struct.pack('>4i',17,18,18,18))==1; struct.pack_into('>4i',b,i,18,18,18,18)
i=b.find(struct.pack('>4f',0,1,0,1)); assert b.count(struct.pack('>4f',0,1,0,1))==1; struct.pack_into('>4f',b,i,0,1,0,K)
p=src.find(old)-16; assert src.count(old)==1
rec=src[p:p+8]+struct.pack('>II',len(b)+16,struct.unpack_from('>I',src,src.find(big)-4)[0])+bytes(b)
out=src[:p]+rec+src[p+16+len(old):]; out=out[:8]+struct.pack('>I',len(out))+out[12:]
open(sys.argv[2],'wb').write(out); print(len(out)-len(src),'bytes more')
