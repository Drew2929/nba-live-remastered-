"""Every signature jump shot of both games, side by side: same take or a new one?"""
import sys,os,glob,pickle; sys.path.insert(0,'.')
import fk as K, numpy as np
from ea import unchunk
import tags
R=os.path.expandvars('$HOME/mnt/')
def get18():
    E={e[0]:e for e in pickle.load(open('e18.pk','rb'))}; h=open(R+'NBA Live 18/anim.big','rb'); os.makedirs('s18',exist_ok=True)
    for n,(a,o,s) in E.items():
        if n.startswith('proxybank_shot_') and n.endswith('.cba') and not os.path.exists('s18/'+n): h.seek(o); open('s18/'+n,'wb').write(unchunk(h.read(s)))
def get14():
    os.makedirs('s14',exist_ok=True); fs={}
    for l in open('../../lab/assets/l14.tsv'):
        a=l.rstrip('\n').split('\t'); n=a[4].split('/')[-1]
        if n.startswith('proxybank_shot_') and n.endswith('.cba') and not os.path.exists('s14/'+n):
            p=[x for x in glob.glob(R+'CUSA00114/**/'+a[0],recursive=True)][0]; h=fs.setdefault(p,open(p,'rb')); h.seek(int(a[1])); open('s14/'+n,'wb').write(unchunk(h.read(int(a[3]))))
if __name__=='__main__':
    get18(); get14(); print(len(os.listdir('s18')),len(os.listdir('s14')))
