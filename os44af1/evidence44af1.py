"""Recheck release identity, VM receipts, navigation evidence and RGB screenshots."""
from hashlib import sha256
from PIL import Image
from sign44af1 import release,NAME
from application44af1 import HERE,program,scheduled_transport,Bytes,compact

def check():
    package=release()[1][NAME]
    digest=sha256(package).hexdigest()
    code=program()
    from extent44af1 import unpack
    assert unpack(package)==code
    from extent44af1 import SPLIT,packet,LIMIT,HEAD
    extra=len(code)-SPLIT
    assert len(code[:SPLIT].rstrip(b'\xcc'))+extra>SPLIT
    assert extra>5 and code[-5]==233
    report=(HERE/'packet.log').read_text()
    assert 'PASS native decoder matches signed image' in report and sha256(code).hexdigest() in report
    assert 'PASS eight expansion sizes' in report and 'PASS seven bad tokens' in report
    a=Bytes()
    with compact():
        scheduled_transport(a)
        client=a.finish()
    assert code.count(client)==1
    assert client.count(bytes.fromhex('50 6a0158cd80 58 9d'))==4
    def read(name):
        report=(HERE/(name+'.log')).read_text()
        assert 'PASS' in report and 'Traceback' not in report,name
        return report
    from js44af1 import interpreter
    body=interpreter()
    assert code.count(body)==1 and 'PASS identical signed interpreter '+str(len(body)) in read('script')
    for name,marker in [('audit','signed app '+str(len(code))),('script','PASS 488 comparison'),
            ('wire','138 body lengths'),('scopecheck','PASS 14 isolated native comparisons'),
            ('scopecheck','65536 statements accepted'),('scopecheck','65537 statements refused'),
            ('scopecheck','PASS seven scope'),('scriptpolicy','PASS 24 script policy'),
            ('schedulecheck','PASS 32 delivered async'),('dynamiccheck','PASS ten dynamic'),
            ('moderncheck','PASS 336 Chromium'),('realmcheck','PASS 153 Chromium'),
            ('ordercheck','PASS 48 Chromium'),('policycompare','PASS 48 policy'),
            ('dynamiccompare','PASS 17 selected'),('coverage','12 of 12'),('measure','PASS authorized'),
            ('globalscheck','collections and'),('metrocheck','PASS three guest states')]:
        assert marker in read(name),(name,marker)
    from znbee44af1 import MAGIC
    offset=code.index(MAGIC)
    assert code.count(MAGIC)==1
    import struct
    last=offset+24
    size=28+struct.unpack_from('<i',code,last)[0]
    assert size==2535 and sha256(code[offset:offset+size]).hexdigest() in read('zncheck')
    assert '257 Chromium differential results and exact dispatch counts' in read('zncheck')
    assert '27 unsupported expressions' in read('zncheck')
    assert 'REL32 records 138' in read('dbes') and sha256(code[SPLIT:]).hexdigest() in read('dbes')
    assert read('znbench').count('50 alternating paired batches of 100000')==3
    live={'google':['PASS query HTTP 200','https://www.google.com/search?q=saturn','HTML query passive 1',
           'LIMIT Google returned its enable-JavaScript interstitial','Offline prefix 2 status 0 passive 0 nonce matches 2',
           'Offline prefix 3 status 0 passive 1','PASS browser teardown, media and TPM'],
          'follow':['PASS results HTTP 200','PASS destination HTTP 200','PASS opened HTTP 200']}
    controlled={'retention':['ZNBEE (2, 131, 1, 3)','PASS retained closures through prototype and array', 'Service code: 205'],
           'signal':['Mode, evaluations, dynamic executions (0, 3, 1)','Inline bytes 100715 statements 25035',
           'PASS 25000 increments','PASS evaluation, nested call','PASS runtime guest'],
           'metro':['policy (1, 2, 0, 1, 3, 1) dynamic (3, 1, 1, 2, 0)','two clicks without refetch']}
    frames={}
    for name,checks in {**live,**controlled}.items():
        log=read(name)
        lines=log.splitlines()
        if name in ('google','repeat'):
            assert lines[-1]=='PASS offline diagnostic completed separately from guest navigation'
            assert log.index('PASS browser teardown, media and TPM')<log.index('Offline prefix 1')
        else:
            assert lines[-1].startswith('PASS') and 'TPM' in lines[-1],name
        assert any(s.startswith('QMP tcg') and 'tpm-tis' in s for s in lines)
        hashes=[s.split()[-1] for s in lines if s.startswith('PASS installation ')]
        assert len(hashes)==1
        if name in live:assert hashes==[digest]
        else:assert 'Disposable' in log and hashes[0]!=digest
        if name=='metro':
            assert log.count('Origin TLSv1.3')==2 and log.count('GET /price.js HTTP/1.1')==1
            assert "[b'/', b'/board.css', b'/price.js']" in log and '/denied.js' not in log
            rate=int(next(s for s in lines if s.startswith('PASS fare ')).split()[2])
            assert 12<=rate<=50 and 'recorded fare '+str(rate)+'\n' in read('metrocheck')
            assert 'PASS three guest states and twelve text values' in read('metrocheck')
            for state,n in [('start',1),('added',2),('reset',1)]:
                visits={'start':1,'added':2,'reset':3}[state]
                assert f'ZNBEE {state} (2, 2, {visits}, {visits})' in lines
                assert f"PASS {state} b'Esplanade to Howrah' b'Total: Rs {n*rate+2}' b'Service fee included' b'Passengers: {n}'" in lines
            assert log.count('Click ')==2
        for marker in checks+['PASS expanded signed RX '+str(len(code))+' bytes','PASS live RX and RO',
                              'PASS bad signature rejected','PASS closed','PASS network pages released','PASS extra frame leases released']:
            assert marker in log,(name,marker)
        for s in lines:
            if not s.startswith('SCREEN '):continue
            _,key,_,_,expected,*_=s.split()
            if key=='installed_desktop':continue
            filename=name+'-'+key+'.png'
            with Image.open(HERE/filename) as im:
                assert im.size==(1280,960) and sha256(im.convert('RGB').tobytes()).hexdigest()==expected,filename
            frames[filename]=expected
    assert set(frames)=={p.name for p in HERE.glob('*.png')}
    for name,keys in [('metro',['start','added']),('google',['entry','query']),('follow',['results','destination','opened'])]:
        assert len({frames[name+'-'+k+'.png'] for k in keys})==len(keys)
    print('Verified',len(live),'release sessions,',len(controlled),'private trials and',len(frames),'guest screenshots')
    print('Google result list and click-through remain unverified')
    print('Package',len(package),digest,'expanded',len(code))
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
