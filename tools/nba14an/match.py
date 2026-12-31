import sys,glob,os,pickle; from fk import *; import show
J=['LeftArm','LeftForeArm','RightArm','RightForeArm','RightShoulder','LeftUpLeg','LeftLeg','RightUpLeg','RightLeg','Spine','Spine1','Hips']
def feat(c): 
    if any(j+'.q' not in c.by for j in J): return None
    return np.stack([c.by[j+'.q'] for j in J],1)     # F,J,4
def rel(path):
    for e,T,t,b in kinds(open(path,'rb').read()):
        if t and t['name']=='ShotBallReleaseTag':
            F2=[f for f in t['fields'] if f['name']=='__base'][0]; p,=struct.unpack_from(e+'Q',b,32+F2['off']); u=[x for x in T.values() if x['name']=='MonitoredTag'][0]; return val(e,T,u,b,p+32)['Time']/2
from chk import *
X18=[]
for f in sorted(glob.glob('s18/*.cba')):
    try:
        for c in load(f,B):
            a=feat(c)
            if a is not None and len(a)>20: X18.append((os.path.basename(f)[15:-4],c.name,a))
    except Exception as x: print('bad',f,repr(x)[:60])
print(len(X18),'clips of 18'); out=[]
for f in sorted(glob.glob('s14/*.cba')):
    r=rel(f)
    for c in load(f,A):
        if not c.name.startswith('sig_shot') or r is None: continue
        a=feat(c); r0=int(r); lo=max(0,r0-8); hi=min(len(a),r0+14); w=a[lo:hi]; best=(9,)
        for n,m,b in X18:
            for s in range(0,len(b)-len(w)+1):
                d=np.degrees(2*np.arccos(np.clip(abs((b[s:s+len(w)]*w).sum(-1)),0,1))).mean()
                if best[0]==9 or d<best[0]: best=(d,n,m,s-lo,len(b))
        out.append((os.path.basename(f)[15:-4],c.name[9:-5],r0,len(a))+best); print('%-20s rel %2d of %3d  -> %5.1f deg %s shift %d of %d'%(out[-1][0],r0,len(a),best[0],best[1],best[3],best[4]),flush=True)
pickle.dump(out,open('match.pk','wb'))
