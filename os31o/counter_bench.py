"""External benchmark of the native signed open path with memory fixtures."""
import ctypes as C, mmap, statistics, time
import counter_cpu_check as test
import authority_o as policy
import authority_cpu_check as baseline

def main():
    root,records,fps=test.fixtures()
    pairs=[api.harness(root,records,fps) for api in (baseline,test)]
    state=mmap.mmap(-1,policy.AUTH_STATE_BYTES)
    disk=mmap.mmap(-1,1024)
    disk[:]=records[2]+records[1]
    ptr=lambda b:C.addressof(C.c_char.from_buffer(b))
    sp=ptr(state)
    test.setq(state,0x80,ptr(disk))
    test.setq(state,0xd8,3)
    timings=[[],[]]
    for i in range(110):
        for n in (i%2,1-i%2):
            fn=pairs[n][1]['init']
            t=time.perf_counter_ns()
            rc=fn(sp,0)
            elapsed=time.perf_counter_ns()-t
            assert rc==0 and test.q(state,policy.AUTH_EPOCH)==3 and test.q(state,policy.AUTH_MASK)==2
            assert disk[:]==records[2]+records[1] and test.q(state,0xd8)==3
            if i>=10:timings[n].append(elapsed/1e6)
    print('Host x86-64 CPU, RAM-backed disk/counter, epoch 3 open, two RSA checks. 10 warmup pairs, 100 timed pairs, alternating order.')
    for tag,samples in zip(('R31-N','R31-O-C'),timings):
        print(f'{tag} median {statistics.median(samples):.3f} ms, p95 {sorted(samples)[94]:.3f} ms')
    print('No firmware, TPM transport, physical disk or boot latency measured.')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    main()
