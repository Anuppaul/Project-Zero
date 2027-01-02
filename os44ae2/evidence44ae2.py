"""Recheck release identity, VM receipts, navigation evidence and RGB screenshots."""
from hashlib import sha256
from PIL import Image
from sign44ae2 import release,NAME
from application44ae2 import HERE,program,scheduled_transport,Bytes,compact

def check():
    package=release()[1][NAME]
    digest=sha256(package).hexdigest()
    code=program()
    from extent44ae2 import unpack
    assert unpack(package)==code
    from extent44ae2 import SPLIT,packet,LIMIT,HEAD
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
    for name,label in [('actions','four same-origin'),('audit','signed app '+str(len(code))),('js','488 comparison'),('checked','native X1'),('visits','41 visits')]:
        log=(HERE/(name+'.log')).read_text()
        assert 'PASS '+label in log and 'Traceback' not in log,name
    js=(HERE/'js.log').read_text()
    from js44ae2 import interpreter
    body=interpreter()
    assert code.count(body)==1 and 'PASS identical signed interpreter '+str(len(body)) in js
    for label in ('HTML cases','100 ordered','reachable cycle','live parsed tree','childNodes and children','43 object','27 calls','append, prepend','object and array arguments','100 combined','dynamic fields','nested objects','element and text creation'):
        assert 'PASS '+label in js,label
    assert 'PASS 12 selector chains' in (HERE/'audit.log').read_text()
    assert 'PASS inline text' in (HERE/'audit.log').read_text()
    def read(name):
        log=(HERE/(name+'.log')).read_text()
        assert 'Traceback' not in log and 'PASS' in log,name
        return log
    for name,needle in {'compat':'PASS title','interop':'224 matching script results','stylecheck':'288 native paint colors',
        'eventcheck':'38 event comparisons','wire':'138 body lengths','oracle':'Crossed tags 324 of 324',
        'compare':'Crossed tags 303 of 324','sitecheck':'203 Chromium','formcheck':'54 Chromium',
        'apicheck':'83','binarycheck':'96','valuecheck':'186 Chromium','jobcheck':'70 Chromium',
        'fieldcheck':'28 field reads','responsecheck':'six responseType','listcheck':'list unpublished',
        'policycheck':'two retained lists'}.items():
        assert needle in read(name),(name,needle)
    for marker in ('PASS 336 Chromium comparisons','PASS 20 input'):
        assert marker in read('moderncheck')
    assert 'PASS three guest states and twelve text values' in read('tidecheck')
    assert 'Selected syntax probes 12 of 12' in read('coverage') and 'GAP' not in read('coverage')
    assert 'PASS 96 location' in read('globalscheck')
    assert read('globalscheck').count('collections and')==4
    assert 'PASS 153 Chromium comparisons' in read('realmcheck')
    assert 'PASS five refusal paths and fresh document globals' in read('realmcheck')
    assert 'PASS four guest states and sixteen text values' in read('atlascheck')
    print('Verified native and external reports including known html5lib differences')
    live={
        'sites':['PASS wikipedia HTTP 200','PASS mdn HTTP 200','LIMIT www.w3.org','Page markers 2 of 3',
                 'PASS no disk changes outside the two profile banks','PASS checksummed profile generation 2'],
        'google':['VIEWPORT home', 'PASS home HTTP 200', 'SCREEN entry', 'https://www.google.com/search?q=saturn',
                  'PASS query HTTP 200','LIMIT Google returned its enable-JavaScript interstitial','PASS example HTTP 200'],
        'verify':['PASS no grant','PASS inline CERN','PASS novel address','PASS search address','PASS confirm address','denied reload'],
        'follow':['PASS results HTTP 200','PASS destination HTTP 200','https://www.iana.org/help/example-domains','PASS opened HTTP 200']}
    controlled={'atlas':['PASS start','PASS updated','PASS error','PASS reset','three clicks without refetch'],
        'tideway':['PASS departures','PASS available','PASS restored','PASS external script'],
        'journey':['PASS full page 302 and 308','PASS exact profile banks'],
        'interactive':['PASS script-backed click','PASS new branch discarded'],
        'direct':['PASS mismatched DNS name','PASS last two nodes'],
        'pair':['PASS second response painted','PASS chunked body 1049600'],
        'reuse':['PASS one fresh hit, two validators'],
        'journal':['PASS passive page skipped image','Host: www.atlas.test']}
    frames={}
    for name,checks in {**live,**controlled}.items():
        log=read(name)
        lines=log.splitlines()
        assert lines[-1].startswith('PASS') and 'TPM' in lines[-1],name
        assert any(s.startswith('QMP tcg') and 'tpm-tis' in s for s in lines)
        hashes=[s.split()[-1] for s in lines if s.startswith('PASS installation ')]
        assert len(hashes)==1
        if name in live:assert hashes==[digest]
        else:assert 'Disposable' in log and hashes[0]!=digest
        if name in ('tideway','atlas'):
            assert log.count('Origin TLSv1.3')==3
            for target in ('/','/board.css','/board.js'):
                assert log.count('GET '+target+' HTTP/1.1')==1
        if name=='atlas':
            price=int(next(s for s in lines if s.startswith('PASS price ')).split()[2])
            assert 12<=price<=50 and 'ticket price '+str(price)+'\n' in read('atlascheck')
            for state,n in [('start',1),('updated',2),('error',2),('reset',1)]:
                row=next(s for s in lines if s.startswith('PASS '+state+' '))
                assert f"b'Tickets: {n}'" in row and f"b'Total: Rs {n*price+3}'" in row
                assert ('Limit reached' in row)==(state=='error')
                assert (' - checked' in row)==(n==2)
            assert log.count('Click ')==3
        if name=='tideway':
            rows=[next(s for s in lines if s.startswith('PASS '+k+' ')) for k in ('departures','available','restored')]
            assert rows[0].split(' ',2)[2]==rows[2].split(' ',2)[2]
            assert '4 departures' in rows[0] and '2 departures' in rows[1]
            assert 'First stop: Howrah' in rows[1] and 'First stop: Belur' in rows[0]
            capacity=int(rows[0].split("b'")[-1].split()[0])
            assert 21<=capacity<=59 and 'recorded seat count '+str(capacity-9)+'\n' in read('tidecheck')
            for row in rows:assert f"b'{capacity} seats remaining'" in row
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
    for name,keys in [('atlas',['start','updated','error']),('tideway',['departures','available','restored']),('google',['home','entry','query','example']),('follow',['results','destination','opened'])]:
        assert len({frames[name+'-'+k+'.png'] for k in keys})==len(keys)
    print('Verified',len(live),'release sessions,',len(controlled),'private trials and',len(frames),'guest screenshots')
    print('Google result list and click-through remain unverified')
    print('Package',len(package),digest,'expanded',len(code))
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
