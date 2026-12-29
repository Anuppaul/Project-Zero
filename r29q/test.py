"""External regression, segment rollover and retained history qualification."""
import os,sys,json,subprocess,tempfile,hashlib,importlib.util,struct
from pathlib import Path
from rollover import ROOT,EPOCHS,SEGMENT,proposal,make_anchor,manifest
from manifest import RELEASE
HERE=Path(__file__).resolve().parent
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
P=load(ROOT/"r29p/test.py","frozen_p")
B=HERE/"dbes-rollover-trust"
def req(x,msg):
    if not x:raise AssertionError(msg)
def main():
    inherited=P.main()
    req(inherited==json.loads((ROOT/"r29p/observation.json").read_text()),"inherited")
    # Exercise all R29-P scenarios through the new native gate as well.
    P.B=B
    compatibility=P.main()
    req(compatibility==inherited,"compatibility")
    rows=[]
    def ok(s):rows.append(s);print("PASS rollover",s,flush=True)
    with tempfile.TemporaryDirectory(prefix=".r29q-",dir=ROOT) as td:
        base=Path(td);t=base/"trust";a=base/"anchor"
        for d in (t,a):d.mkdir(mode=0o700)
        offer=base/"offer"
        def run(args,files,code=0,inj=None):
            fds=[]
            try:
                for p in files:fds.append(os.open(p,os.O_RDONLY|os.O_NOFOLLOW))
                req(fds==list(range(3,3+len(fds))),"descriptor mapping")
                q=subprocess.run([str(B),*args],pass_fds=tuple(fds),env={},capture_output=True,timeout=45,
                    preexec_fn=(lambda:P.F.fault(*inj)) if inj else None)
                req(q.returncode==code and not q.stderr and (not code or not q.stdout),f"{args}, {inj}: {q.returncode}, {q.stdout!r}, {q.stderr!r}")
                return q.stdout
            finally:
                for fd in reversed(fds):os.close(fd)
        def admin(cmd,rec=None,**kw):
            files=[t,a]
            if rec is not None:offer.write_bytes(rec);files.append(offer)
            return run([cmd],files,**kw)
        def verify(gen,key,code=0):
            r=manifest(gen,key);offer.write_bytes(r);return run(["verify"],[RELEASE,offer,t,a],code)
        def snapshot():
            return tuple((d.name,p.name,p.stat().st_ino,p.stat().st_mode,p.read_bytes()) for d in (t,a) for p in sorted(d.iterdir()))
        def refuse(label,cmd,p):
            before=snapshot();admin(cmd,p,code=1);req(snapshot()==before,"refusal changed authority");ok(label)
        prev=anc=None
        def commit(p):
            nonlocal prev,anc
            req(admin("trust-init" if prev is None else "trust-update",p)==p,"policy")
            aa=make_anchor(t,a,p,anc)
            req(admin("anchor-advance",aa)==aa,"anchor");prev,anc=p,aa
        for i in range(1,9):
            slots=[(1,"A")] if i==1 else [(1,"A"),(1,"B")] if i==2 else [(2,"A"),(1,"B"),(1,"C")]
            commit(proposal(i,1,i,prev,slots))
        req(verify(8,"B")==manifest(8,"B") and admin("trust-status")==prev,"epoch8")
        ok("legacy eight-epoch chain admitted without rewriting")
        p8,a8=prev,anc
        refuse("mandatory signed rollover marker","trust-update",proposal(9,9,9,prev,[(1,"D")],marker=0))
        refuse("rollover cannot overlap old generation range","trust-update",proposal(9,8,9,prev,[(1,"D")]))
        refuse("rollover cannot carry active prior delegate","trust-update",proposal(9,9,9,prev,[(1,"B")]))
        refuse("rollover cannot reactivate revoked delegate","trust-update",proposal(9,9,9,prev,[(1,"A")]))
        refuse("rollover cannot begin with revoked slot","trust-update",proposal(9,9,9,prev,[(2,"D"),(1,"E")]))
        refuse("rollover requires exact prior policy","trust-update",proposal(9,9,9,None,[(1,"D")]))
        refuse("rollover requires at least one active delegate","trust-update",proposal(9,9,9,prev,[]))
        p9=proposal(9,9,9,prev,[(1,"D")])
        admin("trust-update",p9,code=1,inj=(316,6))
        req((t/".distribution.pending").read_bytes()==p9,"pending boundary")
        verify(8,"B",1);ok("interrupted rollover policy blocks old admission")
        req(admin("trust-recover")==p9,"recover rollover")
        verify(8,"B",1);verify(9,"D",1);ok("unanchored rollover blocks both generations")
        a9=make_anchor(t,a,p9,anc)
        admin("anchor-advance",a9,code=1,inj=(316,7))
        req((a/".anchor.pending").read_bytes()==a9,"pending anchor")
        verify(9,"D",1);req(admin("anchor-recover")==a9,"anchor recover")
        prev,anc=p9,a9
        req(verify(9,"D")==manifest(9,"D"),"new generation");verify(9,"B",1);verify(8,"D",1)
        ok("rollover exact two-authority recovery and old delegation retirement")
        refuse("mid-segment marker refused","trust-update",proposal(10,9,10,prev,[(1,"D")],marker=1))
        refuse("historical revoked key cannot reenter fresh slot","trust-update",proposal(10,9,10,prev,[(1,"D"),(1,"A")]))
        refuse("historical active key cannot reenter fresh slot","trust-update",proposal(10,9,10,prev,[(1,"D"),(1,"C")]))
        # Independent retained head rejects removal of policy epoch nine.
        pp=t/".distribution.9";save=base/"removed";pp.rename(save)
        verify(8,"B",1);save.rename(pp);ok("cross-segment rollback rejected against retained anchor")
        # An older gate is not a valid substitute after extended history.
        for i in range(10,33):
            seg=(i-1)//SEGMENT;start=seg*SEGMENT+1;key={1:"D",2:"G",3:"J"}[seg]
            if i==17:
                refuse("second rollover cannot reuse first-segment key","trust-update",proposal(i,i,i,prev,[(1,"C")]))
                refuse("second rollover cannot reuse second-segment key","trust-update",proposal(i,i,i,prev,[(1,"D")]))
            if i==25:
                refuse("third rollover cannot reuse historic key","trust-update",proposal(i,i,i,prev,[(1,"A")]))
            commit(proposal(i,start,i,prev,[(1,key)]))
            if i in (16,17,24,25,32):
                req(verify(i,key)==manifest(i,key),"milestone current")
                if i in (17,25):verify(i-1,key,1)
                ok("anchored epoch "+str(i)+" verified")
        req(admin("anchor-status")==anc and admin("trust-status")==prev,"final head")
        req(len(list(t.iterdir()))==EPOCHS and len(list(a.iterdir()))==EPOCHS,"all history retained")
        ok("32 policies and 32 anchors preserved")
        refuse("capacity exhaustion refuses epoch 33 without wrap","trust-update",proposal(33,33,33,prev,[(1,"M")]))
        for d,name in ((t,".distribution.33"),(a,".anchor.33")):
            p=d/name;p.write_bytes(b"unexpected");p.chmod(0o600);verify(32,"J",1);p.unlink();ok("overflow sentinel "+name+" refused")
        old=t/".distribution.8";old.rename(save);verify(32,"J",1);save.rename(old);ok("interior history deletion rejected")
        old=a/".anchor.9";old.rename(save);verify(32,"J",1);save.rename(old);ok("interior anchor deletion rejected")
        req(verify(32,"J")==manifest(32,"J"),"restored valid chain")
        req(admin("trust-sync")==prev and admin("anchor-sync")==anc,"full sync");ok("all segments sync and verify")
        managed=base/"managed";managed.mkdir(mode=0o700)
        offer.write_bytes(manifest(8,"B"))
        run(["run","rc1","stage"],[RELEASE,offer,t,a,managed],code=1)
        req(not list(managed.iterdir()),"downgrade mutated managed directory")
        ok("historical manifest cannot stage release after rollover")
        offer.write_bytes(manifest(32,"J"))
        for i in (1,2):
            for op,tag in (("stage",b"STAGED "),("publish",b"PUBLISHED ")):
                req(run(["run","rc"+str(i),op],[RELEASE,offer,t,a,managed]).startswith(tag),"authenticated actual install")
            ok("epoch 32 rotated delegate actual RC"+str(i)+" install")
        req(verify(32,"J")==manifest(32,"J"),"post install integrity")
        ok("final anchored head remains valid after installation")
    return dict(schema="PZDBES-DISTRIBUTION-ROLLOVER-1",status="PASS",scope="public lab; four retained segments, historical delegate retirement",
        inherited_checks=inherited["inherited_checks"]+len(inherited["anchor_checks"]),compatibility_checks=len(inherited["anchor_checks"]),rollover_checks=rows)
if __name__=="__main__":
    os.umask(0o077);r=main()
    with Path(sys.argv[1]).open("x") as f:json.dump(r,f,indent=2);f.write("\n")
