"""Second, isolated network. An Ethernet fixture relays DTLS bytes to libssl."""
from check39 import *
sys.path.insert(0,str(HERE.parent/'os31i'))
import network_check as eth

RESOLVER=socket.inet_aton('192.0.2.3')
DNSMAC=bytes.fromhex('525400310903')
REMOTE=socket.inet_aton('198.51.100.14')
CONFIG=wire39.configuration('192.0.2.1/24','192.0.2.2','192.0.2.3','198.51.100.14',53,4433)

def gateway(tr,srv):
    link=eth.Link(tr.g.net)
    tr.launch(2,1)
    tr.grant(2)
    tr.submit(2)
    def arp(target,mac):
        probe=link.receive()
        assert probe==eth.arp_request(src=eth.GUEST_MAC,spa=eth.GUEST_IP,tpa=target)
        link.send(eth.arp_request(dst=eth.GUEST_MAC,src=mac,spa=target,tpa=eth.GUEST_IP,op=2))
    arp(RESOLVER,DNSMAC)
    query=link.receive()
    assert query[:12]==DNSMAC+eth.GUEST_MAC and query[26:34]==eth.GUEST_IP+RESOLVER
    port,dst,body=decode(query)
    assert port>=49152 and dst==53
    def reject(frame,offset=56):
        before=tr.stat(offset)
        link.send(frame)
        tr.wait(lambda:tr.stat(offset)>before,'negative packet '+str(offset),1)
        assert tr.stat(52)==0
    def dns(payload,**options):
        return eth.udp_request(payload,53,port,srcmac=DNSMAC,srcip=RESOLVER,**options)
    reply=answer(body,socket.inet_ntoa(REMOTE))
    reject(dns(reply,ip_checksum=False))
    reject(dns(reply,udp_checksum=False))
    reject(dns(bytes([reply[0]^1])+reply[1:]))
    reject(dns(answer(body,'198.51.100.15')))
    assert tr.stat(4)==3
    link.send(dns(reply))
    arp(eth.PEER_IP,eth.PEER_MAC)
    print('PASS DNS on-link, bad IPv4/UDP checksums and mismatched DNS ID/address refused, next hop is gateway')
    def incoming(msg):
        return eth.udp_request(msg,4433,port,srcip=REMOTE)
    with peer39.endpoint() as bridge:
        bridge.settimeout(1)
        def relay():
            frame=link.receive()
            assert frame[:12]==eth.PEER_MAC+eth.GUEST_MAC and frame[26:34]==eth.GUEST_IP+REMOTE
            sp,dp,data=decode(frame)
            assert (sp,dp)==(port,4433) and GOAL not in data
            bridge.sendto(data,srv.peer.addr)
            packet,source=bridge.recvfrom(1500)
            assert source==srv.peer.addr
            return packet
        first=relay()
        assert len(first)==131
        link.send(incoming(first[:106]));link.send(incoming(first[106:]))
        second=relay()
        assert len(second)==75,(len(second),second[:13].hex())
        tr.wait(lambda:srv.peer.online,'OpenSSL accepted handshake',1)
        link.send(incoming(second[:14]))
        def bad(msg):return msg[:-1]+bytes([msg[-1]^1])
        reject(incoming(bad(second[14:])),64)
        assert not tr.stat(44) and srv.peer.inbox==[]
        link.send(incoming(second[14:]))
        third=relay()
        assert srv.peer.inbox==[GOAL]
        reject(incoming(bad(third)),64)
        link.send(incoming(third))
        tr.result(GOAL)
        link.send(incoming(third))
        tr.wait(lambda:tr.stat(68)==1,'duplicate record rejected')
        tr.submit(2)
        fourth=relay()
        link.send(incoming(third))
        tr.wait(lambda:tr.stat(68)==2,'old record during new request')
        assert tr.stat(52)==1
        link.send(incoming(fourth))
        tr.result(GOAL)
        assert srv.peer.inbox==[GOAL,GOAL] and tr.stat(44)==1 and tr.stat(52)==2
        print('PASS split handshake flights, bad Finished and application tags refused, two duplicate records discarded, two deliveries')
        # Old R31-I unauthenticated service must not answer on its prior port.
        before=tr.stat(56)
        link.send(eth.udp_request(b'legacy'))
        tr.wait(lambda:tr.stat(56)>before,'legacy port closed')
        link.silent()
        assert not tr.stat(60)
        print('PASS legacy echo disabled, frame drops',tr.stat(56))
        tr.stop()

def offline(tr,srv):
    assert tr.stat(0)==0xffffffff
    tr.launch(2,1)
    tr.key('f1');tr.key('f2');tr.key('esc')
    tr.submit(2);tr.result(-13)
    assert tr.stat(8)==0 and tr.u(0x1a1048)==0 and not srv.peer.inbox
    tr.key('x',True)
    tr.wait(lambda:tr.g.memory(tr.client+0x528,len(GOAL)+1)==GOAL+b'x','local editing without AES')
    tr.stop()
    print('PASS no AES-NI/RDRAND profile stays offline, no transmit, editor live')

def run_extra(path,n,mod,ps,state,raw):
    nv=m.nv(state)
    for enabled,test in [(True,gateway),(False,offline)]:
        with Service() as srv,session39(path,n,mod,raw,state,CONFIG,srv.key,user=False,features=enabled) as args:
            test(Trial(*args,ps,srv),srv)
        assert m.nv(state)==nv
    print('PASS alternate network and offline',n,'vCPUs',t.sha(raw))
if __name__=='__main__':
    n=int(sys.argv[1])
    mod,ps=packages()
    with tempfile.TemporaryDirectory() as tmp,profile():
        path=Path(tmp)
        state,raw=install(path,n,mod,ps)
        run_extra(path,n,mod,ps,state,raw)
