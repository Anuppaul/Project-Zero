"""R40 external VM harness. Independent namespace media, no guest state injection."""
import market40 as market,distribution40 as dist,store40 as store
from lab39 import *
import check39
from registry_abi import CAT,REG,PENDING,ROWS,POL,WORK,PTA,cap,pool
HERE=Path(__file__).resolve().parent
packages=dist.packages

@contextlib.contextmanager
def session40(path,n,mod,raw,state,srv,media=True):
    original=subprocess.Popen
    def launch(args,**kwargs):
        if '-machine' in args:
            args=args[:];args[args.index('-cpu')+1]+=',+aes,+rdrand'
            args[args.index('-netdev')+1]='user,id=pznet0,ipv6=off'
        return original(args,**kwargs)
    def build(mod,mode,fault):
        abi,labels=net39.build(mod,srv.config,srv.key,mode,fault)
        assert 'version_copy' in labels
        print('R40 normalized EFI',len(abi),t.sha(net39.template(abi,labels,srv.config,srv.key)),flush=True)
        return abi,labels
    with market.ecosystem(),net39.desktop(),patch.object(subprocess,'Popen',launch), \
         equipment(path,'uns' if media else 'us'),patch.object(w,'image',build), \
         patch.object(lab37,'END',net39.END),patch.object(check37,'END',net39.END), \
         patch.object(z.records,'MAPPED',net39.LIMIT),patch.object(t,'memory',memory), \
         session(n,mod,raw,state,False) as (g,p,bounds):
        old.ready(g,p,bounds,lambda:b.q(g,p,STATE+8)>=1 and b.q(g,p,M+72) and b.q(g,p,D+8)>=10 and not b.q(g,p,STATE) and not b.q(g,p,LIVE+24))
        with ui38.install(w):check37.manager_maps(g,p)
        assert b.q(g,p,REG+8)==1
        assert (struct.unpack('<I',g.memory(p+D+0xc0,4))[0]==9)==media
        yield g,p,bounds
