"""Independent external qualification: live supervisor receipts and synthetic branches."""
import hashlib,json,os,struct,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
HERE=ROOT/"r28cc"
sys.path.insert(0,str(ROOT/"r28cb"))
from test import invoke, MODES, PIN, large_request
EXE=HERE/"dbes-receipt-verify"
def sha(b):return hashlib.sha256(b).digest()
def need(ok,why):
    if not ok:raise ValueError(why)
def native(b,mode,code,expected,base):
    with tempfile.TemporaryFile(dir=base) as f:
        f.write(b);f.flush();f.seek(0)
        p=subprocess.run([EXE,MODES[mode][0],str(code)],stdin=f,capture_output=True,env={},timeout=5)
    need(p.returncode==expected and not p.stdout and not p.stderr,f"native -> {p.returncode}, expected {expected}, mode {mode}, code {code}")
def receipt(m=0,o=0,w=0,d=None,n=None,e=0,payload=b"x",t=None,g=None):
    if d is None:d=MODES[m][2]
    if t is None:t=d*1000000-1 if o!=2 else d*1000000
    if n is None:n=len(payload)
    h=struct.pack("<8s6I4Q32s32s",b"PZRSUP01",1,128,m,o,w,d,n,e,len(payload),t,bytes.fromhex(PIN) if g is None else g,sha(payload))
    return h+payload+sha(h)
def main(base,out):
    b=EXE.read_bytes();need(bytes.fromhex((HERE/"dbes-receipt-verify.hex").read_text())==b,"literal mismatch")
    need(b[:16]==b"\x7fELF\x02\x01\x01"+b"\0"*9 and struct.unpack_from("<HHIQQQIHHHHHH",b,16)==(2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0),"ELF header")
    need(struct.unpack_from("<IIQQQQQQ",b,64)==(1,5,0,0x400000,0x400000,len(b),len(b),4096),"RX segment")
    need(struct.unpack_from("<IIQQQQQQ",b,120)==(0x6474e551,6,0,0,0,0,0,16),"NX stack")
    rows=[]
    def check(label,b,m,c,expected,kind):
        try:native(b,m,c,expected,base)
        except ValueError as exc:raise ValueError(label+": "+str(exc)) from exc
        rows.append(dict(case=label,kind=kind,selector=m,supervisor_exit=c,verifier_exit=expected,bytes=len(b)))
    def real(label,m,raw=b"",stall=False,expected_code=0):
        rec,code=invoke(base,MODES[m][0],raw,stall)
        need(code==expected_code,"unexpected actual supervisor exit")
        check(label,rec,m,code,0,"actual")
        check(label+"_wrong_selector",rec,(m+1)%7,code,2,"actual_negative")
        check(label+"_wrong_exit",rec,m,10 if code==0 else 0,2,"actual_negative")
        return rec[128:-32]
    req,lit=large_request(base)
    auth=real("authority_before",2)
    def build(label):
        image=real(label,0,req);need(len(image)==1048576 and image[288:]==lit,"build bytes")
        report=real(label+"_inspect",1,image);need(len(report)==80 and report[:8]==b"PZINSP01" and struct.unpack_from("<I",report,8)[0]==0,"inspect")
        return image
    clean=build("initial")
    for label,m in (("as",3),("fsize",4),("nofile",5),("timeout",6)):
        real(label,m,b"" if m==6 else req,m==6,11 if m==6 else 10)
        need(build("recovery_"+label)==clean,"recovery drift")
    need(real("authority_after",2)==auth,"authority drift")
    # Synthetic valid receipts qualify verifier semantics, not actual publisher behavior.
    valid=[
      ("min_success",receipt(),0,0),
      ("max_success",receipt(payload=b"a"*1048576),0,0),
      ("inspect_success",receipt(m=1,payload=b"a"*80),1,0),
      ("snapshot_success",receipt(m=2,payload=b"a"*712),2,0),
      ("lab_short_success",receipt(m=6),6,0),
      ("nonzero_exit",receipt(o=1,w=0xff00,payload=b"",n=4194304,e=4194304),0,10),
      ("signal_core",receipt(o=1,w=0x8b,payload=b"",n=0),0,10),
      ("signal_max",receipt(o=1,w=64,payload=b"",n=0),0,10),
      ("deadline_exact",receipt(m=6,o=2,w=9,payload=b""),6,11),
      ("deadline_late_reap_zero",receipt(o=2,w=0,payload=b"",t=2**64-1),0,11),
      ("deadline_late_nonzero",receipt(o=2,w=70<<8,payload=b""),0,11),
      ("invalid_empty",receipt(o=3,payload=b"",n=0),0,10),
      ("invalid_stderr",receipt(o=3,payload=b"",n=1,e=1),0,10),
      ("invalid_big",receipt(o=3,payload=b"",n=1048577),0,10),
      ("invalid_inspect_size",receipt(m=1,o=3,payload=b"",n=79),1,10),
      ("invalid_snapshot_size",receipt(m=2,o=3,payload=b"",n=713),2,10)]
    for label,data,m,c in valid:check(label,data,m,c,0,"synthetic_valid")
    baseline=receipt()
    # Corruptions with correct header hashes isolate semantic predicates.
    def edit(off,fmt,value,rehash=True):
        a=bytearray(baseline);struct.pack_into(fmt,a,off,value)
        if rehash:a[-32:]=sha(a[:128])
        return bytes(a)
    invalid=[
      ("empty",b"",0,0),("short_header",baseline[:127],0,0),("truncated",baseline[:-1],0,0),("trailing",baseline+b"x",0,0),
      ("oversize",b"x"*1048737,0,0),("magic",edit(0,"<8s",b"PZRSUP00"),0,0),
      ("version",edit(8,"<I",2),0,0),("header_size",edit(12,"<I",127),0,0),("selector",edit(16,"<I",7),0,0),
      ("outcome",edit(20,"<I",4),0,0),("deadline",edit(28,"<I",250),0,0),("deadline_short",receipt(m=6,d=2000),6,0),
      ("stdout_cap",edit(32,"<Q",4194305),0,0),("stderr_cap",edit(40,"<Q",4194305),0,0),
      ("payload_cap",edit(48,"<Q",1048577),0,0),("payload_length",edit(48,"<Q",0),0,0),
      ("guard_pin",receipt(g=b"\0"*32),0,0),("payload_hash",edit(96,"<32s",b"\0"*32),0,0),
      ("header_hash",baseline[:-1]+bytes([baseline[-1]^1]),0,0),("payload_byte",baseline[:128]+b"y"+baseline[129:],0,0),
      ("success_raw",receipt(w=9),0,0),("success_stderr",receipt(e=1),0,0),("success_empty",receipt(payload=b""),0,0),
      ("success_count",receipt(n=2),0,0),("success_late",receipt(t=2000000000),0,0),
      ("inspect_short",receipt(m=1,payload=b"a"*79),1,0),("snapshot_short",receipt(m=2,payload=b"a"*711),2,0),
      ("failure_zero",receipt(o=1,w=0,payload=b""),0,10),("failure_payload",receipt(o=1,w=9),0,10),
      ("failure_late",receipt(o=1,w=9,payload=b"",t=2000000000),0,10),
      ("timeout_early",receipt(o=2,w=9,payload=b"",t=1999999999),0,11),
      ("timeout_payload",receipt(o=2,w=9),0,11),("invalid_nonzero",receipt(o=3,w=9,payload=b""),0,10),
      ("invalid_valid_output",receipt(o=3,payload=b"",n=1),0,10),("invalid_payload",receipt(o=3,e=1),0,10),
      ("invalid_late",receipt(o=3,payload=b"",t=2000000000),0,10)]
    for raw in (0x80,0x180,0x10009,0x109,65,0x7f,0xffff):
        invalid.append(("raw_"+hex(raw),receipt(o=1,w=raw,payload=b""),0,10))
    for label,data,m,c in invalid:check(label,data,m,c,2,"synthetic_invalid")
    for label,args,stdin,expected in [
        ("pipe",["build-v2","0"],subprocess.PIPE,1),
        ("missing_args",[],subprocess.DEVNULL,1),
        ("unknown_selector",["unknown","0"],subprocess.DEVNULL,1),
        ("unknown_exit",["build-v2","3"],subprocess.DEVNULL,1),
        ("extra_arg",["build-v2","0","extra"],subprocess.DEVNULL,1)]:
        p=subprocess.run([EXE,*args],stdin=stdin,capture_output=True,timeout=5,env={})
        need(p.returncode==expected and not p.stdout and not p.stderr,label)
        rows.append(dict(case=label,kind="admission",verifier_exit=expected))
    counts={kind:sum(r["kind"]==kind for r in rows) for kind in sorted({r["kind"] for r in rows})}
    out.write_text(json.dumps(dict(schema="PZDBES-NATIVE-RECEIPT-VERIFY-LAB-1",verifier_bytes=len(b),verifier_sha256=sha(b).hex(),cases=rows,counts=counts,authority_unchanged=True,production="NOT_ACCEPTED",gate_promoted=False),indent=2,sort_keys=True)+"\n")
    print(len(rows),"native tests",counts,flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:]))
