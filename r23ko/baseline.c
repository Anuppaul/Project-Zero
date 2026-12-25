#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "components.h"
enum {KJ,KD,KM,KL,KN};
typedef struct {const char *cmd;int n,kind;const char *a,*b;} Command;
static const Command commands[]={
 {"install",1,KJ,"install",0},{"recover-install",0,KJ,"recover",0},
 {"status",0,KD,".","status"},{"recover-state",0,KD,".","recover"},
 {"activate",2,KD,".","activate"},{"rollback",1,KD,".","rollback"},
 {"inventory",0,KM,0,0},{"quarantine",2,KL,0,0},{"inspect-quarantine",2,KL,"inspect",0},
 {"restore",2,KN,0,0},{"inspect-restore",1,KN,"inspect",0}};
static int writeall(int fd,const unsigned char *p,size_t n){
 while(n){ssize_t r=write(fd,p,n);if(r<0&&errno==EINTR)continue;if(r<=0)return 0;p+=r;n-=(size_t)r;}return 1;
}
int main(int argc,char **argv){
 if(argc<2)return 1;
 const Command *c=0;for(unsigned i=0;i<sizeof commands/sizeof *commands;i++)if(!strcmp(argv[1],commands[i].cmd)){c=&commands[i];break;}
 if(!c||argc!=c->n+2)return 1;
 char *child[8]={0},*env[1]={0};int j=0;child[j++]=(char*)names[c->kind];if(c->a)child[j++]=(char*)c->a;if(c->b)child[j++]=(char*)c->b;for(int i=0;i<c->n;i++)child[j++]=argv[i+2];
 for(int i=0;i<4;i++)if(fcntl(i,F_GETFD)<0)return 1;
 struct stat st;if(fstat(3,&st)||st.st_mode!=(S_IFDIR|0700)||st.st_uid!=geteuid())return 1;
 if(fcntl(3,F_SETFD,0)||syscall(SYS_close_range,4,~0U,0))return 1;
 if(c->kind==KD&&fchdir(3))return 1;
 int fd=syscall(SYS_memfd_create,"pz-sdk-component",0x13);if(fd<0)return 1;
 if(!writeall(fd,images[c->kind].p,images[c->kind].n)||(c->kind>=KM&&!writeall(fd,shared,sizeof shared)))return 1;
 if(fchmod(fd,0500)||fcntl(fd,F_ADD_SEALS,0x3f)||fcntl(fd,F_GET_SEALS)!=0x3f)return 1;
 if(c->kind==KD&&close(3))return 1;
 syscall(SYS_execveat,fd,"",child,env,0x1000);return 1;
}
