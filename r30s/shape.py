"""Literal x86-64 bytes, private branch relocations and immutable data layout."""
import sys,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image,imm

def document(old,index,vectors,palette,gpos):
    # Keep ID 181's original segmentation, validation, kerning and commit path.
    a=Image()
    h,L,j=a.h,a.label,a.rel
    a.b.extend(old)
    a.labels.update(unit=0xd53,original=0x1063,search=0x10dc,unsupported=0x111b,done=0x113a)
    def redirect(at,expected,op,target,pad=''):
        b=bytes.fromhex(expected)
        replacement=bytes.fromhex(op+'00000000'+pad)
        assert a.b[at:at+len(b)]==b and len(b)==len(replacement)
        a.b[at:at+len(b)]=replacement
        a.fixes.append((at+len(bytes.fromhex(op)),target))
    # Independent vowel + virama and following ya are separate graphemes,
    # but a single shaping cluster. Consume both boundaries only in this case.
    redirect(0x52e,'894c243429d1','e9','boundary','90')
    a.labels['resume']=0x534
    L('boundary')
    h('89ce 29d6 83fe06');j('0f85','single')
    h('8d7103 4c39ee');j('0f87','single')
    h('498d3c14 66813fe0a6');j('0f85','single')
    h('0fb67702 81ee85000000 83fe0f');j('0f87','single')
    h('817f03e0a78de0');j('0f85','single')
    h('66817f07a6af');j('0f85','single')
    h('ff442424 8b8cc410010000')
    L('single');h('894c2434 29d1');j('e9','resume')
    redirect(0x554,'e8fa070000','e8','normalized')
    redirect(0x105c,'498dbe881b0000','e9','dispatch','9090')
    redirect(0x1075,'0f84a0000000','0f84','extra')
    assert a.b[0xd9c:0xda0]==bytes.fromhex('4983f903')
    a.b[0xd9f]=5  # Private staging tags now range from 2 through 5.
    # Original EGC has already passed strict UTF-8 decoding. Compact just the
    # five Bengali canonical pairs in private storage. Never rewrite user data.
    L('normalized')
    h('4883fe06');j('0f82','unit')
    h('4883fe30');j('0f87','unit')
    h('4883ec58 48c744244800000000 4989fa 4c8d1c37 4889e7')
    L('scan')
    h('498d4206 4c39d8');j('0f87','tail')
    for pair,single in [('e0a787e0a6be','e0a78b'),('e0a787e0a797','e0a78c'),
                        ('e0a6a1e0a6bc','e0a79c'),('e0a6a2e0a6bc','e0a79d'),
                        ('e0a6afe0a6bc','e0a79f')]:
        h('41813a'+pair[:8]);j('0f85',single)
        h('6641817a04'+pair[8:]);j('0f85',single)
        if pair[4:6] in ('a1','a2'):h('c6442448'+pair[4:6])
        h('c707'+single+'00 4883c703 4983c206');j('e9','scan')
        L(single)
    L('tail');h('4d39da');j('0f83','compact')
    h('418a02 8807 49ffc2 48ffc7');j('e9','scan')
    L('compact');h('4889fe 4829e6 4889e7 4883fe09');j('0f82','call')
    h('4883fe0c');j('0f82','ra')
    h('813fe0a6b0e2');j('0f85','ra')
    h('817f04808de0a7');j('0f85','ra')
    h('817f088de0a6af');j('0f85','ra')
    h('c744244c01000000 4883c703 4883ee03 66c707e0a6 c64702b0');j('e9','call')
    L('ra')
    h('813fe0a6b0e0');j('0f84','prefix')
    h('813fe0a7b0e0');j('0f85','call')
    L('prefix')
    h('66817f04a78d');j('0f85','call')
    # Two is an internal reph tag. The only caller uses a private 0x1d00
    # byte staging area before record output. Up to seven core glyphs plus three trailing glyphs.
    h('4883c706 4883ee06 41b902000000')
    # Private offsets +48,+52,+56 hold ordered trailing glyph IDs.
    L('call')
    h('4c89442440 31c0 4889442430 89442438 4883fe06');j('0f82','shape')
    h('807c37fde0');j('0f85','shape')
    h('440fb75c37fe 664181fba682');j('0f84','anusvara')
    h('664181fba683');j('0f84','visarga')
    h('664181fba681');j('0f85','ya')
    # Candrabindu on AA anchors to the base before the right vowel glyph.
    h('4883fe09');j('0f82','ya')
    h('66817c37fba6be');j('0f85','nasal')
    h('c744243836000000 4883ee03 66c74437fea681');j('e9','ya')
    L('nasal');h('31c0');j('e9','post')
    L('anusvara');h('b806000000');j('e9','post')
    L('visarga');h('b807000000')
    L('post')
    # Only peel a second mark following an admitted matra.
    h('4883fe09');j('0f82','ya')
    h('440fb75c37fb 664181fba6be');j('0f84','peel')
    h('664181fba6bf');j('0f84','peel')
    h('664181fba7a2');j('0f84','peel')
    h('664181fba7a3');j('0f84','peel')
    h('4181e3ffff0000 6641c1c308 4181eb80a70000 4183fb0c');j('0f87','ya')
    L('peel');h('89442438 4883ee03 85c0');j('0f85','ya')
    h('4183c102')
    L('ya');h('4883fe09');j('0f82','shape')
    # End in virama + ya, or virama + ya and a single vowel/mark.
    h('817c37fae0a78de0');j('0f85','look')
    h('66817c37fea6af');j('0f85','look')
    h('4883ee06');j('e9','insert')
    L('look');h('4883fe0c');j('0f82','shape')
    h('817c37f7e0a78de0');j('0f85','shape')
    h('66817c37fba6af');j('0f85','shape')
    h('440fb75c37fe 4883ee09')
    for pair,gid in [('a6be',54),('a780',56),('a78d',65),('a682',6),('a683',7),('a78b',54),('a78c',67)]:
        h('664181fb'+pair);j('0f85',pair)
        if pair in ('a78b','a78c'):
            h('c70437e0a78700 4883c603')
        if pair=='a78c':
            h('4183f904');j('0f82','au')
            h('4183e902 c7442438e8010000')
            L('au')
        if pair=='a780':
            h('4183f904');j('0f82','regular')
            h('b8f5010000');j('0f85','iinasal')
            h('b801020000')
            L('iinasal');h('89442434 41b903000000');j('e9','insert')
            L('regular')
            h('4183f902');j('0f85','longi')
            h('41b903000000 c744243400020000');j('e9','insert')
            L('longi')
        h('c7442434'+imm(gid));j('e9','insert')
        L(pair)
    # Only the remaining pre-base, below-base and nonspacing marks.
    for pair in ('a681','a6bf','a781','a782','a783','a784','a787','a788','a7a2','a7a3'):
        h('664181fb'+pair);j('0f84','move')
    h('48c7c0a1ffffff');j('e9','return')
    # A decomposed retroflex nukta separates after a below-base vowel
    # before ya. Preserve the scalar spelling for this contextual rule.
    L('move');h('4883fe03');j('0f85','put')
    h('807c244800');j('0f84','put')
    for pair in ('a781','a782','a783','a784','a7a2','a7a3'):
        h('664181fb'+pair);j('0f84','nukta')
    j('e9','put')
    L('nukta');h('8a442448 66c707e0a6 884702 c744243034000000 c7442434ca000000')
    L('put');h('c60437e0 6644895c3701 4883c603')
    L('insert');h('837c243000');j('0f85','shape');h('c7442430ca000000')
    L('shape');j('e8','unit');h('4885c0');j('0f88','return')
    h('488b7c2440 4889c2 48c1e204 4801d7 31c9')
    # Preserve the zero-width joiner's empty glyph immediately after ra.
    h('837c244c00');j('0f84','nojoin')
    h('4889fa 837ff005');j('0f84','before')
    h('817ff00c020000');j('0f85','empty')
    h('c747f0e8010000 c747d037000000')
    L('before');h('4883ea10 f30f6f47f0 f30f7f07')
    L('empty');h('48c70203000000 48c7420800000000 4883c710 48ffc0')
    L('nojoin')
    # With a decomposed nukta, ya and a below-base vowel, HarfBuzz's
    # unmerged candrabindu follows the nukta. Keep its computed anchor.
    h('837c243034');j('0f85','add')
    h('837ff005');j('0f85','add')
    h('f30f6f47f0 f30f7f07 48c747f034000000 48c747f800000000 4883c710 48ffc0 ffc1')
    L('add');h('8b548c30 85d2');j('0f84','skip')
    h('8917 4531d2 83fa41');j('0f84','width')
    h('81fae8010000');j('0f84','width')
    h('83fa34');j('0f84','width')
    h('41ba0a010000 81faca000000');j('0f85','spacing')
    h('41baff000000');j('e9','width')
    L('spacing');h('83fa07');j('0f87','width')
    h('41bab6010000')
    L('width');h('44895704 48c7470800000000 4883c710 48ffc0')
    L('skip');h('ffc1 83f903');j('0f82','add')
    L('return');h('4883c458 c3')
    L('dispatch');h('4883fb03');j('0f85','extra')
    h('498dbe881b0000');j('e9','original')
    # Column table, glyph/context directory, rows of 16-bit word offsets.
    # The table bounds are part of the pinned font contract.
    L('extra')
    j('488d3d','index')
    h('0fb6c2 0fb60407 3dff000000');j('0f84','unsupported')
    h('c1ea08 81fabb030000');j('0f83','unsupported')
    h('89d9 83f103 83e103 8d1491 0fb7945700010000 81faffff0000');j('0f84','unsupported')
    h('01d0 0fb78447'+imm(256+955*8)+' 3dffff0000');j('0f84','unsupported')
    j('488d35','vectors');h('488d3446 31c9 4c89ff')
    j('4c8d05','palette')
    L('expand');h('0fb716 4883c602 89d0 25ff7f0000 4d8d0cc0 410fb701 8907 410fbf4102 894704')
    h('410fbf4104 894708 410fbf4106 89470c 4883c710 ffc1 6685d2');j('0f89','expand')
    h('89c8');j('e9','done')
    # At the R30-CP kerning loop, ECX counts remaining records after RDX.
    # Do not repeat GPOS within the cluster already processed by the unit.
    redirect(0x67a,'0f836a000000','0f83','bengali')
    a.labels['next']=0x6ea
    L('bengali');h('8b02 3da7020000');j('0f83','next')
    j('4c8d05','gpos')
    h('83f806');j('0f85','classes')
    h('8b7a18 81ffa7020000');j('0f83','next')
    h('8b4210 3b4228');j('0f84','next')
    h('410fb68438'+imm(679)+' 294204');j('e9','next')
    L('classes')
    h('450fb60c00 4585c9');j('0f84','next')
    h('4989d2 89c8')
    L('following')
    h('4983c218 418b3a 81ffa7020000');j('0f83','next')
    h('410fb6bc38'+imm(679*2)+' f7c702000000');j('0f84','pair')
    h('ffc8');j('0f85','following');j('e9','next')
    L('pair')
    h('85ff');j('0f84','next')
    h('8b7a10 413b7a10');j('0f84','next')
    h('836a0412 456bc958 4f8d8408'+imm(679*3)+' 488d7a18')
    L('anchor');h('4c39d7');j('0f83','next')
    h('8b07 410fa300');j('0f83','unattached')
    h('83470812')
    L('unattached');h('4883c718');j('e9','anchor')
    L('gpos');a.b.extend(gpos)
    for label,b in [('index',index),('vectors',vectors),('palette',palette)]:
        L(label);a.b.extend(b)
    return a.finish()

def raster(old,size):
    pin=struct.pack('<I',427212)
    assert old.count(pin)==3
    return old.replace(pin,struct.pack('<I',size))
