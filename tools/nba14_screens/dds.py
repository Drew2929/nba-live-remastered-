import struct,numpy as np,texture2ddecoder as td
from PIL import Image
def dds(d):
    H,W=struct.unpack_from('<2I',d,12); four=d[84:88]; mips=struct.unpack_from('<I',d,28)[0]; o=128; f=four.decode('latin1')
    if four==b'DX10': f=struct.unpack_from('<I',d,128)[0]; o=148
    return W,H,f,mips,o
def load(d):
    W,H,f,m,o=dds(d); raw=d[o:]
    if f in(98,99): im=td.decode_bc7(raw,W,H)
    elif f in('DXT5',77): im=td.decode_bc3(raw,W,H)
    elif f in('DXT1',71): im=td.decode_bc1(raw,W,H)
    else: return np.frombuffer(raw[:W*H*4],'u1').reshape(H,W,4)[:,:,[2,1,0,3]],f
    return np.frombuffer(im,'u1').reshape(H,W,4)[:,:,[2,1,0,3]],f
def sheet(folder,out,cw=260,ch=150,cols=6):
    import glob,os
    from PIL import ImageDraw
    fs=sorted(glob.glob(folder+'/*.texture'),key=lambda f:int(os.path.basename(f).split('.')[0])); R=(len(fs)+cols-1)//cols
    S=Image.new('RGB',(cw*cols,ch*R),(90,90,110)); D=ImageDraw.Draw(S)
    for k,f in enumerate(fs):
        a,t=load(open(f,'rb').read()); im=Image.fromarray(a.copy(),'RGBA'); w,h=im.size; s=min((cw-8)/w,(ch-24)/h,2); im=im.resize((max(1,int(w*s)),max(1,int(h*s)))); x,y=k%cols*cw+4,k//cols*ch+20; S.paste(im,(x,y),im); D.text((x,y-16),f'{os.path.basename(f)[:-8]} {w}x{h} {t}',fill=(255,255,0))
    S.save(out)
if __name__=='__main__':
    import sys; sheet(sys.argv[1],sys.argv[2])
