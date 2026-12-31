from build import *; from names18 import names
have=set(P); N18={os.path.basename(f)[15:-4] for f in glob.glob('s18/*.cba')}; MP={'manu':'manuginobili','tparker':'tonyparker','pierce':'paulpierce','pgasol':'paugasol','bjennings':'brandonjennings','monta':'montaellis','nash':'stevenash','ahorford':'alhorford','jcrawford':'jamalcrawford','noah':'joakimnoah','cbutler':'caronbutler','pmillsap':'paulmillsap','isaihthomaslegend':'isaiahthomas','haslem':'udonishaslem','nicbatum':'nicolasbatum','kmart':'kenyonmartin','tchandler':'tysonchandler'}
import pickle; same={}
for x in pickle.load(open('match.pk','rb')): same.setdefault(x[0],[]).append((x[1],x[4]))
S=[]; os.makedirs('out2',exist_ok=True)
for f in sorted(glob.glob('s14/*.cba')):
    b=os.path.basename(f)[15:-4]
    if b in have: continue
    t=b if b in N18 else MP.get(b)
    if t not in N18: continue
    j=[d for n,d in same.get(b,[]) if re.search(r'_jumper_000|straightUp',n)]
    if j and min(j)<8: continue      # the same take already
    try: 
        g=pick18(t)
        if not g: continue
        make(b,t,'out2',S)
    except Exception as x: print(b,'ERR',repr(x)[:100])
print(len(os.listdir('out2'))); sheet(S[::1][:16],range(0,48,4),'m1.png'); sheet(S[16:32] or S[:2],range(0,48,4),'m2.png')
