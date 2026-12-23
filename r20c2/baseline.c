/* Conventional C comparison only; not part of native binary production. */
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
#ifdef SIMD
#include <emmintrin.h>
#endif
typedef struct {uint64_t bytes, lines, words; unsigned inword;} Stats;
static void scalar(Stats *s,const unsigned char *b,size_t n) {
    for(size_t i=0;i<n;i++){
        unsigned c=b[i];
        if(c==10)s->lines++;
        if(c==32||(c>=9&&c<=13))s->inword=0;
        else if(!s->inword){s->words++;s->inword=1;}
    }
}
#ifdef SIMD
__attribute__((target("sse2,popcnt")))
static void vector(Stats *s,const unsigned char *b,size_t n) {
    const __m128i a=_mm_set1_epi8(8),z=_mm_set1_epi8(14),
        space=_mm_set1_epi8(32),lf=_mm_set1_epi8(10);
    uint64_t lines=0,words=0; unsigned prev=s->inword;
    while(n>=16){
        __m128i x=_mm_loadu_si128((const __m128i*)b);
        lines+=__builtin_popcount((unsigned)_mm_movemask_epi8(_mm_cmpeq_epi8(x,lf)));
        __m128i ws=_mm_or_si128(_mm_cmpeq_epi8(x,space),
            _mm_and_si128(_mm_cmpgt_epi8(x,a),_mm_cmpgt_epi8(z,x)));
        unsigned m=(unsigned)_mm_movemask_epi8(ws)^65535u;
        words+=__builtin_popcount(m&~((m<<1)|prev));
        prev=m>>15; b+=16;n-=16;
    }
    s->lines+=lines;s->words+=words;s->inword=prev;
    scalar(s,b,n);
}
#endif
int main(int argc,char**argv){
    (void)argv;if(argc!=1)return 1;
    unsigned char b[16384];Stats s={0};
#ifdef AUDIT
    uint32_t crc=~0u,table[256];
    for(unsigned i=0;i<256;i++){
        uint32_t x=i;
        for(unsigned j=0;j<8;j++)x=(x>>1)^((0u-(x&1u))&0xedb88320u);
        table[i]=x;
    }
#endif
    for(;;){
        ssize_t n=read(0,b,sizeof b);
        if(n<0){if(errno==EINTR)continue;return 1;}
        if(!n)break;
        s.bytes+=(uint64_t)n;
#ifdef SIMD
        if(__builtin_cpu_supports("popcnt"))vector(&s,b,(size_t)n);
        else scalar(&s,b,(size_t)n);
#else
        scalar(&s,b,(size_t)n);
#endif
#ifdef AUDIT
        for(ssize_t i=0;i<n;i++)crc=(crc>>8)^table[(crc^b[i])&255];
#endif
    }
#ifdef AUDIT
    return dprintf(1,"%" PRIu64 " %" PRIu64 " %" PRIu64 " %08" PRIx32 "\n",s.bytes,s.lines,s.words,~crc)<0;
#else
    return dprintf(1,"%" PRIu64 " %" PRIu64 " %" PRIu64 "\n",s.bytes,s.lines,s.words)<0;
#endif
}
