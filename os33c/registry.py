"""R33-C: literal x86-64 transactional persistent package registry.
Native storage uses isolated dual banks per admitted identity. Python is layout.
"""
from pathlib import Path
import sys
from registry_abi import *
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'os31n'))
import crypto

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
    def inc(off):h('498387'+d(off)+'01');br('82','panic')
    def cmp(off,n,cc='85',target='panic'):
        h('4983bf'+d(off)+f'{n&255:02x}');br(cc,target)
    def clear(off,n):h('498dbf'+d(off)+'31c0 b9'+d(n//8)+'fc f348ab')
    def copy(src,dst,n):h('498db7'+d(src)+'498dbf'+d(dst)+'b9'+d(n//8)+'fc f348a5')
    def magic(off,v):h('48b8'+v.hex());save(off)
    def match(off,v,target):h('48b8'+v.hex()+'493987'+d(off));br('85',target)
    def push():h('53 55 4154 4155 4156') # five pushes; call-aligned
    def pop():h('415e415d415c5d5bc3')
    def status(n):h('48c7c0'+d(n))
    def kernel():
        h('0f20d8 498d9700301200 4839d0');br('85','panic');cmp(A+8,0)
    # RCX body, EDX identity. 0 installed, 1 canonical tombstone, -74 invalid.
    L('reg_validate')
    h('53 55 56 57 4154 4883ec20 4889ce 89d3 fc')
    h('48b8'+b'PZAPP003'.hex()+'483906');br('84','rv_installed')
    h('48b8'+b'PZDEAD03'.hex()+'483906');br('85','rv_bad');h('bd01000000');go('rv_common')
    L('rv_installed');h('31ed')
    L('rv_common')
    h('837e0803');br('85','rv_bad');h('395e0c');br('85','rv_bad')
    h('837e1c00');br('85','rv_bad')
    h('81fb01100000');br('85','rv_id_b')
    h('837e1802');br('82','rv_bad');h('f74610faffffff');br('85','rv_bad');go('rv_kind')
    L('rv_id_b');h('81fb02100000');br('85','rv_bad')
    h('837e1803');br('82','rv_bad');h('f74610feffffff');br('85','rv_bad')
    L('rv_kind');h('85ed');br('84','rv_code')
    h('48837e1000');br('85','rv_bad') # rights and code length zero
    h('488d7e20 b9'+d(BODY-32)+'31c0 f3ae');br('85','rv_bad')
    h('b801000000');go('rv_ret')
    L('rv_code')
    h('8b4614 83f801');br('82','rv_bad');h('3d00100000');br('87','rv_bad')
    h('488d7c0620 b900100000 29c1 31c0 f3ae');br('85','rv_bad')
    h('488dbe20110000 b9e0000000 31c0 f3ae');br('85','rv_bad')
    h('4889f1 ba'+d(MESSAGE)+'4c8d8620100000');j('4c8d0d','registry_modulus');call('n_verify');go('rv_ret')
    L('rv_bad');status(-74)
    L('rv_ret');h('4883c420 415c5f5e5d5bc3')
    # Mounted registry retains a private active copy per identity. Each scan
    # reads a full bank and validates seal, extent, body and RSA before publish.
    L('reg_mount');push();kernel();cmp(REG,0)
    clear(REG,SIZE-REG);magic(REG,b'PZREG001')
    for i in range(2):
        for bank in range(2):call('reg_scan_'+str(i)+str(bank));ck('reg_mount_io')
        row=registry(i);cmp(row,0,'85','reg_mount_next'+str(i))
        cmp(row+56,0,'84','reg_mount_next'+str(i));setv(row+32,3)
        L('reg_mount_next'+str(i))
    setv(REG+8,1);h('31c0');pop()
    L('reg_mount_io');setv(REG+8,2);status(-5);pop()
    for i in range(2):
        row=registry(i);ident=0x1001+i;active=ACTIVE[i]
        for bank in range(2):
            name='reg_scan_'+str(i)+str(bank);lba=64+i*32+bank*16
            L(name);push();clear(WORK,8192);clear(SEAL,512)
            for n in range(10):
                h('b8'+d(lba+n));call('blk_read');ck(name+'_io')
                copy(BUF,SEAL if n==0 else WORK+(n-1)*512,512)
            h('498dbf'+d(SEAL)+'b940000000 31c0 f348af');br('85',name+'_nonblank')
            h('498dbf'+d(WORK)+'b9'+d(BODY//8)+'31c0 f348af');br('84',name+'_done')
            L(name+'_nonblank')
            match(SEAL,b'PZREGC01',name+'_dirty')
            h('4d8ba7'+d(SEAL+8)+'4d85e4');br('84',name+'_dirty')
            h('4c89e0 48f7d0 493987'+d(SEAL+24));br('85',name+'_dirty')
            load(SEAL+16);h('48f7d0 493987'+d(SEAL+32));br('85',name+'_dirty')
            cmp(SEAL+40,bank,'85',name+'_dirty')
            h('4981bf'+d(SEAL+48)+d(ident));br('85',name+'_dirty')
            h('4c89e0 48ffc8 83e001 83f8'+f'{bank:02x}');br('85',name+'_dirty')
            h('498db7'+d(SEAL)+'b938000000');call('fs_hash');h('493b87'+d(SEAL+56));br('85',name+'_dirty')
            h('498dbf'+d(SEAL+64)+'b938000000 31c0 f348af');br('85',name+'_dirty')
            h('498db7'+d(WORK)+'b9'+d(BODY));call('fs_hash');h('493b87'+d(SEAL+16));br('85',name+'_dirty')
            h('498d8f'+d(WORK)+'ba'+d(ident));call('reg_validate');h('4883f801');br('87',name+'_dirty')
            h('488d5801') # RBX state 1/2
            h('49838f'+d(row+48)+f'{1<<bank:02x}')
            cmp(row,0,'84',name+'_publish')
            load(row);h('4c39e0');br('82',name+'_newer')
            # Incoming older valid bank. Require adjacent sequence and
            # monotone version; equal version only installed -> tombstone.
            h('498d542401 4839d0');br('85',name+'_conflict') # RDX=R12+1
            h('418b87'+d(WORK+24)+'493b87'+d(row+8));br('87',name+'_conflict');br('82',name+'_done')
            cmp(row+32,2,'85',name+'_conflict');h('4883fb01');br('85',name+'_conflict');go(name+'_done')
            L(name+'_newer');h('48ffc0 4c39e0');br('85',name+'_conflict')
            h('418b87'+d(WORK+24)+'493b87'+d(row+8));br('82',name+'_conflict');br('87',name+'_publish')
            cmp(row+32,1,'85',name+'_conflict');h('4883fb02');br('85',name+'_conflict')
            L(name+'_publish');h('41bd'+d(bank));call('reg_publish_'+str(i));go(name+'_done')
            L(name+'_conflict');setv(row+32,3);clear(active,8192);go(name+'_done')
            L(name+'_dirty');h('49838f'+d(row+56)+f'{1<<bank:02x}')
            L(name+'_done');h('31c0');pop()
            L(name+'_io');status(-5);pop()
        # R12 generation, R13 bank, RBX type; input verified WORK.
        L('reg_publish_'+str(i));clear(active,8192);copy(WORK,active,BODY)
        h('4d89a7'+d(row)+'4d89af'+d(row+40)+'49899f'+d(row+32))
        for off,field in ((8,24),(16,16),(24,20)):
            h('418b87'+d(WORK+field));save(row+off)
        h('31c0 c3')
        # Manager's immutable stage is separate from committed banks.
        L('reg_install_'+str(i));push();cmp(row+32,3,'84','ri_denied'+str(i));clear(WORK,8192)
        for n in range(9):
            h('b8'+d(128+i*16+n));call('blk_read');ck('ri_io'+str(i))
            copy(BUF,WORK+n*512,512)
        h('498d8f'+d(WORK)+'ba'+d(ident));call('reg_validate');ck('ri_bad'+str(i))
        h('418b87'+d(WORK+24)+'493b87'+d(row+8));br('86','ri_stale'+str(i))
        h('bb01000000');go('reg_mutate_'+str(i))
        L('reg_uninstall_'+str(i));push();cmp(row+32,1,'85','ri_missing'+str(i))
        clear(WORK,8192);magic(WORK,b'PZDEAD03')
        h('41c787'+d(WORK+8)+d(3)+'41c787'+d(WORK+12)+d(ident))
        load(row+8);h('418987'+d(WORK+24));h('bb02000000')
        L('reg_mutate_'+str(i))
        h('4d8ba7'+d(row)+'4983fcff');br('84','ri_denied'+str(i))
        h('4d89e5 4183e501 49ffc4 4d89ee 49c1e604 4983c6'+f'{64+i*32:02x}') # R14 target LBA
        # Invalidate, flush, write body, flush, write seal, flush, publish.
        clear(BUF,512);h('4c89f0');call('blk_write');ck('ri_io'+str(i))
        call('blk_flush');ck('ri_io'+str(i))
        L('reg_invalidated_'+str(i))
        for n in range(9):
            copy(WORK+n*512,BUF,512);h('4c89f0 4883c0'+f'{n+1:02x}');call('blk_write');ck('ri_io'+str(i))
            if n==0:L('reg_body_first_'+str(i))
        call('blk_flush');ck('ri_io'+str(i));L('reg_body_flushed_'+str(i))
        clear(BUF,512);magic(BUF,b'PZREGC01')
        h('4d89a7'+d(BUF+8)+'4c89e0 48f7d0');save(BUF+24)
        h('498db7'+d(WORK)+'b9'+d(BODY));call('fs_hash');save(BUF+16);h('48f7d0');save(BUF+32)
        h('4d89af'+d(BUF+40));setv(BUF+48,ident)
        h('498db7'+d(BUF)+'b938000000');call('fs_hash');save(BUF+56)
        h('4c89f0');call('blk_write');ck('ri_io'+str(i));L('reg_commit_written_'+str(i))
        call('blk_flush');ck('ri_io'+str(i));L('reg_committed_'+str(i))
        call('reg_publish_'+str(i));h('4d0fabaf'+d(row+48)+'4d0fb3af'+d(row+56))
        h('4883fb01');br('85','ri_uninstalled'+str(i));inc(row+64);go('ri_success'+str(i))
        L('ri_uninstalled'+str(i));inc(row+72)
        L('ri_success'+str(i));h('31c0');go('ri_result'+str(i))
        L('ri_bad'+str(i));status(-74);go('ri_result'+str(i))
        L('ri_stale'+str(i));status(-116);go('ri_result'+str(i))
        L('ri_denied'+str(i));status(-13);go('ri_result'+str(i))
        L('ri_missing'+str(i));status(-2);go('ri_result'+str(i))
        L('ri_io'+str(i));setv(row+32,3);setv(REG+8,2);status(-5)
        L('ri_result'+str(i));save(row+80);h('4889c5');clear(WORK,8192);h('4889e8');pop()
    # Authenticated queue drained only after app_slice restores kernel CR3.
    L('reg_step');push();cmp(PENDING,0,'84','reg_step_idle');kernel()
    cmp(R+256,1);cmp(cap(4)+32,1)
    load(PENDING+8);h('483d01100000');br('84','reg_step0');h('483d02100000');br('85','panic');go('reg_step1')
    for i in range(2):
        L('reg_step'+str(i));cmp(REG+8,1,'85','reg_step_closed')
        cmp(PENDING,1,'84','reg_step_install'+str(i));cmp(PENDING,2)
        call('reg_uninstall_'+str(i));go('reg_step_result')
        L('reg_step_install'+str(i));call('reg_install_'+str(i));go('reg_step_result')
    L('reg_step_closed');status(-5)
    L('reg_step_result');save(PENDING+16);save(R+256+0x50);setv(PENDING,0);setv(PENDING+8,0);inc(PENDING+24)
    L('reg_step_idle');h('31c0');pop()
    # RAX identity. Return authenticated active record pointer or zero.
    L('reg_admit');push();h('4889c3');kernel();h('4889d8')
    cmp(REG+8,1,'85','reg_admit_fail')
    h('483d01100000');br('84','reg_admit0');h('483d02100000');br('85','reg_admit_fail')
    go('reg_admit1')
    for i in range(2):
        row=registry(i);active=ACTIVE[i];ident=0x1001+i
        L('reg_admit'+str(i));cmp(row+32,1,'85','reg_admit_fail')
        h('498d8f'+d(active)+'ba'+d(ident));call('reg_validate');ck('reg_admit_fail')
        for off,field in ((8,24),(16,16),(24,20)):
            h('418b87'+d(active+field)+'493b87'+d(row+off));br('85','reg_admit_fail')
        h('498d87'+d(active));pop()
    L('reg_admit_fail');h('31c0');pop()
    crypto.emit(a);L('registry_modulus');a.raw.extend(modulus)
