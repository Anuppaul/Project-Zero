/* Conventional C baseline, not used in native production. */
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
#include <immintrin.h>
#ifndef READ_SIZE
#define READ_SIZE 16384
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
__attribute__((target("avx2,popcnt")))
static void vector(Stats *s,const unsigned char *b,size_t n) {
    const __m256i lf=_mm256_set1_epi8(10);
#ifdef LOOKUP
    const __m128i table=_mm_setr_epi8(32,-128,-128,-128,-128,-128,-128,-128,-128,9,10,11,12,13,-128,-128);
    const __m256i lut=_mm256_broadcastsi128_si256(table);
#else
    const __m256i a=_mm256_set1_epi8(8),z=_mm256_set1_epi8(14),space=_mm256_set1_epi8(32);
#endif
    uint64_t lines=0,words=0; unsigned prev=s->inword;
    while(n>=32){
        __m256i x=_mm256_loadu_si256((const __m256i*)b);
        lines+=__builtin_popcount((unsigned)_mm256_movemask_epi8(_mm256_cmpeq_epi8(x,lf)));
#ifdef LOOKUP
        __m256i ws=_mm256_cmpeq_epi8(_mm256_shuffle_epi8(lut,x),x);
#else
        __m256i ws=_mm256_or_si256(_mm256_cmpeq_epi8(x,space),_mm256_and_si256(_mm256_cmpgt_epi8(x,a),_mm256_cmpgt_epi8(z,x)));
#endif
        unsigned m=~(unsigned)_mm256_movemask_epi8(ws);
        words+=__builtin_popcount(m&~((m<<1)|prev));
        prev=m>>31;b+=32;n-=32;
    }
    s->lines+=lines;s->words+=words;s->inword=prev;
    scalar(s,b,n);
}
int main(int argc,char**argv){
    (void)argv;if(argc!=1)return 1;
    unsigned char b[READ_SIZE];Stats s={0};
#ifdef AUDIT
    uint32_t crc=~0u,table[256];
    for(unsigned i=0;i<256;i++){
        uint32_t x=i;
        for(unsigned j=0;j<8;j++)x=(x>>1)^((0u-(x&1u))&0xedb88320u);
        table[i]=x;
    }
#endif
    int available=__builtin_cpu_supports("avx2")&&__builtin_cpu_supports("popcnt");
    for(;;){
        ssize_t n=read(0,b,sizeof b);
        if(n<0){if(errno==EINTR)continue;return 1;}
        if(!n)break;
        s.bytes+=(uint64_t)n;
        if(available)vector(&s,b,(size_t)n);
        else scalar(&s,b,(size_t)n);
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
