"""Dribble moves end as soon as the body has settled and the ball is in the hand; the loop that follows is entered at the same point of the dribble."""
from drb2 import settle; from drb import *; from retag import Edit; import sys
# where in the loops the ball comes to the hand, leaves it, bounces (part of the loop's length)
C_,L_,B1=.18,.70,.82
FM={'FirstStep':20,'Stop':19,'Turn':22,'FaceTrans':20,'IdlePivot':16,'AutoCross':16,'SpeedTrans':18}
def plan(verbose=True):
    rows=pickle.load(open('drbrows.pk','rb')); P=[]; tot=collections.defaultdict(list); why=collections.Counter()
    for n,e,B_,L,ea,g,near in rows:
        c=clip(Dd[A14[n][0][0]],A); k=n.split('_')[1]; F=len(c.q)
        if 'LeftPalmAux.t' not in c.by: why['no hands']+=1; continue
        D=np.minimum(*[np.linalg.norm(c.by[s+'PalmAux.t'],axis=1) for s in('Left','Right')]); on=D<.62; pick=None
        for f in range(FM[k],int(e)-4):
            if not on[f]: continue
            a=f
            while a>0 and on[a-1]: a-=1
            z=f
            while z<F-1 and on[z+1]: z+=1
            if z-a<4 or z-a>24 or z-f<3: continue
            dy,dd,dv=settle(c,f,e)
            if dy<22 and dd<25 and dv<4.5: pick=(f,C_+(L_-C_)*(f-a)/(z-a)); break
        tot[k].append((e,pick[0] if pick else e)); 
        if pick: P.append((n,g,e*2,pick[0]*2,round(pick[1],3)))
        else: why['nothing earlier']+=1
    if verbose:
        for k,v in tot.items(): v=np.array(v); print(k,len(v),'%.2f -> %.2f s'%(v[:,0].mean()/30,v[:,1].mean()/30),'moved',(v[:,1]<v[:,0]).sum())
        print(why)
    return P
if __name__=='__main__':
    P=plan(); E=Edit(sys.argv[1]); by={}
    for n,g,old,new,ph in P: by.setdefault(g,[]).append((new,ph,old,n))
    print(len(P),'moves',len(by),'exits')
    for g,v in by.items():
        k=bytes.fromhex(g); new,ph,old,n=max(v); le=E.get(k,'Length'); t=E.get(k,'Time'); E.set(k,'Time',new); E.set(k,'Length',le+t-new); E.set(k,'DestinationPhase',ph)
        if abs(E.get(k,'Trigger')-t)<.01: E.set(k,'Trigger',new)
    open(sys.argv[2],'wb').write(E.d)
