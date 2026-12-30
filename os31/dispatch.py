"""Native record-mediated event admission, external literal byte layout."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image
def body(auth,sched):
 a=Image();h,L,j=a.h,a.label,a.rel
 def cc(op,lab='bad'):j('0f'+op,lab)
 h('53 4154 4155 4156 4157')
 h('4989fc 4989f5 4989d6 4989cf 4c89c3')
 h('4d85e4');cc('84');h('4d85f6');cc('84');h('4885db');cc('84')
 h('4983f930');cc('85');h('4981ff20040000');cc('85')
 h('4983fd20');cc('82');h('4981fd20080000');cc('87')
 h('4c89e0 4c01e8');cc('82')
 h('4c89f2 4c01fa');cc('82')
 h('4889d9 4883c130');cc('82')
 h('4939c6');cc('83','aq_ok');h('4939d4');cc('82')
 L('aq_ok');h('4839d3');cc('83','qr_ok');h('4939ce');cc('82')
 L('qr_ok');h('4839c3');cc('83','ar_ok');h('4939cc');cc('82')
 L('ar_ok')
 h('48837b0801');cc('85')
 h('4c89e7 4c89ee 488b13 b901000000 41b808000000 4c8b4b10')
 j('e8','auth');h('4885c0');cc('85','done')
 h('4c89f7 4c89fe ba01000000 488d4b18 41b818000000 4531c9')
 j('e8','scheduler');j('e9','done')
 L('bad');h('48c7c0eaffffff')
 L('done');h('415f 415e 415d 415c 5b c3')
 while len(a.b)%16:h('90')
 L('auth');a.b.extend(auth)
 while len(a.b)%16:h('90')
 L('scheduler');a.b.extend(sched)
 return a.finish(),a.labels
if __name__=='__main__':
 p=Path(__file__).resolve().parent
 b,labels=body((p/'authority.bin').read_bytes(),(p/'schedule.bin').read_bytes())
 Path(sys.argv[1]).write_bytes(b)
 print('dispatch',len(b),labels)
