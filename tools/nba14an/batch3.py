"""third batch: partners found by movement (cm.pk): renamed ones and close ones; pairs of two men only together"""
from g5 import *; from enc import encode; import re
G=[o for o in pickle.load(open('cm.pk','rb')) if 4<=o[2]<18 and max(o[3],o[4])<26]; D=dict((o[0],o) for o in G); why=collections.Counter()
T4=lambda s:set(re.findall('[a-z]+',re.sub(r'(?<=[a-z])(?=[A-Z])','_',s).lower()))-{'p','mg','v','mdskill','histam','rh','lh','the'}
FAM={'ps':'ps|pass','rec':'rec|catch','drb':'drb|dribble|physdrb','layup':'layup','post':'post|offball14|bd14|backdown','def':'def|deflow|defgrd','gather':'gather|gtr','dunk':'dnk|dunk','screen':'scrn|screen','steal':'stl|steal','block':'blk|block','boxout':'boxout','jostle':'jostle'}
def fam(n): 
    n=n.lower(); return {k for k,v in FAM.items() if re.search('(^|_|\\d)('+v+')',n)}
keep=[]
for n,m,d,s,e,a,b in G:
    f4,f8=fam(n),fam(m)
    if re.search('_1on1|frontend|bench|conversation|refpass|_ref|inbound.*',m.lower()) and not re.search('inbound',n.lower()): why['odd partner']+=1; continue
    if f4!=f8 and not (d<9 and f4&f8): why['another kind of move']+=1; continue
    keep.append((n,m,d,s,e,a,b))
K={k[0]:k for k in keep}; out=[]
for k in keep:
    n,m=k[0],k[1]; q=re.match(r'(.*__P0)([12])$',n)
    if q:
        o=q[1]+('2' if q[2]=='1' else '1')
        if o in A14:
            base=re.sub('__P0[12]$','',m); 
            if o in K and re.sub('__P0[12]$','',K[o][1])==base and K[o][1]!=m: pass
            elif o in M: why['partner has another source']+=1; continue
            else: why['only one of two']+=1; continue
    out.append(k)
print(len(G),len(keep),len(out),why); print(collections.Counter('_'.join(o[0].split('_')[:3]) for o in out).most_common(40)); pickle.dump(out,open('b3.pk','wb'))
print([(o[0],o[1],round(o[2])) for o in out][::9])
