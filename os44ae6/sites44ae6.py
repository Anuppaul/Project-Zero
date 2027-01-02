"""Additional public page smoke checks. Record missed pages explicitly."""
from verify44ae6 import *
from layout44ae6 import PASSIVE

def check_profile(x,oracle,observed):
    from extent44ae6 import STORE_LBA
    start=STORE_LBA*512
    disk=x.g.disk.read_bytes()
    assert not any(oracle.raw[start:start+196608])
    assert disk[:start]==oracle.raw[:start] and disk[start+196608:]==oracle.raw[start+196608:]
    generations=[]
    for i in range(2):
        bank=disk[start+98304*i:start+98304*(i+1)]
        if not any(bank):continue
        magic,generation=struct.unpack_from('<8sQ',bank)
        assert magic==b'PZSTORE3' and generation>0 and generation%2==1-i
        assert hashlib.sha256(bank[:-32]).digest()==bank[-32:]
        generations.append(generation)
        pos=0x16000+32
        assert not any(bank[16:pos]) and not any(bank[pos+15*512:-32])
        count=0
        for j in range(15):
            row=bank[pos+j*512:pos+(j+1)*512]
            if not any(row):continue
            kl,vl,flags,host,expiry,key,value=struct.unpack('<BxHB3x64sQ72x60s300s',row)
            assert 1<kl<=61 and vl<=300 and expiry>0
            actual=(host.split(bytes(1))[0],key[:kl-1]+b'='+value[:vl])
            assert actual in observed,'persistent cookie absent from authenticated headers'
            count+=1
        print('PASS checksummed profile generation',generation,'response-bound cookies',count)
    assert len(generations)<2 or abs(generations[0]-generations[1])==1
    assert len(generations)!=1 or generations==[1]
    print('PASS no disk changes outside the two profile banks')
    oracle.raw[start:start+196608]=disk[start:start+196608]
    catalog(x,oracle)

def run(out):
    out.mkdir()
    with machine({}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            area=previous.PHYSICAL+SCAN
            x.key('f1');x.key('f2');x.key('esc')
            def read(k):return x.u(area+k)
            def rows():
                data=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                return [(data[i+40:i+116].split(bytes(1))[0],*struct.unpack_from('<2I',data,i+4),struct.unpack_from('<I',data,i+116)[0]) for i in range(0,len(data),128) if data[i+40]]
            observed=set()
            hits=0
            for host,label,term in [('www.wikipedia.org','wikipedia',b'wikipedia'),
                                    ('www.w3.org','w3c',b'w3c'),
                                    ('developer.mozilla.org','mdn',b'mdn')]:
                b.key('l')
                for ch in host:b.key('dot' if ch=='.' else ch)
                assert b.fields(0x230,'40s')[0].split(bytes(1))[0]==host.encode()
                b.key('ret')
                addr=b.fields(0x540,'64s')[0].split(bytes(1))[0]
                n=read(RECEIVED)
                print('VISIT',host,addr,'UI',b.web()[3],'stage',read(ERROR),'bytes',n)
                if not (addr.startswith(b'https://'+host.encode()+b'/') and b.web()[3]==10 and read(ERROR)==0 and
                    read(WIRE_BYTES)>=n>read(BODY_BYTES)>0 and n<=BUDGET and not read(PARTIAL_VIEW)):
                    print('LIMIT',host,'no complete display verified')
                    continue
                raw=b''.join(x.g.memory(x.p+area+HTTP+k,min(16384,n-k)) for k in range(0,n,16384))
                for line in raw.split(b'\r\n\r\n',1)[0].split(b'\r\n'):
                    if line.lower().startswith(b'set-cookie:'):
                        observed.add((host.encode(),line.split(b':',1)[1].strip().split(b';',1)[0]))
                if not (raw.startswith(b'HTTP/1.1 200 ') and term in raw.split(b'\r\n\r\n',1)[1].lower()
                    and any(term in r[0].lower() for r in rows())):
                    print('LIMIT',host,'expected page marker missing')
                    continue
                hits+=1
                print('PASS',label,'HTTP 200 and text marker, passive',read(PASSIVE),'post-framing SHA256',hashlib.sha256(raw).hexdigest())
                b.capture(label)
            print('Page markers',hits,'of 3. No public script compatibility claim.')
            close(x);check_profile(x,oracle,observed);m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS browser teardown, media and TPM')
if __name__=='__main__':run(Path(sys.argv[1]))
