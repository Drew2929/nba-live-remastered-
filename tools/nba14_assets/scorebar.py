"""Drew's score bar into LIVE 14's gameclockseasonupdate screen."""
import sys; sys.path.insert(0,'/home/claude/fe')
from feb import *; from as2 import *; import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter
def ddsraw(im):
    a=np.asarray(im.convert('RGBA')); H,W=a.shape[:2]
    return struct.pack('<8I',542327876,124,4111,H,W,W*4,0,0)+bytes(44)+struct.pack('<13I',32,0x41,0,32,0xff0000,0xff00,0xff,0xff000000,0x1000,0,0,0,0)+a[:,:,[2,1,0,3]].tobytes()
def geo(groups):
    """groups of (texture character or 0, uv matrix of 6, [(x0,y0,x1,y1)], colour)"""
    G=[]
    for tex,m,rects,col in groups:
        v=b''
        for x0,y0,x1,y1 in rects:
            for x,y in((x0,y1),(x0,y0),(x1,y0),(x1,y0),(x1,y1),(x0,y1)): v+=struct.pack('<8f',x,y,0,0,0,0,0,0)
        n=len(v)+0x50; G.append(struct.pack('<4I',n,1,0,16)+struct.pack('<4I',n-16,0 if tex else 2,0,0)+col+struct.pack('<3I',tex,0,0)+struct.pack('<6f',*m)+struct.pack('<2I',2*len(rects),0x40)+v)
    head=16+4*(len(G)-1); head=(head+15)//16*16; o=head; off=[]
    for g in G: off.append(o); o+=len(g)
    h=struct.pack('<4I',o,len(G),0,off[0])+b''.join(struct.pack('<I',x) for x in off[1:]); return h.ljust(head,b'\0')+b''.join(G)
W=b'\xff'*4; K=2.165; X0,Y0=235.5,583. ; S=2 # crop pixels a unit, the bar's corner in the clock's own space, texture pixels a unit
def art():
    c=Image.open('/home/claude/fe/art/ref_bar.png').convert('RGB'); a=np.asarray(c).astype('f4').copy(); H,Wd=a.shape[:2]
    red=np.clip((a[...,0]-np.maximum(a[...,1],a[...,2])*1.35)/60,0,1); red[:, 322:370]=0; shot=a.copy() # the red parts but for the NBA's logo
    def column(x,y0,y1,w=3): return np.median(a[y0:y1,x-w:x+w+1],1)[:,None]
    # words and numbers out: the box's own shading goes on through
    a[24:106,1322:1424]=column(1319,24,106,1); a[24:106,1434:1700]=column(1440,24,106); a[114:156,706:985]=column(700,114,156)
    a[20:109,398:1308]=np.array([20,22,28],'f4') # under the teams' panels
    dv=np.median(shot[20:109,860:864],1)[:,None]; a[20:109,859:863]=dv
    v=a[...,:3].max(-1); bl=np.stack([v*.10,v*.52,v*1.02],-1); red2=np.clip((a[...,0]-np.maximum(a[...,1],a[...,2])*1.35)/60,0,1); red2[:,322:370]=0; a=a*(1-red2[...,None])+bl*red2[...,None]
    # right end: the shot clock's place is dark, the cap goes over it
    cap=np.zeros((H,Wd)); im=Image.new('L',(Wd,H),0); ImageDraw.Draw(im).polygon([(1712,20),(1742,20),(1742,30),(1692,162),(1660,162),(1668,140),(1680,108)],fill=255); cap=np.asarray(im.filter(ImageFilter.GaussianBlur(.7)))/255.
    o=np.asarray(c).astype('f4'); vv=o.max(-1); r3=np.clip((o[...,0]-np.maximum(o[...,1],o[...,2])*1.35)/60,0,1)[...,None]; ocap=o*(1-r3)+np.stack([vv*.10,vv*.52,vv*1.02],-1)*r3; a=a*(1-cap[...,None])+ocap*cap[...,None]
    m=Image.new('L',(Wd*4,H*4),0); P=[(48,14),(1730,14),(1739,21),(1739,33),(1692,150),(1680,160),(73,160),(54,153),(12,99),(11,83),(35,21)]; ImageDraw.Draw(m).polygon([(x*4,y*4) for x,y in P],fill=255); al=np.asarray(m.resize((Wd,H),Image.LANCZOS)).astype('f4')
    bar=Image.fromarray(np.dstack([np.clip(a,0,255),al]).astype('u1'),'RGBA')
    # the shot clock's own box, cut along the cap
    s=shot[20:109,1622:1712].copy(); s[4:86,4:66]=np.median(shot[24:106,1624:1627],1)[:,None]; s=np.repeat(np.median(shot[20:109,1624:1628],1)[:,None],90,1); s[:5]=s[5]; s[85:]=s[84]; im=Image.new('L',(90,89),0); ImageDraw.Draw(im).polygon([(0,0),(88,0),(56,88),(0,88)],fill=255); box=Image.fromarray(np.dstack([np.clip(s,0,255),np.asarray(im)]).astype('u1'),'RGBA')
    return bar,box
def build(d):
    q=files(d); a=Apt(q['0.default'],q['1.const']); D=a.d; new={}
    bar,box=art(); uw,uh=bar.width/K,bar.height/K
    T=Image.new('RGBA',(2048,256),(0,0,0,0)); T.paste(bar.resize((round(uw*S),round(uh*S)),Image.LANCZOS),(0,0)); new['12.texture']=new['15.texture']=ddsraw(T)
    for f,ch in(('13.default',11),('16.default',14)): new[f]=geo([(ch,(S,0,0,S,0,0),[(0,0,uw,uh)],W)])
    pw,ph=206.5,40.2; g=np.linspace(1,0,80)[:,None]**1.2; y=np.tile(150+85*g,(1,416)); y[:40]+=12; y[40:42]-=12; P=Image.new('RGBA',(512,128),(0,0,0,0)); P.paste(Image.fromarray(np.dstack([np.clip(y,0,255)]*3+[np.full_like(y,255)]).astype('u1'),'RGBA'),(0,0)); new['47.texture']=ddsraw(P); new['48.default']=geo([(46,(S,0,0,S,0,0),[(0,0,pw,ph)],W)])
    B=Image.new('RGBA',(128,128),(0,0,0,0)); bw,bh=box.width/K,box.height/K; B.paste(box.resize((round(bw*S),round(bh*S)),Image.LANCZOS),(0,0)); new['24.texture']=new['23.texture']=ddsraw(B); new['25.default']=geo([(22,(S,0,0,S,0,0),[(0,0,bw,bh)],W)])
    new['50.texture']=new['52.texture']=ddsraw(Image.new('RGBA',(128,32),(0,0,0,0)))
    f=lambda o,*v: struct.pack_into(f'<{len(v)}f',D,o,*v)
    def put(c,name,x=None,y=None,sx=None,sy=None,frame=0,depth=None):
        n=0
        for fr,o,k in a.controls(c):
            if k!=3: continue
            p=a.place(o)
            if p['fl']&2 and (p['name']==name if name else p['depth']==depth) :
                if x is not None: f(o+20+16,x)
                if y is not None: f(o+20+20,y)
                if sx is not None: f(o+20,sx)
                if sy is not None: f(o+20+12,sy)
                n+=1
        assert n,(c,name)
    C=66
    put(C,'mcBackground',X0,Y0); put(C,'mcBackgroundAd',X0,Y0)
    y=Y0+20.7/K
    put(C,'mcAwayTeamColor',X0+397/K,y,(860-397)/K/pw); put(C,'mcHomeTeamColor',X0+863/K,y,(1309-863)/K/pw); put(48,'mcMask',0,0,9.8,1.95)
    cx=lambda p: X0+p/K
    put(C,'mcAwayTeamName',cx(618)); put(C,'mcHomeTeamName',cx(1072)); put(C,'mcAwayScore',cx(778)); put(C,'mcAwayScoreChange',cx(778)); put(C,'mcHomeScore',cx(1229)); put(C,'mcHomeScoreChange',cx(1229))
    put(C,'mcAwayTimeoutHolder',cx(618)-46,Y0+93/K); put(C,'mcHomeTimeoutHolder',cx(1072)-46,Y0+93/K)
    put(C,'mcAwayBonus',cx(778)-41,Y0+91/K); put(C,'mcHomeBonus',cx(1229)-41,Y0+91/K)
    put(C,'mcAwayTeamLogo',cx(462),Y0+65/K); put(C,'mcHomeTeamLogo',cx(925),Y0+65/K)
    put(C,None,sy=1.22,depth=1); put(C,None,238,588,28.7,2.05,depth=80); put(C,'mcQuarterInfoMask',cx(1313),588,9.0,2.05); put(C,'mcEndQuarterHolder',cx(1313),y,.89,1.25); put(45,'mcEndQuarterText',sx=1/.89,sy=.8)
    put(28,'mcQuarterDivider',sx=0,sy=0); put(28,'mcPlayClock',cx(1622)); put(27,'mcPlayClock',(1659-1622)/K,3.2); put(28,'mcQuarterText',cx(1371)); put(28,'mcQuarterClock',915.)
    put(65,'mcMask',-60,-40,6,4); put(65,'mcTeamColor',sx=0,sy=0); put(65,'mcTeamLogo',0,0); L=46.
    for fr,o,k in a.controls(64):
        if k==3: f(o+20,L/192,0,0,L/256,-L/2,-L/2)
    for fr,o,k in a.controls(73):
        if k!=3: continue
        p=a.place(o)
        if p['depth']==114 and p['fl']&4: w=p['m'][0]*38.4/31.52; f(o+20,w); f(o+36,640-w*21.45/2)
        if p['depth'] in(116,118) and p['fl']&4: f(o+20,0.,0.,0.,0.)
        if p['name']=='mcEalogo': f(o+20,0.,0.,0.,0.) # Drew: no EA logo by the bar
    # the script: finished places, the clock white, logos stay
    def i16(o,old,v): assert D[o]==0xb6 and struct.unpack_from('<h',D,o+1)[0]==old,(hex(o),D[o:o+3].hex()); struct.pack_into('<h',D,o+1,v)
    i16(0xb97d,591,593); i16(0xb99d,592,593); i16(0xb9ad,592,596); i16(0xd821,592,597); i16(0xd830,858,908); i16(0xd838,863,915); i16(0xd840,875,927); assert D[0xd848:0xd84a]==b'\xb5\x19'; D[0xd849]=15
    assert D[0xb2b1]==0xa2 and D[0xb2bb]==0xb5 and D[0xb2bc]==2; D[0xb2b1:0xb2bb]=b'\x73\x17'*5; D[0xb2bc]=1
    P=[x[1] for x in pools(a) if 'BLACK' in x[1]][0]
    for o,x,z in((0xbaf8,'mcHomeTeamLogo','mcHomeBonus'),(0xbb06,'mcAwayTeamLogo','mcAwayBonus')): assert D[o]==0xaf and P[D[o+1]]==x; D[o+1]=P.index(z)
    for o in(0xbbd1,0xbbe0): assert D[o]==0x74; D[o]=0x73
    # the road team's panel under its timeouts; every team in its own first colour
    for fr,o,k in a.controls(C):
        if k==3 and a.place(o)['name']=='mcAwayTeamColor': assert a.place(o)['depth']==72; struct.pack_into('<i',D,o+12,41)
    for o,x,z in((0xb51d,'awayPrimary','awayPrimaryColor'),(0xb52f,'awayPrimary','awayPrimaryColor'),(0xb543,'homePrimary','homePrimaryColor'),(0xb555,'homePrimary','homePrimaryColor')):
        assert D[o:o+3]==b'\xb9\x05\xaf' and P[D[o+3]]==x,D[o:o+4]; D[o+1]=2; D[o+3]=P.index(z)
    # playoffs and Finals: the script moved everything together to make room for a sign that this bar has no place for; the bar stays as it is, the line below says which game
    assert D[53672]==0xb9 and struct.unpack_from('<I',D,53648)[0]==1251; D[53672:53684]=b'\x99'+bytes(7)+struct.pack('<i',53672+1251-53684)
    new['0.default']=bytes(D); return pack(d,new)
if __name__=='__main__':
    bar,box=art(); s=Image.new('RGB',(1752,400),(190,150,110)); s.paste(bar,(0,0),bar); s.paste(box,(20,200),box); s.save('/home/claude/fe/art/bar_check.png')
    d=open('/home/claude/fe/raw/data_boot/nba/screen/ingame/gameclockseasonupdate.big','rb').read(); r=build(d); os.makedirs('/home/claude/fe/out/nba/screen/ingame',exist_ok=True); open('/home/claude/fe/out/nba/screen/ingame/gameclockseasonupdate.big','wb').write(r); print(len(r))
