"""External R30-M oracle. All queue operations and workers under test are native."""
import ctypes as C
import mmap
import os
import random
import struct
import subprocess
import sys
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

D = Path(sys.argv[1])
P, U = C.c_void_p, C.c_uint32
maps = []
rng = random.Random(30257)


def load(i, *args):
    data = (D / f'{i}.bin').read_bytes()
    mm = mmap.mmap(-1, len(data), flags=mmap.MAP_PRIVATE, prot=3)
    mm.write(data)
    maps.append(mm)
    addr = C.addressof(C.c_char.from_buffer(mm))
    assert C.CDLL(None).mprotect(P(addr), C.c_size_t(len(data)), 5) == 0
    return C.CFUNCTYPE(C.c_int64, *args)(addr)


ring = load(257, P, U, U)
spawn = load(258, P, P, U)
join = load(259, U, U)
event = load(260, P, U, U)


def transitions():
    q = (U * 20)()
    for p in (None, C.byref(q, 1)):
        assert ring(p, 1, 0) == event(p, 0, 0) == -22
    assert ring(q, 4, 0) == event(q, 2, 0) == -22
    for index, value in [(0, 1), (1, 16), (2, 17), (3, 3)]:
        q[index] = value
        before = bytes(q)
        assert ring(q, 0, 5) == (-16 if index == 0 else -22)
        assert bytes(q) == before
        q[index] = 0
    ref = deque()
    for i in range(20000):
        if rng.getrandbits(1):
            item = rng.getrandbits(32)
            result = ring(q, 0, item)
            if len(ref) == 16:
                assert result == -11
            else:
                assert result == 0
                ref.append(item)
        else:
            assert ring(q, 1, 0) == (ref.popleft() if ref else -11)
        assert q[0] == 0 and q[2] == len(ref)
    assert ring(q, 2, 0) == ring(q, 2, 0) == 0
    assert ring(q, 0, 0) == -32
    while ref:
        assert ring(q, 1, 0) == ref.popleft()
    assert ring(q, 1, 0) == -61
    q = (U * 20)()
    assert ring(q, 0, 0xffffffff) == 0 and ring(q, 1, 0) == 0xffffffff
    for i in range(16):
        assert ring(q, 0, i) == 0
    assert ring(q, 0, 9) == -11
    assert ring(q, 3, 0) == ring(q, 3, 0) == 0 and q[2] == 0
    assert all(ring(q, op, 9) == -125 for op in range(3))


def contend():
    q = (U * 20)()
    deadline = time.monotonic() + 10
    def run(op, value=0):
        while time.monotonic() < deadline:
            v = ring(q, op, value)
            if v not in (-11, -16):
                return v
            time.sleep(0)
        raise AssertionError('contention timeout')

    def produce(k):
        for i in range(k, 8192, 2):
            assert run(0, i) == 0

    def consume():
        values = []
        while True:
            value = run(1)
            if value == -61:
                return values
            assert value >= 0
            values.append(value)
    with ThreadPoolExecutor(max_workers=4) as pool:
        readers = [pool.submit(consume) for _ in range(2)]
        writers = [pool.submit(produce, k) for k in range(2)]
        for job in writers:
            job.result()
        assert run(2) == 0
        assert sorted(readers[0].result() + readers[1].result()) == list(range(8192))


def lifecycle():
    with mmap.mmap(-1, 4096, flags=mmap.MAP_SHARED, prot=3) as page:
        addr = C.addressof(C.c_char.from_buffer(page))
        assert spawn(None, addr, 0) == spawn(event, None, 0) == spawn(event, addr, 16) == -22
        assert join(0, 0) == join(0xffffffff, 0) == join(1, 2) == -22
        pid = spawn(event, addr, 0)
        assert pid > 0
        try:
            assert join(pid, 1) == -11
            assert event(addr, 1, 0) == 0
        finally:
            assert join(pid, 0) == 0
        assert join(pid, 1) == -10
        assert event(addr, 0, 0) == 0 and page[:4] == b'\1\0\0\0'
        page[:80] = bytes(80)
        assert ring(addr, 0, 42) == 0
        pid = spawn(ring, addr, 1)
        assert pid > 0 and join(pid, 0) == 42 << 8
        assert ring(addr, 1, 0) == -11


def consumers():
    def invoke(data):
        return subprocess.run([D / 'square-pool'], input=data, capture_output=True, timeout=6)
    passed = 0
    for n in [2, 3, 15, 16, 17, 127, 255, 256] + [rng.randint(2, 256) for _ in range(24)]:
        values = [0xffffffff, 0] + [rng.getrandbits(32) for _ in range(n - 2)]
        for cancel in (0, 1):
            p = invoke(struct.pack('<II' + 'I'*n, n, cancel, *values))
            assert p.returncode == 0 and not p.stderr
            a, b, x, y, *out = struct.unpack('<4I' + 'Q'*n, p.stdout)
            assert 0 < x != y > 0 and a and b
            assert a + b == (2 if cancel else n)
            assert out == [v*v if not cancel or i < 2 else 0 for i, v in enumerate(values)]
            passed += 1
    for bad in (b'', bytes(8), bytes(16), struct.pack('<4I',2,2,1,2),
                struct.pack('<4I',3,0,1,2), struct.pack('<4I',2,0,1,2)+b'!',
                struct.pack('<II',257,0)+bytes(1028)):
        p = invoke(bad)
        assert p.returncode == 1 and p.stdout == b''
    print('M: 20000 FIFO transitions, 8192 contended jobs, lifecycle and futex handoff,',
          passed, 'two-worker runs, 7 invalid streams passed')


transitions()
contend()
lifecycle()
consumers()
