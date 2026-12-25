#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#define MAX 1048576u
static unsigned char in[0x102001],out[MAX];
typedef struct {uint32_t off,len;} Component;
static Component meta[32];
static uint32_t u32(const unsigned char*p){uint32_t n;memcpy(&n,p,4);return n;}
static void w32(unsigned char*p,uint32_t n){memcpy(p,&n,4);}
static void w64(unsigned char*p,uint64_t n){memcpy(p,&n,8);}
static void w16(unsigned char*p,uint16_t n){memcpy(p,&n,2);}
int main(int argc,char **argv){
 (void)argv;if(argc!=1)return 1;
 size_t total=0;for(;;){if(total==sizeof in)return 2;ssize_t k=read(0,in+total,sizeof in-total);if(k<0&&errno==EINTR)continue;if(k<0)return 3;if(!k)break;total+=(size_t)k;}
 if(total<32||memcmp(in,"PZLAY01\0",8)||u32(in+28))return 2;
 uint32_t n=u32(in+8),r=u32(in+12),ei=u32(in+16),eo=u32(in+20),ps=u32(in+24);
 if(!n||n>32||r>256||!ps||ps>MAX)return 2;
 size_t pos=32+8*n+24*r;if(pos+ps!=total)return 2;
 uint32_t end=176;
 for(uint32_t i=0;i<n;i++){uint32_t len=u32(in+32+8*i),a=u32(in+36+8*i);if(!len||len>MAX||!a||a>4096||(a&(a-1)))return 2;
 uint32_t off=(end+a-1)&-a;if(off>MAX||len>MAX-off||pos+len>total)return 2;meta[i]=(Component){off,len};memcpy(out+off,in+pos,len);pos+=len;end=off+len;}
 if(pos!=total||ei>=n||eo>=meta[ei].len)return 2;
 uint32_t prev=0;
 for(uint32_t j=0;j<r;j++){const unsigned char*p=in+32+8*n+24*j;uint32_t si=u32(p),so=u32(p+4),ti=u32(p+8),to=u32(p+12),kind=u32(p+16);if(si>=n||ti>=n||(kind!=1&&kind!=2)||u32(p+20))return 2;
 uint32_t w=kind==1?4:8;if(meta[si].len<w||so>meta[si].len-w||to>=meta[ti].len)return 2;
 uint32_t src=meta[si].off+so,dst=meta[ti].off+to;if(src<prev)return 2;
 for(uint32_t i=0;i<w;i++)if(out[src+i])return 2;
 prev=src+w;if(kind==1)w32(out+src,dst-src-4);else w64(out+src,0x400000u+dst);
 }
 memcpy(out,"\177ELF\2\1\1",7);w16(out+16,2);w16(out+18,62);w32(out+20,1);w64(out+24,0x400000u+meta[ei].off+eo);w64(out+32,64);w16(out+52,64);w16(out+54,56);w16(out+56,2);
 w32(out+64,1);w32(out+68,5);w64(out+80,0x400000);w64(out+88,0x400000);w64(out+96,end);w64(out+104,end);w64(out+112,4096);w32(out+120,0x6474e551);w32(out+124,6);w64(out+168,16);
 size_t p=0;while(p<end){ssize_t k=write(1,out+p,end-p);if(k<0&&errno==EINTR)continue;if(k<=0)return 3;p+=(size_t)k;}return 0;
}
