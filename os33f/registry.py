"""Literal x86-64 catalog transactions, signed key policy, import and admission."""
from registry_abi import *
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os31n'))
import crypto,anchor,hashlib

def emit(a,modulus):
    assert len(modulus)==256 and modulus[0]&1 and modulus[-1]&128
    h,L,j=a.h,a.l,a.r
    def br(cc,n):j('0f'+cc,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def ck(n):h('4885c0');br('85',n)
    def setv(off,n):h('49c787'+d(off)+d(n))
    def load(off):h('498b87'+d(off))
    def save(off):h('498987'+d(off))
    def cmp(off,n,cc='85',target='panic'):
        h('4983bf'+d(off)+f'{n&255:02x}');br(cc,target)
    def clear(off,n):h('498dbf'+d(off)+'31c0 b9'+d(n//8)+'fc f348ab')
    def copy(src,dst,n):h('498db7'+d(src)+'498dbf'+d(dst)+'b9'+d(n//8)+'fc f348a5')
    def magic(off,v):h('48b8'+v.encode().hex());save(off)
    def match(off,v,target):h('48b8'+v.encode().hex()+'493987'+d(off));br('85',target)
    def push():h('53 55 4154 4155 4156 fc')
    def pop():h('415e415d415c5d5bc3')
    def status(n):h('48c7c0'+d(n))
    def kernel():
        h('0f20d8 498d9700301200 4839d0');br('85','panic');cmp(A+8,0)
    def io(kind,off,n,bad):
        h('b9'+d(n)+'498d97'+d(off));call('cat_'+kind);ck(bad)
    def flush(bad):call('blk_flush');ck(bad)
    def hashat(off,n):h('498db7'+d(off)+'b9'+d(n));call('fs_hash')
    # RAX start LBA, ECX sector count, RDX trusted buffer. ATA uses BUF.
    for kind in ('read','write'):
        L('cat_'+kind);push();h('4989c4 4989d5 4189ce')
        L(kind+'_more')
        if kind=='write':h('4c89ee 498dbf'+d(BUF)+'b940000000 f348a5')
        h('4c89e0');call('blk_'+kind);ck(kind+'_end')
        if kind=='read':h('498db7'+d(BUF)+'4c89ef b940000000 f348a5')
        h('49ffc4 4981c500020000 41ffce');br('85',kind+'_more')
        h('31c0');L(kind+'_end');pop()
    # Search full-width id in EAX (zero selects free). Preserve RAX.
    L('cat_find');h('89c2 4839c2');br('85','cf_none')
    h('498dbf'+d(ROWS)+'31d2')
    L('cf_next');h('3907');br('84','cf_done')
    h('4883c720 ffc2 83fa20');br('82','cf_next')
    L('cf_none');h('31ff')
    L('cf_done');h('c3')
    # Policy in WORK: 256 byte header, 8 immutable modulus positions, signature.
    L('policy_verify');push();match(WORK,'PZKEY004','pv_bad')
    cmp(WORK+8,0,'84','pv_bad');load(WORK+16)
    h('4883f801');br('82','pv_bad');h('4883f808');br('87','pv_bad')
    h('89c1');load(WORK+24);h('48d3e8');ck('pv_bad')
    h('498dbf'+d(WORK+32)+'31c0 b91c000000 f348af');br('85','pv_bad')
    # Validate each modulus and refuse duplicates, including revoked keys.
    h('498daf'+d(WORK+256)+'4531e4')
    L('pv_key');h('f6450001');br('84','pv_bad')
    h('f685ff00000080');br('84','pv_bad')
    h('498d9f'+d(WORK+256))
    L('pv_prior');h('4839eb');br('84','pv_next')
    h('4889de 4889ef b920000000 f348a7');br('84','pv_bad')
    h('4881c300010000');go('pv_prior')
    L('pv_next');h('4881c500010000 49ffc4 4d3ba7'+d(WORK+16));br('82','pv_key')
    h('498d8f'+d(WORK+2304)+'4829e9 4889ef 31c0 f3ae');br('85','pv_bad')
    h('498d8f'+d(WORK)+'ba00090000 4d8d87'+d(WORK+2304));j('4c8d0d','policy_root')
    call('n_verify');pop()
    L('pv_bad');status(-74);pop()
    # Signed package header, fixed virtual layout with variable file sizes.
    L('pkg_verify');push();match(WORK,'PZAPP006','pkg_bad')
    for off,n in [(8,6),(44,0),(48,5),(52,0x4000),(56,256),(60,65536),
                  (64,4),(68,0x14000),(72,65792),(76,4096),
                  (80,6),(84,0x15000),(88,69888),(92,4096)]:
        h('4181bf'+d(WORK+off)+d(n));br('85','pkg_bad')
    for off in (12,24,28):
        h('4183bf'+d(WORK+off)+'00');br('84','pkg_bad')
    h('41f787'+d(WORK+16)+d(~5));br('85','pkg_bad')
    h('418b87'+d(WORK+32)+'413b87'+d(WORK+20));br('83','pkg_bad')
    h('498dbf'+d(WORK+96)+'31c0 b914000000 f348af');br('85','pkg_bad')
    for field,start,capacity in [(20,256,65536),(36,65792,4096),(40,69888,4096)]:
        h('418b87'+d(WORK+field)+'3d'+d(capacity));br('87','pkg_bad')
        h('498dbc07'+d(WORK+start)+'b9'+d(capacity)+'29c1 31c0 f3ae');br('85','pkg_bad')
    h('418b87'+d(WORK+28)+'493b87'+d(POL+16));br('87','pkg_bad')
    h('ffc8 490fa387'+d(POL+24));br('82','pkg_denied')
    h('48c1e008 4d8d8c07'+d(POL+256)+'498d8f'+d(WORK)+'ba'+d(73984)+'4d8d87'+d(WORK+73984))
    call('n_verify');pop()
    L('pkg_bad');status(-74);pop()
    L('pkg_denied');status(-13);pop()
    def sha(src,n,out):
        h('498d8f'+d(src)+'ba'+d(n)+'4d8d87'+d(out));call('n_sha256')
    def equal(src,dst,n,bad):
        h('498db7'+d(src)+'498dbf'+d(dst)+'b9'+d(n//8)+'fc f348a7');br('85',bad)
    def derive():
        copy(TMP+16,PAIR,32);sha(TMP,5120,PAIR+32);sha(PAIR,64,NEXT)
    # Catalog snapshot. An absent seal denotes an uncommitted bank.
    # A present but inconsistent seal closes the registry.
    L('reg_mount');push();kernel();clear(REG,SIZE-REG);magic(REG,'PZCAT006')
    call('nv_read');ck('mount_bad');copy(NV+16,CURRENT,32)
    for bank in range(2):
        skip='scan_done'+str(bank);start=192+bank*16
        h('b8'+d(start));io('read',SEAL,1,'mount_bad')
        h('498dbf'+d(SEAL)+'31c0 b940000000 f348af');br('84',skip)
        match(SEAL,'PZSEAL06','mount_bad')
        hashat(SEAL,24);h('493b87'+d(SEAL+24));br('85','mount_bad')
        h('498dbf'+d(SEAL+32)+'31c0 b93c000000 f348af');br('85','mount_bad')
        h('b8'+d(start+1));io('read',TMP,10,'mount_bad')
        hashat(TMP,5120);h('493b87'+d(SEAL+16));br('85','mount_bad')
        match(TMP,'PZCAT006','mount_bad');load(TMP+8);h('4885c0');br('84','mount_bad')
        h('493b87'+d(SEAL+8));br('85','mount_bad')
        h('89c2 83e201 83fa'+f'{1-bank:02x}');br('85','mount_bad')
        # Only a digest match can select a bank, regardless of generation.
        derive();equal(NEXT,CURRENT,32,skip)
        copy(TMP,CAT,5120);L(skip)
    cmp(CAT+8,0,'85','mount_policy')
    j('488d35','nv_genesis');h('498dbf'+d(CURRENT)+'b904000000 f348a7');br('85','mount_bad')
    go('mount_ok')
    L('mount_policy')
    copy(POL,WORK,2560);call('policy_verify');ck('mount_bad')
    h('498daf'+d(ROWS)+'4531e4')
    L('mount_row');h('8b4500 85c0');br('84','mount_empty')
    call('cat_find');h('4839ef');br('85','mount_bad')
    h('837d0400');br('84','mount_bad')
    h('837d1401');br('87','mount_bad')
    h('837d1002');br('84','mount_next')
    h('837d1001');br('85','mount_bad')
    h('8b450c 85c0');br('84','mount_bad')
    h('493b87'+d(POL+16));br('87','mount_bad')
    go('mount_next')
    L('mount_empty');h('4889ef b904000000 31c0 f348af');br('85','mount_bad')
    L('mount_next');h('4883c520 41ffc4 4183fc20');br('82','mount_row')
    L('mount_ok');setv(REG+8,1);h('31c0');pop()
    L('mount_bad');setv(REG+8,2);h('31c0');pop()
    # Single writer. TMP holds candidate. Flush data before the seal.
    L('cat_commit');push();load(CAT+8);h('48ffc0');br('84','commit_fail')
    save(TMP+8);magic(TMP,'PZCAT006');copy(CURRENT,TMP+16,32)
    load(CAT+8);h('83e001 c1e004 05c0000000 4989c4')
    clear(SEAL,512);h('4c89e0');io('write',SEAL,1,'commit_fail');flush('commit_fail')
    L('cat_invalidated');h('498d442401');io('write',TMP,10,'commit_fail');flush('commit_fail')
    L('cat_body_flushed');magic(SEAL,'PZSEAL06');load(TMP+8);save(SEAL+8)
    hashat(TMP,5120);save(SEAL+16);hashat(SEAL,24);save(SEAL+24)
    h('4c89e0');io('write',SEAL,1,'commit_fail');L('cat_seal_written');flush('commit_fail')
    # Read back every byte before extending. Never retry an uncertain extend.
    h('4c89e0');io('read',WORK,11,'commit_fail')
    equal(SEAL,WORK,512,'commit_fail');equal(TMP,WORK+512,5120,'commit_fail')
    call('nv_read');ck('commit_fail');equal(NV+16,CURRENT,32,'commit_fail')
    derive();L('before_extend');call('nv_extend');ck('commit_fail');L('after_extend')
    call('nv_read');ck('commit_fail');equal(NV+16,NEXT,32,'commit_fail')
    copy(NEXT,CURRENT,32)
    L('cat_committed');copy(TMP,CAT,5120);h('31c0');pop()
    L('commit_fail');setv(REG+8,2);status(-5);pop()
    # Named PZFS extent descriptor. No caller pointers or writable source.
    L('reg_step');push();cmp(PENDING,0,'84','step_idle');kernel()
    cmp(R+256,1);cmp(cap(16)+32,1);cmp(REG+8,1,'85','step_io')
    copy(CAT,TMP,5120);cmp(PENDING,2,'84','step_remove')
    load(PENDING+8);save(REQ);h('bb01000000 b908000000');call('fs_lookup')
    h('4883f802');br('8c','step_missing');h('4883f808');br('87','step_missing')
    call('fs_read');h('4883f820');br('85','step_bad')
    match(OUT,'PZSRC006','step_bad')
    load(OUT+8);h('483d80250000');br('82','step_bad')
    cmp(PENDING,3,'84','step_policy')
    h('4981bf'+d(OUT+16)+d(145));br('85','step_bad');h('483d'+d(16384-145));br('87','step_bad')
    io('read',WORK,145,'step_io');call('pkg_verify');ck('step_result')
    h('418b87'+d(WORK+28)+'493b87'+d(POL+16));br('85','step_denied')
    h('418b87'+d(WORK+12)+'493b87'+d(OUT+24));br('85','step_bad')
    for i in range(2,N):
        h('493b87'+d(pool(i)));br('84','step_denied')
    call('cat_find');h('4885ff');br('85','step_existing')
    h('31c0');call('cat_find');h('4885ff');br('84','step_full')
    go('step_selected')
    L('step_existing');h('418b87'+d(WORK+24)+'3b4704');br('86','step_stale')
    L('step_selected');h('488daf00200000 4189d4')
    # Candidate row in TMP. Toggle data bank on each successful install.
    h('837d0000');br('84','step_first');h('83751401')
    L('step_first')
    for dest,src in [(0,12),(4,24),(8,16),(12,28),(24,20),(28,32)]:
        h('418b87'+d(WORK+src)+'8945'+f'{dest:02x}')
    h('c7451001000000 4569e422010000 69451491000000 4401e0 0500010000 4989c4')
    io('write',WORK,145,'step_io');flush('step_io');L('pkg_flushed')
    # Verify all bytes from the target before making it reachable.
    sha(WORK,74240,DIGEST)
    h('498db7'+d(DIGEST)+'488dbd00040000 b904000000 f348a5')
    h('4c89e0');io('read',WORK,145,'step_io')
    sha(WORK,74240,PAIR);equal(DIGEST,PAIR,32,'step_io')
    call('pkg_verify');ck('step_io');go('step_commit')
    L('step_remove');load(PENDING+8)
    for i in range(2,N):
        h('493b87'+d(pool(i)));br('84','step_denied')
    call('cat_find');h('4885ff');br('84','step_missing')
    h('837f1001');br('85','step_missing')
    h('4881c700200000 31c0 48894708 48894718 c7471002000000');go('step_commit')
    L('step_policy');cmp(OUT+16,5,'85','step_bad')
    h('483d'+d(16384-5));br('87','step_bad')
    io('read',WORK,5,'step_io');call('policy_verify');ck('step_result')
    load(POL+8);h('48ffc0 493b87'+d(WORK+8));br('85','step_stale')
    h('493b87'+d(OUT+24));br('85','step_bad')
    load(POL+16);h('493b87'+d(WORK+16));br('87','step_denied')
    h('48c1e005 4889c1 498db7'+d(POL+256)+'498dbf'+d(WORK+256)+'31c0 f348a7');br('85','step_denied')
    load(WORK+24);h('48f7d0 498587'+d(POL+24));br('85','step_denied')
    copy(WORK,TMP+512,2560)
    L('step_commit');call('cat_commit');ck('step_io')
    # Revoke before the next user slice. The usual retirement path scrubs
    # running slots. Cancel outstanding fault/restart choices as well.
    for i in range(2,N):
        done='key_done'+str(i);inactive='key_cancel'+str(i)
        load(pool(i));h('4885c0');br('84',done)
        call('cat_find');h('4885ff');br('84','panic')
        h('8b570c ffca 490fa397'+d(POL+24));br('83',done)
        cmp(R+i*256,1,'85',inactive);setv(R+i*256,3);go(done)
        L(inactive);setv(pool(i),0);setv(pool(i)+8,0);L(done)
    h('31c0');go('step_result')
    L('step_io');setv(REG+8,2)
    for i in range(2,N):
        cmp(R+i*256,1,'85','io_cancel'+str(i));setv(R+i*256,3);go('io_next'+str(i))
        L('io_cancel'+str(i));setv(pool(i),0);setv(pool(i)+8,0);L('io_next'+str(i))
    status(-5);go('step_result')
    for name,n in [('bad',-74),('missing',-2),('denied',-13),('stale',-116),('full',-28)]:
        L('step_'+name);status(n);go('step_result')
    L('step_result');save(PENDING+16);save(R+256+0x50);setv(PENDING,0);setv(PENDING+8,0)
    h('49ff87'+d(PENDING+24));clear(WORK,0x13000)
    L('step_idle');h('31c0');pop()
    # Reload from the selected catalog extent, revalidate and cross-check
    # every loader-visible row field before returning a supervisor pointer.
    L('reg_admit');push();h('4889c3');kernel();h('4889d8')
    cmp(REG+8,1,'85','admit_bad');call('cat_find');h('4885ff');br('84','admit_bad')
    h('837f1001');br('85','admit_bad')
    h('4889fd 69d222010000 69451491000000 01d0 0500010000');io('read',WORK,145,'admit_bad')
    sha(WORK,74240,DIGEST)
    h('498db7'+d(DIGEST)+'488dbd00040000 b904000000 f348a7');br('85','admit_bad')
    call('pkg_verify');ck('admit_bad')
    for dest,src in [(0,12),(4,24),(8,16),(12,28),(24,20),(28,32)]:
        h('418b87'+d(WORK+src)+'3b45'+f'{dest:02x}');br('85','admit_bad')
    h('498d87'+d(WORK));pop()
    L('admit_bad');h('31c0');pop()
    anchor.emit(a)
    seed=hashlib.sha256(b'R33F'+modulus).digest()
    L('nv_genesis');a.raw.extend(hashlib.sha256(bytes(32)+seed).digest())
    crypto.emit(a);L('policy_root');a.raw.extend(modulus)
