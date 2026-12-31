"""Host-only qualification environment. Real NE2000 and UDP peer through QEMU."""
import net39,programs39,wire39,peer39,threading,socket,select
import lab38
from lab38 import *
from registry_abi import TICK
packages=programs39.packages
NET=net39.NET
def install(path,n,mod,ps):
    state=str(path/'tpm')
    Path(state).mkdir()
    assert m.nv(state,mod)==m.genesis(mod)
    with patch.object(z,'Validate',net39.Validate):
        installed=t.run(n,mod,ps,medium('catalog36',ps),'catalog36',{},state)
    raw=desktop_media(installed)
    (path/'work.img').write_bytes(raw)
    return state,raw

@contextlib.contextmanager
def session39(path,n,mod,raw,state,config,key,user=True,devices='',features=True,fault=False):
    real=subprocess.Popen
    def launch(args,**kw):
        if '-machine' in args:
            args=args[:]
            cpu=args.index('-cpu')+1
            if features:args[cpu]+=',+aes,+rdrand'
            if user:
                i=args.index('-netdev')+1
                assert args[i].startswith('socket,id=pznet0')
                args[i]='user,id=pznet0,ipv6=off'
                args+=['-object','filter-dump,id=capture,netdev=pznet0,file='+str(path/'wire.pcap')]
        return real(args,**kw)
    def image(mod,mode,fault):
        # boot38 installs the manager bindings when checking its page tables.
        data,labels=build(mod,config,key,mode,fault)
        print('R39 template',t.sha(net39.template(data,labels,config,key)),flush=True)
        return data,labels
    build=net39.build
    with net39.desktop(),patch.object(lab38,'LIMIT',net39.LIMIT),patch.object(lab38,'END38',net39.END), \
         patch.object(subprocess,'Popen',launch),patch.object(driver,'image',image), \
         boot38(path,n,mod,raw,state,devices=devices,fault=fault) as (g,p,bounds):
        yield g,p,bounds

def answer(query,address):
    assert len(query)==27 and query[2:]==wire39.QUERY,query
    return query[:2]+wire39.ANSWER+struct.pack('!IH',60,4)+socket.inet_aton(address)
class Service:
    def __init__(self):
        self.key=os.urandom(16)
        self.peer=peer39.Peer(self.key)
        self.dns=peer39.endpoint()
        self.address='10.0.2.2'
        self.config=wire39.configuration('10.0.2.15/24',self.address,self.address,self.address,
                                      self.dns.getsockname()[1],self.peer.addr[1])
        self.questions=0
        self.closed=False
        self.exc=None
        self.thread=threading.Thread(target=self.worker,daemon=True)
    def worker(self):
        try:
            while not self.closed:
                ready=select.select([self.peer.sock,self.dns],[],[],.03)[0]
                if self.dns in ready:
                    query,src=self.dns.recvfrom(512)
                    self.questions+=1
                    self.dns.sendto(answer(query,self.address),src)
                if self.peer.sock in ready:self.peer.advance()
        except Exception as err:self.exc=err
    def __enter__(self):
        self.thread.start()
        return self
    def __exit__(self,*args):
        self.closed=True;self.thread.join()
        self.peer.close();self.dns.close()
        if self.exc:raise self.exc
