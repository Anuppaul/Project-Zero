"""Read-only R36 VM study for a possible shared SDK. Run from the repository root."""
import sys,struct,hashlib
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path.cwd()/'os36'))
import check36 as lab

def digest(data):return hashlib.sha256(data).hexdigest()
def u64(g,at):return int.from_bytes(g.memory(at,8),'little')
def study():
    original=lab.service_maps
    client=(lab.z.HERE/'client.bin').read_bytes()
    controls=(lab.z.HERE/'controls.bin').read_bytes()
    def inspect(g,p,fault):
        original(g,p,fault)
        assert lab.v.c.EFI.count(controls)==1
        print('PAINTER',len(controls),'image copies',1,'sha256',digest(controls))
        arena=lab.m.arena(g,p)
        codes=[]
        frames=set()
        for i,name in [(2,'Notes'),(3,'Goals')]:
            pages=[v&0xfffff000 for v in arena[i*32:i*32+31]]
            live={addr for addr in pages if addr}
            assert not live&frames and len(live)==11
            frames.update(live)
            assert lab.b.row(g,p,i)[13]==pages[0]
            assert u64(g,pages[3]+32)&~96==pages[8]|5
            assert u64(g,pages[3]+8)&~96==pages[4]|7|(1<<63)
            data=g.memory(pages[8],4096)
            base=data.index(client[:541])
            call=base+541
            target=call+4+struct.unpack_from('<i',data,call)[0]
            chunk=data[base:base+len(client)]
            assert chunk[:541]+bytes(4)+chunk[545:]==client
            codes.append((data,chunk))
            print('CLIENT',name,'root',hex(pages[0]),'rx',hex(pages[8]),'state',hex(pages[4]),'pages',len(live),'offset',base,'callback',target,'full_page',digest(data),'client',digest(chunk))
        assert codes[0][0]!=codes[1][0] and codes[0][1]==codes[1][1]
        print('DISTINCT',len(frames),'frames','identical client bytes',len(client),'identical whole RX pages',0,flush=True)
    with patch.object(lab,'service_maps',inspect):lab.run(2)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    study()
