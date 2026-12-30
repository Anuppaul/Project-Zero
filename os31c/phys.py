"""R31-C literal x86-64 physical frame allocator; external byte layout only."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r24a'))
sys.path.insert(0,str(ROOT/'os31'))
from byte_layout import Image
from memory import body as memory_body

def body():
    a=Image();h,L,j=a.h,a.label,a.rel
    def cc(op,lab='init_bad'):j('0f'+op,lab)
    # init(state, map, map_len, stride, image_start, image_end), internal SysV.
    # v1 descriptor format is a caller-established contract.
    L('init')
    h('53 55 4154 4155 4156 4157 4883ec48')
    h('4885ff');cc('84')
    h('4885f6');cc('84')
    h('4989fc 4989f5 4989d6 4989cf 4c89c5 4c89cb')
    # State and map pointer spans, nonalias. Private trusted mapped state.
    h('4c89e0 480500001000');cc('82')
    h('4d89ea 4d01f2');cc('82')
    h('4d39d4');cc('83','nonalias')
    h('4939c5');cc('82')
    L('nonalias')
    # Aligned image extent, excluding exactly [start,end); nonempty.
    h('4889e8 4809d8 48a9ff0f0000');cc('85')
    h('4839dd');cc('83')
    # Use exact predecessor validator (map,length,stride,private summary,64,v1).
    h('4c89ef 4c89f6 4c89fa 4889e1 41b840000000 41b901000000')
    j('e8','memory_validate')
    h('4885c0');cc('85')
    # No externally visible writes before successful validation.
    h('4c89e7 31c0 b900001000 fc f3aa')
    h('4d01ee') # r14 = map end
    L('mark_loop')
    h('4d39f5');cc('83','exclude')
    h('41837d0007');cc('85','mark_next') # conventional
    h('490fba65203f');cc('82','mark_next') # runtime bit63
    h('498b4508 498b5518 48c1e20c 4801c2')
    h('483d00001000');cc('83','min_ok')
    h('b800001000')
    L('min_ok')
    h('49ba0000000001000000 4c39d2');cc('86','max_ok')
    h('4c89d2')
    L('max_ok')
    h('4839d0');cc('83','mark_next')
    h('48c1e80c 48c1ea0c 4829c2 498d3c04 4889d1 b001 f3aa')
    L('mark_next')
    h('4d01fd');j('e9','mark_loop')
    L('exclude')
    # Reserve image independently of descriptor types, clipped to state ceiling.
    h('4889e8 4889da 49ba0000000001000000 4c39d2');cc('86','clip_ok')
    h('4c89d2')
    L('clip_ok')
    h('4839d0');cc('83','init_good')
    h('48c1e80c 48c1ea0c 4829c2 498d3c04 4889d1 31c0 f3aa')
    L('init_good');h('31c0');j('e9','init_done')
    L('init_bad');h('48c7c0eaffffff')
    L('init_done');h('4883c448 415f 415e 415d 415c 5d 5b c3')
    # alloc(state)->aligned frame address, or zero/no-change on exhaustion.
    L('alloc')
    h('4885ff');cc('84','empty')
    h('4889f8 480500001000');cc('82','empty')
    h('4889fa 488dbf00010000 b900ff0f00 b001 fc f2ae')
    cc('85','empty')
    h('c647ff02 488d47ff 4829d0 48c1e00c c3')
    L('empty');h('31c0 c3')
    # free(state,pa)->0/-22. Mapped frames (3), free/reserved/invalid refused.
    L('free')
    h('4885ff');cc('84','free_bad')
    h('4889f8 480500001000');cc('82','free_bad')
    h('48f7c6ff0f0000');cc('85','free_bad')
    h('4881fe00001000');cc('82','free_bad')
    h('48b80000000001000000 4839c6');cc('83','free_bad')
    h('48c1ee0c 803c3702');cc('85','free_bad')
    h('c6043701 31c0 c3')
    L('free_bad');h('48c7c0eaffffff c3')
    L('memory_validate');a.b.extend(memory_body())
    return a.finish(),dict(a.labels)

if __name__=='__main__':
    result,labels=body()
    target=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('phys.bin')
    target.write_bytes(result)
    print('bytes',len(result),'entries',{k:labels[k] for k in ('init','alloc','free','memory_validate')})
