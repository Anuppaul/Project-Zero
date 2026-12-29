"""Literal x86-64 transactional shaped action and Bengali X keysym adapter."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
PIN="6b5810964285528317d30ad895824fcaa4009f805cd62ce026bba107b2f7eae0"
SIZE=15656;SHAPE_SIZE=348008;MASK_SIZE=292257
def entries(raw):
    assert sha(raw).hex()==PIN
    magic,v,n,size,res=struct.unpack_from("<8s4I",raw);assert (magic,v,n,res)==(b"PZCAT01\0",1,50,0)
    off=24+56*n;assert off+size==len(raw);out=[]
    for i in range(n):
        p=24+56*i;k,v,s,a,t,r=struct.unpack_from("<6I",raw,p);b=raw[off:off+s];off+=s
        assert r==0 and sha(b)==raw[p+24:p+56];out.append((k,v,b,a,t))
    assert off==len(raw);return out
def catalog(tab):
    data=b"".join(b for _,_,b,_,_ in tab)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(tab),len(data),0)+b"".join(struct.pack("<6I",k,v,len(b),a,t,0)+sha(b) for k,v,b,a,t in tab)+data
def old(i):
    d="r30cb" if i==136 else "r30ca" if i==132 else "r30cc" if i==139 else "r30cd"
    return (ROOT/d/"fixtures"/(str(i)+".bin")).read_bytes()
def action():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);ja=lambda l:j("0f87",l);jb=lambda l:j("0f82",l);jbe=lambda l:j("0f86",l);go=lambda l:j("e9",l);call=lambda l:j("e8",l)
    # state,size,action,shift,desc,desc_size. desc 7 u64: shape ptr/len,
    # grapheme ptr/len, insertion ptr/len, max width px (<= 1024).
    h("4885ff");z("early");h("4881fe20080000");nz("early");h("488d8720080000 4839f8");jb("early")
    h("4d85c0");z("early");h("4983f938");nz("early");h("4d8d5038 4d39c2");jb("early")
    h("4939fa");jbe("valid");h("4939c0");jb("early")
    L("valid");h("53 4154 4155 4156 4157 4881ec00600100 4989fc 4189d5 4189ce")
    # descriptor snapshot at stack 0; state working copy at 0x100.
    h("4c89c6 4889e7 b907000000 fc f348a5")
    h("48817c2408"+imm(SHAPE_SIZE));nz("bad");h("48817c2418"+imm(SIZE));nz("bad")
    h("48817c243000040000");ja("bad")
    # nonempty table and insert spans disjoint from original state
    for off,lenoff,optional in ((0,8,False),(16,24,False),(32,40,True)):
        h("488b4c24"+f"{lenoff:02x}")
        if optional:
            h("4881f900040000");ja("bad");h("4885c9");z("span."+str(off))
        h("488b4424"+f"{off:02x}"+" 4885c0");z("bad");h("4801c1");jb("bad");h("4c39e1");jbe("span."+str(off));h("498d942420080000 4839d0");jb("bad")
        L("span."+str(off))
    h("4c89e6 488dbc2400010000 b904010000 fc f348a5")
    h("488dbc2400010000 be20080000 4489ea 4489f1 4c8d442410 41b920000000");call("edit");h("4885c0");j("0f88","done")
    # Shape the candidate, then visual geometry. 0x1000..0x13000 glyphs; boundaries
    # at 0x13000; 8200 bytes ending at 0x15008.
    h("488dbc2420010000 8bb42400010000 4889e2 b920000000 4c8d842400100000 41b9000c0000");call("shape");h("4885c0");j("0f88","done")
    h("488dbc2400100000 4889c6 8b942400010000 488d8c2400300100 41b801040000");call("layout");h("4885c0");j("0f88","done")
    h("8b84c4fc2f0100 483b442430");ja("room")
    h("488db42400010000 4c89e7 b904010000 fc f348a5 31c0");go("done")
    L("room");h("48c7c0e4ffffff");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4881c400600100 415f 415e 415d 415c 5b c3")
    L("early");h("48c7c0eaffffff c3")
    L("edit");a.b.extend(old(136));L("shape");a.b.extend(old(139));L("layout");a.b.extend(old(142))
    return a.finish()
def keysym():
    a=Image();h,L,j=a.h,a.label,a.rel
    # Bengali X11 UCS keysyms only; modifier restrictions identical to 132,
    # Ctrl delegates so no printable Bengali is inserted under Ctrl.
    h("81ff80090001");j("0f82","legacy");h("81ffff090001");j("0f87","legacy")
    h("f7c6ec000000");j("0f85","ignore")
    h("89f8 25ff000000 83e03f 0d80000000 c1e010 89f9 c1e906 83e13f 81c980000000 c1e108 09c8 0de0000000")
    h("48c1e020 480d06000300 c3")
    L("ignore");h("31c0 c3")
    L("legacy");a.b.extend(old(132))
    return a.finish()
def build(out):
    out.mkdir(parents=True,exist_ok=True);tab=entries((ROOT/"r30cd/fixtures/visual.pzc").read_bytes())
    for i,b in ((145,action()),(146,keysym())):
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n");tab.append((i,1,b,16,0));print(i,len(b),sha(b).hex())
    raw=catalog(tab);(out/"shaped-edit.pzc").write_bytes(raw);print("catalog",len(raw),sha(raw).hex())
if __name__=="__main__":build(Path(sys.argv[1]))
