"""Recheck release identity, VM receipts, navigation evidence and RGB screenshots."""
from hashlib import sha256
from PIL import Image
from sign44ac import release,NAME
from application44ac import HERE,program,scheduled_transport,Bytes,compact

def check():
    package=release()[1][NAME]
    digest=sha256(package).hexdigest()
    code=program()
    from extent44ac import unpack
    assert unpack(package)==code
    from extent44ac import SPLIT,packet,LIMIT,HEAD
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
    from js44ac import interpreter
    body=interpreter()
    assert code.count(body)==1 and 'PASS identical signed interpreter '+str(len(body)) in js
    for label in ('HTML cases','100 ordered','reachable cycle','live parsed tree','childNodes and children','43 object','27 calls','append, prepend','object and array arguments','100 combined','dynamic fields','nested objects','element and text creation'):
        assert 'PASS '+label in js,label
    assert 'PASS 12 selector chains' in (HERE/'audit.log').read_text()
    assert 'PASS inline text' in (HERE/'audit.log').read_text()
    assert 'plus object fields and array length' in (HERE/'guard.log').read_text()
    for token in ['PASS 154 NodeList positions','PASS 120 array comparisons','PASS processing instruction','2048 live cells and rejection at 2049']:
        assert token in js
    assert 'PASS live views after detach' in js
    for file,marker in [('stylecheck','PASS 288 native paint colors'),('eventcheck','PASS 38 event comparisons')]:
        log=(HERE/(file+'.log')).read_text()
        assert marker in log and 'Traceback' not in log and 'Chromium ' in log
    print('Verified 288 paint colors and 38 event dispatch comparisons')
    scripts=(HERE/'interop.log').read_text()
    assert 'PASS 224 matching script results' in scripts and 'Traceback' not in scripts
    assert 'PASS aborted event released growth' in (HERE/'guard.log').read_text()
    assert 'PASS static NodeList of 1100' in (HERE/'ceiling.log').read_text()
    assert 'PASS in-document trim to 64 slots' in (HERE/'ceiling.log').read_text()
    assert 'PASS growth from empty to 2048 slots with 512 fresh RW/NX pages' in (HERE/'ceiling.log').read_text()
    for name,fragments,crossed in [('matrix',51,303),('chromium',52,324)]:
        result=(HERE/(name+'.log')).read_text()
        assert 'PASS named 2231 of 2231' in result and 'PASS numeric 110 of 110' in result
        assert 'Combined fragment matches '+str(fragments)+' of 52' in result
        assert result.splitlines()[-1]=='Crossed tags '+str(crossed)+' of 324'
        assert result.count('DIFFERENCE ')==52-fragments+324-crossed
    print('Verified 224 browser script results and both tree reports including html5lib differences')
    assert 'PASS 40 signed fetch framing' in (HERE/'checked.log').read_text()
    jobs=(HERE/'jobcheck.log').read_text()
    for label in ['70 Chromium','11 timeout boundaries','interval self-cancel','17 simultaneous slots']:
        assert 'PASS '+label in jobs
    assert 'Traceback' not in jobs
    print('Verified 70 asynchronous Chromium comparisons, timer and queue probes')
    values=(HERE/'valuecheck.log').read_text()
    assert 'Traceback' not in values and 'Chromium' in values
    for label in ['186 Chromium results','cyclic serialization refused','7 Unicode','33 malformed']:
        assert 'PASS '+label in values
    assert 'PASS 192 multi-buffer length' in (HERE/'checked.log').read_text()
    print('Verified 186 JSON and await comparisons, callback refusals and sixteen receive windows')
    site=(HERE/'sitecheck.log').read_text()
    assert 'Traceback' not in site and 'External Chromium' in site
    for label in ('203 Chromium string','const reassignment refusals','exact 90076 byte quota','origin separation, 96 records','leap day','persistent cookie expiry boundary','eleven POST snapshot'):
        assert 'PASS '+label in site
    wire=(HERE/'wire.log').read_text()
    assert 'PASS 138 body lengths' in wire and 'PASS saturated pool' in wire and 'Traceback' not in wire
    frames={}
    private_receipts=set()
    forms=(HERE/'formcheck.log').read_text()
    for label in ('7 Chromium multipart bodies','empty body and three independent queued boundaries','54 Chromium FormData','duplicate lengths','complete action URLs at 63','8 file control combinations','9 invalid form refusals'):
        assert 'PASS '+label in forms and 'Traceback' not in forms
    api=(HERE/'apicheck.log').read_text()
    for label in ('Chromium metadata, slice and readyState comparisons 83','three Blob text promises and three deferred FileReader callbacks','eight binary multipart comparisons','five request refusals','awaited Blob text','60 parts, 16 objects'):
        assert 'PASS '+label in api and 'Traceback' not in api
    assert 'PASS six responseType getters and thirteen conversion probes' in (HERE/'responsecheck.log').read_text()
    selection=(HERE/'listcheck.log').read_text()
    assert 'PASS four FileList entries' in selection and 'PASS missing ID' in selection and 'Traceback' not in selection
    binary=(HERE/'binarycheck.log').read_text()
    for label in ('Chromium length, index, slice, shared buffer and byte conversion comparisons 96','zero initialization','Blob arrayBuffer promise','five invalid lengths','empty FileList'):
        assert 'PASS '+label in binary and 'Traceback' not in binary
    runs={'typed':['all six XHR responseType values','typed guest, media and TPM'],
          'cross':['exact and wildcard CORS','origins guest, media and TPM'],
          'picked':['approved FileList','picker guest, media and TPM'],
          'permit':['two OPTIONS requests','preflight guest, media and TPM'],
          'xhrtest':['FileReader slice','exact binary XHR','XMLHttpRequest DONE, HTTP 200','XHR guest, media and TPM'],
          'xcontrol':['immutable File-valued FormData','GET and POST, queued abort without HTTP, HTTP 503 load and responseText','XHR control guest, media and TPM'],
          'forms':['monotone progress to 100 before reply','exact multipart', 'file payload 98307','FormData snapshot preserved duplicate order','form guest, media and TPM'],
          'multi':['page handled click and string reassignment during file delivery','independent Fetch completed before the upload reply','two multipart files in picker order','multi-file guest, media and TPM'],
          'cancel':['interrupted upload, partial file read, no complete POST','picker usable after cancellation','cancellation, media and TPM'],
          'diskpost':['cancellation with no file reads and no POST','exact multipart body, 3 PZFS windows','disk upload, media and TPM'],
          'upgrade':['R44-T cookie and newest local record imported, both original banks intact and new packed disk exact'],
          'parallel':['two POSTs held, right painted first','parallel uploads, media and TPM'],
          'transfer':['multi-record TLS upload 1048576','upload guest'],
          'migration':['R44-S newest local record imported, both original banks intact and new packed disk exact'],
          'surge':['seventeenth request admitted after the sixteenth response while fifteen remained held','held 15 unique RW NX pages 1440','held 0 unique RW NX pages 0','scaled guest'],
          'profile':['POST exact JSON','same-window storage','QMP form POST','two exact SHA256 storage generations','18 localStorage keys and two persistent cookies survived','older valid bank after damage'],
          'scale':['held 16 unique RW NX pages 1536','held 15 unique RW NX pages 1440','held 0 unique RW NX pages 0','sixteen simultaneous HTTPS replies','scaled guest'],
          'live':['chained result','timer repainted during held HTTP response','click triggered','cross-origin rejection','async guest'],
          'recovery':['revoked two pending responses before release, both lanes free and secondary ring cleared','regranted two requests, failed sink rolled back, sibling JSON completed','recovery guest'],
          'pair':['partial stream visible before EOF','second response painted before release of first body','chunked body 1049600 bytes, 129 indexed last bytes, JSON round trip','concurrent guest'],
          'requests':['five queued GETs','failed timer rolled back','denied after network revocation','same document after network regrant','queue guest'],
          'ceiling':['growth from empty','replacement shrank','omitted LI ends','live document links','interpreter via the final five bytes','maximum slot'],
          'verify':['inline CERN link','live same-host upgrade','public article','CERN entire original','search address','confirm address','local reflow'],
          'interactive':['nested route','new text node','scrolled to footer','remove, prepend','object and array state','local bindings','DOMContentLoaded','registered click','registered input','three history','new branch','script-backed click','form GET','root and same-origin','fresh navigation','back to typed'],
          'direct':['mismatched DNS','compact','atlas','full document','last two nodes','remote JPEG','remote WEBP','off-origin','CSS response'],
          'large':['streamed delivery, exact 1 MiB source'],
          'guard':['capture target bubble','failed handler rolled back','PUT refused','two-field GET'],
          'disk':['3938 rows'],'book':['cold boot'],'images':['PNG and BMP'],'bad':['malformed image']}
    runs['group']=runs['multi']
    policy=(HERE/'policycheck.log').read_text()
    for label in ('XHR credentials default','legacy Max-Age bit','two retained lists'):
        assert 'PASS '+label in policy
    runs['readlist']=['live FileList and change handler read without POST','picker guest, media and TPM']
    runs['grant']=['two cookie-free preflights','grant guest, media and TPM']
    runs['credentials']=['credentialed XHR and Fetch','credentials guest, media and TPM']
    fields=(HERE/'fieldcheck.log').read_text()
    for label in ('10 retained properties','30 Fetch and XHR','numeric status concatenation','28 field reads'):
        assert 'PASS '+label in fields and 'Traceback' not in fields
    assert 'PASS 400 API status codes' in (HERE/'checked.log').read_text()
    reference=(HERE/'outcomecheck.log').read_text()
    assert 'Traceback' not in reference and 'Malformed 6x1 Chromium response event' in reference
    for name,count in [('outcome',7),('status',6)]:
        assert f'PASS {name} Chromium and guest agree on {count} displayed values' in reference
    runs['status']=['seven concurrent XHR outcomes','status guest, media and TPM']
    runs['outcome']=['retained Fetch status after await','outcome guest, media and TPM']
    runs['rejected']=['HTTP 503 after complete multipart transfer','picker guest, media and TPM']
    checks=(HERE/'cachecheck.log').read_text()
    for label in ('expiry boundaries','nine exclusion policies','five method policies','independent validators'):
        assert 'PASS '+label in checks and 'Traceback' not in checks
    refs=(HERE/'reference.log').read_text()
    assert 'Traceback' not in refs
    for name,n in [('routing',5),('reuse',4),('change',4)]:
        assert f'PASS {name} Chromium and Zero Browser agree on {n} values' in refs
    runs['routing']=['all five redirect codes','routing guest, media and TPM']
    runs['reuse']=['one fresh hit','reuse guest, media and TPM']
    runs['change']=['XHR fresh hit','change guest, media and TPM']
    assert 'PASS serialized limit' in checks
    runs['journey']=['exact profile banks','full page 302 and 308']
    private={'journey','change','routing','reuse','status','outcome','rejected','credentials','readlist','grant','typed','cross','picked','permit','xhrtest','xcontrol','group','forms','cancel','multi','diskpost','upgrade','parallel','transfer','migration','surge','profile','scale','recovery','pair','live','requests','ceiling','interactive','direct','guard','large'}
    assert len(runs)==42 and len(private)==37 and private.issubset(runs)
    assert set(runs)-private=={'verify','disk','images','bad','book'}
    for name,labels in runs.items():
        log=(HERE/(name+'.log')).read_text()
        lines=log.splitlines()
        assert lines[-1].startswith('PASS') and 'Traceback' not in log,name
        assert any(s.startswith('QMP tcg') and 'tpm-tis' in s for s in lines)
        hashes=[s.split()[-1] for s in lines if s.startswith('PASS installation ')]
        assert len(hashes)==1
        if name in private:
            assert hashes[0]!=digest and 'Disposable' in log
            private_receipts.add(hashes[0])
        else:
            assert hashes==[digest]
        size=LIMIT if name=='ceiling' else len(code)
        assert 'PASS expanded signed RX '+str(size)+' bytes' in log
        if name not in private:assert 'bytes from '+str(SPLIT+len(packet(code[SPLIT:])))+' in '+str((len(code)+4095)//4096)+' pages' in log
        assert 'PASS live RX and RO' in log and 'PASS closed' in log
        assert 'PASS network pages released, bank scratch and value pages scrubbed 160' in log
        assert 'PASS extra frame leases released' in log
        if name=='ceiling':
            packed=int(next(s for s in lines if s.startswith('Packed extension ')).split()[2])
            assert packed>164*1024 and 'bytes from '+str(SPLIT+packed)+' in 78 pages' in log
            graph=next(s for s in lines if s.startswith('PASS live document links ')).split()
            assert int(graph[4])>1024 and int(graph[7])>=19 and int(graph[-1])>=600
        for label in labels:assert 'PASS '+label in log,(name,label)
        if name=='verify':
            row=next(s for s in lines if s.startswith('VIEW project ')).split()[2:]
            assert int(row[7])==24 and int(row[15])==58
        if name=='live':
            trace=next(s for s in lines if s.startswith('PASS timer repainted')).split()
            assert int(trace[-1])>int(trace[-2])
            assert log.count('Origin TLSv1.3')==3 and 'Host: other.test' not in log
            for path in ['/trip/start','/trip/board','/service']:
                assert log.count('GET '+path+' HTTP/1.1')==1
        if name=='journey':
            from journey44ac import expected
            for data in (expected(1)+bytes(98304),expected(3)+expected(2)):
                assert 'PASS exact profile banks '+sha256(data).hexdigest() in log
            assert log.count('If-None-Match: "Map-9"')==1
            assert log.count('GET /station HTTP/1.1')==2
        if name=='reuse':
            from ast import literal_eval
            request=literal_eval(next(s[len('Conditional request '):] for s in lines if s.startswith('Conditional request ')))
            assert request.startswith(b'GET /dock HTTP/1.1\r\nHost: atlas.test\r\n')
            assert request.count(b'If-None-Match: "Dock-A"\r\n')==1
            assert request.count(b'If-Modified-Since: Tue, 02 Jan 2024 08:00:00 GMT\r\n')==1
        if name=='rejected':
            from picked44ac import BINARY
            assert 'PASS file payload 98307 '+sha256(BINARY).hexdigest() in log
            assert log.index('PASS exact multipart')<log.index('SCREEN rejected ')<log.index('PASS HTTP 503')
            assert 'Selection 0 0' in log
        if name=='picked':
            from picked44ac import BINARY
            assert len(BINARY)==98307 and sha256(BINARY).hexdigest() in log
            assert log.index('SCREEN before ')<log.index('SCREEN consent ')<log.index('SCREEN sharing ')<log.index('SCREEN selection ')
            assert 'PASS live FileList and change handler after POST' in log
        if name in ('picked','readlist'):
            from picked44ac import ROUTE
            message=b'Y send/S send+JS/R JS only pass.bin to atlas.test'+ROUTE
            assert len(ROUTE)>64 and 'PASS reviewed full destination and rejected early approval' in log
            pages=[line for line in lines if line.startswith('Review ')]
            assert len(pages)==5
            for i,line in enumerate(pages):
                part=(b'N next > ' if i<4 else b'P back > ')+message[i*34:i*34+34]
                assert line==f'Review {i} {part!r}',line
            assert 'PASS approved FileList, item and index, exact file bytes' in log
        if name=='credentials':
            assert log.count('Cookie fields ')==8
            for path in ['seed','Exact','Anonymous','Missing','Wildcard','Duplicate','Case','fetch']:
                sent=int(path not in ['seed','Anonymous'])
                assert f"Cookie fields b'/{path}' {sent}" in lines
        if name=='grant':
            assert "(b'POST', b'/put')" in log and "(b'POST', b'/deny')" not in log
        if name in ('change','routing','reuse','status','outcome','credentials','grant','typed','cross','permit'):
            import ast
            rows=ast.literal_eval(next(row[8:] for row in lines if row.startswith('Results ')))
            expected={'change':[b'West',b'200 West',b'Updated',b'East'],
                      'routing':[b'Arrival',b'Received',b'201 Saved',b'Denied',b'Denied'],
                      'reuse':[b'Fresh',b'Jetty',b'200',b'New'],
                      'status':[b'201 Created',b'AbC-93',b'204 length 0',b'404 Missing',b'12',b'37',b'0'],
                      'outcome':[b'201 Created',b'true',b'0',b'false',b'Later',b'en-GB',b'Denied'],
                      'credentials':[b'OK']*3+[b'Denied']*4,'grant':[b'Done',b'Denied'],
                      'typed':[b'255',b'732',b'Separate tree',b'application/octet-stream',b'Explicit text',b'Default text'],
                      'cross':[b'Allowed',b'Public',b'Denied',b'Denied',b'Denied',b'Original'],
                      'permit':[b'Done',b'4',b'Refused',b'Done']}
            assert rows[5::2]==expected[name],rows
        if name=='xhrtest':
            from xhrtest44ac import DATA
            assert len(DATA)==49157 and 'PASS exact binary XHR 49157 '+sha256(DATA).hexdigest() in log
            updates=[list(map(int,row.split()[1:])) for row in lines if row.startswith('Progress ')]
            assert all(0<n<=total==len(DATA) for n,total in updates)
            assert len(updates)>=2
            assert updates==sorted(updates) and len(set(map(tuple,updates)))==len(updates)
            assert updates[-1][0]==len(DATA)
            assert log.index('SCREEN sending ')<log.index('SCREEN pending ')<log.index('PASS exact binary XHR')<log.index('SCREEN receipt ')
            events=int(next(row.split()[-1] for row in lines if row.startswith('PASS XMLHttpRequest DONE')))
            assert events>=len(updates)
            print('PASS exact XHR body, progress before receipt, DONE and HTTP 200, events',events)
        if name=='forms':
            from forms44ac import BINARY
            assert sha256(BINARY).hexdigest() in log
            assert "PASS exact multipart b'/upload' 98607 [b'trip', b'ticket', b'region']" in log
            assert "PASS exact multipart b'/note' 240 [b'trip', b'city', b'trip']" in log
            steps=[int(s.split()[1]) for s in lines if s.startswith('Progress ')]
            assert sorted(set(steps))==steps and len(steps)>=3 and steps[-1]==100
            assert log.index('SCREEN form ')<log.index('SCREEN review ')<log.index('SCREEN progress ')<log.index('Progress 100 ')<log.index('SCREEN note ')
            assert 'Y send pass.bin to atlas.test/upload' in log
            print('PASS multipart field order, FormData snapshot and progress changes',len(steps))
        if name=='group':
            from multi44ac import ITEMS
            assert 'Y send a.bin, b.bin to atlas.test/up' in log
            assert 'PASS two multipart files in picker order 78160 '+sha256(b''.join(ITEMS.values())).hexdigest() in log
            assert log.index('SCREEN both ')<log.index('SCREEN waiting ')<log.index('SCREEN received ')
        if name=='multi':
            from multi44ac import ITEMS
            assert 'Y send a.bin, b.bin to atlas.test/in' in log
            content=b''.join(ITEMS.values())
            assert len(content)==77884 and 'PASS two multipart files in picker order 78160 '+sha256(content).hexdigest() in log
            click=next(s for s in lines if s.startswith('PASS page handled click'))
            assert 0<int(click.split()[-1])<len(content)
            assert log.index('SCREEN selected')<log.index(click)<log.index('GET /health HTTP/1.1')<log.index('SCREEN working')<log.index('SCREEN sent')
        if name=='cancel':
            row=next(s for s in lines if s.startswith('PASS interrupted upload'))
            assert 0<int(row.split()[-1])<65539
        if name=='diskpost':
            from diskpost44ac import DATA
            assert len(DATA)==65539 and sha256(DATA).hexdigest() in log
            assert log.index('SCREEN permission')<log.index('PASS cancellation')<log.index('PASS exact multipart')<log.index('SCREEN delivered')
        if name=='parallel':
            from parallel44ac import BLOCK
            assert log.count('PASS exact upload ')==2
            for key,body in [(b'/left',b'L'+BLOCK*13+b'end'),(b'/right',BLOCK+b'R'+BLOCK*13)]:
                line=next(r for r in lines if r.startswith('PASS exact upload '+repr(key)+' '))
                assert int(line.split()[4])>416
                assert line.endswith(str(len(body))+' '+sha256(body).hexdigest())
        if name=='transfer':
            from transfer44ac import CONTENT
            assert len(CONTENT)==1048576 and sha256(CONTENT).hexdigest() in log
            assert 'POST /store HTTP/1.1' in log and 'GET /health HTTP/1.1' in log
        if name=='profile':
            from profile44ac import bank
            assert sha256(bank(21,b'Belur')+bank(20,b'Howrah')).hexdigest() in log
            assert 'POST /book HTTP/1.1' in log and 'POST /order HTTP/1.1' in log
            assert log.count('GET /saved HTTP/1.1')==3
            assert log.count('PASS expanded signed RX ')==3
            assert log.count('PASS network pages released')==3
        if name=='surge':
            assert log.count('PASS held 16 unique RW NX pages 1536')==2
            assert log.index('PASS seventeenth request')<log.index('PASS held 15')<log.index('PASS held 0')
        if name=='scale':
            assert log.index('PASS held 16')<log.index('PASS held 15')<log.index('PASS held 0')
        if name=='recovery':
            assert 'GET /error HTTP/1.1' in log and 'GET /ok HTTP/1.1' in log
        if name=='pair':
            assert log.count('Origin TLSv1.3')==2
            assert 'GET /fast HTTP/1.1' in log and 'GET / HTTP/1.1' in log
            assert log.index('PASS partial stream visible')<log.index('SCREEN partial ')<log.index('PASS second response painted')<log.index('SCREEN finished ')<log.index('PASS chunked body 1049600')
        if name=='requests':
            assert log.count('Origin TLSv1.3')==7
            assert '65536-byte text, status 200 and malformed JSON recovery' in log
            assert log.count('GET /restricted HTTP/1.1')==1
        if name=='interactive':
            assert log.count('GET /find?q=river+walk HTTP/1.1')==4
            assert 'Host: other.test' not in log
        for s in lines:
            if name not in ('journey','change','routing','reuse','status','outcome','rejected','credentials','grant','readlist','typed','cross','picked','permit','xhrtest','xcontrol','group','forms','multi','diskpost','transfer','profile','pair','live','verify','direct','large','interactive') or not s.startswith('SCREEN '):continue
            if name in ('profile','journey') and s.split()[1]=='installed_desktop':continue  # QMP boot reference, outside the browser
            file=HERE/(s.split()[1]+'.png')
            im=Image.open(file).convert('RGB')
            checksum=sha256(im.tobytes()).hexdigest()
            assert im.size==(1280,960) and checksum==s.split()[4],file
            frames[file.stem]=checksum
    assert len(private_receipts)==37 and len(frames)==59
    probe=(HERE/'google.log').read_text()
    assert digest in probe and 'QMP tcg' in probe and 'tpm-tis' in probe
    assert 'Traceback' not in probe and probe.rstrip().endswith('PASS probe teardown, media and TPM')
    for host in ['www.google.com','google.com']:
        key=host.replace('.','-')
        assert 'NOT VERIFIED '+host in probe and 'RESULT '+host+' UI 7 ' in probe
        row=next(line for line in probe.splitlines() if line.startswith('SCREEN '+key+' '))
        im=Image.open(HERE/(key+'.png')).convert('RGB')
        frames[key]=sha256(im.tobytes()).hexdigest()
        assert im.size==(1280,960) and frames[key]==row.split()[4]
    assert frames['www-google-com']==frames['google-com']
    print('Google navigation failed on both hosts. Two unchanged local screens verified.')

    for name,success in [('integrity','PASS unchanged catalog'),('readback','PASS altered installed extension')]:
        log=(HERE/(name+'.log')).read_text()
        assert digest in log and 'tpm-tis' in log and 'Traceback' not in log
        assert log.splitlines()[-1].startswith(success)
    print('PASS two media error runs, signed extension, live heap, page 78 and collector')
    steps=['planner','added','budget','entry','preview','results']
    assert len({frames[k] for k in steps})==6
    assert set(frames)==set(steps)|{'arrival','revalidated','google-com','www-google-com','change','routing','reuse','status','outcome','rejected','readlist','credentials','grant','before','consent','sharing','selection','preflight','origins','typed','sending','pending','receipt','dispatch','both','waiting','received','form','review','progress','note','selected','working','sent','permission','delivered','upload','booking','persisted','recovered','partial','finished','atlas','compact','end','home','cern','project','project_end','novel','confirm','search','stream','timetable','boarding'}=={p.stem for p in HERE.glob('*.png')}
    assert len({frames[n] for n in ('form','review','progress','note')})==4
    assert frames['compact']==frames['home']!=frames['end']
    assert frames['timetable']!=frames['boarding']
    assert len({frames[n] for n in ('booking','persisted','recovered')})==3
    assert len({frames[k] for k in ('selected','working','sent')})==3
    assert len({frames[k] for k in ('sending','pending','receipt','dispatch')})==4
    assert frames['partial']!=frames['finished']
    print('PASS 5 release receipts, 37 separate private packages and 61 RGB frame digests',digest)

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    check()
