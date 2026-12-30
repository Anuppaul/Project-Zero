"""Re-exercise previous native networking and storage on the integrated J image."""
import contextlib
import vm_check as v
import network_check as n
import fixture
import display_check as d
def run():
    v.initialize()
    n.run_online(v)
    # Exact older persistent filesystem bytes while graphics remains admitted.
    records=[(fixture.DIR,0,b'',b''),(fixture.FILE,1,'বাংলা'.encode(),b'\x00\xffbinary')]
    initial=fixture.put_snapshot(fixture.make(),0,7,records)
    with contextlib.closing(v.Guest(256,initial=initial)) as g:
        p,*_=v.ready(g)
        before=g.disk.read_bytes()
        assert fixture.parse_volume(before)==fixture.parse_volume(initial)
        d.check(g,p)
        g.qmp('cont')
        n.serial_probe(v,g,p)
        g.qmp('stop')
        assert g.disk.read_bytes()==before==initial
        print('PASS integrated R31-J graphics + PZFS generation 7 + serial; disk byte-exact')
if __name__=='__main__':run()
