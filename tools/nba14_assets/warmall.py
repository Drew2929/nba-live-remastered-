"""All clubs' warm-ups into a copy of LIVE 14's playercommon archive: new pictures at its end, the table pointed at them. warmall.py OUT"""
import sys,os,struct,shutil; H_=os.path.expanduser('~/'); sys.path[:0]=[H_+'w19/conv',H_+'w19',H_+'mnt/e/recomp/nba-live-14/lab/new',H_+'mnt/e/recomp/nba-live-14/lab']
import get; from outfit import *; from convert import texture,chunk; import warmups as WU; from PIL import Image
LAB=H_+'mnt/e/recomp/nba-live-14/lab/'; Z=dict(np.load(LAB+'new/warmmaps.npz'))
T={x:x for x in '76ers bucks bulls cavaliers celtics clippers grizzlies hawks heat jazz kings knicks lakers magic mavericks nets nuggets pacers pelicans pistons raptors rockets spurs suns thunder warriors wizards'.split()}; T.update(blazers='trailblazers',bobcats='hornets',twolves='timberwolves',was='wizards',eas='allstars')
W=get.index('l19.tsv',r'gameexplorer/(\w+2017_warm\w+)\.gnf$'); g19=lambda n:unchunk(get.read(get.G19,max(W[n],key=lambda e:get.R19.get(e[0],-1))))
f=open(get.G14+'/data_boot.big','rb'); BASE,SIZE=295185232,522412528; f.seek(BASE); hd=f.read(0x90000); E={n:(k,o,s) for k,(n,o,s) in enumerate(entries(hd))}
rd=lambda n:(f.seek(BASE+E[n][1]),unchunk(f.read(E[n][2])))[1]
like={k:rd(f'lakers_r_warmupshols_{k}.gnf') for k in('col','mm','spec','norm')}; new={}; pics=[]; from convert import tile; NORM=WU.bc5(WU.smooth(gnf.load(like['norm'])[0]),like['norm'],gnf,tile)
for a,b in T.items():
    L=lambda n:gnf.load(g19(f'{b}2017_{n}'))[0]; c,s=WU.design(L('warmupnike_col'),L('warmupnike_spec'),L('warmup_nikepants_col'),L('warmup_nikepants_spec'),Z); pics.append(Image.fromarray(c.astype('u1')).resize((192,384),Image.LANCZOS))
    al=lambda x:np.dstack([x,np.full(x.shape[:2],255.)]).astype('f4'); sh=lambda w,h:np.asarray(Image.fromarray(s).resize((w,h),Image.BOX))
    k=sh(512,1024)[...,None]; sp=np.array([107,60,244,108.])*(1-k)+np.array([70,190,250,108.])*k; k=sh(256,512)[...,None]; mm=np.array([0,0,255,255.])*(1-k)+np.array([0,0,0,255.])*k
    P=f'{a}_r_warmupshols_'
    for e,x in (('col',al(c)),('spec',sp.astype('f4')),('mm',mm.astype('f4'))):
        if P+e+'.gnf' in E: assert gnf.info(rd(P+e+'.gnf'))[:4]==gnf.info(like[e])[:4],(P,e); new[P+e+'.gnf']=texture(x,like[e],e)
    if P+'norm.gnf' in E: new[P+'norm.gnf']=NORM
    print(a,b,flush=True)
new['suitjacket_norm_avg_texture.gnf']=same(g19('lakers2017_warmupnike_norm')); new['suitpant_norm_texture.gnf']=same(g19('lakers2017_warmup_nikepants_norm'))
for n in('suitjacket_norm_avg_texture.gnf','suitpant_norm_texture.gnf'): print(n,gnf.info(rd(n)),gnf.info(new[n]))
S=Image.new('RGB',(16*192,2*384)); [S.paste(p,(i%16*192,i//16*384)) for i,p in enumerate(pics)]; S.save(LAB+'s/warm.jpg',quality=88)
dst=sys.argv[1]; f.seek(BASE); o=open(dst+'.tmp','wb'); left=SIZE
while left: x=f.read(min(left,1<<24)); o.write(x); left-=len(x)
at=o.tell(); sh=hd[10]; al=1<<sh; tab={}
for n,x in new.items(): z=chunk(x); o.write(b'\0'*(-at%16)); at+=-at%16; tab[n]=(at,len(z)); o.write(z); at+=len(z)
o.write(b'\0'*(-at%16)); at+=-at%16
fl=struct.unpack('>H',hd[8:10])[0]; assert not fl&1
for n,(a,l) in tab.items():
    for k,(m,_,_) in enumerate(entries(hd)):
        if m==n: o.seek(48+16*k); o.write(struct.pack('>III',a>>sh,0,l))
o.seek(24); o.write(struct.pack('>Q',at)); o.close(); os.replace(dst+'.tmp',dst)
h=open(dst,'rb'); q=h.read(0x90000); c=0
for n,a,l in entries(q):
    if n in new: h.seek(a); assert unchunk(h.read(l))==new[n]; c+=1
print('done',c,len(new),at,os.path.getsize(dst))
