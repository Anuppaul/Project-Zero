"""Native expanded line opportunities: default-policy differential, independent rules,
guarded/atomic output, legacy equivalence and actual linked CLI."""
import ctypes as C,mmap,random,struct,json,sys,subprocess,tarfile,tempfile,hashlib
from pathlib import Path
import oracle as o
import importlib.util
spec=importlib.util.spec_from_file_location("tailored",Path(__file__).resolve().parent.parent/"r30cm/oracle.py")
tailored=importlib.util.module_from_spec(spec);spec.loader.exec_module(tailored)
H=Path(__file__).resolve().parent;R=H.parent
P=C.c_void_p;Q=C.c_uint64
maps=[]
def native(path):
    b=path.read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    libc=C.CDLL(None);libc.mprotect.argtypes=[P,Q,C.c_int];assert libc.mprotect(p,len(b),5)==0
    maps.append(m);return C.CFUNCTYPE(C.c_int64,P,Q,P,Q,P,Q)(p)
def main():
    f=native(H/'fixtures/167.bin');old=native(R/'r30cm/fixtures/165.bin')
    asset=(R/'r30cl/fixtures/161.bin').read_bytes();tab=C.create_string_buffer(asset);oldasset=asset;oldtab=tab;legacyasset=(R/'r30ch/fixtures/line-break.pzl').read_bytes();legacytab=C.create_string_buffer(legacyasset)
    oldprofile=o.PROFILE-{o.ID[x] for x in 'AK AP AS VF VI'.split()}
    counts={};rng=random.Random(30163)
    # Full native lookup qualification with the pinned normalized properties.
    b=(R/'r30cl/fixtures/162.bin').read_bytes();m=mmap.mmap(-1,len(b),prot=3);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));libc=C.CDLL(None);libc.mprotect.argtypes=[P,Q,C.c_int];assert libc.mprotect(p,len(b),5)==0
    prop=C.CFUNCTYPE(C.c_int64,P,Q,Q)(p);maps.append(m)
    for cp,value in enumerate(o.DATA):
        assert prop(tab,len(asset),cp)==(-22 if 0xd800<=cp<=0xdfff else value),(cp,value)
    counts["all_scalar_property_matches"]=1112064;counts["surrogate_property_refusals"]=2048
    assert prop(tab,len(asset),0x110000)==-22 and prop(legacytab,len(legacyasset),0)==-22
    counts["property_admission_refusals"]=2
    def check(raw,want,err=None,compare=False):
        t=C.create_string_buffer(raw);out=C.create_string_buffer(b'X'*(len(raw)+3),len(raw)+3)
        args=(t,len(raw),tab,len(asset),C.byref(out,1),len(raw)+1)
        ret=f(*args)
        if want is None:
            assert ret<0 and (err is None or ret==err) and out.raw==b'X'*len(out),(raw,ret,err)
            return
        assert ret==len(want) and out.raw==b'X'+want+b'X',(raw,ret,want,out.raw)
        assert f(t,len(raw),tab,len(asset),None,0)==ret
        if compare:
            assert old(t,len(raw),oldtab,len(oldasset),C.byref(out,1),len(raw)+1)==ret and out.raw==b'X'+want+b'X'
    n=changed=changed_boundaries=0
    for st,want in o.vectors():
        assert want is not None and tailored.flags(st)==want
        raw=st.encode();default=o.flags(st)
        check(raw,default,compare=(default==want))
        out=C.create_string_buffer(len(want));t=C.create_string_buffer(raw)
        assert old(t,len(raw),tab,len(asset),out,len(want))==len(want) and out.raw==want
        changed+=default!=want;changed_boundaries+=sum(a!=b for a,b in zip(default,want));n+=1
    assert n==10274 and changed>0
    counts.update(tailored_corpus_default_differential_cases=n,tailored_corpus_different_maps=changed,tailored_corpus_changed_boundaries=changed_boundaries)
    # Select representative assigned/other raw-class members from pinned property
    # data, excluding surrogate scalars.
    reps={}
    for cp,v in enumerate(o.DATA):
        if 0xd800<=cp<=0xdfff:continue
        c=v&63
        if c in o.PROFILE and c not in reps:reps[c]=chr(cp)
    assert set(reps)==o.PROFILE and len(reps)==47
    n=0
    for a in reps.values():
        for b in reps.values():
            for s in (a+b,a+' '+b,a+'\u0308'+b,a+'\u0308 '+b):
                check(s.encode(),o.flags(s));n+=1
    counts["class_pair_context_cases"]=n
    pool=list(reps.values())+list("ক।বাংলা ১২-3$%.,/()［］“”«»◌")+["\u200d","\u0308","\u2014","\u200b","\u00a0","\u05d0","\u1100","\u1160","\u11a8","\U0001f1e6","\U0001f1e7"]
    # Danda/emdash/Hangul/GL/RI/ZWJ/CM and mixed-context random strings.
    assert all(o.DATA[ord(c)]&63 in o.PROFILE for c in pool)
    samples=[]
    for i in range(6000):
        s=''.join(rng.choices(pool,k=rng.randrange(0,90)));raw=s.encode();want=o.flags(s);check(raw,want)
        if i<150:samples.append((raw,want))
    counts["seeded_mixed_context_cases"]=6000
    identical=changed=0
    for _ in range(2000):
        st=''.join(rng.choices(list(reps.values()),k=rng.randrange(0,80)))
        default=o.flags(st);prev=tailored.flags(st);check(st.encode(),default,compare=(default==prev))
        identical+=default==prev;changed+=default!=prev
    counts.update(random_policy_identical=identical,random_policy_different=changed)
    # Hand-derived boundary expectations independent of both algorithms.
    explicit={")$":(0,1),"$[":(0,1),"/1":(0,1),",1":(0,1),"1,%":(1,0)}
    for st,(d,t) in explicit.items():
        i=len(st)-1 if st=="1,%" else 1
        assert o.flags(st)[i]==d and tailored.flags(st)[i]==t,(st,o.flags(st),tailored.flags(st))
        check(st.encode(),o.flags(st))
    counts["explicit_policy_discriminators"]=len(explicit)
    # Every numeric class sequence up to length four, and attached CM contexts.
    import itertools
    symbols=[reps[o.ID[x]] for x in ("CL","CP","PO","PR","NU","OP","HY","IS","SY")]
    n=changed=0
    for k in range(1,5):
        for q in itertools.product(symbols,repeat=k):
            st="".join(q);default=o.flags(st);check(st.encode(),default);n+=1;changed+=default!=tailored.flags(st)
    for q in itertools.product(symbols,repeat=3):
        st="\u0308".join(q);default=o.flags(st);check(st.encode(),default);n+=1;changed+=default!=tailored.flags(st)
    counts.update(exhaustive_numeric_context_cases=n,exhaustive_numeric_policy_differences=changed)
    context=["$12,345.67%","$-12","$(12)","$(x)","12,34/56.78%","x/2","12)€","12) 3","12,3)€","12, 3","€(\u030812)","a（b","a(b","a)2","a）2","“a b” x","a “ b","« a »","x » y","a « b","x \u200b « b","ไทย","ก้","ก้1"]
    for st in context:
        check(st.encode(),o.flags(st))
    indic=[reps[o.ID[x]] for x in ("AK","AP","AS","VF","VI")];ak,ap,ass,vf,vi=indic;dc="\u25cc"
    # Exhaustive 6-symbol Indic sequence through length 4, then all
    # 6^3 permutations with attached CM between each adjacent pair.
    import itertools
    symbols=indic+[dc]
    for k in range(1,5):
        for q in itertools.product(symbols,repeat=k):
            st="".join(q);check(st.encode(),o.flags(st))
    for q in itertools.product(symbols,repeat=3):
        st="\u0308".join(q);check(st.encode(),o.flags(st))
    counts["indic_exhaustive_context_cases"]=sum(6**k for k in range(1,5))+6**3
    counts["targeted_context_cases"]=len(context)
    # Exercise distinct property flags, not just a singleton of each class.
    special={}
    for cp,value in enumerate(o.DATA):
        if 0xd800<=cp<=0xdfff or value&63 not in o.PROFILE:continue
        if value not in special:special[value]=chr(cp)
    special[0x10000]="\u25cc"
    for a in special.values():
        for b in special.values():
            for st in (a+b,a+' '+b,a+'\u0308'+b):
                check(st.encode(),o.flags(st))
    counts["distinct_property_context_cases"]=3*len(special)**2

    for raw in (b'',b'a'*1024,b' '*1024,b'\n'*1024,b'1'*1024,('ক।'*170).encode()+b'1234'):
        check(raw,o.flags(raw.decode()))
    counts["capacity_cases"]=6
    # Every valid Unicode scalar gets an actual native single-scalar map,
    # and all 2,048 UTF-8 surrogate encodings are rejected atomically.
    buf=C.create_string_buffer(4);dst=C.create_string_buffer(7);pointer=C.byref(dst,1)
    for cp in range(0x110000):
        raw=chr(cp).encode("utf8","surrogatepass");n=len(raw)
        C.memmove(buf,raw,n);dst.raw=b"Z"*7
        r=f(buf,n,tab,len(asset),pointer,n+1)
        if 0xd800<=cp<=0xdfff:assert r==-84 and dst.raw==b"Z"*7,(cp,r)
        else:assert r==n+1 and dst.raw==b"Z"+bytes(n)+b"\2"+b"Z"*(5-n),(cp,r,dst.raw)
    counts["all_valid_scalar_maps"]=1112064;counts["all_surrogate_utf8_refusals"]=2048
    # Explicit unsupported raw class values from every excluded non-surrogate class.
    excluded_reps={}
    for cp,v in enumerate(o.DATA):
        if 0xd800<=cp<=0xdfff:continue
        cl=v&63
        if cl not in o.PROFILE and cl not in excluded_reps:excluded_reps[cl]=chr(cp)
    for s in excluded_reps.values():check(s.encode(),None,-95)
    counts["excluded_raw_class_refusals"]=len(excluded_reps)
    for raw in (b'\xff',b'\xc0\x80',b'\xe0\x80\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xe0',b' '*1025):
        check(raw,None)
    counts["malformed_utf8_or_size_refusals"]=7
    t=C.create_string_buffer(b'abc');out=C.create_string_buffer(b'Z'*8,8)
    for args,err in [((t,3,tab,len(asset),out,3),-28),((t,3,tab,len(asset),t,4),-22),((t,3,tab,len(asset)-1,out,8),-22),((t,3,None,len(asset),out,8),-22),((t,3,tab,len(asset),None,8),-22),((t,3,tab,len(asset),out,0),-22),((t,3,tab,len(asset),tab,8),-22),((None,3,tab,len(asset),out,8),-22)]:
        assert f(*args)==err and out.raw==b'Z'*8 and t.raw==b'abc\0' and tab.raw==asset+b'\0'
    counts["pointer_extent_capacity_refusals"]=8
    exe=H/'fixtures/default-line-map'
    for raw,want in samples+[(b'',b'\2'),(b'a'*1024,o.flags('a'*1024)),('বাংলা।শিক্ষা'.encode(),o.flags('বাংলা।শিক্ষা'))]:
        p=subprocess.run([exe],input=raw,capture_output=True,timeout=5);assert p.returncode==0 and p.stdout==want and not p.stderr
    counts["actual_native_cli_success"]=len(samples)+3
    # Every official test vector is also run through the actual linked
    # standalone executable (not just the callable native component).
    cli_vectors=0
    for st,_ in o.vectors():
        want=o.flags(st)
        p=subprocess.run([exe],input=st.encode(),capture_output=True,timeout=5)
        assert p.returncode==0 and p.stdout==want and not p.stderr
        cli_vectors+=1
    assert cli_vectors==10274
    counts["actual_native_cli_default_differential_corpus"]=cli_vectors
    for raw in [b'\xff',b'x'*1025,b'\xed\xa0\x80',b'\xed\xbf\xbf']+[s.encode() for s in excluded_reps.values()]:
        p=subprocess.run([exe],input=raw,capture_output=True,timeout=5);assert p.returncode==2 and not p.stdout and not p.stderr
    counts["actual_native_cli_refusals"]=len(excluded_reps)+4
    # Catalog now genuinely exceeds frozen capacity.
    cat=(H/'fixtures/default-line-layout.pzc').read_bytes();assert struct.unpack_from('<I',cat,12)[0]==74
    wire=(H/'fixtures/default-line-map.pzs').read_bytes();pin=hashlib.sha256(cat).hexdigest()
    with tempfile.TemporaryDirectory() as tmp,tarfile.open(R/'r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz') as tf:
        oldsdk=Path(tmp)/'sdk';oldsdk.write_bytes(tf.extractfile('bin/pz-sdk').read());oldsdk.chmod(0o700)
        p=subprocess.run([oldsdk,pin],input=wire,capture_output=True);assert p.returncode==5 and not p.stdout
    assert subprocess.run([R/'r30ci/fixtures/pz-sdk-expanded',pin],input=wire,capture_output=True,check=True).stdout==exe.read_bytes()
    counts.update(genuine_catalog_entries=74,raw_admitted_classes=47,raw_property_classes=48,frozen_selector_refuses_new_catalog=True)
    print(json.dumps(counts,indent=2),flush=True);return counts
if __name__=='__main__':Path(sys.argv[1]).write_text(json.dumps(main(),indent=2)+'\n')
