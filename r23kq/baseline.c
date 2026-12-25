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
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <sys/prctl.h>
#include <sys/timerfd.h>
#include <poll.h>
#include <zlib.h>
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
static void sha_compress(uint32_t s[8],const unsigned char p[64]){
 uint32_t w[64];for(unsigned i=0;i<16;i++)w[i]=((uint32_t)p[4*i]<<24)|((uint32_t)p[4*i+1]<<16)|((uint32_t)p[4*i+2]<<8)|p[4*i+3];
 for(unsigned i=16;i<64;i++){uint32_t a=w[i-15],b=w[i-2];w[i]=(ro(a,7)^ro(a,18)^(a>>3))+(ro(b,17)^ro(b,19)^(b>>10))+w[i-16]+w[i-7];}
 uint32_t a=s[0],b=s[1],c=s[2],d=s[3],e=s[4],f=s[5],g=s[6],h=s[7];
 for(unsigned i=0;i<64;i++){uint32_t t1=h+(ro(e,6)^ro(e,11)^ro(e,25))+((e&f)^(~e&g))+K[i]+w[i],t2=(ro(a,2)^ro(a,13)^ro(a,22))+((a&b)^(a&c)^(b&c));h=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2;}
 s[0]+=a;s[1]+=b;s[2]+=c;s[3]+=d;s[4]+=e;s[5]+=f;s[6]+=g;s[7]+=h;
}
static void hash(const unsigned char *p,size_t n,unsigned char out[32]){
 uint32_t s[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
 uint64_t bits=(uint64_t)n*8;while(n>=64){sha_compress(s,p);p+=64;n-=64;}
 unsigned char pad[128]={0};memcpy(pad,p,n);pad[n]=0x80;size_t end=n<56?64:128;
 for(unsigned i=0;i<8;i++)pad[end-1-i]=(unsigned char)(bits>>(8*i));
 sha_compress(s,pad);if(end==128)sha_compress(s,pad+64);
 for(unsigned i=0;i<8;i++)for(unsigned j=0;j<4;j++)out[4*i+j]=(unsigned char)(s[i]>>(24-8*j));
}
static unsigned char in[NLEN+1],out[DLEN],buf[sizeof verifier];
static int parent,root,dfds[NDIRS];static uid_t uid;static struct stat rootst;
static int writeall(int fd,const void *v,size_t n){const unsigned char *p=v;while(n){ssize_t r=write(fd,p,n);if(r<0&&errno==EINTR)continue;if(r<=0)return 0;p+=r;n-=(size_t)r;}return 1;}
static int ack(const char *s){return writeall(1,s,strlen(s))?0:1;}
static int once(int fd,void *b,size_t n){ssize_t r;do{r=pread(fd,b,n,0);}while(r<0&&errno==EINTR);return r==(ssize_t)n;}
static int dircheck(int fd,struct stat *s){return !fstat(fd,s)&&s->st_uid==uid&&s->st_mode==(S_IFDIR|0700);}
static int opendir_at(int p,const char *n){int f=openat(p,n,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_DIRECTORY);struct stat s;if(f<0||!dircheck(f,&s))return -1;return f;}
static int present(const char *n){struct stat s;if(!fstatat(parent,n,&s,AT_SYMLINK_NOFOLLOW))return 1;return errno==ENOENT?0:-1;}
static int same(const char *name){struct stat s;return !fstatat(parent,name,&s,AT_SYMLINK_NOFOLLOW)&&s.st_dev==rootst.st_dev&&s.st_ino==rootst.st_ino&&s.st_mode==rootst.st_mode&&s.st_uid==rootst.st_uid;}
static int metadata(int fd,const File *f){struct stat s;return !fstat(fd,&s)&&s.st_uid==uid&&s.st_mode==(mode_t)(S_IFREG|f->mode)&&s.st_nlink==1&&s.st_size==(off_t)f->size;}
static int open_dirs(int create){
 dfds[0]=root;for(unsigned i=1;i<NDIRS;i++){if(create&&mkdirat(dfds[dirs[i].parent],dirs[i].name,0700))return 0;dfds[i]=opendir_at(dfds[dirs[i].parent],dirs[i].name);if(dfds[i]<0)return 0;}return 1;
}
static int syncdirs(void){for(int i=NDIRS-1;i>=0;i--)if(fsync(dfds[i]))return 0;return 1;}
static int input(void){
 size_t n=0;for(;;){ssize_t r=read(0,in+n,sizeof in-n);if(r<0&&errno==EINTR)continue;if(r<0)return 0;if(!r)break;n+=(size_t)r;if(n>NLEN)return 0;}
 unsigned char digest[32];if(n!=NLEN)return 0;hash(in,n,digest);if(memcmp(digest,chash,32))return 0;
 z_stream z={0};if(inflateInit2(&z,15+16)!=Z_OK)return 0;z.next_in=in;z.avail_in=NLEN;z.next_out=out;z.avail_out=DLEN;int rc=inflate(&z,Z_FINISH);int okay=rc==Z_STREAM_END&&z.total_in==NLEN&&z.total_out==DLEN;inflateEnd(&z);if(!okay)return 0;hash(out,DLEN,digest);return !memcmp(digest,dhash,32);
}
static int verify(void){
 int fd=openat(dfds[1],"verify-kit",O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);const File *f=&files[VER_INDEX];
 if(fd<0||!metadata(fd,f)||!once(fd,buf,sizeof verifier)||memcmp(buf,verifier,sizeof verifier)||close(fd))return 0;
 int e=syscall(SYS_memfd_create,"pz-kq-exe",0x13),o=syscall(SYS_memfd_create,"pz-kq-out",0x0b),d=syscall(SYS_memfd_create,"pz-kq-err",0x0b);
 if(e<0||o<0||d<0||!writeall(e,verifier,sizeof verifier)||fchmod(e,0500)||fcntl(e,F_ADD_SEALS,0x3f)||fcntl(e,F_GET_SEALS)!=0x3f)return 0;
 int t=timerfd_create(CLOCK_MONOTONIC,TFD_CLOEXEC|TFD_NONBLOCK);struct itimerspec ts={0};ts.it_value.tv_sec=30;if(t<0||timerfd_settime(t,0,&ts,0))return 0;
 pid_t pp=getpid(),c=fork();if(c<0)return 0;
 if(!c){if(prctl(PR_SET_PDEATHSIG,SIGKILL)||getppid()!=pp||dup2(o,1)<0||dup2(d,2)<0||dup2(root,3)<0)_exit(1);char *argv[]={"verify-kit",0},*env[]={0};syscall(SYS_execveat,e,"",argv,env,0x1000);_exit(1);}
 int pidfd=syscall(SYS_pidfd_open,c,0),status;struct pollfd p[2]={{t,POLLIN,0},{pidfd,POLLIN,0}};int r;
 if(pidfd<0)r=-1;else do{r=poll(p,2,-1);}while(r<0&&errno==EINTR);
 int good=r>0&&!p[0].revents&&(p[1].revents&POLLIN);if(!good)kill(c,SIGKILL);
 pid_t w;do{w=waitpid(c,&status,0);}while(w<0&&errno==EINTR);
 if(pidfd>=0)close(pidfd);
 close(t);close(e);struct stat os,ds;char b[20];good=good&&w==c&&status==0&&!fstat(o,&os)&&!fstat(d,&ds)&&os.st_size==19&&ds.st_size==0&&once(o,b,19)&&!memcmp(b,"VERIFIED_KIT 1.0.0\n",19);close(o);close(d);return good;
}
int main(int argc,char **argv){
 if(argc!=2)return 1;
 int mode=!strcmp(argv[1],"stage")?0:!strcmp(argv[1],"publish")?1:!strcmp(argv[1],"inspect")?2:-1;
 if(mode<0)return 1;
 for(int i=0;i<4;i++)if(fcntl(i,F_GETFD)<0)return 1;
 if(syscall(SYS_close_range,4,~0U,0))return 1;
 uid=geteuid();parent=opendir_at(3,".");if(parent<0||flock(parent,LOCK_EX|LOCK_NB))return 1;
 umask(077);sigset_t mask;sigemptyset(&mask);sigaddset(&mask,SIGPIPE);if(sigprocmask(SIG_BLOCK,&mask,0)||signal(SIGCHLD,SIG_DFL)==SIG_ERR)return 1;
 int s=present(STAGE),d=present(DEST);if(s<0||d<0)return 1;
 if(mode==2){
  if(s&&d)return 1;
  if(!s&&!d)return ack("EMPTY\n");
  root=opendir_at(parent,s?STAGE:DEST);if(root<0||!open_dirs(0)||!verify())return 1;
  return ack(s?"OBSERVED_STAGE " STAGE "\n":"OBSERVED_PUBLISHED " DEST "\n");
 }
 if(d||(mode==0?s:!s))return 1;
 if(mode==0&&(!input()||mkdirat(parent,STAGE,0700)))return 1;
 root=opendir_at(parent,STAGE);if(root<0||!dircheck(root,&rootst)||!open_dirs(mode==0))return 1;
 if(mode==0){
  for(unsigned i=0;i<NFILES;i++){const File *f=&files[i];int fd=openat(dfds[f->parent],f->name,O_WRONLY|O_CLOEXEC|O_NOFOLLOW|O_CREAT|O_EXCL,0600);if(fd<0||!writeall(fd,out+f->offset,f->size)||fchmod(fd,f->mode)||!metadata(fd,f)||fsync(fd)||close(fd))return 1;}
  if(!verify()||!syncdirs()||fsync(parent)||!same(STAGE))return 1;
  return ack("STAGED " STAGE "\n");
 }
 if(!verify())return 1;
 for(unsigned i=0;i<NFILES;i++){const File *f=&files[i];int fd=openat(dfds[f->parent],f->name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);if(fd<0||!metadata(fd,f)||fsync(fd)||close(fd))return 1;}
 if(!syncdirs()||!same(STAGE)||syscall(SYS_renameat2,parent,STAGE,parent,DEST,1)||!same(DEST)||fsync(parent))return 1;
 return ack("PUBLISHED " DEST "\n");
}
