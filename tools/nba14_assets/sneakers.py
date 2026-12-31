"""White trainers for the coaches: LIVE 19's staff shoe in the place of LIVE 14's dress shoe (six models, colour, shine) -> OUT (loose parts)"""
import sys,os; sys.path[:0]=['/home/claude/danilenko22/nba-live-19-ps4-port-windows/tools/nba14_assets']
import numpy as np,gnf; from outfit import dress; from uniform import pic7; from scipy.ndimage import gaussian_filter as G, median_filter; from PIL import Image
I,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True); rd=lambda n: open(f'{I}/{n}','rb').read()
ld=lambda n: np.clip(np.asarray(gnf.load(rd(n))[0]),0,255).astype('f4')
for k in range(6): x,md,mx=dress(rd(f'dressshoe_avg_lod{k}_model.mcd'),rd('dressshoe_avg_lod0_model.mcd'),rd(f'staff_male_nikesportsshoe_avg_lod{min(k,5)}.mcd')); open(f'{O}/dressshoe_avg_lod{k}_model.mcd','wb').write(x); print(k,len(x),md,mx)
a=ld('staff_male_nikesportsshoe_col.gnf'); l=a[...,:3].mean(-1); m=np.median(l[l>30]); dark=G((l<m*.62).astype('f4'),1.2)[...,None]; f=np.clip(l/m,.55,1.18); g=np.clip(l/np.maximum(G(l,7),4),.7,1.25)
w=np.array([182,183,186],'f4')*np.clip(f,.72,1.1)[...,None]**.8; b=np.array([150,152,156],'f4')*g[...,None]; o=a.copy(); o[...,:3]=np.clip(w*(1-dark)+b*dark,0,250); o[...,3]=255
s0=ld('dressshoe_spec_texture.gnf'); print('spec was',np.median(s0.reshape(-1,4),0)); s=np.zeros_like(o); s[:]=np.median(s0.reshape(-1,4),0)
open(f'{O}/dressshoe_col_texture.gnf','wb').write(pic7(o)); open(f'{O}/dressshoe_spec_texture.gnf','wb').write(pic7(s)); np.save('/tmp/shoe.npy',o); print(o.shape)
