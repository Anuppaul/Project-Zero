"""Signed x86-64 component. Python places bytes and resolves label references only."""
from layout44af1 import *
from js44af1 import TEMP_ID

MAGIC=b'ZNBEE001'
ENTRIES=('zn_initializer','zn_read','zn_eval','zn_fast','zn_end')
# A pool cell has 48 bytes of header followed by 58 eight-byte records.
# +0 count, +4 form (0 unary, 1 factory, 2 bound), +8 capture, +12 plan,
# +16 parameter and +32 outer parameter. Only integers may escape here.
def component(a,token,eat):
    h,L,j=a.h,a.l,a.r
    def br(c,n='failed'):j('0f'+c,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def ws():call('trivia5')
    def inc(i):h('ff85'+d(ZN+4*i))
    def depth():h('41ffc4 4183fc0c');br('87')
    def popdepth():h('41ffcc')
    def copy(off):
        for i in (0,8):h('488b85'+d(TEMP_ID+i)+'488943%02x'%(off+i))
    def match(off,miss):
        for i in (0,8):
            h('488b85'+d(TEMP_ID+i)+'483b43%02x'%(off+i));br('85',miss)
    # The signed directory uses the same rel32 placement as executable edges.
    a.raw.extend(MAGIC)
    for name in ENTRIES:j('',name)
    L('zn_initializer')
    h('53 56');call('zn_head');br('85','zn_old')
    h('4883c408 6a1958');call('alloc_m');h('50 488d9c05'+d(POOL))
    copy(16)
    ws();h('56');call('zn_head');br('85','zn_single')
    h('4883c408 c7430401000000 488b4310 48894320 488b4318 48894328')
    copy(16);go('zn_parse')
    L('zn_single');h('5e')
    L('zn_parse');call('zn_or');ws()
    h('4c39de');br('84','zn_commit')
    h('803e3b');br('84','zn_commit')
    h('803e2c');br('85')
    L('zn_commit')
    # Select a prebuilt three-record routine only for exact operand shapes.
    h('833b03');br('85','zn_publish')
    h('837b3001');br('85','zn_publish')
    h('837b3802');br('85','zn_publish')
    h('8b4340 83e803 83f802');br('87','zn_publish')
    h('ffc0 89430c')
    L('zn_publish');inc(0);h('58 5b 41b819000000 c3')
    L('zn_old');h('5e 5b');go('typed_l')
    # Look ahead for a single binding with optional parentheses. A miss
    # restores the cursor in the caller without executing any operand.
    L('zn_head');h('4c39de');br('83','zn_miss')
    h('4531c9 803e28');br('85','zn_head_id')
    h('48ffc6 41ffc1');call('js_space')
    L('zn_head_id');h('4c39de');br('83','zn_miss')
    call('identifier_start_k');br('87','zn_miss')
    call('name_k');h('4585c9');br('84','zn_space')
    call('js_space');h('4c39de');br('83','zn_miss')
    h('803e29');br('85','zn_miss')
    h('48ffc6')
    L('zn_space');h('4c39de');br('83','zn_miss')
    h('803e20');br('84','zn_skip')
    h('803e09');br('85','zn_arrow')
    L('zn_skip');h('48ffc6');go('zn_space')
    L('zn_arrow');h('488d4602 4c39d8');br('87','zn_miss')
    h('66813e3d3e');br('85','zn_miss')
    h('4883c602')
    # Reject reserved words in the supported strict binding grammar.
    j('488d0d','zn_words')
    L('zn_keyword');h('803900');br('84','zn_valid')
    h('488b01 483b85'+d(TEMP_ID));br('85','zn_next_keyword')
    h('488b4108 483b85'+d(TEMP_ID+8));br('84')
    L('zn_next_keyword');h('4883c110');go('zn_keyword')
    L('zn_words')
    for word in ('arguments eval await break case catch class const continue debugger default delete do else enum export extends false finally for function if implements import in instanceof interface let new null package private protected public return static super switch this throw true try typeof var void while with yield').split():
        a.raw.extend(word.encode().ljust(16,b'\0'))
    h('00')
    L('zn_valid');h('31c0 c3')
    L('zn_miss');h('6a0158 85c0 c3')

    # Source to postfix. RSI stays within R11. No page-controlled jump targets.
    levels=[('or',[('|',10)]),('xor',[('^',11)]),('and',[('&',12)]),
            ('shift',[('<<',13),('>>',14)]),('sum',[('+',3),('-',4)]),
            ('prod',[('*',5),('/',6),('%',7)]),('atom',[])]
    for i,(name,ops) in enumerate(levels[:-1]):
        sub='zn_'+levels[i+1][0]
        L('zn_'+name);call(sub)
        loop='zn_more_'+name
        L(loop);ws();h('4c39de');br('83','js_ret')
        for op,k in ops:
            miss='zn_miss_'+str(k)
            token(op,miss)
            if op in ('+','-'):
                h('4c39de');br('83')
                h('803e%02x'%ord(op));br('84')
            call(sub);h('6a%02x58'%k);call('zn_put');go(loop)
            L(miss)
        h('c3')
    L('zn_atom');ws();h('4c39de');br('83')
    for symbol,k in [('-',8),('~',9),('+',0),('(',None)]:
        miss='zn_unary_'+str(k)
        h('803e%02x'%ord(symbol));br('85',miss)
        depth();h('48ffc6')
        if k is None:
            call('zn_or');eat(')')
        else:
            if symbol!='~':
                h('4c39de');br('83')
                h('803e%02x'%ord(symbol));br('84')
            call('zn_atom')
        popdepth()
        if k:h('6a%02x58'%k);go('zn_put')
        else:h('c3')
        L(miss)
    call('identifier_start_k');br('87','zn_number')
    call('name_k');match(16,'zn_outer');h('6a0158');go('zn_put')
    L('zn_outer');h('837b0401');br('85')
    match(32,'failed');h('6a0258');go('zn_put')
    L('zn_number');h('0fb606 83e830 83f809');br('87')
    h('85c0');br('85','zn_decimal')
    h('48ffc6 31d2');go('zn_literal')
    L('zn_decimal');call('js_number');h('89c2')
    L('zn_literal');h('31c0');go('zn_store')
    L('zn_put');h('31d2')
    L('zn_store');h('8b0b 83f93a');br('83')
    h('8944cb30 8954cb34 ff03 c3')

    # A read enters with the existing path flag on the stack. Validate a
    # handle before resolving it. Nested calls evaluate their argument once.
    L('zn_read');h('833c2400');br('85')
    h('4c39de');br('83','path_end_l')
    h('803e28');br('85','path_end_l')
    h('8b4210 a9ff010000');br('85')
    h('89c1 c1e909 3b8d'+d(CAPACITY));br('83')
    h('80bc0d'+d(TAGS)+'19');br('85')
    h('53 50 48ffc6');depth();call('js_sum');h('50');eat(')');popdepth()
    h('58 59 488d9c0d'+d(POOL)+'837b0401');br('85','zn_apply')
    # Copy the immutable template and bind a distinct captured integer.
    h('50 6a1958');call('alloc_m')
    h('56 57 4889de 488dbc05'+d(POOL)+'b940000000 f348a5 5f 5e 59')
    h('c78405'+d(POOL+4)+d(2)+'898c05'+d(POOL+8));inc(1)
    h('41b819000000');go('zn_result')
    L('zn_apply');h('837b0402');br('87')
    h('57');call('zn_eval');h('5f 41b801000000')
    L('zn_result');h('5b 488d95'+d(ZN_TEMP)+'894210 44894214 4183f819');br('84','path_more_l');go('path_end_l')

    # EAX argument, RBX function. R8D holds the argument, R9D the
    # remaining count and R10 points into the immutable record sequence.
    L('zn_eval');h('837b0c00');br('85','zn_fast')
    inc(2);h('4189c0 448b0b 4183f93a');br('87')
    h('4c8d5330 31ff') # RDI is saved by the caller of this routine.
    L('zn_next');h('4585c9');br('84','zn_done')
    h('41ffc9 418b02 4983c208 83f802');br('87','zn_op')
    h('85c0');br('84','zn_imm')
    h('83f801');br('84','zn_arg')
    h('8b4308');go('zn_push')
    L('zn_arg');h('4489c0');go('zn_push')
    L('zn_imm');h('418b42fc')
    L('zn_push');h('50 ffc7');go('zn_next')
    L('zn_op');h('85ff');br('84')
    h('83f808');br('84','zn_neg')
    h('83f809');br('84','zn_not')
    h('83ff02');br('82')
    h('ffcf 89c2 59 58')
    for k,code in [(3,'01c8'),(4,'29c8'),(5,'0fafc1'),(10,'09c8'),(11,'31c8'),
                   (12,'21c8'),(13,'d3e0'),(14,'d3f8')]:
        miss='zn_bin_'+str(k)
        h('83fa%02x'%k);br('85',miss);h(code)
        if k<=5:br('80')
        go('zn_replace');L(miss)
    h('83fa06');br('84','zn_div')
    h('83fa07');br('85')
    h('85c9');br('84')
    h('3d00000080');br('84')
    h('99 f7f9 89d0');go('zn_replace')
    L('zn_div');h('85c9');br('84')
    h('3d00000080');br('84')
    h('99 f7f9 85d2');br('85');go('zn_replace')
    L('zn_neg');h('58 f7d8');br('80');go('zn_replace')
    L('zn_not');h('58 f7d0')
    L('zn_replace');h('50');go('zn_next')
    L('zn_done');h('83ff01');br('85')
    h('58 c3')
    L('zn_fast');inc(3)
    h('837b0c01');br('85','zn_sub')
    h('034308');br('80');h('c3')
    L('zn_sub');h('837b0c02');br('85','zn_mul')
    h('2b4308');br('80');h('c3')
    L('zn_mul');h('837b0c03');br('85')
    h('0faf4308');br('80');h('c3')
    L('zn_end')
