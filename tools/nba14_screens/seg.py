"""seg.py FILE POOLINDEX FROM TO : a screen's script, plain."""
import sys; sys.path[:0]=['/home/claude/fe','/home/claude/fe/art']
import menu; from as2 import *; from title import *
d=menu.best(sys.argv[1]); q=files(d); a=Apt(q['0.default'],q['1.const']); S=pools(a); k=int(sys.argv[2]); o,P,c,e=S[k]; end=S[k+1][0] if k+1<len(S) else len(a.d)-24
f,t=(int(x,16) for x in sys.argv[3:5])
print(' ; '.join(f'{s:x} {x}' for s,x in dis(a,c,min(end,t),P) if s>=f))
