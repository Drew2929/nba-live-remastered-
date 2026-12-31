"""Which screen files hold a word: words.py WORD..."""
import sys,os,pickle; sys.path.insert(0,'/home/claude/fe'); from feb import *
P='/home/claude/fe/words.pkl'
if os.path.exists(P): W=pickle.load(open(P,'rb'))
else:
    W={}
    for r,_,fs in os.walk('/home/claude/fe/all'):
        for f in fs:
            try: q=files(open(r+'/'+f,'rb').read())
            except Exception as e: continue
            W[(r+'/'+f)[len('/home/claude/fe/all/'):]]=set(x.decode('latin1') for x in q.get('1.const',b'').split(b'\0') if len(x)>2)
    pickle.dump(W,open(P,'wb'))
for w in sys.argv[1:]: print(w,[k for k,v in W.items() if w in v][:20])
