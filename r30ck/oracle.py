"""Independent external rule-order reference for the expanded raw-class profile."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'r30ch'))
from ucd_data import properties,ID,CLASSES
PROFILE=set(ID[x] for x in "AL HL NU ID CM ZWJ SP ZW WJ GL BK CR LF NL RI EB EM AI B2 BA BB CB CJ CL EX H2 H3 HY IN JL JT JV NS XX".split())
DATA=properties()
def flags(s):
    out=bytearray(len(s.encode())+1);off=0;prev=None;eff=None;before=None;last=None;ep=False;ri=0;zw=False
    hard={'BK','CR','LF','NL'}
    for c in s:
        val=DATA[ord(c)];raw=val&63
        if raw not in PROFILE:raise ValueError("unsupported")
        cl=CLASSES[raw]
        cl={'AI':'AL','XX':'AL','CJ':'NS'}.get(cl,cl)
        attached=cl in {'CM','ZWJ'} and prev is not None and prev not in hard|{'SP','ZW'}
        e=eff if attached else 'AL' if cl in {'CM','ZWJ'} else cl
        next_ep=ep if attached else bool(val&64)
        if prev is None or prev=='CR' and cl=='LF':f=0
        elif prev in hard:f=2
        elif cl in hard|{'SP','ZW'}:f=0
        elif zw:f=1
        elif prev=='ZWJ' or attached:f=0
        elif 'WJ' in (eff,e) or eff=='GL' or e=='GL' and eff not in {'SP','BA','HY'}:f=0
        elif e in {'CL','EX'}:f=0
        elif last=='CL' and e=='NS' or last=='B2' and e=='B2':f=0
        elif eff=='SP':f=1
        elif 'CB' in (eff,e):f=1
        elif e in {'BA','HY','NS'} or eff=='BB':f=0
        elif before=='HL' and eff in {'HY','BA'}:f=0
        elif e=='IN':f=0
        elif eff=='HY' and e=='NU':f=0
        elif eff in {'AL','HL','NU'} and e in {'AL','HL','NU'}:f=0
        elif eff=='JL' and e in {'JL','JV','H2','H3'} or eff in {'JV','H2'} and e in {'JV','JT'} or eff in {'JT','H3'} and e=='JT':f=0
        elif eff==e=='RI' and ri%2:f=0
        elif e=='EM' and (eff=='EB' or ep):f=0
        else:f=1
        out[off]=f;off+=len(c.encode())
        if not attached:
            before=eff
            ri=ri+1 if e=='RI' else 0
        if e!='SP':last=e
        prev=cl;eff=e;ep=next_ep;zw=cl=='ZW' or cl=='SP' and zw
    out[-1]=2
    return bytes(out)
def vectors():
    for l in (ROOT/'r30ch/ucd/line-break-test.txt').read_text().splitlines():
        if l.startswith('#'):continue
        t=l.split();cp=[int(x,16) for x in t[1::2]]
        s=''.join(map(chr,cp));admit=all(DATA[c]&63 in PROFILE and not 0xd800<=c<=0xdfff for c in cp)
        if not admit:yield s,None;continue
        raw=s.encode();f=bytearray(len(raw)+1);off=0
        for i,c in enumerate(cp):
            if t[i*2]=='÷':f[off]=2 if i and 10<=DATA[cp[i-1]]&63<=13 else 1
            off+=len(chr(c).encode())
        f[-1]=2;yield s,bytes(f)
if __name__=='__main__':
    n=bad=0
    for s,f in vectors():
        if f is None:continue
        n+=1;g=flags(s)
        if g!=f:
            bad+=1
            if bad<25:print([hex(ord(c)) for c in s],[CLASSES[DATA[ord(c)]&63] for c in s],f.hex(),g.hex())
    print(n,bad)
