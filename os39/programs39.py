"""Signed R37 clients using a private request and response area. No socket handles."""
import net39,programs37 as prior
import apps36 as prev
from apps36 import f,fixtures,patch,sys,d
from pathlib import Path
FILE=Path(__file__).with_name('public.json')
class Client(prior.Client):
    def l(self,name):
        if name=='mount':
            # A stale claim and a request for another slot cannot use the grant.
            for delta in ['48ffca','4883f101']:
                self.h(delta+'bb01390000 6a3f58cd80 4883f8f3 7402 0f0b')
                self.h('48ffc2' if delta=='48ffca' else delta)
            self.h('31db')
        super().l(name)
        h,j=self.h,self.r
        if name=='toggle':
            # F6 explicitly sends the visible editor bytes to the pinned echo endpoint.
            h('83bf080b000000');j('0f85','events')
            h('57 51 8b4d1c 4881c7000c0000 890f 4883c704 488d7528 f3a4 59 5f')
            h('bb00390000 f7879c00000002000000');j('0f84','net_request')
            h('83c303')
            super().l('net_request');h('6a3f58cd80 488987000b0000 4885c0');j('0f88','net_error')
            h('c787080b000001000000');j('e9','net_wait')
        if name=='events':
            h('83bf080b000000');j('0f84','net_idle')
            h('bb01390000 6a3f58cd80 4883f8f5');j('0f84','net_idle')
            h('c787080b000000000000 488987000b0000 4885c0');j('0f88','net_error')
            h('48ff87100b0000');j('e9','net_ok')
            super().l('net_error');h('4883f8f3');j('0f84','net_deny')
            for n,caption in [('error','Offline'),('deny','Denied'),('wait','Sending'),('ok','Received')]:
                if n!='error':super().l('net_'+n)
                h('48b8'+caption.encode().ljust(8,b' ').hex());j('e9','net_caption')
            super().l('net_caption')
            h('488985a8030000 bb07000000');j('e8','submit')
            super().l('net_idle')

def application(i):
    with patch.object(f.k,'Bytes',Client):msg=bytearray(original(i))
    if i==1:msg[16]|=16  # Signed network eligibility for Goals only.
    if i!=2:
        msg[256:]=msg[256:].replace(b'F6\0\0',b'SEND')
        end=256+int.from_bytes(msg[20:24],'little')
        msg[end-128:end]=prev.client.control(10,8,272,60,0x6bdfc4 if not i else 0xf8bb7c,6,0,'F6 Send ')
    return bytes(msg)
original=prev.application
def messages(keys):
    with patch.object(prev,'application',application):return prev.messages(keys)
def packages():
    with patch.object(prev,'FILE',FILE),patch.object(prev,'application',application):return prev.packages()
if __name__=='__main__':
    if '--create' in sys.argv:
        with patch.object(fixtures,'FILE',FILE),patch.object(fixtures,'messages',messages):fixtures.create()
    packages()
