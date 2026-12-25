/* Independent conventional lifecycle comparator, same pinned KT seed and exact installed tools. */
#define _GNU_SOURCE
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/file.h>
#include <sys/syscall.h>
#include <sys/prctl.h>
#include <sys/timerfd.h>
#include <sys/wait.h>
#include <sys/mman.h>
#include <linux/openat2.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <string.h>
#include <signal.h>
#include <poll.h>
#include <errno.h>
#include <stdio.h>
#include <dirent.h>
#include <time.h>
#include "fixture.h"
#define STATE ".pz-active"
#define PENDING ".pz-active.pending"
#define DF (O_DIRECTORY|O_CLOEXEC)
#define FF (O_RDONLY|O_NONBLOCK|O_CLOEXEC)
static const char empty[]="{\"current\":null,\"generation\":0,\"previous\":null}\n";
static int timer,root;
static uint64_t deadline;
static void need(int ok){if(!ok)_exit(1);}
static int validfd(int f){need(f>=0);return f;}
static struct stat info(int f){struct stat s;need(fstat(f,&s)==0);return s;}
static void owner(struct stat s,mode_t mode){need(s.st_mode==mode&&s.st_uid==geteuid());}
static void dirinfo(int f){owner(info(f),S_IFDIR|0700);}
static int open2(int f,const char *n,uint64_t flags,uint64_t mode,uint64_t resolve){struct open_how how={flags,mode,resolve};return (int)syscall(SYS_openat2,f,n,&how,sizeof how);}
static uint64_t now(void){struct timespec t;need(clock_gettime(CLOCK_MONOTONIC,&t)==0);return (uint64_t)t.tv_sec*1000000000u+t.tv_nsec;}
static void budget(void){need(now()<deadline);}
static void lockroot(int mode){
 for(;;){budget();if(!flock(root,mode|LOCK_NB)){budget();return;}if(errno==EINTR)continue;need(errno==EWOULDBLOCK);
  uint64_t end=now()+10000000u;if(end>deadline)end=deadline;
  struct timespec t={(time_t)(end/1000000000u),(long)(end%1000000000u)};int r=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&t,NULL);need(r==0||r==EINTR);
 }
}
static void readexact(int f,unsigned char *b,size_t n){while(n){ssize_t k=read(f,b,n);if(k<0&&errno==EINTR)continue;need(k>0);b+=k;n-=k;}unsigned char extra;ssize_t k;do{k=read(f,&extra,1);}while(k<0&&errno==EINTR);need(k==0);}
static void writeall(int f,const unsigned char *b,size_t n){while(n){ssize_t k=write(f,b,n);if(k<0&&errno==EINTR)continue;need(k>0);b+=k;n-=k;}}
static int readfile(int par,const char *name,mode_t mode,unsigned char *b,size_t lim,int missing){
 struct stat a,s;if(fstatat(par,name,&a,AT_SYMLINK_NOFOLLOW)){need(missing&&errno==ENOENT);return -1;}
 owner(a,mode);need(a.st_nlink==1&&a.st_size>0&&(uint64_t)a.st_size<=lim);
 int f=validfd(open2(par,name,FF,0,15));s=info(f);owner(s,mode);need(s.st_dev==a.st_dev&&s.st_ino==a.st_ino&&s.st_nlink==1&&s.st_size==a.st_size);
 readexact(f,b,(size_t)s.st_size);need(close(f)==0);return (int)s.st_size;
}
static void countdir(int f,int n){DIR *d=fdopendir(validfd(dup(f)));need(d!=NULL);struct dirent *e;errno=0;while((e=readdir(d)))if(strcmp(e->d_name,".")&&strcmp(e->d_name,".."))need(--n>=0);need(!errno&&n==0);need(closedir(d)==0);}
static int hexchar(unsigned char c){return (c>='0'&&c<='9')||(c>='a'&&c<='f');}
static int stagename(const unsigned char *s){if(memcmp(s,".pz-stage-",10))return 0;for(int i=10;i<42;i++)if(!hexchar(s[i]))return 0;return 1;}
static void consume(const unsigned char **p,const unsigned char *end,const char *s){size_t n=strlen(s);need((size_t)(end-*p)>=n&&!memcmp(*p,s,n));*p+=n;}
typedef struct {uint64_t gen;char cur[43],prev[43];} State;
static uint64_t decimal(const unsigned char **p,const unsigned char *end){uint64_t g=0;need(*p<end&&**p>='0'&&**p<='9');need(**p!='0'||*p+1==end||(*p)[1]<'0'||(*p)[1]>'9');while(*p<end&&**p>='0'&&**p<='9'){unsigned digit=*(*p)++-'0';need(g<=((uint64_t)INT64_MAX-digit)/10);g=g*10+digit;}return g;}
static State parse(const unsigned char *b,size_t n){
 State s={0};const unsigned char *p=b,*end=b+n;consume(&p,end,"{\"current\":\"");need(end-p>=42&&stagename(p));memcpy(s.cur,p,42);p+=42;consume(&p,end,"\",\"generation\":");s.gen=decimal(&p,end);need(s.gen>0);consume(&p,end,",\"previous\":");
 if(end-p>=4&&!memcmp(p,"null",4))p+=4;else{need(s.gen>=2);consume(&p,end,"\"");need(end-p>=42&&stagename(p)&&memcmp(p,s.cur,42));memcpy(s.prev,p,42);p+=42;consume(&p,end,"\"");}consume(&p,end,"}\n");need(p==end);return s;
}
static void verify(const char *name){
 budget();int stage=validfd(open2(root,name,DF,0,15));dirinfo(stage);countdir(stage,2);
 int tools=validfd(open2(stage,"tools",DF,0,15)),prof=validfd(open2(stage,"profile",DF,0,15));dirinfo(tools);dirinfo(prof);countdir(tools,2);
 unsigned char buf[sizeof seed];need(readfile(tools,"verify-profile",S_IFREG|0755,buf,sizeof oldver,0)==sizeof oldver&&!memcmp(buf,oldver,sizeof oldver));need(readfile(tools,"launch-static",S_IFREG|0755,buf,sizeof launcher,0)==sizeof launcher&&!memcmp(buf,launcher,sizeof launcher));close(tools);
 int ex=validfd(memfd_create("pz-kw-c-fd-verifier",0x13));writeall(ex,seed,sizeof seed);need(fchmod(ex,0500)==0&&fcntl(ex,F_ADD_SEALS,63)==0&&fcntl(ex,F_GET_SEALS)==63);struct stat s=info(ex);need(s.st_mode==(S_IFREG|0500)&&s.st_size==sizeof seed);need(lseek(ex,0,SEEK_SET)==0);readexact(ex,buf,sizeof seed);need(!memcmp(buf,seed,sizeof seed));
 budget();pid_t parent=getpid(),child=fork();need(child>=0);
 if(!child){char *av[]={"verify-profile-fd",NULL},*env[]={NULL};need(prctl(PR_SET_PDEATHSIG,SIGKILL)==0&&getppid()==parent&&syscall(SYS_close_range,3,~0U,4)==0&&dup2(prof,3)==3&&prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)==0);budget();syscall(SYS_execveat,ex,"",av,env,AT_EMPTY_PATH);_exit(1);}
 int pf=(int)syscall(SYS_pidfd_open,child,0),status,r=-1;struct pollfd fds[]={{pf,POLLIN,0},{timer,POLLIN,0}};
 if(pf>=0){do{r=poll(fds,2,-1);}while(r<0&&errno==EINTR);}
 int ok=r>0&&!fds[1].revents&&(fds[0].revents&POLLIN)&&now()<deadline;if(!ok)kill(child,SIGKILL);
 pid_t got;do{got=waitpid(child,&status,0);}while(got<0&&errno==EINTR);
 if(pf>=0)close(pf);
 close(ex);close(prof);close(stage);need(ok&&got==child&&status==0);
}
static void syncfd(int f){need(fsync(f)==0);}
static int pending(void){struct stat s;if(fstatat(root,PENDING,&s,AT_SYMLINK_NOFOLLOW)){need(errno==ENOENT);return 0;}need((s.st_mode&~0600)==S_IFREG&&s.st_uid==geteuid()&&s.st_nlink==1&&s.st_size<=512);need(unlinkat(root,PENDING,0)==0);syncfd(root);return 1;}
int main(int argc,char **argv){
 need(argc>=3);int op=0;if(!strcmp(argv[2],"activate")&&argc==5)op=1;else if(!strcmp(argv[2],"status")&&argc==3)op=2;else if(!strcmp(argv[2],"recover")&&argc==3)op=3;else if(!strcmp(argv[2],"rollback")&&argc==4)op=4;need(op);
 for(int i=0;i<3;i++)need(fcntl(i,F_GETFD)>=0);
 struct sigaction action={.sa_handler=SIG_DFL};sigemptyset(&action.sa_mask);need(!sigaction(SIGCHLD,&action,0)&&!sigaction(SIGINT,&action,0)&&!sigaction(SIGTERM,&action,0));
 sigset_t mask;sigemptyset(&mask);sigaddset(&mask,SIGINT);sigaddset(&mask,SIGTERM);need(sigprocmask(SIG_UNBLOCK,&mask,0)==0);
 deadline=now()+10000000000u;timer=validfd(timerfd_create(CLOCK_MONOTONIC,TFD_CLOEXEC));struct itimerspec it={.it_value={(time_t)(deadline/1000000000u),(long)(deadline%1000000000u)}};need(timerfd_settime(timer,TFD_TIMER_ABSTIME,&it,0)==0);
 uint64_t expected=0;if(op==1||op==4){const unsigned char *p=(unsigned char*)argv[3],*end=p+strlen(argv[3]);expected=decimal(&p,end);need(p==end&&expected<INT64_MAX);}
 if(op==1)need(strlen(argv[4])==42&&stagename((unsigned char*)argv[4]));
 root=validfd(open2(AT_FDCWD,argv[1],DF,0,6));dirinfo(root);lockroot(op==2?LOCK_SH:LOCK_EX);
 unsigned char raw[512];int n=readfile(root,STATE,S_IFREG|0600,raw,sizeof raw,1);State s={0};if(n>=0)s=parse(raw,(size_t)n);
 if(op==2||op==3){if(n>=0)verify(s.cur);else{memcpy(raw,empty,sizeof empty-1);n=sizeof empty-1;}budget();if(op==3&&!pending())syncfd(root);}
 else{
  need(expected==s.gen);const char *candidate=op==1?argv[4]:s.prev;
  if(op==1){need(strcmp(candidate,s.cur)!=0);if(s.gen)verify(s.cur);}else need(s.gen&&s.prev[0]);verify(candidate);
  char prev[46];if(op==1&&s.gen)snprintf(prev,sizeof prev,"\"%s\"",s.cur);else memcpy(prev,"null",5);
  n=snprintf((char*)raw,sizeof raw,"{\"current\":\"%s\",\"generation\":%llu,\"previous\":%s}\n",candidate,(unsigned long long)(s.gen+1),prev);need(n>0&&n<(int)sizeof raw);
  budget();pending();int f=validfd(open2(root,PENDING,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600,15));need(fchmod(f,0600)==0);writeall(f,raw,(size_t)n);syncfd(f);need(close(f)==0&&renameat(root,PENDING,root,STATE)==0);syncfd(root);
 }
 need(close(root)==0);sigemptyset(&mask);sigaddset(&mask,SIGPIPE);need(sigprocmask(SIG_BLOCK,&mask,0)==0);writeall(1,raw,(size_t)n);return 0;
}
