/* Conventional comparison only. Identical wire format / CAS / fsync contract. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <stdio.h>
#include <string.h>
#include <nmmintrin.h>
#ifndef MODE
#define MODE 0
#endif
#define MAX (16+256*4096)
static const char current[]="versions.pzt",pending[]=".pz-txn-pending";
static const uint64_t magic=0x3156545a50ULL;
static uint64_t u64(const void *p){uint64_t x;memcpy(&x,p,8);return x;}
static uint32_t u32(const void *p){uint32_t x;memcpy(&x,p,4);return x;}
static void set64(void *p,uint64_t x){memcpy(p,&x,8);}
static ssize_t fill(int fd,void *p,size_t n){
    size_t k=0;while(k<n){ssize_t r=read(fd,(char*)p+k,n-k);if(r<0&&errno==EINTR)continue;if(r<0)return -1;if(!r)break;k+=r;}return k;
}
static int put(int fd,const void *p,size_t n){
    while(n){ssize_t r=write(fd,p,n);if(r<0&&errno==EINTR)continue;if(r<=0)return 1;p=(const char*)p+r;n-=r;}return 0;
}
static uint32_t crc(const unsigned char *p){
    uint64_t c=0xffffffffu;
    for(size_t i=0;i<4088;i+=8)c=_mm_crc32_u64(c,u64(p+i));
    return ~_mm_crc32_u32((uint32_t)c,u32(p+4088));
}
static int valid(const unsigned char *p,uint64_t gen){
    uint32_t n=u32(p+8);
    if(u64(p)!=gen||u32(p+12)!=0x31545a50u||n<1||n>15)return 0;
    uint64_t last=0;
    for(uint32_t i=0;i<n;i++){
        const unsigned char *e=p+16+i*256;
        uint64_t id=u64(e);uint32_t size=u32(e+8);
        if(id<=last||(size>240&&size!=UINT32_MAX)||u32(e+12))return 0;
        last=id;
    }
    return crc(p)==u32(p+4092);
}
static int syncfd(int fd){int r;do r=fsync(fd);while(r<0&&errno==EINTR);return r;}
static int cleanup(int d){int r;do r=unlinkat(d,pending,0);while(r<0&&errno==EINTR);return r<0&&errno==ENOENT?0:r;}
static int openflags(int d,const char *p,int flags){int r;do r=openat(d,p,flags,0600);while(r<0&&errno==EINTR);return r;}
static int lockfd(int d){int r;do r=flock(d,LOCK_EX);while(r<0&&errno==EINTR);return r;}
static int operation(int d){
    unsigned char b[MAX+4097];size_t n;uint64_t count;
    if((MODE==0||MODE==3)&&(lockfd(d)||cleanup(d)))return 1;
    if(MODE==3&&syncfd(d))return 1;
    int f=openflags(d,current,O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC);
    if(f<0){
        if(errno!=ENOENT)return 1;
        if(MODE!=0)return 4;
        set64(b,magic);set64(b+8,0);n=16;count=0;
    }else{
        struct stat st;
        if(fstat(f,&st)||!S_ISREG(st.st_mode)){close(f);return 1;}
        ssize_t got=fill(f,b,MAX+1);if(close(f)||got<16)return 1;
        n=got;count=u64(b+8);
        if(u64(b)!=magic||count<1||count>256||n!=16+count*4096)return 1;
        for(uint64_t i=0;i<count;i++)if(!valid(b+16+i*4096,i+1))return 1;
    }
    if(MODE==2||MODE==3)return 0;
    if(MODE==4)return put(1,b,n);
    if(MODE==1){
        if(fill(0,b+n,17)!=16)return 1;
        uint64_t g=u64(b+n),id=u64(b+n+8);
        if(!id)return 1;
        if(g==UINT64_MAX)g=count;
        if(g>count)return 4;
        while(g){
            unsigned char *r=b+16+(--g)*4096;
            for(uint32_t i=0;i<u32(r+8);i++){
                unsigned char *e=r+16+i*256;
                if(u64(e)==id){uint32_t size=u32(e+8);return size==UINT32_MAX?4:put(1,e+16,size);}
            }
        }
        return 4;
    }
    if(fill(0,b+n,4097)!=4096||!valid(b+n,u64(b+n)))return 1;
    if(u64(b+n)!=count+1)return 5;
    if(count==256)return 6;
    set64(b+8,count+1);n+=4096;
    f=openflags(d,pending,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW);
    if(f<0)return 1;
    if(put(f,b,n)||syncfd(f)){close(f);cleanup(d);return 1;}
    if(close(f)){cleanup(d);return 1;}
    if(renameat(d,pending,d,current)||syncfd(d))return 2;
    return 0;
}
int main(int argc,char **argv){
    if(argc!=2||!__builtin_cpu_supports("sse4.2"))return 1;
    int d=openflags(AT_FDCWD,argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    if(d<0)return 1;int r=operation(d);close(d);return r;
}
