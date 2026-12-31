"""USB HID reports to the resident's focus router. No client pointers."""
from registry_abi import d
from scene36 import LIVE,MAIL,STATE
def emit(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(cc,n):j('0f'+cc,n)
    def go(n):j('e9',n)
    L('keyboard38')
    h('418b7520 807e0100');br('85','hid_done')
    h('6a025b')
    L('rollover38');h('0fb6041e ffc8 83f803');br('82','hid_done')
    h('ffc3 83fb08');br('82','rollover38')
    h('6a025b')
    L('check_usage')
    h('0fb6041e 83f804');br('82','usage_skip')
    h('83f852');br('87','usage_skip')
    h('498d7d3a 6a0659 f2ae');br('84','usage_skip')
    j('488d15','usage38');h('0fb70442 85c0');br('84','usage_skip')
    h('ff4554 f60622');br('84','normal_usage')
    h('83f839');br('87','normal_usage')
    h('83f801');br('84','normal_usage')
    h('50 6a3d58');call('deliver38');h('58');call('deliver38');h('6a3d58')
    L('normal_usage');call('deliver38')
    L('usage_skip');h('ffc3 83fb08');br('82','check_usage')
    h('488b06 49894538 c3')
    L('deliver38')
    # Leave the PS/2 mailbox intact. The common GUI route handles modal
    # capture, queue limits, focus, F12 and application isolation.
    h('53 56 57 498d9f'+d(MAIL)+'ff7310 ff7318 894310 48c7431801000000')
    call('gui_input');h('8f4318 8f4310 5f 5e 5b c3')
    L('pointer_repaint');h('55 498daf'+d(LIVE));call('ui_full');h('5d c3')
    L('mouse38')
    h('418b7520 ff4558')
    for k,limit in [(0,639),(1,479)]:
        h('0fbe46%02x 0345%02x 31d2 85c0 0f48c2 ba'%(k+1,0x64+k*4)+d(limit)+'39d0 0f47c2 8945%02x'%(0x64+k*4)+'418987'+d(LIVE+64+4*k))
    h('41c787'+d(LIVE+72)+d(1)+'0fb606 874560 f7d0 2206 89c3')
    call('pointer_repaint');h('418b7520')
    h('f6c302');br('84','check_left')
    h('6a0158');go('deliver38')
    L('check_left');h('f6c301');br('85','click38')
    h('41837d3004');br('82','hid_done')
    h('807e0300');br('84','hid_done')
    h('b848010000 ba50010000 0f4cc2');go('deliver38')
    L('hid_done');h('c3')
    L('click38');h('ff455c 8b5d64 8b7568 83fe1e');br('83','surface38')
    for x,y,key in [(58,126,59),(130,204,67),(208,284,68),(288,376,87),(380,466,15)]:
        h('8d83'+d(-x)+'3d'+d(y-x));br('83','next_button'+str(x))
        h('b8'+d(key));go('deliver38')
        L('next_button'+str(x))
    go('hid_done')
    L('surface38')
    h('4183bf'+d(STATE+0x108)+'00');br('84','client_hit')
    # Position travels with the click, even if a newer motion arrives first.
    h('89f0 c1e00a 09d8 0d00000040');go('deliver38')
    L('client_hit')
    h('498dbf'+d(LIVE)+'8b4f04')
    L('pick38');h('85c9');br('84','hid_done')
    h('ffc9 0fb6440f20 89c2 c1e208 4801fa')
    h('4189d8 442b4208 443b4210');br('83','pick38')
    h('4189f1 442b4a0c 443b4a14');br('83','pick38')
    # Focus with the generation of the visible window. A second click
    # activates a hit-tested R36 button on the focused surface.
    h('3b07');br('84','active38')
    h('4c8b5200 4d85d2');br('84','hid_done')
    h('488d740f21 488d7c0f20 498d97'+d(LIVE)+'8b4a04 4829d7 83ef20 29f9 ffc9 488d7eff f3a4 aa 8902')
    h('55 4889d5');call('ui_flush');call('ui_full');h('5d c3')
    L('active38')
    # Check the actual retained control bounds of the focused client.
    h('4183e804 4183e91c c1e00a 498dbc07'+d(0x41c000))
    for i,key in [(1,60),(2,64),(3,61),(4,63),(6,65)]:
        h('488d97'+d(i*128)+'4489c0 2b02 3b4208');br('83','miss'+str(i))
        h('4489c8 2b4204 3b420c');br('83','miss'+str(i))
        h('b8'+d(key));go('deliver38')
        L('miss'+str(i))
    h('c3')
    L('usage38')
    usage=[0]*83
    usage[4:30]=[30,48,46,32,18,33,34,35,23,36,37,38,50,49,24,25,16,19,31,20,22,47,17,45,21,44]
    usage[30:40]=range(2,12)
    usage[40:57]=[28,1,14,15,57,12,13,26,27,43,43,39,40,41,51,52,53]
    usage[58:70]=[*range(59,69),87,88]
    usage[74:83]=[0x147,0,0x153,0x14f,0,0x14d,0x14b,0x150,0x148]
    for v in usage:a.raw.extend(v.to_bytes(2,'little'))
