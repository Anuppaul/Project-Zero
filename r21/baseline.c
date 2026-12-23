/* C baseline only, same record format and scalar CRC-32 algorithm. */
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <unistd.h>
#ifndef MODE
#define MODE 0
#endif
static ssize_t fill(int fd, void *p,size_t n){
    unsigned char *b=p;size_t done=0;
    while(done<n){
        ssize_t r=read(fd,b+done,n-done);
        if(r<0){if(errno==EINTR)continue;return -1;}
        if(!r)break;
        done+=(size_t)r;
    }
    return (ssize_t)done;
}
static int put(int fd,const void *p,size_t n){
    const unsigned char *b=p;
    while(n){
        ssize_t r=write(fd,b,n);
        if(r<0&&errno==EINTR)continue;
        if(r<=0)return 1;
        b+=r;n-=(size_t)r;
    }
    return 0;
}
static void init(uint32_t t[256]){
    for(unsigned i=0;i<256;i++){uint32_t x=i;
        for(unsigned j=0;j<8;j++)x=(x>>1)^((0u-(x&1u))&0xedb88320u);
        t[i]=x;
    }
}
static uint32_t crc(const uint32_t t[256],const unsigned char *b,size_t n){
    uint32_t c=~0u;
    for(size_t i=0;i<n;i++)c=(c>>8)^t[(c^b[i])&255];
    return ~c;
}
typedef struct {uint32_t size,crc;uint64_t seq;} Header;
_Static_assert(sizeof(Header)==16,"wire header layout");
int main(int argc,char **argv){
    (void)argv;if(argc!=1)return 1;
    const unsigned char magic[8]={'P','Z','R','F',1,0,0,0};
    unsigned char b[16384];uint32_t t[256];init(t);
    uint64_t seq=0;Header h;
    if(MODE==0){
        if(put(1,magic,8))return 1;
        for(;;){
            ssize_t n=fill(0,b,sizeof b);if(n<0)return 1;
            h=(Header){(uint32_t)n,crc(t,b,(size_t)n),seq};
            if(put(1,&h,sizeof h))return 1;
            if(!n)return 0;
            if(put(1,b,(size_t)n)||++seq==0)return 1;
        }
    }
    if(fill(0,b,8)!=8||memcmp(b,magic,8))return 1;
    for(;;){
        if(fill(0,&h,sizeof h)!=sizeof h||h.seq!=seq||h.size>sizeof b)return 1;
        if(!h.size)return h.crc!=0||fill(0,b,1)!=0;
        if(fill(0,b,h.size)!=h.size||crc(t,b,h.size)!=h.crc)return 1;
        if(MODE==1&&put(1,b,h.size))return 1;
        if(++seq==0)return 1;
    }
}
