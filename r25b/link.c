#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#define MAX 1048576u
static unsigned char in[0x102001],out[MAX];
typedef struct {uint32_t off,fs,ms,k;} Comp;
static Comp meta[32];
static uint32_t u32(const unsigned char*p){uint32_t n;memcpy(&n,p,4);return n;}
static void w16(unsigned char*p,uint16_t n){memcpy(p,&n,2);}
static void w32(unsigned char*p,uint32_t n){memcpy(p,&n,4);}
static void w64(unsigned char*p,uint64_t n){memcpy(p,&n,8);}
static void segment(uint32_t k,uint32_t off,uint32_t fs,uint32_t ms){
 unsigned char*p=out+64+56*k;w32(p,1);w32(p+4,k==0?5:k==1?4:6);w64(p+8,off);w64(p+16,0x400000u+off);w64(p+24,0x400000u+off);w64(p+32,fs);w64(p+40,ms);w64(p+48,4096);
}
int main(int argc,char **argv){
 (void)argv;if(argc!=1)return 1;
 size_t total=0;for(;;){if(total==sizeof in)return 2;ssize_t k=read(0,in+total,sizeof in-total);if(k<0&&errno==EINTR)continue;if(k<0)return 3;if(!k)break;total+=(size_t)k;}
 if(total<32||memcmp(in,"PZLAY02\0",8)||u32(in+28))return 2;
 uint32_t n=u32(in+8),r=u32(in+12),ei=u32(in+16),eo=u32(in+20),ps=u32(in+24);
 if(!n||n>32||r>256||!ps||ps>MAX)return 2;
 size_t pos=32+16*n+24*r;if(pos+ps!=total)return 2;
 uint32_t end=288,memend=288,start=0,kind=0;
 for(uint32_t i=0;i<n;i++){
 const unsigned char*p=in+32+16*i;uint32_t fs=u32(p),ms=u32(p+4),a=u32(p+8),k=u32(p+12);
 if(k>2||k<kind||(!i&&k)||!ms||ms>MAX||fs>ms||!a||a>4096||(a&(a-1))||(fs!=ms&&(k!=2||i!=n-1)))return 2;
 if(k!=kind){segment(kind,start,end-start,memend-start);start=(end+4095)&-4096;end=start;kind=k;}
 uint32_t off=(end+a-1)&-a;if(off>MAX||ms>MAX-off||pos+fs>total)return 2;
 meta[i]=(Comp){off,fs,ms,k};memcpy(out+off,in+pos,fs);pos+=fs;end=off+fs;memend=off+ms;
 }
 segment(kind,start,end-start,memend-start);
 if(pos!=total||ei>=n||meta[ei].k!=0||eo>=meta[ei].fs)return 2;
 uint32_t prev=0;
 for(uint32_t j=0;j<r;j++){const unsigned char*p=in+32+16*n+24*j;uint32_t si=u32(p),so=u32(p+4),ti=u32(p+8),to=u32(p+12),k=u32(p+16);if(si>=n||ti>=n||(k!=1&&k!=2)||u32(p+20))return 2;
 uint32_t w=k==1?4:8;if(meta[si].fs<w||so>meta[si].fs-w||to>=meta[ti].ms)return 2;
 uint32_t src=meta[si].off+so,dst=meta[ti].off+to;if(src<prev)return 2;for(uint32_t i=0;i<w;i++)if(out[src+i])return 2;
 prev=src+w;if(k==1)w32(out+src,dst-src-4);else w64(out+src,0x400000u+dst);}
 memcpy(out,"\177ELF\2\1\1",7);w16(out+16,2);w16(out+18,62);w32(out+20,1);w64(out+24,0x400000u+meta[ei].off+eo);w64(out+32,64);w16(out+52,64);w16(out+54,56);w16(out+56,4);
 w32(out+232,0x6474e551);w32(out+236,6);w64(out+280,16);
 size_t p=0;while(p<end){ssize_t k=write(1,out+p,end-p);if(k<0&&errno==EINTR)continue;if(k<=0)return 3;p+=(size_t)k;}return 0;
}
