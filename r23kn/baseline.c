/* Conventional external comparison only. Same frozen lab data and inventory ABI. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dirent.h>
#include <unistd.h>
#include <signal.h>
#include <sys/stat.h>
#include <sys/file.h>
#include <sys/syscall.h>
#include "fixture.h"
typedef struct { uint32_t kind,status,role,flags; uint64_t expected; char name[64],receipt[44]; unsigned char padding[28]; } Rec;
typedef struct { char magic[8]; uint32_t state,count; uint64_t generation; uint32_t flags,seen; char current[44],previous[44]; unsigned char padding[136]; } Header;
typedef struct { Header h; Rec r[256]; } Report;
_Static_assert(sizeof(Header)==256 && sizeof(Rec)==160,"ABI");
static Report report;
static unsigned char buf[65536];
static struct stat ps;
static uid_t uid;
static int parent,amb,inspect_mode;
static const char *selected;static struct stat selected_stat;
static int dircheck(int fd,struct stat *s){return !fstat(fd,s)&&s->st_mode==(S_IFDIR|0700)&&s->st_uid==uid;}
static int opendirat(int fd,const char *n){return openat(fd,n,O_RDONLY|O_CLOEXEC|O_DIRECTORY|O_NOFOLLOW);}
static int readf(int fd,const char *n,mode_t mode,int size){
 struct stat pre,s;
 if(fstatat(fd,n,&pre,AT_SYMLINK_NOFOLLOW))return errno==ENOENT?-2:-1;
 if(pre.st_uid!=uid||pre.st_mode!=mode||pre.st_nlink!=1)return -1;
 int f=openat(fd,n,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
 if(f<0)return -1;
 int r=-1;
 if(!fstat(f,&s)&&s.st_dev==pre.st_dev&&s.st_ino==pre.st_ino&&s.st_size==pre.st_size&&s.st_uid==uid&&s.st_mode==mode&&s.st_nlink==1&&s.st_size>=0&&s.st_size<=65536&&
    (size<0?(s.st_size>0&&s.st_size<=512):s.st_size==size)){
  ssize_t got;do{got=pread(f,buf,s.st_size,0);}while(got<0&&errno==EINTR);
  if(got==s.st_size)r=(int)got;
 }
 if(close(f))return -1;
 return r;
}
static int hexchar(unsigned char c){return (c>='0'&&c<='9')||(c>='a'&&c<='f');}
static int namehex(const char *n,const char *prefix){
 size_t k=strlen(prefix);if(strlen(n)!=k+32||memcmp(n,prefix,k))return 0;
 for(size_t i=k;i<k+32;i++)if(!hexchar(n[i]))return 0;
 return 1;
}
static int stageref(const unsigned char *n){if(memcmp(n,".pz-stage-",10))return 0;for(int i=10;i<42;i++)if(!hexchar(n[i]))return 0;return 1;}
static int consume(const unsigned char **p,const unsigned char *end,const char *s){
 size_t k=strlen(s);if((size_t)(end-*p)<k||memcmp(*p,s,k))return 0;*p+=k;return 1;
}
static int parse(int len){
 const unsigned char *p=buf,*end=buf+len;char c[44]={0},v[44]={0};uint64_t gen=0;
 if(!consume(&p,end,"{\"current\":\"")||end-p<42||!stageref(p))return 0;
 memcpy(c,p,42);p+=42;
 if(!consume(&p,end,"\",\"generation\":")||p==end||*p<'1'||*p>'9')return 0;
 while(p<end&&*p>='0'&&*p<='9'){unsigned d=*p++-'0';if(gen>((uint64_t)INT64_MAX-d)/10u)return 0;gen=gen*10+d;}
 if(!consume(&p,end,",\"previous\":"))return 0;
 if(!consume(&p,end,"null")){
  if(gen<2)return 0;
  if(!consume(&p,end,"\"")||end-p<42||!stageref(p)||!memcmp(p,c,42))return 0;
  memcpy(v,p,42);p+=42;if(!consume(&p,end,"\""))return 0;
 }
 if(!consume(&p,end,"}\n")||p!=end)return 0;
 report.h.generation=gen;memcpy(report.h.current,c,44);memcpy(report.h.previous,v,44);return 1;
}
static int dot(const char *n){return !strcmp(n,".")||!strcmp(n,"..");}
static int countdir(int fd,int expected){
 DIR *d=fdopendir(dup(fd));if(!d)return 0;int okay=1;struct dirent *e;
 errno=0;while((e=readdir(d)))if(!dot(e->d_name)&&--expected<0){okay=0;break;}
 if(errno||expected)okay=0;
 closedir(d);return okay;
}
static int sameid(const struct stat *a,const struct stat *b){return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_mode==b->st_mode&&a->st_uid==b->st_uid;}
static int checkstage(const char *n){
 int fds[9];for(int i=0;i<9;i++)fds[i]=-1;struct stat s;int okay=0;
 fds[0]=opendirat(parent,n);if(fds[0]<0||!dircheck(fds[0],&s))goto done;
 if(!inspect_mode&&!strcmp(n,selected)&&!sameid(&s,&selected_stat))goto done;
 for(int i=0;i<9;i++){
  if(i){fds[i]=opendirat(fds[dirdata[i].parent],dirdata[i].name);if(fds[i]<0||!dircheck(fds[i],&s))goto done;}
  if(!countdir(fds[i],dirdata[i].count))goto done;
 }
 for(int i=0;i<33;i++)if(readf(fds[filedata[i].parent],filedata[i].name,S_IFREG|filedata[i].mode,filedata[i].size)<0||memcmp(buf,filedata[i].data,filedata[i].size))goto done;
 okay=1;
 done:for(int i=0;i<9;i++)if(fds[i]>=0)close(fds[i]);return okay;
}
static uint64_t u64(const unsigned char *p){uint64_t x;memcpy(&x,p,8);return x;}
static void journal(Rec *r){
 struct stat s;int f=opendirat(parent,r->name);if(f<0||!dircheck(f,&s))goto bad;
 if(flock(f,LOCK_SH|LOCK_NB)){if(errno==EWOULDBLOCK){r->status=4;amb=1;close(f);return;}goto bad;}
 if(readf(f,".pz-kj-intent",S_IFREG|0600,64)<0||memcmp(buf,"PZKJ001\0",8)||u64(buf+8)!=ps.st_dev||u64(buf+16)!=ps.st_ino||u64(buf+24)!=s.st_dev||u64(buf+32)!=s.st_ino||u64(buf+56)>INT64_MAX-1u)goto bad;
 if(r->kind!=2){const char *hex="0123456789abcdef",*tail=r->name+(r->kind==3?12:17);for(int i=0;i<16;i++)if(tail[i*2]!=hex[buf[40+i]>>4]||tail[i*2+1]!=hex[buf[40+i]&15])goto bad;}
 r->expected=u64(buf+56);
 int n=readf(f,".pz-kj-staged",S_IFREG|0600,43);
 if(n==-2&&r->kind!=3){r->status=2;amb=1;close(f);return;}
 if(n<0||buf[42]!='\n'||!stageref(buf))goto bad;
 memcpy(r->receipt,buf,42);r->status=1;
 r->role=report.h.state==2?3:report.h.generation==r->expected+1&&!memcmp(r->receipt,report.h.current,42)?1:2;
 r->flags=1;
 for(unsigned i=0;i<report.h.count;i++)if(report.r[i].kind==1&&!memcmp(r->receipt,report.r[i].name,42)){r->flags=0;break;}
 if(r->flags&1)amb=1;
 close(f);return;
 bad:if(f>=0)close(f);r->status=3;amb=1;
}
static int qname(const char *n,uint64_t *gen){
 size_t len=strlen(n);if(len<43||len>61||memcmp(n,".pz-kl-q-",9)||n[41]!='-')return 0;
 for(int i=9;i<41;i++)if(!hexchar(n[i]))return 0;
 if(n[42]=='0'&&n[43])return 0;
 uint64_t g=0;for(size_t i=42;i<len;i++){unsigned d=(unsigned)(n[i]-'0');if(d>9||g>((uint64_t)INT64_MAX-d)/10)return 0;g=g*10+d;}
 *gen=g;return 1;
}
static int kind(const char *n){
 if(namehex(n,".pz-stage-"))return 1;
 if(!strcmp(n,".pz-kj-install"))return 2;
 if(namehex(n,".pz-kj-done-"))return 3;
 if(namehex(n,".pz-kj-recovered-"))return 4;
 if(!strcmp(n,".pz-ki-work"))return 5;
 if(namehex(n,".pz-ki-retired-"))return 6;
 if(namehex(n,".pz-ki-quarantine-"))return 7;
 if(!strcmp(n,".pz-active.pending"))return 8;
 uint64_t g;if(qname(n,&g))return 10;
 return 9;
}
static int genparse(const char *s,uint64_t *out){
 if(!*s||(*s=='0'&&s[1]))return 0;
 uint64_t g=0;for(;*s;s++){unsigned d=(unsigned char)*s-'0';if(d>9||g>((uint64_t)INT64_MAX-d)/10)return 0;g=g*10+d;}*out=g;return 1;
}
static int no_live(void){struct stat s;return fstatat(parent,".pz-kj-install",&s,AT_SYMLINK_NOFOLLOW)<0&&errno==ENOENT;}
static int emit(const char *prefix,const char *name){
 char out[80];int len=snprintf(out,sizeof out,"%s%s\n",prefix,name);if(len<0||(size_t)len>=sizeof out)return 1;
 const char *p=out;size_t size=len;while(size){ssize_t n=write(1,p,size);if(n<0&&errno==EINTR)continue;if(n<=0)return 1;p+=n;size-=n;}return 0;
}
int main(int argc,char **argv){
 if(argc!=3)return 1;
 uint64_t expected=0,encoded;selected=argv[2];inspect_mode=!strcmp(argv[1],"inspect");
 if((!inspect_mode&&!genparse(argv[1],&expected))||!qname(selected,&encoded))return 1;
 char dest[44]={0};memcpy(dest,".pz-stage-",10);memcpy(dest+10,selected+9,32);
 for(int i=0;i<4;i++)if(fcntl(i,F_GETFD)<0)return 1;
 if(syscall(SYS_close_range,4,~0U,0))return 1;
 uid=geteuid();parent=opendirat(3,".");if(parent<0||!dircheck(parent,&ps)||flock(parent,LOCK_EX|LOCK_NB))return 1;
 sigset_t mask;sigemptyset(&mask);sigaddset(&mask,SIGPIPE);if(sigprocmask(SIG_BLOCK,&mask,0))return 1;
 if(inspect_mode){
  struct stat s;int source=0;
  if(!fstatat(parent,selected,&s,AT_SYMLINK_NOFOLLOW)){if(!checkstage(selected))return 1;source=1;}else if(errno!=ENOENT)return 1;
  if(!fstatat(parent,dest,&s,AT_SYMLINK_NOFOLLOW)){if(source||!checkstage(dest))return 1;return emit("OBSERVED_STAGE ",dest);}else if(errno!=ENOENT)return 1;
  return source?emit("RETAINED ",selected):1;
 }
 if(!no_live())return 1;
 int qfd=opendirat(parent,selected);if(qfd<0||!dircheck(qfd,&selected_stat))return 1;
 int s=readf(parent,".pz-active",S_IFREG|0600,-1);
 if(s==-2)report.h.state=0;else if(s<0||!parse(s)){report.h.state=2;amb=1;}else report.h.state=1;
 DIR *d=fdopendir(dup(parent));if(!d)return 1;
 struct dirent *e;errno=0;
 while((e=readdir(d))){
  const char *n=e->d_name;if(dot(n))continue;
  if(++report.h.seen>256){closedir(d);return 1;}
  if(strncmp(n,".pz-",4)||!strcmp(n,".pz-active"))continue;
  Rec *r=&report.r[report.h.count++];r->kind=kind(n);
  if(r->kind==9)amb=1;else {memcpy(r->name,n,strlen(n));if(r->kind==10){qname(n,&r->expected);memcpy(r->receipt,".pz-stage-",10);memcpy(r->receipt+10,n+9,32);}}
 }
 if(errno){closedir(d);return 1;}closedir(d);
 for(unsigned i=0;i<report.h.count;i++){Rec *r=&report.r[i];if(r->kind==2)return 1;if(r->kind>=3&&r->kind<=4)journal(r);else if(r->kind!=1&&r->kind!=10){r->status=5;amb=1;}}
 for(unsigned i=0;i<report.h.count;i++){
  Rec *r=&report.r[i];if(r->kind!=1&&r->kind!=10)continue;
  r->status=checkstage(r->name)?1:3;if(r->status!=1)amb=1;
  if(r->kind==1&&report.h.state==1){
   if(!memcmp(r->name,report.h.current,42))report.h.flags|=1;
   if(!memcmp(r->name,report.h.previous,42))report.h.flags|=2;
  }
 }
 if(report.h.state==1&&(!(report.h.flags&1)||(report.h.previous[0]&&!(report.h.flags&2))))amb=1;
 for(unsigned i=0;i<report.h.count;i++){
  Rec *r=&report.r[i];if(r->kind!=10)continue;
  if(report.h.state==2)r->flags|=64;
  else{
   if(r->expected>report.h.generation)r->flags|=32;
   if(!memcmp(r->receipt,report.h.current,42))r->flags|=4;
   if(!memcmp(r->receipt,report.h.previous,42))r->flags|=8;
  }
  for(unsigned j=0;j<report.h.count;j++){
   Rec *a=&report.r[j];if(i==j)continue;
   if(a->kind==1&&!memcmp(a->name,r->receipt,42)){r->flags|=1;if(a->flags&1)a->flags|=2;a->flags|=1;}
   if(a->kind==10&&!memcmp(a->receipt,r->receipt,42))r->flags|=2;
   if(a->kind>=2&&a->kind<=4&&a->status==1&&!memcmp(a->receipt,r->receipt,42)){r->flags|=16;if(a->flags&2)a->flags|=4;a->flags|=2;}
  }
  r->role=r->status==1&&!r->flags?6:7;if(r->role==7)amb=1;
 }
 if(amb||report.h.generation!=expected)return 1;
 int found=0;for(unsigned i=0;i<report.h.count;i++){Rec *r=&report.r[i];if(r->kind==10&&!strcmp(r->name,selected)&&r->status==1&&r->role==6)found=1;}
 struct stat endst;if(!found||!no_live()||fstatat(parent,selected,&endst,AT_SYMLINK_NOFOLLOW)||!sameid(&endst,&selected_stat))return 1;
 if(syscall(SYS_renameat2,parent,selected,parent,dest,1))return 1;
 if(fstatat(parent,dest,&endst,AT_SYMLINK_NOFOLLOW)||!sameid(&endst,&selected_stat)||fsync(parent))return 1;
 return emit("RESTORED ",dest);
}
