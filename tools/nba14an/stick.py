import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from fk import *
BONES=[('Hips','Spine'),('Spine','Spine1'),('Spine1','Spine2'),('Spine2','Spine3'),('Spine3','Neck'),('Neck','Head'),('Spine3','LeftArm'),('LeftArm','LeftForeArm'),('LeftForeArm','LeftHand'),('Spine3','RightArm'),('RightArm','RightForeArm'),('RightForeArm','RightHand'),('Hips','LeftUpLeg'),('LeftUpLeg','LeftLeg'),('LeftLeg','LeftFoot'),('LeftFoot','LeftToeBase'),('Hips','RightUpLeg'),('RightUpLeg','RightLeg'),('RightLeg','RightFoot'),('RightFoot','RightToeBase')]
def sheet(rows,frames,out,ax=(2,1)):
    """rows: (title, clip)"""
    fig,A_=plt.subplots(len(rows),1,figsize=(2+1.5*len(frames),3.6*len(rows)),squeeze=False)
    for (t,c),a in zip(rows,A_[:,0]):
        P=c.P if hasattr(c,'P') else fk(c); 
        for k,f in enumerate(frames):
            if f>=len(c.q): continue
            for u,v in BONES:
                p,q=P[u][f],P[v][f]; col='#c33' if 'Right' in v else '#36c' if 'Left' in v else '#222'; a.plot([p[ax[0]]*1+k*4,q[ax[0]]+k*4],[p[1],q[1]],c=col,lw=2)
            b=c.P['RightHand'][f]+qr(c.Q['RightHand'][f],c.by['RightPalmAux.t'][f]); 
            if b[1]<13: a.add_patch(plt.Circle((b[ax[0]]+k*4,b[1]),.4,color='orange',alpha=.8))
            a.text(k*4,-.5,str(f),ha='center')
        a.set_title(t); a.set_aspect('equal'); a.set_ylim(-1,13); a.axis('off')
    plt.tight_layout(); plt.savefig(out,dpi=60)
