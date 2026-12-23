/* Conventional C baseline only; matches R21-B format and durability barriers. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
#ifndef MODE
#define MODE 0
#endif
static const char pending[]=".pz-pending",current[]="current.pzrf";
static const unsigned char magic[8]={'P','Z','R','F',1,0,0,0};
static ssize_t fill(int fd,void *p,size_t n){
    unsigned char *b=p;size_t done=0;
    while(done<n){ssize_t r=read(fd,b+done,n-done);
        if(r<0){if(errno==EINTR)continue;return -1;}
        if(!r)break;
        done+=(size_t)r;
    }return (ssize_t)done;
}
static int put(int fd,const void *p,size_t n){
    const unsigned char *b=p;
    while(n){ssize_t r=write(fd,b,n);
        if(r<0&&errno==EINTR)continue;
        if(r<=0)return 1;
        b+=r;n-=(size_t)r;
    }return 0;
}
static void init(uint32_t t[256]){
    for(unsigned i=0;i<256;i++){uint32_t x=i;
        for(unsigned j=0;j<8;j++)x=(x>>1)^((0u-(x&1u))&0xedb88320u);
        t[i]=x;
    }
}
static uint32_t crc(const uint32_t t[256],const unsigned char *b,size_t n){
    uint32_t c=~0u;for(size_t i=0;i<n;i++)c=(c>>8)^t[(c^b[i])&255];return ~c;
}
typedef struct {uint32_t size,crc;uint64_t seq;} Header;
typedef struct {Header h;unsigned char data[16384];} Frame;
_Static_assert(sizeof(Header)==16&&offsetof(Frame,data)==16,"record layout");
static int pack(int in,int out){
    Frame f;uint32_t t[256];init(t);uint64_t seq=0;
    if(put(out,magic,8))return 1;
    for(;;){
        ssize_t n=fill(in,f.data,sizeof f.data);if(n<0)return 1;
        f.h=(Header){(uint32_t)n,crc(t,f.data,(size_t)n),seq};
        if(put(out,&f,sizeof(Header)+(size_t)n))return 1;
        if(!n)return 0;
        if(++seq==0)return 1;
    }
}
static int parse(int in,int emit){
    unsigned char b[16384];uint32_t t[256];init(t);uint64_t seq=0;Header h;
    if(fill(in,b,8)!=8||memcmp(b,magic,8))return 1;
    for(;;){
        if(fill(in,&h,sizeof h)!=sizeof h||h.seq!=seq||h.size>sizeof b)return 1;
        if(!h.size)return h.crc!=0||fill(in,b,1)!=0;
        if(fill(in,b,h.size)!=h.size||crc(t,b,h.size)!=h.crc)return 1;
        if(emit&&put(1,b,h.size))return 1;
        if(++seq==0)return 1;
    }
}
static int open_dir(const char *p){int r;do r=open(p,O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);while(r<0&&errno==EINTR);return r;}
static int lock_dir(int d){int r;do r=flock(d,LOCK_EX);while(r<0&&errno==EINTR);return r;}
static int sync_fd(int d){int r;do r=fsync(d);while(r<0&&errno==EINTR);return r;}
static int cleanup(int d){int r;do r=unlinkat(d,pending,0);while(r<0&&errno==EINTR);return r<0&&errno==ENOENT?0:r;}
static int temp(int d){int r;do r=openat(d,pending,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);while(r<0&&errno==EINTR);return r;}
static int snapshot(int d){
    int r;do r=openat(d,current,O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);while(r<0&&errno==EINTR);
    if(r<0)return errno==ENOENT?-2:-1;
    struct stat st;
    if(fstat(r,&st)<0||!S_ISREG(st.st_mode)){close(r);return -1;}
    return r;
}
static int commit(int d){
    if(lock_dir(d)||cleanup(d))return 1;
    int f=temp(d);if(f<0)return 1;
    if(pack(0,f)||sync_fd(f)){close(f);cleanup(d);return 1;}
    if(close(f)){cleanup(d);return 1;}
    if(renameat(d,pending,d,current))return 2;
    return sync_fd(d)?2:0;
}
int main(int argc,char **argv){
    if(argc!=2)return 1;
    int d=open_dir(argv[1]);if(d<0)return 1;
    if(MODE==0){int r=commit(d);close(d);return r;}
    if(MODE==3&&(lock_dir(d)||cleanup(d)||sync_fd(d))){close(d);return 1;}
    int f=snapshot(d);
    if(MODE!=3)close(d);
    int r=f==-2?4:f<0?1:parse(f,MODE==1);
    if(f>=0)close(f);
    if(MODE==3)close(d);
    return r;
}
