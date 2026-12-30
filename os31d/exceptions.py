"""R31-D exception probes and IST entry gates; literal x86-64 bytes only."""
import struct

DIAG = 0x134000
IST1_TOP = 0x13f000
IST2_TOP = 0x144000
IST3_TOP = 0x149000
ERROR_CODE = (8, 10, 11, 12, 13, 14, 17, 21, 29, 30)


def emit(a,user=False):
    h, L, j = a.h, a.l, a.r
    def d(n): return struct.pack('<I', n).hex()
    def bad(cc='85'): j('0f'+cc,'exception_terminal')
    def probe_bad(cc='85'): j('0f'+cc,'panic')
    def read_frame(off): h('488b47'+f'{off:02x}')
    def rd(off):
        h(('488b42'+f'{off:02x}') if off<128 else ('488b82'+d(off)))
    def wr(off):
        h(('488942'+f'{off:02x}') if off<128 else ('488982'+d(off)))

    # Normalize all 32 architectural exceptions to:
    # vector,error,RIP,CS,RFLAGS,old RSP,old SS (7 qwords).
    # In IA-32e mode an IST switch always has the full old RSP/SS frame.
    for n in range(32):
        L('exc_'+str(n))
        if n not in ERROR_CODE:
            h('6a00')
        h('6a'+f'{n:02x}')
        j('e9','exception_common')
    L('unexpected_vector')
    h('6a00 68ff000000')
    j('e9','exception_common')

    L('exception_common')
    if user:
        # NMI/DF retain the kernel path. Other CPL3 exceptions go to task_fault.
        h('48833c2402');j('0f84','exception_kernel')
        h('48833c2408');j('0f84','exception_kernel')
        h('f644241803');j('0f85','task_fault')
        L('exception_kernel')
    # Save every GPR touched by the normal and NMI paths.
    h('50 51 52 57 4157 488d7c2428')
    # Derive R15 without relying on the interrupted code's register state.
    j('4c8d3d','report')
    h('498d97'+d(DIAG))
    h('48833f02')
    j('0f84','exception_nmi')

    # Last-event diagnostic, including true interrupted RIP, CR2, old RSP
    # and address of the normalized frame on the IST stack.
    for frame_off,diag_off in ((0,80),(8,88),(16,104),(40,112),
                              (24,128),(48,136),(32,144)):
        read_frame(frame_off); wr(diag_off)
    h('0f20d0'); wr(96)
    h('48897a78')

    # DF and every unarmed/unexpected error use the terminal path.
    h('48833f08'); j('0f84','exception_terminal')
    h('48837a2800'); bad('84')
    # Controlled events require matching vector,error,RIP,old RSP.
    for fo,do in ((0,8),(8,16),(16,24),(40,48)):
        read_frame(fo); h('483b42'+f'{do:02x}'); bad()
    h('48833f0e'); j('0f85','exception_no_cr2_check')
    h('0f20d0 483b4220'); bad()
    L('exception_no_cr2_check')
    # Exact IST1 frame location, not the interrupted ordinary stack.
    h('498d87'+d(IST1_TOP-56)+' 4839c7'); bad()
    h('48837f1808'); bad()
    h('48837f3010'); bad()
    h('48f7472000060000'); bad()
    h('488b4a38 4883f905'); bad('83')
    h('486bc948 488d8c0a00020000')
    # Record validated controlled exception in order, 72-byte entries.
    for n in range(9):
        rd(80+n*8)
        h('488941'+f'{n*8:02x}')
    # A one-shot continuation is consumed before IRETQ. No recovery on a
    # mismatch or reentry; the previous continuation cannot be reused.
    rd(40); h('48894710 48c7422800000000 48ff4238')
    j('e9','exception_return')

    L('exception_nmi')
    # An NMI is asynchronous and must not disturb a pending controlled
    # recovery or overwrite its last-event record. Dedicated IST3.
    h('48837f0800'); bad()
    h('498d87'+d(IST3_TOP-56)+' 4839c7'); bad()
    if user:
        h('48837f1833');j('0f85','exception_nmi_kernel')
        h('48837f302b');bad();j('e9','exception_nmi_ss_ok')
        L('exception_nmi_kernel')
    h('48837f1808'); bad()
    h('48837f3000'); j('0f84','exception_nmi_ss_ok')
    h('48837f3010'); bad()
    L('exception_nmi_ss_ok')
    h('4889f8'); wr(152)
    for frame_off,diag_off in ((40,160),(16,168),(24,176),(32,184),(48,192)):
        read_frame(frame_off); wr(diag_off)
    h('48ff4240')
    L('exception_return')
    h('415f 5f 5a 59 58 4883c410 48cf')

    L('exception_terminal')
    # NMI invariant failures reach here as well. Capture the terminal
    # frame independently so it remains inspectable regardless of origin.
    for frame_off,diag_off in ((0,80),(8,88),(16,104),(40,112),
                              (24,128),(48,136),(32,144)):
        read_frame(frame_off); wr(diag_off)
    h('0f20d0'); wr(96); h('48897a78 48ff4248 48c7422800000000')
    j('e9','panic')

    L('exception_probe')
    # SysV private call with R15=report. Only volatile RAX/RCX/RDX/R8 are
    # used. Every test arms one known continuation and matches the saved
    # hardware frame, including exact caller RSP.
    h('4d8d87'+d(DIAG))
    h('48b8'+b'PZEXC004'.hex()+' 498900')
    h('4983782800'); probe_bad()
    h('4983783800'); probe_bad()
    h('4983784800'); probe_bad()
    def arm(name, vector, saved_rip, op, setup='', cr2=False):
        h('49c74008'+d(vector)+' 49c7401000000000')
        j('488d05',saved_rip)
        h('49894018')
        if cr2:
            h('498d8700200100 49894020')
        else:
            h('49c7402000000000')
        j('488d05','exc_probe_resume_'+name)
        h('49894028 49896030')
        if setup: h(setup)
        L('exc_probe_'+name)
        h(op)
        if name=='bp': L('exc_probe_bp_post')
        j('e9','panic')
        L('exc_probe_resume_'+name)
        h('4983782800'); probe_bad()
    arm('de',0,'exc_probe_de','f7f2',setup='31c0 31d2')
    h('4983783801'); probe_bad()
    arm('bp',3,'exc_probe_bp_post','cc')
    h('4983783802'); probe_bad()
    arm('ud',6,'exc_probe_ud','0f0b')
    h('4983783803'); probe_bad()
    arm('gp',13,'exc_probe_gp','488b00',setup='48b80000000000800000')
    h('4983783804'); probe_bad()
    arm('pf',14,'exc_probe_pf','488b00',setup='498d8700200100',cr2=True)
    h('4983783805'); probe_bad()
    h('31c0 c3')
