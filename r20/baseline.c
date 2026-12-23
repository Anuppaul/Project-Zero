/* Conventional comparison only: same buffer size and algorithms. */
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
#include <errno.h>
#include <inttypes.h>
int main(int argc, char **argv) {
    (void)argv;
    if(argc!=1) return 1;
    unsigned char buf[16384];
#ifdef CRC
    uint32_t crc=~0u,table[256];
    for(unsigned i=0;i<256;i++){
        uint32_t x=i;
        for(unsigned j=0;j<8;j++) x=(x>>1)^((0u-(x&1u))&0xedb88320u);
        table[i]=x;
    }
#else
    uint64_t bytes=0,lines=0,words=0;
    int inword=0;
#endif
    for(;;){
        ssize_t n=read(0,buf,sizeof buf);
        if(n<0){if(errno==EINTR)continue;return 1;}
        if(!n)break;
#ifdef CRC
        for(ssize_t i=0;i<n;i++)crc=(crc>>8)^table[(crc^buf[i])&255];
#else
        bytes+=(uint64_t)n;
        for(ssize_t i=0;i<n;i++){
            unsigned c=buf[i];
            if(c==10)lines++;
            if(c==32||(c>=9&&c<=13))inword=0;
            else if(!inword){words++;inword=1;}
        }
#endif
    }
#ifdef CRC
    return dprintf(1,"%08" PRIx32 "\n",~crc)<0;
#else
    return dprintf(1,"%" PRIu64 " %" PRIu64 " %" PRIu64 "\n",bytes,lines,words)<0;
#endif
}
