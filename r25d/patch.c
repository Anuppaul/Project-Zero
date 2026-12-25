#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#define MAX 1048576u
static unsigned char in[0x202001],out[MAX];
extern const unsigned char _binary_sha256_bin_start[];
typedef int (*hash_fn)(const void*,size_t,void*);
static int sha(const void*p,size_t n,void*d){return ((hash_fn)(uintptr_t)_binary_sha256_bin_start)(p,n,d);}
static uint32_t u32(const unsigned char*p){uint32_t n;memcpy(&n,p,4);return n;}
int main(int argc,char **argv){
 (void)argv;if(argc!=1)return 1;
 size_t total=0;for(;;){if(total==sizeof in)return 2;ssize_t k=read(0,in+total,sizeof in-total);if(k<0&&errno==EINTR)continue;if(k<0)return 3;if(!k)break;total+=(size_t)k;}
 if(total<88||memcmp(in,"PZPAT01\0",8)||u32(in+20))return 2;
 uint32_t bs=u32(in+8),ns=u32(in+12),n=u32(in+16);if(!bs||bs>MAX||!ns||ns>MAX||!n||n>256)return 2;
 size_t pos=88+16*n;if(pos+bs>total)return 2;
 const unsigned char*old=in+pos;pos+=bs;unsigned char d[32];if(sha(old,bs,d))return 3;if(memcmp(d,in+24,32))return 4;
 uint32_t end=0,prev=UINT32_MAX,olen=0;
 for(uint32_t i=0;i<n;i++){
 const unsigned char*p=in+88+16*i;uint32_t off=u32(p),ol=u32(p+4),nl=u32(p+8);
 if(u32(p+12)||off>bs||(prev!=UINT32_MAX&&off<=prev)||off<end||ol>bs-off||(!ol&&!nl)||nl>ns)return 2;
 uint32_t gap=off-end;if(gap>ns-olen)return 2;memcpy(out+olen,old+end,gap);olen+=gap;
 if(pos+nl>total||nl>ns-olen)return 2;
 memcpy(out+olen,in+pos,nl);olen+=nl;pos+=nl;end=off+ol;prev=off;
 }
 if(pos!=total||bs-end!=ns-olen)return 2;
 memcpy(out+olen,old+end,bs-end);if(sha(out,ns,d))return 3;if(memcmp(d,in+56,32))return 5;
 size_t p=0;while(p<ns){ssize_t k=write(1,out+p,ns-p);if(k<0&&errno==EINTR)continue;if(k<=0)return 3;p+=(size_t)k;}return 0;
}
