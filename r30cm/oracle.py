"""Independent external two-pass UAX #14 Unicode 15.1 test-profile rules."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r30cl"))
from ucd_data_ext import properties,ID,CLASSES
PROFILE=set(range(48))-{ID[x] for x in 'SG'.split()}
DATA=properties()
HARD={'BK','CR','LF','NL'}
HANGUL={'JL','JV','JT','H2','H3'}
ALPHA={'AL','HL'}
ALNUM=ALPHA|{'NU'}
NUM={'NU','IS','SY'}
CLOSE={'CL','CP'}
PRICE={'PR','PO'}
QUOTE_FOLLOW={'SP','GL','WJ','CL','QU','CP','EX','IS','SY','BK','CR','LF','NL','ZW',None}
QUOTE_PREV=HARD|{'OP','QU','GL','SP','ZW',None}
def flags(s):
    # effective records ignore attached CM/ZWJ; preserve raw status per scalar
    raw=[];records=[];offset=0
    for c in s:
        v=DATA[ord(c)];cl=CLASSES[v&63]
        if v&63 not in PROFILE:raise ValueError('unsupported')
        cl={'AI':'AL','XX':'AL','CJ':'NS','SA':'CM' if v&1024 else 'AL'}.get(cl,cl)
        attach=cl in {'CM','ZWJ'} and raw and raw[-1][0] not in HARD|{'SP','ZW'}
        if not attach:records.append(('AL' if cl in {'CM','ZWJ'} else cl,v|(2048 if c=="\u25cc" else 0)))
        raw.append((cl,len(records)-1,offset,bool(attach)));offset+=len(c.encode())
    out=bytearray(offset+1)
    def at(i):return records[i][0] if 0<=i<len(records) else None
    def prop(i):return records[i][1] if 0<=i<len(records) else 0
    for k,(cl,i,off,attached) in enumerate(raw):
        prev=raw[k-1][0] if k else None;e=at(i);p=at(i-1);pp=at(i-2);nx=at(i+1)
        # Last non-space before boundary.
        j=i-1
        while at(j)=='SP':j-=1
        last=at(j)
        # NU (NU|IS|SY)* to left, optionally a closing punctuation.
        jnum=i-1;num=False
        while at(jnum) in NUM:
            num|=at(jnum)=='NU';jnum-=1
        nclose=num
        if p in CLOSE:
            jnum=i-2;nclose=False
            while at(jnum) in NUM:nclose|=at(jnum)=='NU';jnum-=1
        if k==0 or prev=='CR' and cl=='LF':f=0
        elif prev in HARD:f=2
        elif cl in HARD|{'SP','ZW'}:f=0
        elif last=='ZW' and not attached:f=1
        elif prev=='ZWJ' or attached:f=0
        elif 'WJ' in (p,e) or p=='GL' or e=='GL' and p not in {'SP','BA','HY'}:f=0
        elif e=='EX' or e in CLOSE|{'IS','SY'} and p!='NU':f=0
        elif last=='OP':f=0
        elif last=='QU' and prop(j)&256 and at(j-1) in QUOTE_PREV:f=0
        elif e=='QU' and prop(i)&512 and nx in QUOTE_FOLLOW:f=0
        elif last in CLOSE and e=='NS' or last=='B2' and e=='B2':f=0
        elif p=='SP':f=1
        elif 'QU' in (p,e):f=0
        elif 'CB' in (p,e):f=1
        elif e in {'BA','HY','NS'} or p=='BB':f=0
        elif pp=='HL' and p in {'HY','BA'} or p=='SY' and e=='HL':f=0
        elif e=='IN':f=0
        elif p in ALNUM and e in ALNUM:f=0
        elif p=='PR' and e in HANGUL|{'ID','EB','EM'} or p in HANGUL|{'ID','EB','EM'} and e=='PO':f=0
        elif p in PRICE and e in ALPHA or p in ALPHA and e in PRICE:f=0
        elif p in PRICE and (e=='NU' or e in {'OP','HY'} and nx=='NU'):f=0
        elif p in {'OP','HY'} and e=='NU' or num and e in NUM|CLOSE or nclose and e in PRICE:f=0
        elif p=='JL' and e in {'JL','JV','H2','H3'} or p in {'JV','H2'} and e in {'JV','JT'} or p in {'JT','H3'} and e=='JT':f=0
        elif p=='AP' and (e in {'AK','AS'} or prop(i)&2048):f=0
        elif (p in {'AK','AS'} or prop(i-1)&2048) and e in {'VF','VI'}:f=0
        elif (pp in {'AK','AS'} or prop(i-2)&2048) and p=='VI' and (e=='AK' or prop(i)&2048):f=0
        elif (p in {'AK','AS'} or prop(i-1)&2048) and (e in {'AK','AS'} or prop(i)&2048) and nx=='VF':f=0
        elif p=='IS' and e in ALPHA:f=0
        elif p in ALNUM and e=='OP' and not prop(i)&128 or p=='CP' and not prop(i-1)&128 and e in ALNUM:f=0
        elif p==e=='RI':
            jri=i-1
            while at(jri)=='RI':jri-=1
            f=0 if (i-1-jri)%2 else 1
        elif e=='EM' and (p=='EB' or prop(i-1)&64):f=0
        else:f=1
        out[off]=f
    out[-1]=2;return bytes(out)
def vectors():
    for l in (ROOT/'r30ch/ucd/line-break-test.txt').read_text().splitlines():
        if l.startswith('#'):continue
        t=l.split();cp=[int(x,16) for x in t[1::2]];s=''.join(map(chr,cp))
        if not all(DATA[c]&63 in PROFILE and not 0xd800<=c<=0xdfff for c in cp):yield s,None;continue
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
            if bad<35:print([hex(ord(c)) for c in s],[CLASSES[DATA[ord(c)]&63] for c in s],f.hex(),g.hex())
    print(n,bad)
