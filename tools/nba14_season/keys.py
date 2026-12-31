"""Which player has which body numbers in LIVE 14 (common_character_vault): name, id, key, 24 numbers."""
import struct,sys
sys.path.insert(0,'/home/claude/l19')
from vault import blocks
D='/home/claude/bodies/v/vault/'
v=open(D+'common_character_vault.vlt','rb').read(); b=open(D+'common_character_vault.bin','rb').read()
B=blocks(v); o,n=B['PtrN']; P=[struct.unpack_from('<IHHI',v,o+8+12*i) for i in range((n-8)//12)]
S={}
for a,t,i,d in P:
    if t==3 and d<561376: S[a]=b[d:b.index(b'\0',d)].decode('latin1')
C=struct.pack('<I',0xd0d7d536); R=[]
o=-1
while 1:
    o=b.find(C,o+1)
    if o<0: break
    q=[S.get(o+k) for k in range(0,40,4)]
    n=next((x for x in q if x and '_Player' in x),None)
    if n: R.append((n,q,struct.unpack_from('<I',b,o+4)[0],o))
# the numbers: each key's own string in the vlt: a small xml text? kept for the reader below
