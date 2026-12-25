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
#include <sys/socket.h>
#include <sys/mman.h>
#include <sys/random.h>
#include <sys/timerfd.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <poll.h>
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
/* Independent C coordinator. Same KG and KT pinned native executables; no compiler output used in native runtime. */
static int parent=3,timer=-1,diag=-1,dfd[9],dc,fc,created;
static unsigned char *tar;
static char name[44];
static uid_t uid;
static int writeall(int fd,const void *v,size_t n){const unsigned char *p=v;while(n){ssize_t r=write(fd,p,n);if(r<0&&errno==EINTR)continue;if(r<=0)return 0;p+=r;n-=(size_t)r;}return 1;}
static int readall(int fd,void *v,size_t n){unsigned char *p=v;while(n){ssize_t r=read(fd,p,n);if(r<0&&errno==EINTR)continue;if(r<=0)return 0;p+=r;n-=(size_t)r;}return 1;}
static int dcheck(int fd){struct stat s;return fd>=0&&!fstat(fd,&s)&&s.st_uid==uid&&s.st_mode==(S_IFDIR|0700);}
static int identity(void){struct stat a,b;return dfd[0]>=0&&!fstat(dfd[0],&a)&&!fstatat(parent,name,&b,AT_SYMLINK_NOFOLLOW)&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino&&a.st_mode==(S_IFDIR|0700)&&b.st_mode==a.st_mode&&a.st_uid==uid&&b.st_uid==uid;}
static int cleanup(void){
 if(!created)return 1;
 name[42]=0;int error=0;
 while(fc){const File *f=&files[--fc];if(unlinkat(dfd[f->parent],f->name,0))error=1;}
 while(dc){const Dir *d=&dirs[--dc];if(unlinkat(dfd[d->parent],d->name,AT_REMOVEDIR))error=1;}
 if((dfd[0]>=0&&!identity())||unlinkat(parent,name,AT_REMOVEDIR)||error){name[42]='\n';(void)write(2,name,43);return 2;}
 return 1;
}
static int image(const unsigned char *p,size_t n){
 int fd=syscall(SYS_memfd_create,"pz-ku-c-exe",0x13);
 if(fd<0||!writeall(fd,p,n)||fchmod(fd,0500)||fcntl(fd,F_ADD_SEALS,0x3f)||fcntl(fd,F_GET_SEALS)!=0x3f){if(fd>=0)close(fd);return -1;}return fd;
}
static int childrun(const unsigned char *p,size_t n,int output,int profile,const char *arg){
 int fd=image(p,n);if(fd<0)return 0;
 pid_t pp=getpid(),child=fork();if(child<0){close(fd);return 0;}
 if(!child){
  if(prctl(PR_SET_PDEATHSIG,SIGKILL)||getppid()!=pp||(profile>=0&&dup2(profile,3)!=3)||dup2(output,1)!=1||dup2(diag,2)!=2)_exit(1);
  char *args[]={(char*)arg,0},*env[]={0};syscall(SYS_execveat,fd,"",args,env,0x1000);_exit(1);
 }
 int pf=syscall(SYS_pidfd_open,child,0),r=-1,status;
 if(pf>=0){struct pollfd fds[]={{timer,POLLIN,0},{pf,POLLIN,0}};do{r=poll(fds,2,-1);}while(r<0&&errno==EINTR);r=r>0&&!fds[0].revents&&(fds[1].revents&POLLIN);}
 int ok=pf>=0&&r==1;if(!ok)kill(child,SIGKILL);
 pid_t w;do{w=waitpid(child,&status,0);}while(w<0&&errno==EINTR);
 if(pf>=0)close(pf);
 close(fd);return ok&&w==child&&status==0;
}
static int quiet(void){struct stat s;return !fstat(diag,&s)&&s.st_size==0;}
static int admit(void){
 int s[2];if(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,s))return 0;
 if(!childrun(kg,sizeof kg,s[1],-1,"admit-index-native")||close(s[1])||!quiet())return 0;
 unsigned char receipt[1041];union{struct cmsghdr align;unsigned char b[64];}control;
 struct iovec io={receipt,sizeof receipt};struct msghdr msg={.msg_iov=&io,.msg_iovlen=1,.msg_control=control.b,.msg_controllen=sizeof control.b};
 ssize_t n;do{n=recvmsg(s[0],&msg,MSG_CMSG_CLOEXEC);}while(n<0&&errno==EINTR);
 if(n!=1040||memcmp(receipt,index_data,1040)||msg.msg_controllen!=CMSG_SPACE(sizeof(int))||(msg.msg_flags&~MSG_CMSG_CLOEXEC))return 0;
 struct cmsghdr *c=CMSG_FIRSTHDR(&msg);if(!c||c->cmsg_len!=CMSG_LEN(sizeof(int))||c->cmsg_level!=SOL_SOCKET||c->cmsg_type!=SCM_RIGHTS)return 0;
 int tfd;memcpy(&tfd,CMSG_DATA(c),sizeof tfd);if(fcntl(tfd,F_GETFD)!=FD_CLOEXEC)return 0;
 io.iov_len=2;msg.msg_controllen=sizeof control.b;msg.msg_flags=0;do{n=recvmsg(s[0],&msg,MSG_CMSG_CLOEXEC);}while(n<0&&errno==EINTR);
 if(n||msg.msg_controllen||(msg.msg_flags&~MSG_CMSG_CLOEXEC)||close(s[0]))return 0;
 struct stat st;if(fstat(tfd,&st)||st.st_mode!=(S_IFREG|0400)||st.st_uid!=uid||st.st_nlink||st.st_size!=194560||fcntl(tfd,F_GET_SEALS)!=0x3f)return 0;
 tar=mmap(0,194560,PROT_READ,MAP_PRIVATE,tfd,0);if(tar==MAP_FAILED)return 0;
 unsigned char digest[32];hash(tar,194560,digest);return !memcmp(digest,tarhash,32);
}
int main(void){
 for(int i=0;i<9;i++)dfd[i]=-1;
 for(int i=0;i<4;i++)if(fcntl(i,F_GETFD)<0)return 1;
 if(fcntl(3,F_SETFD,FD_CLOEXEC)||syscall(SYS_close_range,4,~0U,0))return 1;
 uid=geteuid();if(!dcheck(parent))return 1;umask(077);sigset_t sig;sigemptyset(&sig);sigaddset(&sig,SIGPIPE);if(sigprocmask(SIG_BLOCK,&sig,0))return 1;
 timer=timerfd_create(CLOCK_MONOTONIC,TFD_CLOEXEC|TFD_NONBLOCK);struct itimerspec it={0};it.it_value.tv_sec=20;
 if(timer<0||timerfd_settime(timer,0,&it,0))return 1;
 diag=syscall(SYS_memfd_create,"pz-ku-c-diag",0x0b);if(diag<0||!admit())return 1;
 static const char digits[]="0123456789abcdef";memcpy(name,".pz-stage-",10);
 for(int i=0;i<16;i++){unsigned char rnd[16];ssize_t r;do{r=getrandom(rnd,sizeof rnd,0);}while(r<0&&errno==EINTR);if(r!=16)return 1;for(int k=0;k<16;k++){name[10+2*k]=digits[rnd[k]>>4];name[11+2*k]=digits[rnd[k]&15];}if(!mkdirat(parent,name,0700)){created=1;break;}if(errno!=EEXIST)return 1;}
 if(!created)return 1;
 dfd[0]=openat(parent,name,O_RDONLY|O_NOFOLLOW|O_DIRECTORY|O_CLOEXEC);if(!dcheck(dfd[0]))return cleanup();
 for(unsigned i=0;i<sizeof dirs/sizeof *dirs;i++){const Dir *d=&dirs[i];if(mkdirat(dfd[d->parent],d->name,0700))return cleanup();dc++;dfd[i+1]=openat(dfd[d->parent],d->name,O_RDONLY|O_NOFOLLOW|O_DIRECTORY|O_CLOEXEC);if(!dcheck(dfd[i+1]))return cleanup();}
 unsigned char buf[32768];
 for(unsigned i=0;i<sizeof files/sizeof *files;i++){
  const File *f=&files[i];const unsigned char *b=f->kind==1?oldver:f->kind==2?launcher:tar+f->offset;
  int fd=openat(dfd[f->parent],f->name,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);if(fd<0)return cleanup();fc++;
  struct stat s;if(!writeall(fd,b,f->size)||fchmod(fd,f->mode)||fstat(fd,&s)||s.st_mode!=(mode_t)(S_IFREG|f->mode)||s.st_uid!=uid||s.st_nlink!=1||s.st_size!=(off_t)f->size||lseek(fd,0,SEEK_SET)||!readall(fd,buf,f->size)||memcmp(buf,b,f->size)||close(fd))return cleanup();
 }
 if(!childrun(fdver,sizeof fdver,diag,dfd[1],"verify-profile-fd")||!quiet()||!identity())return cleanup();
 struct pollfd t={timer,POLLIN,0};int n;do{n=poll(&t,1,0);}while(n<0&&errno==EINTR);if(n!=0)return cleanup();
 name[42]='\n';ssize_t w;do{w=write(1,name,43);}while(w<0&&errno==EINTR);if(w!=43)return cleanup();return 0;
}
