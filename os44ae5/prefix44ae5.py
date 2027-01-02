"""Offline diagnostic on complete leading script elements from a guest response.
Never feed replay results back into the VM. Keep the enforcing field and
original script tags together in memory. Do not log document or nonce values.
"""
import re
from scriptpolicy44ae5 import *
from js44ae5 import JS_N

def prefixes(raw):
    assert unpack(release()[1][NAME]).count(interpreter())==1
    headers,_,body=raw.partition(b'\r\n\r\n')
    policy=[line.split(b':',1)[1] for line in headers.split(b'\r\n') if line.lower().startswith(b'content-security-policy:')]
    scripts=re.findall(br'<script\b[^>]*>.*?</script>',body,re.S|re.I)
    print('Offline script diagnostic only, enforcing fields',len(policy),'elements',len(scripts))
    if len(policy)!=1:return
    head=b'HTTP/1.1 200 OK\r\ncontent-type: text/html\r\ncontent-security-policy:'+policy[0]+b'\r\n\r\n'
    for n in range(1,min(8,len(scripts))+1):
        page=b''.join(scripts[:n])
        if len(head+page)>256*1024:break
        t=Test(emit,['unit'])
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/search?q=saturn\0')
        t.put(mem.NAME,b'www.google.com\0')
        t.put(LAST,b'https://www.google.com/search?q=saturn\0')
        t.put(HEADLEN,struct.pack('<I',len(head)))
        t.put(END,struct.pack('<I',len(page)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP+len(head)))
        off=0x200000+HTTP
        t.arena[off:off+len(head+page)+64]=head+page+bytes(64)
        status=t.run('unit')
        def read(k):return struct.unpack_from('<I',t.mem,k)[0]
        print('Offline prefix',n,'status',status,'passive',read(PASSIVE),'nonce matches',read(PERMITTED),'statement count',read(JS_N))
        if status or read(PASSIVE) or read(PERMITTED)!=n:break
