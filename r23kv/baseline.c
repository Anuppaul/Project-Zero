/* Conventional comparison only. Same KU seed and compatible KI transaction format. */
#define _GNU_SOURCE
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/file.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/timerfd.h>
#include <sys/wait.h>
#include <sys/random.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <string.h>
#include <signal.h>
#include <poll.h>
#include <errno.h>
#include <stdlib.h>
#include "fixture.h"
#define WORK ".pz-ki-work"
#define MARK ".pz-ki-owner"
#define DF (O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
#define FF (O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC)
static void need(int ok){if(!ok)_exit(1);}
static int fdok(int f){need(f>=0);return f;}
static struct stat info(int f){struct stat s;need(fstat(f,&s)==0);return s;}
static struct stat dirinfo(int f){struct stat s=info(f);need(s.st_mode==(S_IFDIR|0700)&&s.st_uid==geteuid());return s;}
static void same(int f,int par,const char *name){struct stat a=info(f),b;need(fstatat(par,name,&b,AT_SYMLINK_NOFOLLOW)==0);need(a.st_dev==b.st_dev&&a.st_ino==b.st_ino&&a.st_mode==b.st_mode&&a.st_uid==b.st_uid);}
static void syncfd(int f){need(fsync(f)==0);}
static void move(int a,const char *x,int b,const char *y){need(syscall(SYS_renameat2,a,x,b,y,1)==0);}
static void ack(const char *s){size_t n=strlen(s);need(write(1,s,n)==(ssize_t)n);_exit(0);}
static void name(char *dst,const char *prefix,const unsigned char *nonce){static const char h[]="0123456789abcdef";size_t n=strlen(prefix);memcpy(dst,prefix,n);for(int j=0;j<16;j++){dst[n+2*j]=h[nonce[j]>>4];dst[n+2*j+1]=h[nonce[j]&15];}dst[n+32]=0;}
static void prefix(unsigned char *b,int p,int w){struct stat a=dirinfo(p),s=dirinfo(w);uint64_t ids[]={a.st_dev,a.st_ino,s.st_dev,s.st_ino};memcpy(b,"PZKI001",8);memcpy(b+8,ids,32);}
static void fill(int f,const unsigned char *b,size_t n){while(n){ssize_t k=write(f,b,n);if(k<0&&errno==EINTR)continue;need(k>0);b+=k;n-=k;}}
static int run(int w,int out,int diag,int timer){
 int ex=fdok(memfd_create("pz-kv-c-ku",0x13));fill(ex,seed,sizeof seed);need(fchmod(ex,0500)==0&&fcntl(ex,F_ADD_SEALS,63)==0&&fcntl(ex,F_GET_SEALS)==63);
 pid_t parent=getpid(),child=fork();need(child>=0);
 if(!child){char *av[]={"stage-native",NULL},*env[]={NULL};need(prctl(PR_SET_PDEATHSIG,SIGKILL)==0&&getppid()==parent);need(dup2(w,3)==3&&dup2(out,1)==1&&dup2(diag,2)==2);syscall(SYS_execveat,ex,"",av,env,AT_EMPTY_PATH);_exit(1);}
 int pf=(int)syscall(SYS_pidfd_open,child,0),st;struct pollfd fds[]={{timer,POLLIN,0},{pf,POLLIN,0}};int r=-1;
 if(pf>=0){do{r=poll(fds,2,-1);}while(r<0&&errno==EINTR);}
 int ok=r>0&&!fds[0].revents&&(fds[1].revents&POLLIN);if(!ok)kill(child,SIGKILL);
 pid_t got;do{got=waitpid(child,&st,0);}while(got<0&&errno==EINTR);
 if(pf>=0)close(pf);
 close(ex);need(ok&&got==child&&st==0);return 0;
}
int main(int argc,char **argv){
 need(argc==2&&(!strcmp(argv[1],"create")||!strcmp(argv[1],"recover")));
 for(int i=0;i<4;i++)need(fcntl(i,F_GETFD)>=0);
 need(fcntl(3,F_SETFD,FD_CLOEXEC)==0&&syscall(SYS_close_range,4,~0U,0)==0);
 int p=fdok(openat(3,".",DF));dirinfo(p);need(flock(p,LOCK_EX|LOCK_NB)==0);umask(077);
 sigset_t ss;sigemptyset(&ss);sigaddset(&ss,SIGPIPE);need(sigprocmask(SIG_BLOCK,&ss,NULL)==0);
 unsigned char b[64]={0};char alt[64];
 if(!strcmp(argv[1],"recover")){
  int w=openat(p,WORK,DF);if(w<0&&errno==ENOENT)ack("clean\n");fdok(w);prefix(b,p,w);
  int m=fdok(openat(w,MARK,FF));struct stat s=info(m);need(s.st_mode==(S_IFREG|0600)&&s.st_uid==geteuid()&&s.st_nlink==1&&s.st_size==64);
  unsigned char old[64];need(pread(m,old,64,0)==64&&!memcmp(old,b,40)&&!memcmp(old+56,b+56,8));
  same(w,p,WORK);same(m,w,MARK);name(alt,".pz-ki-quarantine-",old+40);move(p,WORK,p,alt);syncfd(p);strcat(alt,"\n");ack(alt);
 }
 need(mkdirat(p,WORK,0700)==0);int w=fdok(openat(p,WORK,DF));prefix(b,p,w);need(getrandom(b+40,16,0)==16);
 int m=fdok(openat(w,MARK,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600));need(write(m,b,64)==64);syncfd(m);syncfd(w);syncfd(p);
 int timer=fdok(timerfd_create(CLOCK_MONOTONIC,TFD_CLOEXEC|TFD_NONBLOCK));struct itimerspec it={.it_value={30,0}};need(timerfd_settime(timer,0,&it,NULL)==0);
 int out=fdok(memfd_create("pz-kv-c-out",0xb)),diag=fdok(memfd_create("pz-kv-c-diag",0xb));run(w,out,diag,timer);
 char stage[44];need(info(diag).st_size==0&&info(out).st_size==43&&pread(out,stage,43,0)==43&&!memcmp(stage,".pz-stage-",10)&&stage[42]=='\n');
 for(int i=10;i<42;i++)need((stage[i]>='0'&&stage[i]<='9')||(stage[i]>='a'&&stage[i]<='f'));
 stage[42]=0;
 int d[9];d[0]=fdok(openat(w,stage,DF));dirinfo(d[0]);
 for(unsigned i=0;i<8;i++){d[i+1]=fdok(openat(d[dirs[i].parent],dirs[i].name,DF));dirinfo(d[i+1]);}
 for(unsigned i=0;i<33;i++){int f=fdok(openat(d[files[i].parent],files[i].name,FF));struct stat s=info(f);need(s.st_mode==(S_IFREG|files[i].mode)&&s.st_uid==geteuid()&&s.st_nlink==1&&s.st_size==files[i].size);syncfd(f);need(close(f)==0);}
 for(int i=8;i>=0;i--)syncfd(d[i]);
 syncfd(w);struct pollfd t={timer,POLLIN,0};need(poll(&t,1,0)==0);
 same(d[0],w,stage);move(w,stage,p,stage);same(d[0],p,stage);syncfd(w);syncfd(p);
 same(w,p,WORK);name(alt,".pz-ki-retired-",b+40);move(p,WORK,p,alt);syncfd(p);same(w,p,alt);same(m,w,MARK);
 need(unlinkat(w,MARK,0)==0);syncfd(w);need(unlinkat(p,alt,AT_REMOVEDIR)==0);syncfd(p);
 stage[42]='\n';stage[43]=0;ack(stage);return 1;
}
