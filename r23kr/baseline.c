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
static unsigned char buf[500000];
static uid_t uid;
static int countdir(int fd,int expected){
 DIR *d=fdopendir(dup(fd));if(!d)return 0;struct dirent *e;errno=0;
 while((e=readdir(d))){if(strcmp(e->d_name,".")&&strcmp(e->d_name,"..")&&--expected<0){closedir(d);return 0;}}
 int okay=!errno&&expected==0;closedir(d);return okay;
}
static int readcheck(int parent,const File *f){
 struct stat a,b;int fd;
 if(fstatat(parent,f->name,&a,AT_SYMLINK_NOFOLLOW)||a.st_uid!=uid||a.st_mode!=(mode_t)(S_IFREG|f->mode)||a.st_nlink!=1||a.st_size!=(off_t)f->size)return 0;
 fd=openat(parent,f->name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);if(fd<0)return 0;
 int okay=0;
 if(!fstat(fd,&b)&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino&&a.st_nlink==b.st_nlink&&a.st_mode==b.st_mode&&a.st_size==b.st_size&&b.st_uid==uid){
  ssize_t n;do{n=pread(fd,buf,f->size,0);}while(n<0&&errno==EINTR);
  if(n==(ssize_t)f->size){unsigned char digest[32];hash(buf,f->size,digest);okay=!memcmp(digest,f->digest,32);}
 }
 if(close(fd))return 0;
 return okay;
}
/* Fixed report, explicit root-identity guard and no-replace transfer. */
typedef struct {uint32_t status,reserved;uint64_t dev,ino;uint32_t mode,uid;} Record;
typedef struct {char magic[8];Record r[5];} Report;
_Static_assert(sizeof(Report)==168,"report layout");
static int same(const struct stat *s,const Record *r){return (uint64_t)s->st_dev==r->dev&&(uint64_t)s->st_ino==r->ino&&s->st_mode==r->mode&&s->st_uid==r->uid;}
static int exact(int root){
 int fds[sizeof dirs/sizeof *dirs];for(unsigned i=0;i<sizeof fds/sizeof *fds;i++)fds[i]=-1;
 int ok=0;fds[0]=root;
 for(unsigned i=0;i<sizeof dirs/sizeof *dirs;i++){struct stat s;if(i)fds[i]=openat(fds[dirs[i].parent],dirs[i].name,O_RDONLY|O_CLOEXEC|O_DIRECTORY|O_NOFOLLOW);if(fds[i]<0||fstat(fds[i],&s)||s.st_uid!=uid||s.st_mode!=(S_IFDIR|0700)||!countdir(fds[i],dirs[i].count))goto done;}
 for(unsigned i=0;i<sizeof filedata/sizeof *filedata;i++)if(!readcheck(fds[filedata[i].parent],&filedata[i]))goto done;
 ok=1;
 done:for(unsigned i=1;i<sizeof fds/sizeof *fds;i++)if(fds[i]>=0)close(fds[i]);return ok;
}
static int absent(int parent,int i){struct stat s;return fstatat(parent,names[i],&s,AT_SYMLINK_NOFOLLOW)==-1&&errno==ENOENT;}
static int emit(const void *p,size_t n){const char *b=p;while(n){ssize_t w=write(1,b,n);if(w<0&&errno==EINTR)continue;if(w<=0)return 1;b+=w;n-=w;}return 0;}
int main(int argc,char **argv){
 if(argc!=2)return 1;
 const char *cmds[]={"inventory","retain-0","retain-1","retain-2","restore-0","restore-1","restore-2"};int mode=0;
 while(mode<7&&strcmp(argv[1],cmds[mode]))mode++;
 if(mode==7)return 1;
 for(int i=0;i<4;i++)if(fcntl(i,F_GETFD)<0)return 1;
 if(syscall(SYS_close_range,4,~0U,0))return 1;
 uid=geteuid();int parent=openat(3,".",O_RDONLY|O_CLOEXEC|O_DIRECTORY|O_NOFOLLOW);struct stat s;
 if(parent!=4||fstat(parent,&s)||s.st_uid!=uid||s.st_mode!=(S_IFDIR|0700)||flock(parent,LOCK_EX|LOCK_NB))return 1;
 sigset_t sig;sigemptyset(&sig);sigaddset(&sig,SIGPIPE);if(sigprocmask(SIG_BLOCK,&sig,0))return 1;
 Report report={.magic="PZKR001"};
 for(int i=0;i<5;i++){Record *r=&report.r[i];if(fstatat(parent,names[i],&s,AT_SYMLINK_NOFOLLOW)){if(errno==ENOENT)continue;return 1;}
  r->dev=s.st_dev;r->ino=s.st_ino;r->mode=s.st_mode;r->uid=s.st_uid;r->status=3;
  if(s.st_mode!=(S_IFDIR|0700)||s.st_uid!=uid)continue;
  r->status=2;int fd=openat(parent,names[i],O_RDONLY|O_CLOEXEC|O_DIRECTORY|O_NOFOLLOW);
  if(fd>=0){if(!fstat(fd,&s)&&same(&s,r)&&exact(fd))r->status=1;close(fd);}
 }
 if(!mode)return emit(&report,sizeof report);
 if(report.r[1].status)return 1;
 for(int i=0;i<5;i++)if(report.r[i].status==3)return 1;
 int src=mode<=3?0:mode-2,dst=mode<=3?mode+1:0;Record *r=&report.r[src];
 if(report.r[dst].status||!r->status||(mode>3&&r->status!=1))return 1;
 unsigned char token[17];size_t n=0;while(1){ssize_t w=read(0,token+n,sizeof token-n);if(w<0&&errno==EINTR)continue;if(w<0)return 1;if(!w)break;n+=(size_t)w;if(n>16)return 1;}
 if(n!=16||memcmp(token,&r->dev,16))return 1;
 int root=openat(parent,names[src],O_RDONLY|O_CLOEXEC|O_DIRECTORY|O_NOFOLLOW);
 if(root<0||fstat(root,&s)||!same(&s,r)||(mode>3&&!exact(root)))return 1;
 if(fstatat(parent,names[src],&s,AT_SYMLINK_NOFOLLOW)||!same(&s,r)||!absent(parent,dst)||!absent(parent,1))return 1;
 if(syscall(SYS_renameat2,parent,names[src],parent,names[dst],1)||fstatat(parent,names[dst],&s,AT_SYMLINK_NOFOLLOW)||!same(&s,r)||fsync(parent))return 1;
 char ack[11];memcpy(ack,mode<=3?"RETAINED ":"RESTORED ",9);ack[9]='0'+(mode-1)%3;ack[10]='\n';return emit(ack,sizeof ack);
}
