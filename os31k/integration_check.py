"""Actual isolated VM network integration with admitted applications."""
import vm_check as v
import app_check as ac
import network_check as n

def run():
    pkgs=ac.packages()
    disk=ac.volume(ac.files(pkgs))
    original=v.Guest
    class Guest(original):
        def __init__(self,*args,**kwargs):
            kwargs['initial']=disk
            super().__init__(*args,**kwargs)
    previous=v.ready
    def ready(g):
        result=previous(g)
        p=result[0]
        ac.loader(g,p,7,[1,1,1])
        ac.sc.check(g,p,7,pkgs,variant='default')
        ac.service(g,p,7,'fault')
        assert g.disk.read_bytes()==disk
        return result
    v.Guest=Guest
    v.ready=ready
    try:n.run_online(v)
    finally:v.Guest=original;v.ready=previous
if __name__=='__main__':
    v.initialize();run()
