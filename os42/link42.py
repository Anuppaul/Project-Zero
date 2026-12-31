"""Native DBES service. Run after the authenticated manager dispatch at the SMP join."""
from abi42 import *
import pe42,verify42
def emit(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='db_refuse'):j('0f'+c,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def ck():h('85c0');br('85')
    def put(off,num):h('c785'+d(off)+d(num))
    def stage(n):put(16,n)
    def cp(x,y):h('498db7'+d(x)+'498dbf'+d(y)+'6a0459 f348a5')
    def same(x,y):h('498db7'+d(x)+'498dbf'+d(y)+'6a0459 f348a7');br('85')
    def sha(src,count,out):
        h('498d8f'+d(src)+'ba'+d(count)+'4d8d87'+d(out));call('n_sha256')
    def clean():h('498dbf'+d(OUT)+'31c0 b9'+d(BANK//8)+'f348ab')
    def io(op,new=False):
        h('8b451c')
        if new:h('83f001')
        h('ba'+d(op));call('disk42_bank');ck()
    # Route 17 preview, 18 install and 19 discard only from the launcher.
    L('db_request')
    h('83bd8000000001');br('85','ui_denied')
    h('4983bf'+d(REG+8)+'01');br('85','ui_denied')
    h('4983bf'+d(PENDING)+'00');br('85','ui_empty')
    h('8b85d8000000 83e808 83f80b');br('87','ui_invalid')
    h('8b95080e0000 498997'+d(PENDING+8)+'498987'+d(PENDING));go('ui_success')
    L('db_step')
    h('498daf'+d(B)+'837d100e');br('83','db_refuse')
    h('4983bf'+d(PENDING)+'0b');br('84','db_cancel')
    stage(1)
    # Resolve requested identity in the live signed catalog. Version, mask
    # and grant changes between the two key presses invalidate the preview.
    h('418b87'+d(PENDING+8)+'85c0');br('84')
    h('498db7'+d(CAT+3072)+'6a2059')
    L('db_find');h('3906');br('84','db_found')
    h('4883c620 ffc9');br('85','db_find');go('db_refuse')
    L('db_found')
    h('837e1001');br('85')
    h('f7460808000000');br('84')
    h('8b560c ffca 83fa07');br('87')
    h('490fa397'+d(CAT+536));br('82')
    h('498b97'+d(CAT+8)+'4983bf'+d(PENDING)+'09');br('84','db_new')
    h('837d0001');br('85')
    h('394504');br('85')
    h('48395508');br('85')
    # Before any disk operation verify the pending bytes against the
    # saved SHA-256. A second independent build must match before writing.
    stage(2);sha(OUT,BANK,B+160);same(B+160,B+128);go('db_source')
    L('db_new');h('894504 48895508')
    L('db_source');put(0,0)
    stage(3);call('disk42_probe');ck()
    stage(4);call('db_nv_read');ck()
    cp(NV+16,B+32)
    j('4c8d25','db_plan');h('418b442408 83e001 89451c')
    stage(5);io(0)
    # Bind active disk, TPM and executing immutable sections. No disk bytes
    # from this read are used as source instructions for the next generation.
    stage(6);j('4c8d25','db_plan')
    h('498db7'+d(OUT)+'48b8'+TAG.hex()+'483906');br('85')
    h('488b4608 493b442408');br('85')
    cp(OUT+32,B+192);sha(OUT,BANK,B+224);sha(B+192,64,B+160);same(B+160,B+32)
    j('488d35','entry');h('498dbf'+d(OUT+1536)+'418b4c2410 c1e903 f348a7');br('85')
    h('418b4c2414 f3a6');br('85')
    stage(7);call('db_link');ck();call('db_verify');ck()
    stage(8);sha(OUT,BANK,B+64);sha(B+32,64,B+96)
    h('4983bf'+d(PENDING)+'0a');br('84','db_install')
    cp(B+64,B+128);put(0,1);go('db_ok')
    L('db_install')
    same(B+64,B+128)
    # Write one inactive bank, flush, compare every byte. The only
    # publication point is TPM NV_Extend. An uncertain result is terminal.
    stage(9);io(1,True)
    stage(10);io(2,True)
    stage(11);call('db_nv_read');ck();same(NV+16,B+32)
    stage(12);sha(OUT,BANK,B+160);same(B+160,B+64)
    stage(14);L('db_before_extend');call('db_nv_extend');ck()
    L('db_after_extend');stage(15);call('db_nv_read');ck();same(NV+16,B+96)
    stage(16);L('db_reboot')
    h('0faef0 fa 66baf90c b002 ee b006 ee f4 ebfd')
    L('db_cancel');put(0,0);put(16,0);clean()
    L('db_ok');h('31c0');go('step_result')
    L('db_refuse');put(0,0);clean();h('48c7c0fbffffff');go('step_result')
    # A separate, provisioned OS-build index. The R33-F registry retains
    # its own identity and its own digest. Reuse its exact TIS transport.
    for op,pkt,count in [('read',READ,53),('extend',EXTEND,19)]:
        L('db_nv_'+op);h('9c fa 53 56 57 4154 fc 41bc'+d(count))
        j('488d35','db_wire_'+op);h('498dbf'+d(NV)+'b9'+d(len(pkt))+'f3a4')
        if op=='extend':h('488d7540 6a0459 f348a5')
        h('498db7'+d(NV)+'ba'+d(35 if op=='read' else 65));go('tis_submit')
        L('db_wire_'+op);a.raw.extend(pkt)
    pe42.emit(a)
    verify42.emit(a)
