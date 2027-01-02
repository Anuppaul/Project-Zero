"""Live public navigation check. Report Google's interstitial separately.
QMP enters characters and clicks only. Read back HTTP, guest UI and frames.
"""
from verify44ae6 import *
from layout44ae6 import PASSIVE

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
            def record(label,url,visible,marker):
                addr=b.fields(0x540,'64s')[0].split(bytes(1))[0]
                n=read(RECEIVED)
                print('VIEWPORT',label,addr,b.web(),read(PASSIVE),read(ERROR),n)
                b.capture(label)
                assert addr==url and b.web()[3]==10 and read(PASSIVE)==1 and read(ERROR)==0
                assert read(WIRE_BYTES)>=n>read(BODY_BYTES)>0 and n<=BUDGET and not read(PARTIAL_VIEW)
                raw=b''.join(x.g.memory(x.p+area+HTTP+k,min(16384,n-k)) for k in range(0,n,16384))
                assert raw.startswith(b'HTTP/1.1 200 ') and marker in raw.split(b'\r\n\r\n',1)[1]
                assert any(visible in r[0] for r in rows())
                assert x.g.memory(x.p+area+0x3200,512)==bytes(512)
                print('PASS',label,'HTTP 200, text, display and cleared keys',read(BODY_BYTES),'decoded bytes, post-framing SHA256',hashlib.sha256(raw).hexdigest())
                # Read-only diagnostics. Record only fixed tag categories.
                body=raw.partition(b'\r\n\r\n')[2]
                headers=raw.partition(b'\r\n\r\n')[0].lower().split(b'\r\n')
                print('HTTP policy counts',label,'enforced',sum(t.startswith(b'content-security-policy:') for t in headers),
                      'report-only',sum(t.startswith(b'content-security-policy-report-only:') for t in headers))
                print('Dynamic evaluation marker',label,b'eval(' in body)
                keys=(b'<script nonce',b'<script type="module',b'<script>(function(',b'<script src=/',
                      b'<style nonce',b'<svg ',b'<link rel=icon',b'<link rel="preconnect"')
                found=sorted((body.find(k),i) for i,k in enumerate(keys) if k in body)
                print('HTML',label,'passive',read(PASSIVE),'script tags',body.count(b'<script'),
                      'first matching prefix',repr(keys[found[0][1]]) if found else 'unknown',
                      'nonce script tags',body.count(b'<script nonce'))
                return raw
            def visit(host):
                b.key('l')
                for ch in host:b.key({'.':'dot','/':'slash'}.get(ch,ch))
                b.key('ret')
            visit('google.com')
            page=record('home',b'https://www.google.com/',b'Google',b'/search')
            assert b'name="q"' in page and any(t==b'Google Search' and i>=64 for t,_,_,i in rows())
            left,top=next((x,y) for t,x,y,i in rows() if t==b'Enter text' and i>=64)
            b.click(left+8,top+74)
            for c in 'saturn':b.key(c)
            assert any(t==b'saturn|' for t,_,_,_ in rows())
            b.capture('entry')
            b.key('ret')
            raw=record('query',b'https://www.google.com/search?q=saturn',b'Google Search',b'Google Search')
            if b'/httpservice/retry/enablejs' in raw:
                assert any(b'redirected' in r[0] for r in rows())
                print('LIMIT Google returned its enable-JavaScript interstitial. No Google result or destination verified.')
            else:print('LIMIT Google response changed. Results require independent inspection.')
            visit('example.com')
            record('example',b'https://example.com/',b'Example Domain',b'Example Domain')
            close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS browser teardown, media and TPM')
    from prefix44ae6 import prefixes
    prefixes(raw)
    print('PASS offline diagnostic completed separately from guest navigation')
if __name__=='__main__':run(Path(sys.argv[1]))
