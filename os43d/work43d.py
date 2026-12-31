"""Secondary-master ATA waits for the PC and Q35 work disks."""
import native43c as base
block=base.prior.abi.f.registry_block
original=block.emit
d=base.d

def admission(a,q35):
    # IF already clear in blk_init. Preserve PCI configuration address and
    # require the expected PIIX4 or ICH9 function, decode and PMBA.
    h,j=a.h,a.r
    h('66baf80c ed 89c1')
    bdf=0x8000f800 if q35 else 0x80000b00
    probes=(((0,'3d86801829'),(0x44,'a880'),(0x40,'2580ffffff 3d00060000')) if q35 else
            ((0,'3d86801371'),(0x80,'a801'),(0x40,'25feffffff 3d00b00000')))
    for reg,check in probes:
        h('b8'+d(bdf+reg)+' 66baf80c ef 66bafc0c ed '+check)
        j('0f84' if reg in (0x44,0x80) else '0f85','work_no_clock')
    h('89c8 66baf80c ef')
    j('e9','work_clock_ready')
    a.l('work_no_clock')
    h('89c8 66baf80c ef')
    j('e9','blk_no_device')
    a.l('work_clock_ready')

def wait(a,q35):
    timer='66ba0806' if q35 else '66ba08b0'
    h,L,j=a.h,a.l,a.r
    # R9/R10 carry LBA and direction across the wait. No shared scratch
    # space. Sample elapsed time every 256 misses, retaining the old ABI.
    h('4151 4152 4153 4531d2 4531db 31c9')
    h(timer+' ed 25ffffff00 4189c1 66ba7603')
    L('ata_wait_loop')
    h('ec 0fb6c0 49ff87'+d(block.C+block.POLLS)+' 498987'+d(block.C+block.STATUS))
    h('84c0');j('0f84','work_absent')
    h('3cff');j('0f84','work_absent')
    h('a880');j('0f85','ata_wait_next')
    h('a821');j('0f85','work_error')
    h('2448 3440 4438c0');j('0f84','ata_wait_ok')
    L('ata_wait_next')
    h('f390 ffc1 84c9');j('0f85','ata_wait_loop')
    h(timer+' ed 25ffffff00 66ba7603 4439c8')
    j('0f84','work_stalled')
    h('4189c3 4429c8 4589d9 4531db 25ffffff00 4101c2')
    h('4181fa'+d(base.BUDGET));j('0f82','ata_wait_loop')
    L('work_timeout')
    h('415b 415a 4159 48c7c092ffffff c3')
    L('work_stalled')
    h('41ffc3 4181fb00400000');j('0f82','ata_wait_loop')
    j('e9','work_timeout')
    for label,target in [('work_absent','ata_absent'),('work_error','ata_error')]:
        L(label);h('415b 415a 4159');j('e9',target)
    L('ata_wait_ok')
    h('415b 415a 4159 31c0 c3')

def emit(a,q35=False):
    class Port:
        replacing=False
        def l(self,name):
            if name=='ata_final_status':
                self.replacing=False
                a.l('ata_absent');a.h('48c7c0edffffff c3')
                a.l('ata_error');a.h('48c7c0fbffffff c3')
            if self.replacing:return
            a.l(name)
            if name=='blk_ident_admitted':admission(a,q35)
            if name=='ata_wait':
                wait(a,q35)
                self.replacing=True
        def h(self,s):
            if not self.replacing:a.h(s)
        def r(self,op,target):
            if not self.replacing:a.r(op,target)
    original(Port())
