/* Conventional C comparator, same frozen native child images. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include <signal.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include "components.h"
static int writeall(int fd,const void *p,size_t n){
 const unsigned char *b=p;while(n){ssize_t r=write(fd,b,n);if(r<0&&errno==EINTR)continue;if(r<=0)return 0;b+=r;n-=(size_t)r;}return 1;
}
typedef struct {uint32_t state,zero;uint64_t dev,ino;uint32_t mode,uid;} Record;
typedef struct {char magic[8];Record r[5];} Report;
_Static_assert(sizeof(Report)==168,"report size");
static const char *cmds[]={"stage","publish","inspect","inventory","retain-0","retain-1","retain-2","restore-0","restore-1","restore-2","version","describe","guard-stage","guard-retained-0","guard-retained-1","guard-retained-2"};
static const char *labels[]={"stage","published","retained-0","retained-1","retained-2"};
static const char *states[]={"ABSENT\n","EXACT\n","UNVERIFIED\n","UNSAFE\n"};
int main(int argc,char **argv){
 if(argc!=2)return 1;
 unsigned mode=0;while(mode<sizeof cmds/sizeof *cmds&&strcmp(argv[1],cmds[mode]))mode++;
 if(mode>=sizeof cmds/sizeof *cmds)return 1;
 for(int i=0;i<(mode<10?4:3);i++)if(fcntl(i,F_GETFD)<0)return 1;
 if(mode<10){
  struct stat s;if(fstat(3,&s)||s.st_mode!=(S_IFDIR|0700)||s.st_uid!=geteuid()||fcntl(3,F_SETFD,0)||syscall(SYS_close_range,4,~0U,0))return 1;
  int k=mode>=3;int fd=syscall(SYS_memfd_create,"pz-deploy-component",0x13);if(fd<0||!writeall(fd,images[k].p,images[k].n)||fchmod(fd,0500)||fcntl(fd,F_ADD_SEALS,0x3f)||fcntl(fd,F_GET_SEALS)!=0x3f)return 1;
  char *args[]={(char*)names[k],argv[1],0},*env[]={0};syscall(SYS_execveat,fd,"",args,env,0x1000);return 1;
 }
 if(syscall(SYS_close_range,3,~0U,0))return 1;
 sigset_t sig;sigemptyset(&sig);sigaddset(&sig,SIGPIPE);if(sigprocmask(SIG_BLOCK,&sig,0))return 1;
 if(mode==10){const char *v="Project Zero deployment lab 1.0.0\n";return !writeall(1,v,strlen(v));}
 unsigned char raw[169];size_t n=0;for(;;){ssize_t r=read(0,raw+n,sizeof raw-n);if(r<0&&errno==EINTR)continue;if(r<0)return 1;if(!r)break;n+=(size_t)r;if(n>168)return 1;}
 Report report;if(n!=sizeof report)return 1;memcpy(&report,raw,sizeof report);if(memcmp(report.magic,"PZKR001",8))return 1;
 for(unsigned i=0;i<5;i++){Record *r=&report.r[i];if(r->state>3||r->zero||(!r->state&&(r->dev||r->ino||r->mode||r->uid))||(r->state>0&&r->state<3&&r->mode!=(S_IFDIR|0700)))return 1;}
 if(mode==11){for(unsigned i=0;i<5;i++)if(!writeall(1,labels[i],strlen(labels[i]))||!writeall(1," ",1)||!writeall(1,states[report.r[i].state],strlen(states[report.r[i].state])))return 1;return 0;}
 unsigned idx=mode==12?0:mode-11;Record *r=&report.r[idx];if(!r->state||r->state==3)return 1;return !writeall(1,&r->dev,16);
}
