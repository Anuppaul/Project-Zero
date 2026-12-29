"""External differential qualification; runtime under test is direct machine code."""
import ctypes as C, hashlib, json, mmap, os, random, struct, subprocess, sys, tarfile, tempfile
from pathlib import Path
import build, oracle
H=Path(__file__).resolve().parent; R=H.parent; M=1048576; CM=8*M
sha=lambda b:hashlib.sha256(b).digest()
p32=lambda *x:struct.pack('<'+'I'*len(x),*x)
def entries(cat):
    n=struct.unpack_from('<I',cat,12)[0]; pos=24+56*n; out=[]
    for i in range(n):
        off=24+56*i;id,v,fs,a,k,res=struct.unpack_from('<6I',cat,off);b=cat[pos:pos+fs]
        assert res==0 and sha(b)==cat[off+24:off+56]
        out.append((id,v,b,a,k));pos+=fs
    assert pos==len(cat);return out
def catalog(es):
    return b'PZCAT01\0'+p32(1,len(es),sum(len(e[2]) for e in es),0)+b''.join(p32(i,v,len(b),a,k,0)+sha(b) for i,v,b,a,k in es)+b''.join(e[2] for e in es)
def request(cat,es,rs=()):
    return b'PZSDK01\0'+p32(1,len(cat),len(es),len(rs),0,0,sum(len(b) for i,v,b,a,k in es if not i),0)+cat+b''.join(p32(i,v,len(b),len(b),a,k)+sha(b) for i,v,b,a,k in es)+b''.join(p32(*r) for r in rs)+b''.join(b for i,v,b,a,k in es if not i)
def swapcat(w,cat):
    n=struct.unpack_from('<I',w,12)[0]
    return w[:12]+p32(len(cat))+w[16:40]+cat+w[40+n:]
def change(b,off,val):
    return b[:off]+p32(val)+b[off+4:]
def run(exe,pin,w):
    p=subprocess.run([exe,pin],input=w,capture_output=True,timeout=25)
    assert not p.stderr,(p.returncode,p.stderr);return p.returncode,p.stdout
def sha_tests():
    libc=C.CDLL(None,use_errno=True);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
    rng=random.Random(31029);count=0
    for expanded,limit in [(False,M),(True,CM)]:
        code=build.sha_code(expanded);mm=mmap.mmap(-1,4096,prot=3);mm.write(code);addr=C.addressof(C.c_char.from_buffer(mm));assert libc.mprotect(addr,4096,5)==0
        f=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,C.c_void_p)(addr)
        data=rng.randbytes(CM);buf=mmap.mmap(-1,CM+4096,prot=3);buf.write(data);base=C.addressof(C.c_char.from_buffer(buf));assert libc.mprotect(base+CM,4096,0)==0
        for n in sorted(set([0,1,55,56,57,63,64,65,127,128,129,M-1,M,limit-1,limit]+[rng.randrange(1024) for _ in range(100)]+[rng.randrange(limit+1) for _ in range(12)])):
            dest=C.create_string_buffer(b'A'*48,48)
            assert f(base+CM-n if n else base,n,C.addressof(dest)+8)==0
            assert dest.raw==b'A'*8+sha(data[CM-n:] if n else b'')+b'A'*8
            count+=1
        for ptr,n in [(base,limit+1),(0,1),(2**64-8,16)]:
            dest=C.create_string_buffer(b'A'*48,48)
            assert f(ptr,n,C.addressof(dest)+8)!=0 and dest.raw==b'A'*48;count+=1
        assert f(base,1,None)!=0;count+=1
        del f;assert libc.mprotect(base+CM,4096,3)==0;buf.close();mm.close()
    return count
def main(out):
    counts={'native_sha_differential_and_refusal':sha_tests()};base=entries((R/'r30ch/fixtures/word-layout.pzc').read_bytes());assert len(base)==63
    high=(0xffffffff,0xffffffff,bytes.fromhex('488d0437c3'),1,0)
    caller=(0,0,bytes.fromhex('bf7b000000 bec8010000 e800000000 50 4889e6 ba08000000 bf01000000 b801000000 0f05 31ff b83c000000 0f05'),1,0)
    # call rel32 operand starts at 11; native caller writes 123+456.
    rels=[(0,11,1,0,1,0)]
    simple=(0,0,bytes.fromhex('31ffb83c0000000f05'),1,0)
    cases=0;legacy=0;expanded_rebuilds=0
    with tempfile.TemporaryDirectory() as tmp,tarfile.open(build.ARCHIVE) as tf:
        old=Path(tmp)/'old';old.write_bytes(build.frozen());old.chmod(0o700)
        exe=out/'pz-sdk-expanded'
        def check(cat,w,expected=None,pin=None):
            nonlocal cases
            if pin is None:pin=sha(cat).hex()
            ref=oracle.build(pin,w);got=run(exe,pin,w)
            assert got==ref,(got[0],ref[0],len(got[1]),len(ref[1]))
            if expected is not None:assert got[0]==expected,(got[0],expected)
            cases+=1;return got[1]
        # Genuine catalog unchanged; test-only entries deliberately do not count as SDK components.
        add=entries(tf.extractfile('catalogs/r26a-add64.pzc').read())
        extra=[e for e in add if e[0] not in {x[0] for x in base}]
        for e in add:
            for b in base:
                if e[0]==b[0]:assert e==b
        seed=sorted(base+extra);assert len(seed)<1024
        def expanded(n,sz=None):
            es=seed[:min(len(seed),n-1)]+[(1000+i,1,b'x',1,1) for i in range(max(0,n-1-len(seed)))]+[high]
            if sz is not None:
                remaining=sz-len(catalog(es));assert remaining>=0
                for i in range(len(es)-2,-1,-1):
                    id,v,b,a,k=es[i]
                    if id<1000:continue
                    delta=min(M-len(b),remaining)
                    es[i]=(id,v,b+bytes([id%256])*delta,a,k);remaining-=delta
                    if not remaining:break
                assert not remaining
            return catalog(es)
        for n in [1,2,63,64,65,128,256,512,1023,1024,1025]:
            cat=expanded(n);w=request(cat,[caller,high],rels);check(cat,w,0 if n<=1024 else 5)
            if n<=64:assert run(old,sha(cat).hex(),w)==oracle.build(sha(cat).hex(),w)
            elif n==65:assert run(old,sha(cat).hex(),w)==(5,b'')
        cat=expanded(1024,CM);assert len(cat)==CM
        w=request(cat,[caller,high],rels);elf=check(cat,w,0)
        assert run(old,sha(cat).hex(),w)==(2,b'')
        app=Path(tmp)/'app';app.write_bytes(elf);app.chmod(0o700)
        p=subprocess.run([app],capture_output=True,timeout=5,cwd=tmp,env={})
        assert p.returncode==0 and p.stdout==struct.pack('<Q',579) and not p.stderr
        (out/'high-id-caller.elf').write_bytes(elf);(out/'high-id-caller.elf').chmod(0o755)
        for n in [CM-1,CM+1]:
            c=expanded(1024,n);check(c,request(c,[simple]),0 if n<CM else 2)
        # Integrity of unselected entries, including last descriptor; pin and framing.
        off=24+56*1023
        for offset,value in [(off,1000),(off+4,0),(off+8,M+1),(off+12,3),(off+16,2),(off+20,1)]:
            c=change(cat,offset,value);check(c,swapcat(w,c),5)
        c=cat[:-1]+bytes([cat[-1]^1]);check(c,swapcat(w,c),5)
        c=cat[:24+56*1024]+bytes([cat[24+56*1024]^1])+cat[25+56*1024:];check(c,swapcat(w,c),5)
        for slot in [0,511,1022]:
            e=entries(cat)[slot]
            if len(e[2])<M-4096:
                check(cat,request(cat,[simple,e]),0)
        check(cat,w,4,'0'*64);check(cat,w,1,'Z'*64)
        for q in [w[:-1],w+b'x',change(w,16,33),change(w,20,257),change(w,8,2),change(w,36,1)]:check(cat,q,2)
        for off in [0,4,8,12,16,20,24]:
            i=40+len(cat)+56+off;check(cat,change(w,i,struct.unpack_from("<I",w,i)[0]^2),6)
        c=expanded(65);q=request(c,[simple]);check(c,q[:-1]+bytes([q[-1]^1]),7)
        check(c,request(c,[(0,0,b'x'*M,1,0),(0,0,b'y',1,0)]),2)
        check(c,request(c,[(0,0,b'x'*(M-288),1,0)]),0)
        check(c,request(c,[(0,0,b'x'*(M-287),1,0)]),8)
        cs=[(0,0,bytes(1024),1,0)]+[(0,0,b'x',1,0)]*31
        check(cat,request(cat,cs,[(0,i*4,31,0,1,0) for i in range(256)]),0)
        # Prior exact executable outputs, both old original and new full-sized catalog.
        pairs=[]
        for n in ('add64','exportquery-v10','exportquery-v11','native-relay','service-probe','note-mirror','textcount','signal-panel','text-summary','text-fingerprint'):
            pairs.append((tf.extractfile('requests/'+n+'.pzs').read(),tf.extractfile('examples/'+n).read()))
        for d,n in [('r30a','graphics-demo'),('r30b','surface-demo'),('r30c','text-editor'),('r30c','text-renderer'),('r30ca','native-editor'),('r30cb','grapheme-editor'),('r30cb','grapheme-offsets'),('r30cc','bengali-shape'),('r30cc','bengali-render'),('r30cd','bengali-visual'),('r30cd','selection-render'),('r30ce','shaped-editor'),('r30cf','multiline-query'),('r30cf','multiline-render'),('r30cg','multiline-editor'),('r30ch','word-query'),('r30ch','word-render')]:
            pairs.append(((R/d/'fixtures'/(n+'.pzs')).read_bytes(),(R/d/'fixtures'/n).read_bytes()))
        for wire,expected in pairs:
            ln=struct.unpack_from('<I',wire,12)[0];orig=wire[40:40+ln];pin=sha(orig).hex()
            assert run(old,pin,wire)==(0,expected)
            assert check(orig,wire,0)==expected;legacy+=1
            assert check(cat,swapcat(wire,cat),0)==expected;expanded_rebuilds+=1
    counts.update(native_selector_oracle_cases=cases,legacy_exact_rebuilds=legacy,expanded_exact_rebuilds=expanded_rebuilds,maximum_entries=1024,maximum_catalog_bytes=CM,genuine_components=63,test_only_high_id_native_sum=579,expanded_sdk_full_gates='1/14')
    print(json.dumps(counts,indent=2),flush=True);return counts
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    result=main(out);Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
