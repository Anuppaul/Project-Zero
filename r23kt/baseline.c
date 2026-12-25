/* External conventional comparison only: scalar SHA-256 and exact installed metadata. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <string.h>
#include <signal.h>
#include <dirent.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <linux/openat2.h>
#include "fixture.h"
static const uint32_t K[64]={
0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
static uint32_t ro(uint32_t x,unsigned n){return (x>>n)|(x<<(32-n));}
static void compress(uint32_t s[8],const unsigned char p[64]){
 uint32_t w[64];for(unsigned i=0;i<16;i++)w[i]=((uint32_t)p[4*i]<<24)|((uint32_t)p[4*i+1]<<16)|((uint32_t)p[4*i+2]<<8)|p[4*i+3];
 for(unsigned i=16;i<64;i++){uint32_t a=w[i-15],b=w[i-2];w[i]=(ro(a,7)^ro(a,18)^(a>>3))+(ro(b,17)^ro(b,19)^(b>>10))+w[i-16]+w[i-7];}
 uint32_t a=s[0],b=s[1],c=s[2],d=s[3],e=s[4],f=s[5],g=s[6],h=s[7];
 for(unsigned i=0;i<64;i++){uint32_t t1=h+(ro(e,6)^ro(e,11)^ro(e,25))+((e&f)^(~e&g))+K[i]+w[i],t2=(ro(a,2)^ro(a,13)^ro(a,22))+((a&b)^(a&c)^(b&c));h=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2;}
 s[0]+=a;s[1]+=b;s[2]+=c;s[3]+=d;s[4]+=e;s[5]+=f;s[6]+=g;s[7]+=h;
}
static void hash(const unsigned char *p,size_t n,unsigned char out[32]){
 uint32_t s[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
 uint64_t bits=(uint64_t)n*8;while(n>=64){compress(s,p);p+=64;n-=64;}
 unsigned char pad[128]={0};memcpy(pad,p,n);pad[n]=0x80;size_t end=n<56?64:128;
 for(unsigned i=0;i<8;i++)pad[end-1-i]=(unsigned char)(bits>>(8*i));
 compress(s,pad);if(end==128)compress(s,pad+64);
 for(unsigned i=0;i<8;i++)for(unsigned j=0;j<4;j++)out[4*i+j]=(unsigned char)(s[i]>>(24-8*j));
}
/* Independent conventional implementation of FD-based catalog checks. */
static unsigned char buf[32768];
static int confined(int dir,const char *name,uint64_t flags){
 struct open_how how={.flags=flags,.resolve=RESOLVE_BENEATH|RESOLVE_NO_XDEV|RESOLVE_NO_MAGICLINKS|RESOLVE_NO_SYMLINKS};
 return syscall(SYS_openat2,dir,name,&how,sizeof how);
}
static int same(const struct stat *a,const struct stat *b){
 return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_nlink==b->st_nlink&&a->st_mode==b->st_mode&&a->st_uid==b->st_uid&&a->st_size==b->st_size&&a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static int countdir(int fd,int expected){
 int dupfd=dup(fd);if(dupfd<0)return 0;DIR *d=fdopendir(dupfd);if(!d){close(dupfd);return 0;}struct dirent *e;errno=0;
 while((e=readdir(d))){if(strcmp(e->d_name,".")&&strcmp(e->d_name,"..")&&--expected<0){closedir(d);return 0;}}
 int ok=!errno&&expected==0;closedir(d);return ok;
}
static int filecheck(int parent,const File *f){
 struct stat a,b;int path=confined(parent,f->name,O_PATH|O_NOFOLLOW|O_CLOEXEC),fd=-1,last=-1,ok=0;
 if(path<0||fstat(path,&a)||a.st_mode!=(mode_t)(S_IFREG|f->mode)||a.st_nlink!=1||a.st_size!=(off_t)f->size)goto done;
 fd=confined(parent,f->name,O_RDONLY|O_NONBLOCK|O_NOCTTY|O_NOFOLLOW|O_CLOEXEC);
 if(fd<0||fstat(fd,&b)||!same(&a,&b))goto done;
 size_t n=0;while(n<f->size){ssize_t r=read(fd,buf+n,f->size-n);if(r<0&&errno==EINTR)continue;if(r<=0)goto done;n+=(size_t)r;}
 char extra;ssize_t r;do{r=read(fd,&extra,1);}while(r<0&&errno==EINTR);if(r||fstat(fd,&b)||!same(&a,&b))goto done;
 last=confined(parent,f->name,O_PATH|O_NOFOLLOW|O_CLOEXEC);if(last<0||fstat(last,&b)||!same(&a,&b))goto done;
 unsigned char digest[32];hash(buf,n,digest);if(memcmp(digest,f->digest,32))goto done;ok=1;
 done:if(last>=0&&close(last))ok=0;if(fd>=0&&close(fd))ok=0;if(path>=0&&close(path))ok=0;return ok;
}
int main(int argc,char **argv){
 (void)argv;if(argc!=1)return 1;
 if(fcntl(3,F_GETFD)<0||syscall(SYS_close_range,4,~0U,0))return 2;
 int fds[sizeof dirs/sizeof *dirs];struct stat pre[sizeof dirs/sizeof *dirs],s,root;
 if(fstat(3,&root))return 2;
 fds[0]=confined(3,".",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);if(fds[0]<0||fstat(fds[0],&s)||s.st_dev!=root.st_dev||s.st_ino!=root.st_ino||s.st_mode!=root.st_mode||s.st_uid!=root.st_uid||close(3))return 2;
 for(unsigned i=0;i<sizeof dirs/sizeof *dirs;i++){
  if(i)fds[i]=confined(fds[dirs[i].parent],dirs[i].name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
  if(fds[i]<0||fstat(fds[i],&pre[i])||pre[i].st_mode!=(S_IFDIR|0700)||!countdir(fds[i],dirs[i].count))return 2;
 }
 for(unsigned i=0;i<sizeof filedata/sizeof *filedata;i++)if(!filecheck(fds[filedata[i].parent],&filedata[i]))return 2;
 for(unsigned i=0;i<sizeof dirs/sizeof *dirs;i++){
  if(fstat(fds[i],&s)||!same(&pre[i],&s))return 2;
  if(i){int fd=confined(fds[dirs[i].parent],dirs[i].name,O_PATH|O_NOFOLLOW|O_CLOEXEC);if(fd<0||fstat(fd,&s)||!same(&pre[i],&s)||close(fd))return 2;}
 }
 return 0;
}
