"""Replay guest fixtures in Chromium on loopback only. Compare visible
results while recording the different cross-origin dispatch decisions."""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
import ast, http.server, shutil, threading
from playwright.sync_api import sync_playwright
import reuse44ae3,routing44ae3,change44ae3

@contextmanager
def serve(callback):
    class Endpoint(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body=self.rfile.read(int(self.headers.get('Content-Length',0)))
            raw=callback(self.path.encode(),self.command,body,self.headers)
            self.connection.sendall(raw)
            self.close_connection=True
        do_POST=do_GET
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),Endpoint) as srv:
        worker=threading.Thread(target=srv.serve_forever)
        worker.start()
        try:yield ('http://127.0.0.1:%d'%srv.server_port).encode()
        finally:srv.shutdown();worker.join()

def compare(browser,module):
    def exercise(_,site,expected,name,check,banks=None):
        requests=[];outside=[]
        def forbidden(path,*args):
            outside.append(path)
            return b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'
        def fixture(path,method,body,headers):
            if path==b'/favicon.ico':return b'HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n'
            requests.append((path,method,body,headers.get('If-None-Match'),headers.get('If-Modified-Since')))
            if path==b'/desk':return b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\n\r\n'+site[path][1]
            out=[]
            class Writer:
                def sendall(self,data):out.append(data)
            site[path](Writer())
            return (out[0].replace(b'https://atlas.test',main)
                    .replace(b'https://www.atlas.test',foreign)
                    .replace(b'//other.test',foreign[5:]))
        with serve(fixture) as main,serve(forbidden) as foreign:
            page=browser.new_page()
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(main.decode()+'/desk',wait_until='domcontentloaded',timeout=60000)
            page.wait_for_function("() => [...document.querySelectorAll('article p[id]')].every(n => n.textContent!='Waiting')",timeout=60000)
            values=[x.encode() for x in page.locator('article p[id]').all_text_contents()]
            page.close()
        print(name,'requests',requests,'other loopback port',outside)
        log=Path(__file__).with_name(name+'.log').read_text()
        guest=ast.literal_eval(next(s[8:] for s in log.splitlines() if s.startswith('Results ')))[5::2]
        assert not errors and values==guest==list(expected.values()),(errors,values,guest)
        if name=='routing':
            for path,method,body,*_ in requests:
                if path in (b'/again',b'/save'):assert (method,body)==('POST',b'Record')
                if path==b'/receipt':assert (method,body)==('GET',b'')
        elif name=='change':
            assert [(r[1],r[2]) for r in requests]==[('GET',b''),('GET',b''),('POST',b'East'),('GET',b'')]
        else:
            paths=[r[0] for r in requests]
            assert [paths.count(p) for p in (b'/clock',b'/dock',b'/market')]==[1,2,2]
            assert any(r[0]==b'/dock' and r[3]=='"Dock-A"' for r in requests)
        print('PASS',name,'Chromium and Zero Browser agree on',len(values),'values',values)
    with patch.object(module,'exercise',exercise):module.run(None)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        print('Chromium',browser.version,'loopback HTTP, Zero Browser private HTTPS')
        for module in reuse44ae3,routing44ae3,change44ae3:compare(browser,module)
        browser.close()
