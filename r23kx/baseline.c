/* Independent conventional guarded-install coordinator, same sealed KV/KW seeds. */
#define _GNU_SOURCE
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/file.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/timerfd.h>
#include <sys/wait.h>
#include <sys/mman.h>
#include <sys/random.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <string.h>
#include <signal.h>
#include <poll.h>
#include <errno.h>
#include "fixture.h"
#define WORK ".pz-kj-install"
#define MARK ".pz-kj-intent"
#define RECEIPT ".pz-kj-staged"
#define DF (O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
static int parent,timer;
static const char empty[]="{\"current\":null,\"generation\":0,\"previous\":null}\n";
static void need(int ok){if(!ok)_exit(1);}
static int fdok(int f){need(f>=0);return f;}
static struct stat info(int f){struct stat s;need(fstat(f,&s)==0);return s;}
static struct stat dirinfo(int f){struct stat s=info(f);need(s.st_mode==(S_IFDIR|0700)&&s.st_uid==geteuid());return s;}
static void same(int f,int par,const char *n){struct stat a=info(f),b;need(fstatat(par,n,&b,AT_SYMLINK_NOFOLLOW)==0);need(a.st_dev==b.st_dev&&a.st_ino==b.st_ino&&a.st_mode==b.st_mode&&a.st_uid==b.st_uid);}
static void syncfd(int f){need(fsync(f)==0);}
static void writeonce(int f,const void *p,size_t n){need(write(f,p,n)==(ssize_t)n);}
static void fill(int f,const unsigned char *b,size_t n){while(n){ssize_t k=write(f,b,n);if(k<0&&errno==EINTR)continue;need(k>0);b+=k;n-=k;}}
static void identity(unsigned char *b,int w){struct stat a=dirinfo(parent),s=dirinfo(w);uint64_t x[]={a.st_dev,a.st_ino,s.st_dev,s.st_ino};memcpy(b,"PZKJ001",8);memcpy(b+8,x,32);}
static int record(int w,const char *n,const void *b,size_t size){int f=fdok(openat(w,n,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600));writeonce(f,b,size);syncfd(f);syncfd(w);return f;}
static int readrecord(int w,const char *n,void *b,size_t size,int optional){
 int f=openat(w,n,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);if(optional&&f<0&&errno==ENOENT)return -1;fdok(f);
 struct stat s=info(f);need(s.st_mode==(S_IFREG|0600)&&s.st_uid==geteuid()&&s.st_nlink==1&&s.st_size==(off_t)size);need(pread(f,b,size,0)==(ssize_t)size);return f;
}
static void retire(int w,int m,const unsigned char *b,const char *prefix){
 static const char hex[]="0123456789abcdef";char dst[64];size_t n=strlen(prefix);memcpy(dst,prefix,n);
 for(int i=0;i<16;i++){dst[n+2*i]=hex[b[40+i]>>4];dst[n+2*i+1]=hex[b[40+i]&15];}dst[n+32]=0;
 same(w,parent,WORK);same(m,w,MARK);need(syscall(SYS_renameat2,parent,WORK,parent,dst,1)==0);syncfd(parent);
}
static int hexchar(unsigned char x){return (x>='0'&&x<='9')||(x>='a'&&x<='f');}
static int stagename(const unsigned char *s){if(memcmp(s,".pz-stage-",10))return 0;for(int i=10;i<42;i++)if(!hexchar(s[i]))return 0;return 1;}
static void consume(const unsigned char **p,const unsigned char *end,const char *s){size_t n=strlen(s);need((size_t)(end-*p)>=n&&!memcmp(*p,s,n));*p+=n;}
static uint64_t decimal(const unsigned char **p,const unsigned char *end){uint64_t g=0;need(*p<end&&**p>='0'&&**p<='9');need(**p!='0'||*p+1==end||(*p)[1]<'0'||(*p)[1]>'9');while(*p<end&&**p>='0'&&**p<='9'){unsigned digit=*(*p)++-'0';need(g<=((uint64_t)INT64_MAX-digit)/10);g=g*10+digit;}return g;}
typedef struct {uint64_t gen;char cur[43],prev[43];} State;
static State parse(const unsigned char *b,size_t n){
 State s={0};if(n==sizeof empty-1&&!memcmp(b,empty,n))return s;
 const unsigned char *p=b,*end=b+n;consume(&p,end,"{\"current\":\"");need(end-p>=42&&stagename(p));memcpy(s.cur,p,42);p+=42;consume(&p,end,"\",\"generation\":");s.gen=decimal(&p,end);need(s.gen>0);consume(&p,end,",\"previous\":");
 if(end-p>=4&&!memcmp(p,"null",4))p+=4;else{need(s.gen>=2);consume(&p,end,"\"");need(end-p>=42&&stagename(p)&&memcmp(p,s.cur,42));memcpy(s.prev,p,42);p+=42;consume(&p,end,"\"");}consume(&p,end,"}\n");need(p==end);return s;
}
static size_t childop(int lifecycle,const char *op,const char *generation,const char *name,unsigned char *buf){
 int out=fdok(memfd_create("pz-kx-c-out",0xb)),diag=fdok(memfd_create("pz-kx-c-diag",0xb)),ex=fdok(memfd_create("pz-kx-c-native",0x13));
 fill(ex,lifecycle?kw:kv,lifecycle?sizeof kw:sizeof kv);need(fchmod(ex,0500)==0&&fcntl(ex,F_ADD_SEALS,63)==0&&fcntl(ex,F_GET_SEALS)==63);
 pid_t me=getpid(),c=fork();need(c>=0);
 if(!c){char *av[6]={"install-native",NULL,NULL,NULL,NULL,NULL},*env[]={NULL};int i=1;if(lifecycle)av[i++]=".";av[i++]=(char*)op;if(generation){av[i++]=(char*)generation;av[i++]=(char*)name;}
  need(prctl(PR_SET_PDEATHSIG,SIGKILL)==0&&getppid()==me&&dup2(parent,3)==3&&dup2(out,1)==1&&dup2(diag,2)==2&&fchdir(parent)==0);
  syscall(SYS_execveat,ex,"",av,env,AT_EMPTY_PATH);_exit(1);}
 int pf=(int)syscall(SYS_pidfd_open,c,0),st,r=-1;struct pollfd fds[]={{timer,POLLIN,0},{pf,POLLIN,0}};
 if(pf>=0){do{r=poll(fds,2,-1);}while(r<0&&errno==EINTR);}
 int ok=r>0&&!fds[0].revents&&(fds[1].revents&POLLIN);if(!ok)kill(c,SIGKILL);
 pid_t got;do{got=waitpid(c,&st,0);}while(got<0&&errno==EINTR);
 if(pf>=0)close(pf);
 need(ok&&got==c&&st==0&&close(ex)==0&&info(diag).st_size==0&&close(diag)==0);
 off_t n=info(out).st_size;need(n>0&&n<=512&&pread(out,buf,(size_t)n,0)==n&&close(out)==0);return (size_t)n;
}
static void emit(const char *prefix,const unsigned char *b,size_t n){unsigned char ack[600];size_t k=strlen(prefix);memcpy(ack,prefix,k);memcpy(ack+k,b,n);writeonce(1,ack,k+n);}
int main(int argc,char **argv){
 int install=argc==3&&!strcmp(argv[1],"install");need(install||(argc==2&&!strcmp(argv[1],"recover")));
 uint64_t expected=0;if(install){const unsigned char *p=(unsigned char*)argv[2],*end=p+strlen(argv[2]);expected=decimal(&p,end);need(p==end&&expected<INT64_MAX);}
 for(int i=0;i<4;i++)need(fcntl(i,F_GETFD)>=0);
 need(fcntl(3,F_SETFD,FD_CLOEXEC)==0&&syscall(SYS_close_range,4,~0U,0)==0);
 parent=fdok(openat(3,".",DF));dirinfo(parent);umask(077);
 struct sigaction sa={.sa_handler=SIG_DFL};sigemptyset(&sa.sa_mask);need(sigaction(SIGCHLD,&sa,0)==0);
 sigset_t mask;sigemptyset(&mask);sigaddset(&mask,SIGPIPE);need(sigprocmask(SIG_BLOCK,&mask,0)==0);
 timer=fdok(timerfd_create(CLOCK_MONOTONIC,TFD_CLOEXEC|TFD_NONBLOCK));struct itimerspec it={.it_value={60,0}};need(timerfd_settime(timer,0,&it,0)==0);
 unsigned char buf[512],b[64]={0},stage[44];size_t n;
 if(install){
  n=childop(1,"status",NULL,NULL,buf);State old=parse(buf,n);need(old.gen==expected);
  need(mkdirat(parent,WORK,0700)==0);int w=fdok(openat(parent,WORK,DF));dirinfo(w);need(flock(w,LOCK_EX|LOCK_NB)==0);identity(b,w);need(getrandom(b+40,16,0)==16);memcpy(b+56,&expected,8);
  int m=record(w,MARK,b,64);syncfd(parent);
  n=childop(0,"create",NULL,NULL,buf);need(n==43&&stagename(buf)&&buf[42]=='\n');memcpy(stage,buf,43);record(w,RECEIPT,stage,43);emit("STAGED ",stage,43);
  stage[42]=0;n=childop(1,"activate",argv[2],(char*)stage,buf);State active=parse(buf,n);need(active.gen==expected+1&&!memcmp(active.cur,stage,42)&&!strcmp(active.prev,old.cur));
  retire(w,m,b,".pz-kj-done-");emit("ACTIVE ",buf,n);
 }else{
  int w=openat(parent,WORK,DF);if(w<0&&errno==ENOENT){writeonce(1,"CLEAN\n",6);return 0;}fdok(w);dirinfo(w);need(flock(w,LOCK_EX|LOCK_NB)==0);identity(b,w);
  unsigned char stored[64];int m=readrecord(w,MARK,stored,64,0);need(!memcmp(stored,b,40));memcpy(b+40,stored+40,24);memcpy(&expected,b+56,8);need(expected<INT64_MAX);
  int receipt=readrecord(w,RECEIPT,stage,43,1);if(receipt>=0){need(stagename(stage)&&stage[42]=='\n'&&close(receipt)==0);}
  childop(0,"recover",NULL,NULL,buf);n=childop(1,"recover",NULL,NULL,buf);State active=parse(buf,n);
  const char *prefix=receipt<0?"RECOVERED UNIDENTIFIED ":active.gen==expected+1&&!memcmp(active.cur,stage,42)?"RECOVERED ACTIVE ":"RECOVERED NOT_CURRENT ";
  retire(w,m,b,".pz-kj-recovered-");emit(prefix,buf,n);
 }
 return 0;
}
