"""grepas.py FILE REGEX [before after]: lines of a screen's script around a match, in every pool."""
import sys,re; sys.path[:0]=['/home/claude/fe','/home/claude/fe/art']
import menu; from as2 import *; from title import *
d=menu.best(sys.argv[1]); q=files(d); a=Apt(q['0.default'],q['1.const']); rx=re.compile(sys.argv[2]); b,c=(int(x) for x in (sys.argv[3:5] or (2,2)))
S=pools(a); done=set()
for k,(o,P,co,e) in enumerate(S):
    if not any(rx.search(x) for x in P): continue
    end=S[k+1][0] if k+1<len(S) else min(o+0x9000,len(a.d)-24)
    L=dis(a,co,end,P); hit=[i for i,(s,t) in enumerate(L) if rx.search(t)]
    print('== pool',hex(o),len(P),'code',hex(co),hex(end)); last=-1
    for i in hit:
        lo=max(i-b,last+1)
        if lo>last+1: print(' ..')
        for s,t in L[lo:i+c+1]: print(f'{s:x} {t}',end='; ')
        last=max(last,i+c)
    print()
