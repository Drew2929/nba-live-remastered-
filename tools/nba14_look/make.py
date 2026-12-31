import glob,os,shutil
from patch import *
import hashlib
out='look'; shutil.rmtree(out,ignore_errors=True); os.makedirs(out); seen={}; bad=[]
for f in sorted(glob.glob('d2/fs_0x*_*.spv')+glob.glob('dumps/fs_0x*_*.spv')):
    h=os.path.basename(f)[5:21]; n=name(h,f)
    if n in seen: continue
    try:
        k,i=build(f,'work/t.spv')
        if k: os.replace('work/t.spv',f'{out}/{n}'); seen[n]=k
    except Exception as e: bad.append((f,str(e)[:200]))
print(len(seen),'shaders:',sorted({v for v in seen.values()})); print('not done:',bad); print('\n'.join(sorted(seen)))
