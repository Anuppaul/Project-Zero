"""Second host-only oracle. Parse generated, offline test fragments in Chromium."""
import shutil
from playwright.sync_api import sync_playwright
from unittest.mock import patch
import compare44ae4

def check():
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"),headless=True)
        print('External Chromium',browser.version,'offline, generated documents only')
        ctx=browser.new_context(offline=True,java_script_enabled=False,service_workers="block")
        page=ctx.new_page()
        page.route("**/*",lambda route:route.abort())
        cdp=ctx.new_cdp_session(page)
        def reference(doc):
            # Read the DOM through the browser's accessibility-independent
            # snapshot. No site code or user profile is opened.
            page.set_content('<!doctype html><body>'+doc,wait_until='domcontentloaded')
            snapshot=cdp.send('DOMSnapshot.captureSnapshot',{'computedStyles':[]})
            nodes=snapshot['documents'][0]['nodes']
            strings=snapshot['strings']
            names=[strings[i] for i in nodes['nodeName']]
            # Generated CSS boxes (for example ::marker) are outside childNodes.
            pseudo=set(nodes.get('pseudoType',{}).get('index',()))
            probe=names.index('DIV')
            def tree(i,ns=''):
                name=names[i]
                value=nodes['nodeValue'][i]
                if nodes['nodeType'][i]==7:return '#pi',(name,strings[value] if value>=0 else '')
                if name=='#text':return strings[value]
                if name=='#comment':return '#comment',(strings[value],)
                if name=='svg':ns='{http://www.w3.org/2000/svg}'
                if name=='math':ns='{http://www.w3.org/1998/Math/MathML}'
                return ns+(name if ns else name.lower()),tuple(tree(k,ns) for k,p in enumerate(nodes['parentIndex']) if p==i and k not in pseudo)
            return tree(probe)
        try:
            with patch.object(compare44ae4,'reference',reference):
                return compare44ae4.check()
        finally:
            browser.close()

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    if not check() and '--strict' in compare44ae4.sys.argv:raise SystemExit(1)
