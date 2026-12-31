"""Native TPM 2.0 TIS locality zero, one disposable VM owner NV_EXTEND index.
Only for isolated developer media. No provisioning or reset operation in guest.
"""
from registry_abi import *
READ=bytes.fromhex('8002000000230000014e4000000101505a350000000940000009000000000000200000')
EXTEND=bytes.fromhex('800200000041000001364000000101505a35000000094000000900000000000020')
PDE=0x128fb0
def emit(a):
    h,L,r=a.h,a.l,a.r
    def bad(c):r('0f'+c,'tis_bad')
    def wait(label,off,mask,want):
        h('b900001000')
        L('tis_'+label);h('8a43'+off+'24'+mask+'3c'+want);r('0f84','ok_'+label)
        h('f390 ffc9');r('0f85','tis_'+label);r('e9','tis_bad')
        L('ok_'+label)
    for op,packet,size in [('read',READ,53),('extend',EXTEND,19)]:
        L('nv_'+op);h('9c fa 53 56 57 4154 fc 41bc'+d(size))
        r('488d35','wire_'+op);h('498dbf'+d(NV)+'b9'+d(len(packet))+'f3a4')
        if op=='extend':h('498db7'+d(PAIR+32)+'b904000000 f348a5')
        h('498db7'+d(NV)+'ba'+d(35 if op=='read' else 65));r('e9','tis_submit')
    L('tis_submit')
    # Interrupts off, resident CR3 only. Publish one temporary UC, NX,
    # supervisor-only leaf, then remove it before returning to any user root.
    h('0f20d8 498d8f'+d(0x123000)+'4839c8');r('0f85','tis_refuse')
    h('4983bf'+d(PDE)+'00');r('0f85','tis_refuse')
    h('498dbf'+d(TIS_PT)+'31c0 b900020000 f348af');r('0f85','tis_refuse')
    h('bb0000d4fe 48b81b00d4fe00000080 498987'+d(TIS_PT+0xa00))
    h('498d87'+d(TIS_PT)+'4883c803 498987'+d(PDE)+'0f013b')
    h('8a03 3cff');bad('84');h('24a0 3ca0');r('0f84','tis_active')
    h('c60302');wait('access','00','a0','a0')
    L('tis_active');h('c6431840');wait('ready','18','40','40')
    L('tis_put');h('ac 884324 ffca');r('0f84','tis_last')
    wait('more','18','88','88');r('e9','tis_put')
    L('tis_last');wait('sent','18','88','80')
    h('c6431820 498dbf'+d(NV)+'ba0a000000')
    L('tis_take');wait('reply','18','90','90')
    h('8a4324 aa ffca');r('0f85','tis_take')
    h('498d87'+d(NV+10)+'4839c7');r('0f85','tis_parse')
    h('8b57f8 0fca 4439e2');bad('85')
    h('83ea0a');r('e9','tis_take')
    L('tis_parse');wait('empty','18','90','80')
    # Require exact TPM_ST_SESSIONS success, parameter size and PW trailer.
    h('498d8f'+d(NV)+'6681398002');bad('85')
    h('83790600');bad('85')
    h('817ffc00010000');bad('85')
    h('807ffb00');bad('85')
    h('4183fc13');r('0f84','tis_extended')
    h('81790a00000022');bad('85')
    h('6681790e0020');bad('85')
    r('e9','tis_ok')
    L('tis_extended');h('83790a00');bad('85')
    L('tis_ok');h('31c0');r('e9','tis_done')
    L('tis_bad');h('b801000000')
    L('tis_done');h('c6431840 c60320 49c787'+d(PDE)+d(0)+'0f013b')
    h('49c787'+d(TIS_PT+0xa00)+d(0));r('e9','tis_return')
    L('tis_refuse');h('b801000000')
    L('tis_return');h('415c 5f 5e 5b 9d c3')
    L('wire_read');a.raw.extend(READ)
    L('wire_extend');a.raw.extend(EXTEND)
