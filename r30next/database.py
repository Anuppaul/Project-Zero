"""R30-L. Native immutable snapshots, ordered primary key index and transactional store."""
from program import Program, Image, imm, refuse

name = 'pz-db'


def snapshot():
    # rdi image, rsi exact length, edx 0 verify / 1 seal. CRC-32/ISO-HDLC.
    a = Image()
    h,j,L = a.h,a.rel,a.label
    for op,cc in [('4885ff','84'),('488d46f0 483d00200000','87'),('4889f8 4801f0','82'),
                  ('83fa01','87'),('813f505a4431','85'),('8b4f08 81f900040000','87'),
                  ('488d04cd10000000 4839f0','85')]:
        h(op);j('0f'+cc,'bad')
    h('83f901');j('0f86','hash')
    h('b801000000')
    L('order');h('448b44c704 443944c70c');j('0f86','bad')
    h('ffc0 39c8');j('0f82','order')
    L('hash');h('4883ee04 b8ffffffff 4531c0')
    L('octet');h('42320407 b908000000')
    L('bit');h('d1e8');j('0f83','next')
    h('352083b8ed')
    L('next');h('ffc9');j('0f85','bit')
    h('49ffc0 4939f0');j('0f82','octet')
    h('f7d0 85d2');j('0f84','verify')
    h('890437')
    L('verify');h('390437');j('0f85','bad')
    h('8b4704 c3')
    refuse(a)
    return a.finish()


def lower():
    # Ordered array of u32 key-value pairs, count, unsigned key.
    a = Image()
    h,j,L = a.h,a.rel,a.label
    h('81fe00040000');j('0f87','bad')
    h('31c0 85f6');j('0f84','done')
    h('4885ff');j('0f84','bad')
    h('89f6 488d0cf7 4839f9');j('0f82','bad')
    L('search');h('39f0');j('0f83','done')
    h('8d0c30 d1e9 3914cf');j('0f83','hi')
    h('8d4101');j('e9','search')
    L('hi');h('89ce');j('e9','search')
    L('done');h('c3')
    refuse(a)
    return a.finish()


def transaction():
    # src, exact size, batch, exact bytes, nonalias output scratch, capacity
    a = Image()
    h,j,L = a.h,a.rel,a.label
    for op,cc in [('4885d2','84'),('4d85c0','84'),('4981f910200000','82'),
                  ('498d8010200000 4c39c0','82'),('4881f9100c0000','87'),
                  ('4883f914','82'),('4989d1 4901c9','82'),('4881fe10200000','87'),
                  ('4989fa 4901f2','82')]:
        h(op);j('0f'+cc,'bad')
    # RAX output end, R9 batch end, R10 snapshot end.
    h('4839f8');j('0f86','batch')
    h('4d39d0');j('0f82','bad')
    L('batch');h('4839d0');j('0f86','count')
    h('4d39c8');j('0f82','bad')
    L('count');h('8b4204 448d58ff 4181fbff000000');j('0f87','bad')
    h('8d0440 8d048508000000 4839c8');j('0f85','bad')
    # r12 original, r13 batch cursor, r14 scratch, r15 remaining, ebx count
    h('53 4154 4155 4156 4157 4989fc 4989d5 4d89c6 448b7a04 31d2')
    j('e8','snapshot')
    h('4885c0');j('0f88','end')
    h('413b4500');j('0f85','stale')
    h('83f8ff');j('0f84','overflow')
    h('418b5c2408 8d4b02 4c89e6 4c89f7 f348a5 41ff4604 4983c508')
    L('step');h('498d7e0c 89de 418b5504');j('e8','lower')
    h('4d8d44c60c 458b4d00 458b5504 458b5d08 39d8');j('0f84','missing')
    h('453910');j('0f85','missing')
    for i,label in [(1,'put'),(2,'del'),(3,'duplicate'),(4,'predicate')]:
        h('4183f9%02x'%i);j('0f84',label)
    j('e9','invalid')
    L('predicate');h('45395804');j('0f85','stale');j('e9','advance')
    L('del');h('4585db');j('0f85','invalid')
    h('ffcb 89d9 29c1 4c89c7 498d7008 f348a5');j('e9','advance')
    L('missing');h('4183f902');j('0f84','absent')
    h('4183f904');j('0f84','absent')
    h('4183f901');j('0f84','insert')
    h('4183f903');j('0f85','invalid')
    L('insert');h('81fb00040000');j('0f83','full')
    h('89d9 29c1 498d7cde0c 488d77f8 fd f348a5 fc ffc3')
    L('put');h('458910 45895804')
    L('advance');h('4983c50c 41ffcf');j('0f85','step')
    h('41895e08 4c89f7 8d34dd10000000 ba01000000');j('e8','snapshot')
    h('4885c0');j('0f88','end')
    h('8d04dd10000000');j('e9','end')
    for error,value in [('invalid',-22),('stale',-11),('full',-28),('absent',-2),
                        ('duplicate',-17),('overflow',-75)]:
        L(error);h('48c7c0'+imm(value));j('e9','end')
    L('end');h('415f 415e 415d 415c 5b c3')
    refuse(a)
    L('snapshot');a.b.extend(snapshot())
    L('lower');a.b.extend(lower())
    return a.finish()


def store(t):
    # db(dirfd,request,length,output,capacity). No writes before full validation.
    a = Image()
    h,j,L = a.h,a.rel,a.label
    for op,cc in [('85ff','88'),('4885f6','84'),('488d42fc 483d080c0000','87'),
                  ('4889f0 4801d0','82'),('4885c9','84'),('4981f810200000','82'),
                  ('488d8110200000 4839c8','82')]:
        h(op);j('0f'+cc,'bad')
    # r12 opened independent directory, r13 input, r14 size, r15 output.
    # Private stack holds two physical slots and a scratch transaction.
    h('53 55 4154 4155 4156 4157 4881ec08610000 4989f5 4989d6 4989cf')
    j('488d35','dot');h('ba00000900 b801010000 0f05 4885c0');j('0f88','done')
    h('4189c4 89c7 be06000000 b849000000 0f05 4885c0');j('0f88','finish')
    h('4489e7');j('488d35','even');h('4889e2');j('e8','slot')
    h('4883f8fb');j('0f84','finish')
    h('4889c5 4885c0');j('0f8e','oddslot')
    h('a801');j('0f84','oddslot')
    h('48c7c5b6ffffff')
    L('oddslot');h('4489e7');j('488d35','odd');h('488d942420200000');j('e8','slot')
    h('4883f8fb');j('0f84','finish')
    h('4885c0');j('0f8e','choose')
    h('a801');j('0f85','choose')
    h('48c7c0b6ffffff')
    L('choose');h('4889e3 4839c5');j('0f8d','evenhigher')
    h('488d9c2420200000 4885c0');j('0f8f','request');j('e9','corrupt')
    L('evenhigher');h('4885ed');j('0f8f','request')
    h('4809e8');j('0f85','corrupt')
    # No slots yet. Create a generation-zero empty snapshot in memory.
    h('48b8505a443100000000 488903 c7430800000000 4889df be10000000 ba01000000')
    j('e8','snapshot')
    L('request');h('418b4500 83f802');j('0f84','commit')
    h('85c0');j('0f84','get')
    h('83f801');j('0f85','invalid')
    h('4983fe04');j('0f85','invalid')
    h('8b4b08 8d0ccd10000000 4889de');j('e9','return')
    L('get');h('4983fe08');j('0f85','invalid')
    h('488d7b0c 8b7308 418b5504');j('e8','lower')
    h('3b4308');j('0f83','absent')
    h('418b5504 3954c30c');j('0f85','absent')
    h('8b54c310 8b4304 418907 41895704 b808000000');j('e9','finish')
    L('commit')
    h('4889df 8b7308 8d34f510000000 498d5504 498d4efc 4c8d842440400000 41b910200000')
    j('e8','tx')
    h('4885c0');j('0f88','finish')
    h('4889c5 4489e7');j('e8','recover')
    h('4885c0');j('0f88','finish')
    h('4489e7 488d942440400000 4889e9 f6420401');j('0f84','saveeven')
    j('488d35','odd');j('e9','save')
    L('saveeven');j('488d35','even')
    L('save');j('e8','publish')
    h('4885c0');j('0f88','finish')
    h('488db42440400000 4889e9')
    L('return');h('4c89ff 4889c8 f3a4');j('e9','finish')
    for label,err in [('invalid',-22),('absent',-2),('corrupt',-74)]:
        L(label);h('48c7c0'+imm(err));j('e9','finish')
    L('finish');h('4889c3 4489e7 b803000000 0f05 4889d8')
    L('done');h('4881c408610000 415f 415e 415d 415c 5d 5b c3')
    refuse(a)

    # slot returns 0 if absent, positive generation if valid, -74 if
    # corrupt and -5 on I/O error. Refuse to recover across I/O errors.
    L('slot');h('4154 4155 4156 4989d4 4889f2 be01000000');j('e8','fs')
    h('4883f8fe');j('0f84','missing')
    h('4885c0');j('0f88','io')
    h('4189c5 4531f6')
    L('read');h('4489ef 4b8d3434 ba11200000 4429f2 31c0 0f05 4883f8fc');j('0f84','read')
    h('4885c0');j('0f88','readfailed');j('0f84','eof')
    h('4101c6 4181fe11200000');j('0f82','read')
    L('eof');h('4489ef b803000000 0f05 4885c0');j('0f88','io')
    h('4c89e7 4489f6 31d2');j('e8','snapshot')
    h('4885c0');j('0f8f','slotend')
    h('48c7c0b6ffffff');j('e9','slotend')
    L('readfailed');h('4489ef b803000000 0f05')
    L('io');h('48c7c0fbffffff');j('e9','slotend')
    L('missing');h('31c0')
    L('slotend');h('415e 415d 415c c3')
    L('dot');a.b.extend(b'.\0')
    L('even');a.b.extend(b'table.a\0')
    L('odd');a.b.extend(b'table.b\0')
    L('snapshot');a.b.extend(snapshot())
    L('lower');a.b.extend(lower())
    L('tx');a.b.extend(transaction())
    entries = {i:b for i,v,b,align,kind in t}
    for tag,i in [('fs',238),('publish',239),('recover',240)]:
        L(tag);a.b.extend(entries[i])
    return a.finish()


def records(t):
    return [(247,snapshot()), (248,lower()), (249,transaction()), (250,store(t))]


def code():
    # pz-db uses private directory FD 3 and consumes exactly one stdin request.
    a = Program([100,101,250])
    h,j,L,e = a.h,a.rel,a.label,a.ext
    h('4881ec00400000 4531e4')
    L('input');h('31ff 4a8d3424 ba0d0c0000 4429e2');e(100);a.guard()
    j('0f84','query')
    h('4101c4 4181fc0c0c0000');j('0f87','fail');j('e9','input')
    L('query');h('bf03000000 4889e6 4489e2 488d8c2400100000 41b810200000');e(250);a.guard()
    h('4889c2 bf01000000 488db42400100000');e(101);a.guard()
    a.exits()
    return a.result()
