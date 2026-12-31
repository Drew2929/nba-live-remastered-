from ant import *; import pickle,collections,signal
class Slow(Exception): pass
def bell(*a): raise Slow()
signal.signal(signal.SIGALRM,bell); bad=collections.Counter()
def run(path,out,n):
    c=Bank(path); R=[]
    for i in range(len(c.recs)):
        signal.setitimer(signal.ITIMER_REAL,.03)
        try: r=whole(c,i,n); r['__i']=i; R.append(r)
        except (Slow,Exception) as e: bad[(rtype(c,i),repr(e)[:50])]+=1
        signal.setitimer(signal.ITIMER_REAL,0)
    pickle.dump(R,open(out,'wb')); print(out,len(R),bad.most_common(12),flush=True)
run('common.cba.raw','common.pkl',4000); run('common_clip.cba.raw','clip.pkl',300)
