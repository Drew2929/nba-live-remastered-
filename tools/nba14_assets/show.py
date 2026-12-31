from mcd import *; from gnf import *; from view import draw
import sys
n=sys.argv[1]; R=[]
for p in ('c14','n14'):
    for l in (0,):
        col,_=load(p+f'/{n}_head_col.gnf'); hc,_=load(p+f'/{n}_haircap_col.gnf')
        m=Model(open(f'{p}/{n}_head_lod{l}_model.mcd','rb').read()); big=int(np.argmax([len(m.arrays(k)['p0']) for k in range(len(m.index))])); a=m.arrays(big); h=Model(open(f'{p}/{n}_hair_lod{l}_model.mcd','rb').read()); b=h.arrays(0)
        e=np.full((8,8,4),255,'u1')
        parts=[(a['p0'],a['n0'],a['t0'],m.tris(big),col,0),(b['p0'],b['n0'],b['t0'],h.tris(0),hc,1)]+[(m.arrays(k)['p0'],m.arrays(k)['n0'],m.arrays(k)['t0'],m.tris(k),e,0) for k in range(big) if 'n0' in m.arrays(k)]
        R.append(np.concatenate([draw(parts,y) for y in (0,-.6,.75,1.57)],1))
Image.fromarray(np.concatenate(R,0)).resize((2000,1000)).save('heads2.png')
