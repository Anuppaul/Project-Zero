"""External staged transaction differential and prior SDK verification."""
import ctypes as C,mmap,struct,sys,json,random,hashlib,subprocess,tarfile,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
P=C.c_void_p;Q=C.c_uint64;S=C.c_int64
maps=[]
def native(path,*args):
    b=path.read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));assert C.CDLL(None).mprotect(P(p),Q(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def main():
    counts={};rng=random.Random(30152)
    edit=native(HERE/"fixtures/184.bin",P,Q,Q,Q,P,Q)
    old=native(ROOT/"r30cb/fixtures/136.bin",P,Q,Q,Q,P,Q)
    shape=native(HERE/"fixtures/181.bin",P,Q,P,Q,P,Q)
    wrap=native(HERE/"fixtures/183.bin",P,Q,Q,P,P,Q)
    br=native(ROOT/"r30cn/fixtures/167.bin",P,Q,P,Q,P,Q)
    lbraw=(ROOT/"r30cl/fixtures/161.bin").read_bytes();lb=C.create_string_buffer(lbraw)
    tabraw=(HERE/"fixtures/fallback.pzb").read_bytes();graw=(ROOT/"r30cb/fixtures/grapheme.pzg").read_bytes()
    tab=C.create_string_buffer(tabraw);gt=C.create_string_buffer(graw);desc=(Q*4)(C.addressof(tab),len(tabraw),C.addressof(gt),len(graw))
    def state(s,c,a,clip=""):
        t=s.encode();b=clip.encode()
        return struct.pack("<4I",len(t),c,a,len(b))+bytes(16)+t.ljust(1024,b"\0")+b.ljust(1024,b"\0")
    def check(initial,op,shift,t,width):
        raw=t if isinstance(t,bytes) else t.encode()
        src=C.create_string_buffer(raw);p=C.addressof(src) if raw else 0
        d=(Q*9)(*desc,p,len(raw),width,C.addressof(lb),len(lbraw));prior=(Q*4)(desc[2],desc[3],p,len(raw))
        e=C.create_string_buffer(initial,2080);r=old(e,2080,op,shift,prior,32)
        expected=initial
        if r==0:
            n=struct.unpack_from("<I",e.raw)[0];glyphs=C.create_string_buffer(24*3072)
            r=shape(C.byref(e,32),n,desc,32,glyphs,3072)
            if r>=0:
                stops=C.create_string_buffer(16*2049)
                count=r;flags=C.create_string_buffer(n+1);r=br(C.byref(e,32),n,lb,len(lbraw),flags,n+1)
                if r>=0:
                    wdesc=C.create_string_buffer(struct.pack("<QII",C.addressof(flags),width,r))
                    r=wrap(glyphs,count,n,wdesc,stops,2049)
                    if r>=0:r=0;expected=e.raw
        b=C.create_string_buffer(b"X"+initial+b"Y",2082)
        actual=edit(C.byref(b,1),2080,op,shift,d,72)
        assert actual==r and b.raw==b"X"+expected+b"Y",(actual,r,op,shift,t,width,initial[:32],b.raw[1:17],expected[:16])
        return expected,r
    pool=["ক","ি","্","ষ","ক্ষ","বাংলা","বাংলাদেশ","শিক্ষা","প্রগতি","স্কুল","ক্ক","গু","রু","কঁ","কৌ"," ","।","😀","A","ক্খ","াা","“বাংলা”","(১২৩)","৳১২,৩৪৫.৬৭","—","₹","১কে","◌","AV","English","Café","Å","$@&" ,"\n","\n\n","বাংলা\nশিক্ষা","ক্ষ\nক্ষ",""]
    passed=refused=0
    for _ in range(200):
        s=state("",0,0)
        width=rng.choice((0,1,20,64,256,528,960))
        for __ in range(80):
            op=rng.randrange(1,12);shift=rng.randrange(2) if op<=4 else 0
            t=rng.choice(pool) if op==6 else ""
            s,r=check(s,op,shift,t,width)
            if r==0:passed+=1
            else:refused+=1
    counts["randomized_transactions_committed"]=passed;counts["randomized_transactions_refused_atomic"]=refused
    cases=[(state("কি",2,2),7,0,"",528),(state("ক্ষ",3,3),1,0,"",528),(state("ক্ষ",3,0),6,0,b"\xff",528),(state("ক্ষ",3,0),6,0,"A",528),(state("ক্ষ",3,0),6,0,"ক্খ",528),(state("ক্ষ",3,0),6,0,"ক "*200,0),(state("ক্ষ",3,0),10,0,"",1),(state("",0,0),6,0,"ক",1),(state("",0,0),6,0,"\n"*1024,1),(state("",0,0),6,0," "*1024,1),(state("কি",1,1),1,0,"",528),(state("ক্ষ",3,0),12,0,"",528),(state("ক্ষ",3,0),6,1,"ক",528),(state("ক\nক্ষ",2,2),7,0,"",528),(state("ক\nক্ষ",1,1),8,0,"",528),(state("ক\nক্ষ",5,0),10,0,"",528),(state("ক\nক্ষ",5,0),9,0,"",528),(state("",0,0,"ক\nক্ষ"),11,0,"",528)]
    for x in cases:check(*x)
    counts["specific_transaction_cases"]=len(cases)
    base=state("ক্ষ",3,0);s=C.create_string_buffer(base,2080);d=(Q*9)(*desc,0,0,544,C.addressof(lb),len(lbraw))
    invalid=[(None,2080,1,0,d,72),(s,2079,1,0,d,72),(s,2080,1,0,None,72),(s,2080,1,0,d,71),(s,2080,1,0,s,72)]
    for args in invalid:assert edit(*args)==-22 and s.raw==base
    for i,v in [(0,0),(1,len(tabraw)-1),(2,0),(3,len(graw)-1),(4,C.addressof(s)),(5,1025),(6,961),(7,0),(7,C.addressof(s)),(8,len(lbraw)-1)]:
        b=(Q*9)(*d);b[i]=v
        if i==4:b[5]=1
        assert edit(s,2080,6,0,b,72)==-22 and s.raw==base
    counts["descriptor_refusals"]=len(invalid)+10
    # Corrupt the LB asset header, and test newly unsupported line class.
    badlb=C.create_string_buffer(b"Z"+lbraw[1:]);bad=(Q*9)(*d);bad[7]=C.addressof(badlb)
    assert edit(s,2080,1,0,bad,72)==-22 and s.raw==base
    _,r=check(state("",0,0),6,0,"।",528);assert r==0
    counts["line_asset_header_refusals"]=1;counts["danda_admission"]=1
    digits=["১২৩","বাংলা১২৩","১২,৩৪৫.৬৭","১২৩।","(১২৩)","১২৩%","“বাংলা”"]
    results=[check(state("",0,0),6,0,x,528)[1] for x in digits]
    counts["contextual_shape_admissions"]=sum(r==0 for r in results)
    counts["contextual_shape_refusals"]=sum(r<0 for r in results)
    assert all(r==0 for r in results);print("contextual samples",list(zip(digits,results)),flush=True)
    # New line classes may be admitted by the map but are not part of the
    # pinned Bengali glyph shaping repertoire; state must fail atomically.
    indic=["\u1b05","\u1b44","\u25cc","\u1b05\u1b44\u1b05","\u25cc\u1b44","\U00011003\U00011013"] 
    outcomes=[check(state("",0,0),6,0,x,528)[1] for x in indic]
    counts["indic_shape_admissions"]=sum(r==0 for r in outcomes)
    counts["indic_shape_refusals"]=sum(r<0 for r in outcomes)
    assert outcomes==[-95,-95,0,-95,-95,-95];print("Indic samples",list(zip(indic,outcomes)),flush=True)
    basecat=(ROOT/"r30co/fixtures/mixed-layout.pzc").read_bytes();cat=(HERE/"fixtures/fallback-layout.pzc").read_bytes()
    assert cat[24:24+56*82]==basecat[24:24+56*82]
    assert cat[24+56*91:24+56*91+len(basecat)-24-56*82]==basecat[24+56*82:]
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes((ROOT/"r30ci/fixtures/pz-sdk-expanded").read_bytes());sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0];new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        for d,n in (("r30a","graphics-demo"),("r30b","surface-demo"),("r30c","text-editor"),("r30c","text-renderer"),("r30ca","native-editor"),("r30cb","grapheme-editor"),("r30cb","grapheme-offsets"),("r30cc","bengali-shape"),("r30cc","bengali-render"),("r30cd","bengali-visual"),("r30cd","selection-render"),("r30ce","shaped-editor"),("r30cf","multiline-query"),("r30cf","multiline-render"),("r30cg","multiline-editor"),("r30ch","word-query"),("r30ch","word-render"),("r30cj","word-editor"),("r30ck","line-editor"),("r30ck","line-map"),("r30cl","context-editor"),("r30cl","context-map"),("r30cm","full-line-editor"),("r30cm","full-line-map"),("r30cn","default-line-editor"),("r30cn","default-line-map"),("r30co","mixed-editor"),("r30co","mixed-shape")):
            rebuild((ROOT/d/"fixtures"/(n+".pzs")).read_bytes(),(ROOT/d/"fixtures"/n).read_bytes())
    counts["legacy_exact_rebuilds"]=37
    return counts
if __name__=="__main__":
    r=main();print(r,flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+"\n")
