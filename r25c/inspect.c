#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#define MAX 1048576u
#define NO UINT32_MAX
static unsigned char in[0x102001],report[80];
static uint32_t u32(const unsigned char*p){uint32_t n;memcpy(&n,p,4);return n;}
static uint64_t u64(const unsigned char*p){uint64_t n;memcpy(&n,p,8);return n;}
static uint16_t u16(const unsigned char*p){uint16_t n;memcpy(&n,p,2);return n;}
static void w32(unsigned char*p,uint32_t n){memcpy(p,&n,4);}
static int zero(const unsigned char*p,size_t n){for(size_t i=0;i<n;i++)if(p[i])return 0;return 1;}
static int send(uint32_t status,uint32_t idx){
 if(status){memset(report,0,80);w32(report+8,status);w32(report+28,idx);}
 memcpy(report,"PZINSP01",8);size_t off=0;while(off<80){ssize_t k=write(1,report+off,80-off);if(k<0&&errno==EINTR)continue;if(k<=0)return 3;off+=(size_t)k;}return (int)status;
}
int main(int argc,char **argv){
 (void)argv;if(argc!=1)return 1;
 size_t total=0;for(;;){if(total==sizeof in)return send(2,NO);ssize_t k=read(0,in+total,sizeof in-total);if(k<0&&errno==EINTR)continue;if(k<0)return 3;if(!k)break;total+=(size_t)k;}
 if(total<8)return send(2,NO);
 unsigned char*b=in,*side=NULL;uint32_t size=(uint32_t)total,count=0;
 if(!memcmp(in,"PZIN",4)){if(total<16||memcmp(in,"PZINS01\0",8))return send(2,NO);size=u32(in+8);count=u32(in+12);if(size>MAX||!count||count>256||total!=16u+size+16u*count)return send(2,NO);b=in+16;side=b+size;}
 else if(size>MAX)return send(2,NO);
 if(size<64||memcmp(b,"\177ELF\2\1\1",7)||!zero(b+7,9)||u16(b+16)!=2||u16(b+18)!=62||u32(b+20)!=1||u64(b+32)!=64||u64(b+40)||u32(b+48)||u16(b+52)!=64||u16(b+54)!=56||!zero(b+58,6))return send(4,NO);
 uint32_t n=u16(b+56);if(n!=2&&n!=4)return send(4,NO);uint32_t header=64+56*n;
 if(size<header)return send(4,NO);
 unsigned char*p=b+header-56;if(u32(p)!=0x6474e551||u32(p+4)!=6||!zero(p+8,40)||u64(p+48)!=16)return send(4,NO);
 uint32_t prev=0;for(uint32_t i=0;i<n-1;i++){p=b+64+56*i;if(i&&zero(p,56))continue;
 uint32_t off=(prev+4095)&-4096,flags=i==0?5:i==1?4:6;uint64_t fs=u64(p+32),ms=u64(p+40);
 if(u32(p)!=1||u32(p+4)!=flags||u64(p+8)!=off||u64(p+16)!=0x400000u+off||u64(p+24)!=0x400000u+off||u64(p+48)!=4096||!ms||ms>MAX||fs>ms||(i!=2&&fs!=ms)||off+ms>MAX||off+fs>size||(!i&&fs<=header)||!zero(b+prev,off-prev))return send(5,i);
 unsigned char*q=report+32+16*i;w32(q,off);w32(q+4,(uint32_t)fs);w32(q+8,(uint32_t)ms);w32(q+12,flags);prev=off+(uint32_t)fs;}
 if(prev!=size)return send(5,n-2);
 uint64_t entry=u64(b+24);if(entry<0x400000u+header||entry>=0x400000u+u32(report+36))return send(6,NO);
 uint32_t end=0;
 for(uint32_t i=0;i<count;i++){p=side+16*i;uint32_t src=u32(p),dst=u32(p+4),k=u32(p+8),w=k==1?4:8;
 if((k!=1&&k!=2)||u32(p+12)||src<end||src<header||dst<header||src>=MAX||dst>=MAX||src>MAX-w)return send(7,i);
 int source=0,target=0;for(uint32_t j=0;j<3;j++){unsigned char*q=report+32+16*j;uint32_t off=u32(q),fs=u32(q+4),ms=u32(q+8);if(ms&&src>=off&&src+w<=off+fs)source=1;if(ms&&dst>=off&&dst<off+ms)target=1;}
 if(!source||!target||(k==1?u32(b+src)!=dst-src-4:u64(b+src)!=0x400000u+dst))return send(7,i);
 end=src+w;}
 w32(report+12,n==2?1:2);w32(report+16,size);w32(report+20,(uint32_t)(entry-0x400000));w32(report+24,count);w32(report+28,NO);return send(0,NO);
}
