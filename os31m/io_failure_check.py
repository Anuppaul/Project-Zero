"""Actual QEMU BlockIO transport refusal with a disposable fault-injected file."""
import subprocess,gzip,contextlib,time
from unittest.mock import patch
import qualification as q
import provision_oracle as o
def run():
    claim=o.claimed_target()
    medium=gzip.decompress((q.HERE/'provision.img.gz').read_bytes())
    original=subprocess.Popen
    def launch(args,**kw):
        path=kw['cwd']
        (path/'provision-blkdebug.conf').write_text('[inject-error]\nevent = "write_aio"\nerrno = "5"\nimmediately = "on"\n')
        matches=[i for i,a in enumerate(args) if isinstance(a,str) and 'id=rel,format=raw,cache=writeback,file=target.img' in a]
        assert len(matches)==1,matches
        i=matches[0]
        args[i]=args[i].replace('file=target.img','file=blkdebug:provision-blkdebug.conf:target.img')+',werror=report,rerror=report'
        return original(args,**kw)
    with patch.object(subprocess,'Popen',launch):
        with contextlib.closing(q.v.Guest(claim,command=medium)) as g:
            output=g.until(q.F,q.OK,timeout=180)
            assert q.TARGET in output and q.F in output and q.OK not in output,output[-500:]
            stats=g.qmp('query-blockstats')
            result=g.shutdown()
    o.assert_unchanged(claim,result,'actual failed first write')
    print('PASS actual firmware BlockIO write error at first dirty chunk; native FAIL; whole 64MiB target unchanged')
    assert q.operation(result)==o.canonical()
    print('PASS fresh native retry after actual I/O failure with normal transport')
if __name__=='__main__':run()
