"""Shared literal selector/authority arity decoder (external layout only)."""
from byte_layout import imm
def select(a,h,L,j,put,FIRST,RUN,bad):
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);go=lambda l:j("e9",l)
    def match(off,s,label):
        h("498bb7"+imm(off));j("488d3d","select.str."+s);h("b9"+imm(len(s)+1)+" f3a6");z(label)
    put(FIRST,7);put(RUN,0)
    h("49833f02");z("select.verify");h("49833f04");z("select.run");h("49833f05");nz(bad)
    L("select.run");match(16,"run","select.profile");go(bad)
    L("select.verify");match(16,"verify","select.done")
    for i,n in enumerate(("trust-init","trust-update","trust-status","trust-recover","trust-quarantine","trust-sync","anchor-advance","anchor-recover","anchor-quarantine","anchor-status","anchor-sync"),2):match(16,n,"select.trust."+str(i))
    go(bad)
    for i in range(2,13):
        L("select.trust."+str(i));put(RUN,i);put(FIRST,6 if i in (2,3,8) else 5);go("select.done")
    L("select.profile");put(RUN,1);put(FIRST,8)
    match(24,"rc1","select.rc");match(24,"rc2","select.rc");match(24,"bootstrap","select.bootstrap");go(bad)
    L("select.rc");h("49833f04");nz(bad)
    for n in ("admit","stage","publish","inspect","inventory","retain","restore","sync-published","sync-retained"):
        match(32,n,"select.done")
    go(bad)
    L("select.bootstrap")
    for n in ("install","verify"):match(32,n,"select.single")
    for n in ("resync","recover-stage","quarantine-stage"):match(32,n,"select.ack")
    match(32,"launch","select.launch");go(bad)
    L("select.single");h("49833f04");nz(bad);go("select.done")
    L("select.ack");h("49833f05");nz(bad);match(40,"owner-verified-quiescent","select.done");go(bad)
    L("select.launch");h("49833f05");nz(bad);put(FIRST,10);go("select.done")
    L("select.done")
def strings(a,L):
    for n in ("verify","run","rc1","rc2","bootstrap","admit","stage","publish","inspect","inventory","retain","restore","sync-published","sync-retained","install","resync","recover-stage","quarantine-stage","launch","owner-verified-quiescent","trust-init","trust-update","trust-status","trust-recover","trust-quarantine","trust-sync","anchor-advance","anchor-recover","anchor-quarantine","anchor-status","anchor-sync"):
        L("select.str."+n);a.b.extend(n.encode()+b"\0")
