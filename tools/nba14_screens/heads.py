import sys; sys.path[:0]=['/home/claude/fe','/home/claude/l19']
from feb import *
import numpy as np,io
from PIL import Image
U='/mnt/user-data/uploads/e/recomp/nba-live-14/lab/assets/'
class Heads:
    def __init__(s,n): s.d=open(U+n+'.big','rb').read(); s.b=big(s.d); s.ix={nm:k for k,(nm,*_) in enumerate(s.b)}
    def raw(s,i):
        nm,e,sh,f=s.b[s.ix[f'{i}.texture']]; x=s.d[e[0]<<sh:(e[0]<<sh)+(e[1] or e[2])]
        return refpack(x) if x[1:2]==b'\xfb' else un(x)
import dds as D_, gnf
def pic(x):
    if x[:3]==b'GNF': return Image.fromarray(gnf.load(x)[0].copy(),'RGBA')
    return Image.fromarray(D_.load(x)[0].copy(),'RGBA')
