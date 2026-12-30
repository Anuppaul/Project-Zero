"""Literal x86-64 firmware memory-map admission. External byte placement only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image,imm

def body():
 a=Image();h,L,j=a.h,a.label,a.rel
 def cc(op,lab='bad'):j('0f'+op,lab)
 # SysV: map,length,stride,out,extent,version.
 # Preserve rbx,r12-r15; stack stores totals/conventional/max/min/count.
 h('53 4154 4155 4156 4157 4883ec30')
 h('4885ff');cc('84');h('4885c9');cc('84')
 h('4983f840');cc('85');h('4983f901');cc('85')
 h('4883fa28');cc('82');h('4881fa00100000');cc('87');h('f6c207');cc('85')
 h('4885f6');cc('84');h('4881fe00000100');cc('87')
 h('4989fc 4989f5 4989d6 4989cf')
 # Check pointer spans and nonalias.
 h('4c89e0 4c01e8');cc('82');h('4c89fa 4883c240');cc('82')
 h('4939c7');cc('83','nonalias');h('4939d4');cc('82')
 L('nonalias')
 h('4c89e8 31d2 49f7f6 4885d2');cc('85')
 h('483d66060000');cc('87');h('4885c0');cc('84');h('89442428')
 # zero local summary, min conventional initial -1.
 h('31c0 48890424 4889442408 4889442410 48c7442418ffffffff 4889442420')
 h('4c89e3') # cursor
 L('next')
 # phys start r8, pages r9.
 h('4c8b4308 4c8b4b18 49f7c0ff0f0000');cc('85')
 h('4d85c9');cc('84')
 h('4c89c8 48c1e834');cc('85') # pages <= 2^52-1
 h('4c89c8 48c1e00c 4c01c0');cc('82') # end
 h('4989c2') # r10 = end
 # Detect overlaps with prior validated descriptors.
 h('4c89e1') # rcx prev
 L('overlap')
 h('4839d9');cc('83','count')
 h('488b5108 488b7118 48c1e60c 4801d6')
 h('4939f0');cc('83','no_overlap') # start>=prior_end
 h('4c39d2');cc('82') # prior_start < end
 L('no_overlap');h('4c01f1');j('e9','overlap')
 L('count')
 h('4c010c24');cc('82')
 h('4c3b542410');cc('86','max_done');h('4c89542410')
 L('max_done')
 h('833b07');cc('85','advance')
 h('4c014c2408');cc('82')
 h('48ff442420')
 h('4c3b442418');cc('83','advance');h('4c89442418')
 L('advance');h('4c01f3 4c89e0 4c01e8 4839c3');cc('82','next')
 # Publish exactly 64 bytes after complete validation.
 h('48b8505a4d454d303031 498907 41c7470801000000 8b442428 4189470c')
 for src,dst in [(0,16),(8,24),(16,32),(24,40),(32,48)]:
  h('488b4424'+f'{src:02x}'+' 498947'+f'{dst:02x}')
 h('49c7473800000000 31c0');j('e9','done')
 L('bad');h('48c7c0eaffffff')
 L('done');h('4883c430 415f 415e 415d 415c 5b c3')
 return a.finish()
if __name__=='__main__':Path(sys.argv[1]).write_bytes(body())
