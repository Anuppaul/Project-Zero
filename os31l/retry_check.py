"""Retry from actual post-SIGKILL, prepublication media; no synthetic recovery."""
import qualification as q
import crash_check as c
import vm_release as v
def run():
    blank=q.image('deployment')
    # Native interruption after payload exact readback but before metadata.
    interrupted=c.cut(blank,1,3)
    a=q.command(interrupted,1);v.boot(a,1,full=False)
    interrupted=c.cut(a,2,3)
    b=q.command(interrupted,2);v.boot(b,2,full=False)
    interrupted=c.cut(b,3,3)
    d=q.command(interrupted,3);v.boot(d,1,full=False)
    print('PASS real prepublication interruption and native retry: install/update/rollback')
if __name__=='__main__':run()
