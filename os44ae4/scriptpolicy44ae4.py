"""Native tests. No network for policy trials. Immutable resource for import trials."""
from schedulecheck44ae4 import *
import layout44ae4 as mem

def suite():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(emit,['unit'])
    def run(code,header=b'',payload=b'',fail=False,requests=0):
        raw=b'<p id="out">old</p>'+code.encode()
        head=b'HTTP/1.1 200 OK\r\ncontent-type: text/html\r\n'+header+b'\r\n'
        assert not (header and payload) and max(len(head),len(payload))<4096
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/checks\0')
        t.put(mem.NAME,b'atlas.test\0')
        t.put(LAST,b'https://atlas.test/checks\0')
        t.put(HEADLEN,struct.pack('<I',0 if payload else len(head)))
        t.put(END,struct.pack('<I',len(raw)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP+4096))
        off=0x200000+HTTP
        t.arena[off+4096:off+4096+len(raw)+64]=raw+bytes(64)
        data=payload or head
        t.arena[off:off+len(data)]=data
        t.put(0x1300,struct.pack('<I',len(payload)))
        status=t.run('unit')
        n=struct.unpack_from('<I',t.mem,COUNT_H)[0]
        assert status==(-1 if fail else 0) and n==requests,(code,status,n)
        end=struct.unpack_from('<I',t.mem,END)[0]
        return t.arena[0x100000:0x100000+end]
    dom='document.getElementById("out").textContent='
    write=dom+'42;'
    def header(policy):return b'content-security-policy: '+policy.encode()+b'\r\n'
    nonce="script-src 'nonce-Bx54'"
    def trial(policy,value,permit):
        attr=' nonce="'+value+'"' if value else ''
        page=run('<script'+attr+'>'+write+'</script>',header(policy))
        assert page.endswith(b'>42</p>' if permit else b'>old</p>'),(policy,page[-50:])
        assert struct.unpack_from('<I',t.mem,DENIED)[0]==int(not permit)
    for v in ('Bx54','bx54','BX54','Bx5','Bx540',''):
        trial(nonce,v,v=='Bx54')
        trial(nonce+" 'unsafe-inline'",v,v=='Bx54')
    for policy,value,permit in [
        ("default-src 'none'; SCRIPT-SRC 'UNSAFE-INLINE'",'',True),
        ("default-src 'nonce-Bx54'; script-src 'none'",'Bx54',False),
        (nonce+"; script-src-elem 'none'",'Bx54',False),
        ("script-src-elem 'nonce-Bx54'; script-src 'none'",'Bx54',True),
        (nonce+" 'nonce-Kk8='",'Kk8=',True),
        ("script-src 'nonce-A=B'",'A=B',False),
        ("script-src 'self'",'',False),
        ("script-src 'unsafe-inline' 'sha256-YWJjZA=='",'',False),
        ("script-src 'strict-dynamic' 'unsafe-inline'",'',False),
        (nonce+", script-src 'self'",'Bx54',False)]:
        trial(policy,value,permit)
    for extra,permit in [(header(nonce)+header("script-src 'none'"),False),
                         (b"content-security-policy-report-only: script-src 'none'\r\n",True)]:
        assert run('<script>'+write+'</script>',extra).endswith(b'>42</p>' if permit else b'>old</p>')
    for attrs in ['nonce="bx54"','type="module"', 'async','defer']:
        assert run('<script '+attrs+' src="/blocked.js"></script>',header(nonce)).endswith(b'>old</p>')
    print('PASS 24 script policy decisions and four external refusals before transfer')
    for key,expected in [('document.domain','atlas.test'),('window.document.URL','https://atlas.test/checks'),
                         ('document.documentURI','https://atlas.test/checks'),('document.contentType','text/html'),
                         ('location.origin','https://atlas.test'),('window.origin','https://atlas.test'),('navigator.language','en-US')]:
        page=run('<script>'+dom+key+';</script>')
        assert page.endswith(('>'+expected+'</p>').encode()),(key,page[-70:])
    print('PASS seven document, origin and language reads')
    assert run('<p>eval(</p><script>'+write+'</script>').endswith(b'>42</p><p>eval(</p>')
    run('<script nonce="Bx54">'+write+'</script><script nonce="Bx54">eval("1");</script>',header(nonce))
    assert struct.unpack_from('<I',t.mem,PASSIVE)[0]==1 and struct.unpack_from('<I',t.mem,PERMITTED)[0]==0
    assert run('<script>'+write+'</script>').endswith(b'>42</p>')
    assert not struct.unpack_from('<I',t.mem,PASSIVE)[0]
    print('PASS unsupported evaluation selects passive mode before scripts and clears on the next document')
    t=Test(fixture,['unit'])
    def mod(body):return '<script type="module">'+body+'</script>'
    named='import {price} from "/fare.js";'
    payload=b'export const price=7;'
    for n in range(1,8):
        page=run(mod(named+'const x=price;')*(n-1)+mod(named+dom+'price+1;'),payload=payload,requests=1)
        assert page.endswith(b'>8</p>') and struct.unpack_from('<I',t.mem,MODULE_RUNS)[0]==n+1
    assert run(mod('import "/fare.js";'+write),payload=payload,requests=1).endswith(b'>42</p>')
    run(mod(named),payload=b'export const other=5;',fail=True,requests=1)
    run(mod(named),payload=named.encode(),fail=True,requests=1)
    run(mod(named),header(nonce),requests=0)
    run('<script type="module" nonce="Bx54">'+named+'</script>',header(nonce),fail=True)
    run(mod(named)*8,payload=payload,fail=True)
    for path in ['//other.test/f.js','https://other.test/f.js','/a.js#x','/a.js?q=3','./a.js','/a%20b.js']:
        run(mod('import "'+path+'";'),payload=payload,fail=True)
    assert run(mod('const x=2;')+mod('const x=3;'+dom+'x;')).endswith(b'>3</p>')
    assert run('<script type="module" src="/fare.js"></script>'*2,payload=payload,requests=1)
    assert struct.unpack_from('<I',t.mem,MODULE_RUNS)[0]==1
    print('PASS ninth module refused, six unsupported paths, separate bindings and repeated external root')
    print('PASS shared dependency for one through seven roots, side effects, missing export, cycle and policy denials')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    suite()
