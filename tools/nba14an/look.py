import sys; from show import *
f=sys.argv[1]
for e,T,t,b in kinds(open(f,'rb').read()):
    if t and t['name']=='VbrAnimationAsset':
        off=16 if e=='>' else 16
        import struct
        # find body base: instance begins after header; try both
        for base in (32,16,48):
            try: v=val(e,T,t,b,base); 
            except Exception as x: continue
            if v['QuaternionCount']<300: break
        print(base,{k:(x if not isinstance(x,(tuple,list)) else (len(x),x[:30])) for k,x in v.items()})
        d=v['Data'] if isinstance(v['Data'],tuple) else ()
        print(len(d),bytes(d[:260]).hex(' ',4)); print(sum(v['FrameBlockSizes']),len(d)-sum(v['FrameBlockSizes']))
        break
