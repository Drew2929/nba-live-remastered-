"""LIVE 19: player name -> id and body key."""
import struct,sys
sys.path.insert(0,'/home/claude/l19')
from vault import blocks
D='/home/claude/bodies/v3/vault19/gc_jumbo_vault'
v=open(D+'.vlt','rb').read(); b=open(D+'.bin','rb').read(); B=blocks(v)
import numpy as np
o,n=B['PtrN']; P=np.frombuffer(v,'<u4',(n-8)//12*3,o+8).reshape(-1,3)
SE=blocks(b)['StrE'][1]
