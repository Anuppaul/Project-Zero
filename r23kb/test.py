import json, random, re, subprocess, pathlib
P=pathlib.Path(__file__).parent
NAME=re.compile(r'\.pz-stage-[0-9a-f]{32}\Z')
def encode(s):return (json.dumps(s,sort_keys=True,separators=(',',':'))+'\n').encode('ascii')
def valid(data):
    try:
        s=json.loads(data); g,c,p=s['generation'],s['current'],s['previous']
        return (type(s)==dict and set(s)=={'generation','current','previous'} and type(g)==int and 1<=g<=2**63-1 and isinstance(c,str) and NAME.fullmatch(c) is not None and (p is None or isinstance(p,str) and NAME.fullmatch(p) is not None and p!=c and g>=2) and encode(s)==data)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):return False
A='.pz-stage-'+'a'*32; B='.pz-stage-'+'b'*32
samples=[encode(dict(current=A,generation=g,previous=p)) for g in (0,1,2,9,10,99,100,2**63-2,2**63-1,2**63) for p in (None,A,B)]
base=samples[7*3+2]; cases=list(samples)
cases.extend(base[:i] for i in range(len(base)))
cases.extend(base[:i]+bytes([v])+base[i+1:] for i in range(len(base)) for v in range(256))
r=random.Random(2302)
for _ in range(1000):
    s=bytearray(base)
    for _ in range(r.randrange(1,8)):
        i=r.randrange(len(s));s[i]=r.randrange(256)
    cases.append(bytes(s))
cases.extend([b'',b'x'*512,b'x'*513,b'x'*4096,base+b'\0',base+b'\n'])
for i,data in enumerate(cases):
    expected=bool(valid(data));p=subprocess.run([P/'state-check'],input=data,capture_output=True,timeout=2)
    assert (p.returncode,p.stdout,p.stderr)==(0 if expected else 1,data if expected else b'',b''),(i,data,p.returncode,p.stdout,p.stderr,expected)
print(f'{len(cases)} differential cases passed')
