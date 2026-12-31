"""imm.py V..: every instruction with that whole number as its immediate (not an address or an offset)"""
import sys
exec(open('load.py').read())
md.detail=True
from capstone.x86 import *
def find(v):
    r=[]
    for m in re.finditer(re.escape(struct.pack('<I',v&0xffffffff)),image[0x400000:0x24b0000]):
        a=m.start()+0x400000; f=image.rfind(b'\x55\x48\x89\xe5',0x400000,a)
        if a-f>0x8000: f=a-0x200
        for s in (f,a-40,a-39,a-38,a-37):
            ok=None
            for i in md.disasm(image[s:a+12],s):
                if i.address<=a<i.address+i.size: ok=i
            if ok and ok.id and any(o.type==X86_OP_IMM and o.imm&0xffffffff==v&0xffffffff for o in ok.operands): r.append((a,ok.address,ok.mnemonic+' '+ok.op_str,ok.bytes.hex(),f)); break
    return r
if __name__=='__main__':
    for v in sys.argv[1:]:
        for x in find(int(v)): print(v,hex(x[1]),x[2],x[3],'f',hex(x[4]))
