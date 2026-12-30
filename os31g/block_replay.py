"""Standalone actual QEMU R31-G block success and refusal replay."""
import contextlib,struct,time
import vm_check as v
import block_check as b

def run():
    v.initialize()
    prior=None
    for kind,initial in [('normal',None),('repeat',None),('absent',None),('wrong_capacity',None),('wrong_header',None),('write_error',None),('unsupported',None)]:
        guest_kind='normal' if kind=='repeat' else kind
        if kind=='repeat':initial=prior;assert initial is not None
        print(f'-- {kind} --')
        with contextlib.closing(v.Guest(256,False,guest_kind,initial)) as g:
            marker=g.wait();time.sleep(.02);g.qmp('stop')
            r=g.regs();p=r['R15']
            if kind in ('normal','repeat'):
                assert marker[:8]==b'PZLIVE02' and struct.unpack_from('<Q',marker,8)[0]==p
                b.check(g,p);prior=g.disk.read_bytes()
            else:
                assert struct.unpack('<8sQQQ',marker)==(b'PZFAIL02',0x8000000000000015,1,p)
                assert r['HLT']==1 and r['CR3']==p+0x123000
                b.check_failure(g,p,kind)
            for x in g.qmp('query-blockstats'):
                if x.get('device') in ('ide0-hd0','ide1-hd0','esp'):
                    stats=x['stats'];print('  QMP',x['device'],{k:stats[k] for k in ('rd_bytes','rd_operations','wr_bytes','wr_operations','flush_operations','failed_wr_operations')})
    print('PASS all seven separate block replays')

if __name__=='__main__':run()
