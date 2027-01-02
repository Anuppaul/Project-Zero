"""Layout pass selector chains. Reuse the 128 source-order rule slots."""
from layout44ae2 import *

def selector(a):
    h=a.h
    def label(n):Bytes.l(a,'css_'+n)
    def br(c,n):a.r('0f'+c,'css_'+n)
    def go(n):a.r('e9','css_'+n)
    # Slots contain the identifier hash, kind, relation to previous,
    # accumulated priority, continuation flag and declaration pointer.
    # 0x1e0 holds the pending relation, priority and term count.
    h('8907 884f04 418a8424e0010000 884705 c6470700')
    h('41fe8424e2010000 4180bc24e201000004');a.r('0f87','bad')
    h('83f901');br('84','rank')
    h('b001 83f902');br('84','increment')
    h('b005 83f903');br('84','increment')
    h('b019')
    label('increment');h('41008424e1010000')
    label('rank');h('418a8424e1010000 884706 4989f0');a.r('e8','ws')
    for c in (',','{'):h('803e%02x'%ord(c));br('84','end')
    h('c6470701 803e3e');br('85','gap')
    h('48ffc6');a.r('e8','ws');h('b002');go('save')
    label('gap');h('b001 4c39c6');br('85','save')
    h('b003 803e23');br('84','save')
    h('803e2e');a.r('0f85','bad')
    label('save');h('41888424e0010000');a.r('e9','selector')
    label('end');h('41c78424e001000000000000')

def cascade(a):
    h=a.h
    def label(n):Bytes.l(a,'paint_'+n)
    def br(c,n):a.r('0f'+c,'paint_'+n)
    def go(n):a.r('e9','paint_'+n)
    h('413b5c240c');a.r('0f83','inline')
    h('89d8 c1e004 4d8db40400500000 41807e0700');a.r('0f85','continue')
    h('4d89f0 4d89e9');a.r('e8','paint_test')
    h('85c0');a.r('0f84','continue')
    h('450fb65e06');a.r('e9','applies')
    # R8 walks rule terms from right to left, R9 walks open boxes.
    label('test');h('410fb64004 83f801');br('84','ok')
    h('83f802');br('85','attr')
    h('418b01 413b00');br('85','no');go('ok')
    label('attr');h('4c89ca 4c29e2 48c1ea04 83f804');br('84','id')
    h('4883c208')
    label('id');h('498bb414005a0000 4885f6');br('84','no')
    label('word');a.r('e8','ident');h('85c0');br('84','no')
    h('413b00');br('84','ok')
    h('4180780404');br('84','no')
    h('803e20');br('85','no')
    a.r('e8','ws');go('word')
    label('ok');h('4180780500');br('84','yes')
    h('4180780503 4d8d40f0');br('84','test')
    label('up');h('4981e900010000 498d842400040000 4939c1');br('86','no')
    h('4150 4151');a.r('e8','paint_test')
    h('4159 4158 85c0');br('85','yes')
    h('4180781501');br('84','up')
    label('no');h('31c0 c3')
    label('yes');h('6a0158 c3')
