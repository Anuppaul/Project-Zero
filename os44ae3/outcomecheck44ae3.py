"""External reference for the two guest pages using local HTTP and Chromium."""
from contextlib import contextmanager
from pathlib import Path
import ast, shutil, socketserver, threading
from unittest.mock import patch
from playwright.sync_api import sync_playwright
import status44ae3, outcome44ae3

@contextmanager
def server(site):
    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            line=self.rfile.readline(8192)
            if not line:return
            path=line.split()[1]
            while self.rfile.readline(8192) not in (b'',b'\r\n'):pass
            if path==b'/favicon.ico':
                self.request.sendall(b'HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n')
            else:
                self.request.sendall(site[path])
    with socketserver.ThreadingTCPServer(('127.0.0.1',0),Handler) as http:
        http.daemon_threads=True
        worker=threading.Thread(target=http.serve_forever)
        worker.start()
        try:yield ('http://127.0.0.1:%d'%http.server_address[1]).encode()
        finally:http.shutdown();worker.join()

def compare(browser,module):
    def exercise(_,site,expected,name,check):
        wire={}
        with server(wire) as main,server(wire) as foreign:
            class Writer:
                def sendall(self,data):
                    wire[key]=data.replace(b'https://atlas.test',main)
            for key,reply in site.items():
                if key==b'/desk':
                    html=reply[1].replace(b'https://www.atlas.test',foreign)
                    wire[key]=b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\n\r\n'+html
                else:reply(Writer())
            page=browser.new_page()
            errors=[]
            page.on('pageerror',lambda err:errors.append(str(err)))
            diagnostic=[]
            page.on('response',lambda res:diagnostic.append(res.status) if res.url.endswith('/bad') else None)
            page.goto(main.decode()+'/desk',wait_until='networkidle')
            page.wait_for_function("() => [...document.querySelectorAll('article p[id]:not(#Invalid)')].every(n=>n.textContent!='Waiting')")
            actual=[v.encode() for v in page.locator('article p[id]').all_text_contents()]
            page.close()
            log=Path(__file__).with_name(name+'.log').read_text()
            guest=ast.literal_eval(next(r[8:] for r in log.splitlines() if r.startswith('Results ')))[5::2]
            assert guest==list(expected.values()) and len(actual)==7 and not errors,(actual,guest,errors)
            if name=='status':
                # The malformed wire code is deliberately outside the comparison.
                print('Malformed 6x1 Chromium response event',diagnostic,'display',actual[-1],'guest',guest[-1])
                actual=actual[:-1];guest=guest[:-1]
            assert actual==guest,(actual,guest)
            print('PASS',name,'Chromium and guest agree on',len(guest),'displayed values',actual)
    with patch.object(module,'exercise',exercise):module.run(None)

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
        print('Reference Chromium',browser.version,'two loopback HTTP origins, guest uses private HTTPS')
        for module in status44ae3,outcome44ae3:compare(browser,module)
        browser.close()
