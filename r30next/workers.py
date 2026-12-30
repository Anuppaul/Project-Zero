"""R30-M. Literal Linux x86-64 bytes, native process workers and shared ring."""
from program import Image, Program, refuse

name = 'square-pool'


def ring():
    # Zeroed 80-byte shared record, operation, u32 value.
    a = Image()
    h, j, L = a.h, a.rel, a.label
    h('4885ff'); j('0f84', 'bad')
    h('40f6c703'); j('0f85', 'bad')
    h('488d4750 4839f8'); j('0f82', 'bad')
    h('83fe03'); j('0f87', 'bad')
    h('31c0 41b901000000 f0440fb10f'); j('0f85', 'busy')
    # Acquire succeeded. Validate indices before indexing slots.
    h('8b4704 8b4f08 448b470c 83f80f'); j('0f87', 'invalid')
    h('83f910'); j('0f87', 'invalid')
    h('4183f802'); j('0f87', 'invalid')
    h('83fe03'); j('0f84', 'cancel')
    h('4183f802'); j('0f84', 'canceled')
    h('83fe02'); j('0f84', 'seal')
    h('85f6'); j('0f85', 'pop')
    h('4585c0'); j('0f85', 'sealed')
    h('83f910'); j('0f84', 'retry')
    h('01c8 83e00f 89548710 ff4708'); j('e9', 'ok')
    L('pop'); h('85c9'); j('0f84', 'empty')
    h('8d5001 83e20f 895704 ff4f08 8b448710'); j('e9', 'release')
    L('empty'); h('4585c0'); j('0f84', 'retry')
    h('48c7c0c3ffffff'); j('e9', 'release')
    L('cancel'); h('c7470800000000 c7470c02000000'); j('e9', 'ok')
    L('seal'); h('c7470c01000000')
    L('ok'); h('31c0'); j('e9', 'release')
    L('invalid'); h('48c7c0eaffffff'); j('e9', 'release')
    L('sealed'); h('48c7c0e0ffffff'); j('e9', 'release')
    L('retry'); h('48c7c0f5ffffff'); j('e9', 'release')
    L('canceled'); h('48c7c083ffffff')
    L('release'); h('c70700000000 c3')
    L('busy'); h('48c7c0f0ffffff c3')
    refuse(a)
    return a.finish()


def launch():
    # Trusted SysV callback(context, index). Only machine code runs in the child.
    a = Image()
    h, j, L = a.h, a.rel, a.label
    h('4885ff'); j('0f84', 'bad')
    h('4885f6'); j('0f84', 'bad')
    h('83fa0f'); j('0f87', 'bad')
    h('b839000000 0f05 4885c0'); j('0f85', 'parent')
    h('4883ec08 4889f8 4889f7 89d6 ffd0 89c7 b83c000000 0f05 0f0b')
    L('parent'); h('c3')
    refuse(a)
    return a.finish()


def join():
    # wait4 on one positive child PID. Preserve the raw wait status.
    a = Image()
    h, j, L = a.h, a.rel, a.label
    h('85ff'); j('0f8e', 'bad')
    h('83fe01'); j('0f87', 'bad')
    h('4883ec08 89f2 4889e6 4531d2')
    L('wait'); h('b83d000000 0f05 4883f8fc'); j('0f84', 'wait')
    h('4885c0'); j('0f88', 'end'); j('0f84', 'pending')
    h('8b0424'); j('e9', 'end')
    L('pending'); h('48c7c0f5ffffff')
    L('end'); h('4883c408 c3')
    refuse(a)
    return a.finish()


def event():
    # Shared aligned u32 generation. Caller rechecks the predicate after wakeup.
    a = Image()
    h, j, L = a.h, a.rel, a.label
    h('4885ff'); j('0f84', 'bad')
    h('40f6c703'); j('0f85', 'bad')
    h('83fe01'); j('0f87', 'bad'); j('0f84', 'signal')
    h('3917'); j('0f85', 'ok')
    h('6a00 6a02 4989e2 b8ca000000 0f05 4883c410 4883f8f5')
    j('0f84', 'ok'); h('c3')
    L('signal'); h('f0ff07 baffffff7f b8ca000000 0f05 4885c0')
    j('0f88', 'error')
    L('ok'); h('31c0')
    L('error'); h('c3')
    refuse(a)
    return a.finish()


def records(t):
    return [(257, ring()), (258, launch()), (259, join()), (260, event())]


def code():
    a = Program([100, 101, 257, 258, 259, 260])
    h, j, L, e = a.h, a.rel, a.label, a.ext

    # Parent. Read n, cancel, n words, and reject any trailing byte.
    h('4881ec20040000 4531ed')
    L('input'); h('31ff 4a8d342c ba09040000 4429ea'); e(100)
    a.guard(); j('0f84', 'validate')
    h('4101c5 4181fd08040000'); j('0f86', 'input'); j('e9', 'fail')
    L('validate'); h('4183fd10'); j('0f82', 'fail')
    h('448b3424 448b7c2404 418d46fe 3dfe000000'); j('0f87', 'fail')
    h('4183ff01'); j('0f87', 'fail')
    h('428d04b508000000 4439e8'); j('0f85', 'fail')

    # One shared page. Ring at 0, ready/go at 80/84, counts/PIDs at
    # 88/96, 256 input words at 128 and 256 output qwords at 1152.
    h('31ff be00100000 ba03000000 41ba21000000 49c7c0ffffffff 4531c9 b809000000 0f05')
    a.guard()
    h('4989c4 498dbc2480000000 488d742408 4489f1 f3a5 4531ed')
    L('fill'); h('4c89e7 31f6 4489ea'); e(257); a.guard()
    h('41ffc5 4539f5'); j('0f83', 'spawn')
    h('4183fd10'); j('0f82', 'fill')
    L('spawn'); j('488d3d', 'worker'); h('4c89e6 31d2'); e(258)
    a.guard(); h('4189442460')
    j('488d3d', 'worker'); h('4c89e6 ba01000000'); e(258)
    h('4885c0'); j('0f88', 'abort')
    h('4189442464')

    # Both workers must hold one completed result before either may resume.
    L('ready'); h('418b542450 83fa02'); j('0f84', 'published')
    h('498d7c2450 31f6'); e(260); h('4885c0'); j('0f88', 'abort')
    j('e9', 'ready')
    L('published'); h('31ed 4585ff'); j('0f85', 'cancel')
    h('498d7c2454 be01000000'); e(260); h('4885c0'); j('0f88', 'abort')
    h('bb00000400')
    L('produce'); h('4539f5'); j('0f83', 'seal')
    h('4c89e7 31f6 4489ea'); e(257); h('4885c0'); j('0f88', 'again')
    h('41ffc5'); j('e9', 'produce')
    L('seal'); h('4c89e7 be02000000'); e(257); h('4885c0'); j('0f89', 'reap')
    L('again'); h('4883f8f0'); j('0f84', 'yield')
    h('4883f8f5'); j('0f85', 'abort')
    L('yield'); h('b818000000 0f05 ffcb'); j('0f85', 'produce')

    # Abort releases any waiting child. Reap the exact launched PIDs even
    # on a partial launch or worker failure. No automatic process-wide wait.
    L('abort'); h('bd01000000')
    L('cancel'); h('4c89e7 be03000000'); e(257)
    h('4885c0'); j('0f89', 'open')
    h('bd01000000')
    L('open'); h('498d7c2454 be01000000'); e(260)
    L('reap'); h('418b7c2460 31f6'); e(259)
    h('4885c0'); j('0f84', 'second')
    h('bd01000000')
    L('second'); h('418b7c2464 85ff'); j('0f84', 'fail')
    h('31f6'); e(259); h('4885c0'); j('0f85', 'fail')
    h('85ed'); j('0f85', 'fail')
    h('bf01000000 498d742458 ba10000000'); e(101); a.guard()
    h('bf01000000 498db42480040000 428d14f500000000'); e(101); a.guard()
    a.exits()

    # Worker. Only the producer writes the input array. Dequeue grants
    # exclusive ownership of that output index. Counts are per-worker.
    L('worker'); h('53 4154 4155 4156 4157 4989fc 4189f5 4531f6 bb00000400')
    L('take'); h('4c89e7 be01000000'); e(257)
    h('4885c0'); j('0f88', 'state')
    h('483dff000000'); j('0f87', 'broken')
    h('89c2 418b848480000000 480fafc0 498984d480040000 43ff44ac58')
    h('4585f6'); j('0f85', 'take')
    h('41ffc6 498d7c2450 be01000000'); e(260)
    h('4885c0'); j('0f88', 'broken')
    L('gate'); h('41837c245400'); j('0f85', 'take')
    h('498d7c2454 31f6 31d2'); e(260)
    h('4885c0'); j('0f88', 'broken'); j('e9', 'gate')
    L('state'); h('4883f8c3'); j('0f84', 'complete')
    h('4883f883'); j('0f84', 'complete')
    h('4883f8f0'); j('0f84', 'pause')
    h('4883f8f5'); j('0f85', 'broken')
    L('pause'); h('b818000000 0f05 ffcb'); j('0f85', 'take')
    L('broken'); h('b801000000'); j('e9', 'return')
    L('complete'); h('31c0')
    L('return'); h('415f 415e 415d 415c 5b c3')
    return a.result()
