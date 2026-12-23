/* Conventional comparison only: same client phase, record and polling policy. */
#include "../r22d/baseline.c"
#include <sys/mman.h>
#include <limits.h>
#include <stdlib.h>
#define MAX 1048576
#define N 16
enum {HEADER,BODY,SHUTDOWN,REPLY,EOF_PHASE,DONE,FAILED};
struct session {struct ctx c;uint32_t phase,pos;uint64_t len,hash;const unsigned char*body;unsigned char frame[24],scratch,reserved[39];};
_Static_assert(sizeof(struct session)==128,"state size");
static int parsefd(const char*s){unsigned long v=0;unsigned n=0;while(*s){if(++n>10||*s<'0'||*s>'9')return -1;v=v*10+*s++-'0';if(v>INT_MAX)return -1;}return n&&v>=3?(int)v:-1;}
static uint32_t u32(const void*p){uint32_t v;memcpy(&v,p,4);return v;}
static uint64_t u64(const void*p){uint64_t v;memcpy(&v,p,8);return v;}
static void put32(void*p,uint32_t v){memcpy(p,&v,4);}
static void put64(void*p,uint64_t v){memcpy(p,&v,8);}
static int start(struct session*s,int fd,const unsigned char*b,uint64_t len){
 memset(s,0,sizeof(*s));s->body=b;s->len=len;s->hash=14695981039346656037ULL;s->phase=FAILED;
 put32(s->frame,0x31455a50);put32(s->frame+4,0x0101);put64(s->frame+8,len);
 int r=init(&s->c,32,1,fd,0);if(!r)s->phase=HEADER;return r;
}
static int before(struct session*s){int64_t t=now();return t>=0&&t<s->c.deadline;}
static int step(struct session*s,int ready){
 if(s->phase==DONE||s->phase==FAILED)return s->phase;
 if(s->phase>EOF_PHASE||s->c.version!=1||s->c.size!=32||s->c.fd<3||s->c.reserved||!s->body||s->len>MAX||!before(s))goto fail;
 if(!ready)return s->phase;
 const unsigned char*p=NULL;size_t n=0;ssize_t k;
 switch(s->phase){
 case HEADER:if(s->pos>=16)goto fail;p=s->frame+s->pos;n=16-s->pos;break;
 case BODY:if(s->pos>=s->len)goto fail;p=s->body+s->pos;n=s->len-s->pos;if(n>4096)n=4096;break;
 case REPLY:if(s->pos>=24)goto fail;p=s->frame+s->pos;n=24-s->pos;break;
 case EOF_PHASE:p=&s->scratch;n=1;break;
 }
 if(s->phase==SHUTDOWN)k=shutdown(s->c.fd,SHUT_WR);
 else if(s->phase<SHUTDOWN)k=send(s->c.fd,p,n,MSG_NOSIGNAL);
 else k=read(s->c.fd,(void*)p,n);
 int err=errno;if(!before(s))goto fail;
 if(k<0){if(err==EINTR||err==EAGAIN||err==EWOULDBLOCK)return s->phase;goto fail;}
 if(s->phase==SHUTDOWN){if(k)goto fail;s->phase=REPLY;s->pos=0;return s->phase;}
 if(s->phase==EOF_PHASE){if(k)goto fail;s->phase=DONE;return s->phase;}
 if(!k)goto fail;s->pos+=k;
 if(s->phase==HEADER&&s->pos==16){s->pos=0;s->phase=s->len?BODY:SHUTDOWN;}
 else if(s->phase==BODY){
  for(ssize_t i=0;i<k;i++)s->hash=(s->hash^p[i])*1099511628211ULL;
  if(s->pos==s->len){s->phase=SHUTDOWN;s->pos=0;}
 }else if(s->phase==REPLY&&s->pos==24){
  if(u32(s->frame)!=0x31455a50||u32(s->frame+4)!=0x0201||u64(s->frame+8)!=s->len||u64(s->frame+16)!=s->hash)goto fail;
  s->phase=EOF_PHASE;s->pos=0;
 }
 return s->phase;
 fail:s->c.version=s->c.size=0;s->phase=FAILED;return FAILED;
}
static int read_all(void*v,size_t n){char*p=v;while(n){ssize_t k=read(0,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p+=k;n-=k;}return 0;}
static int write_all(const void*v,size_t n){const char*p=v;while(n){ssize_t k=write(1,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p+=k;n-=k;}return 0;}
int main(int argc,char**argv){
 int n=argc-1;if(n<1||n>N)return 1;
 struct session s[N];struct pollfd pf[N];uint64_t lengths[N];
 for(int i=0;i<n;i++){int fd=parsefd(argv[i+1]);if(fd<0)return 1;for(int j=0;j<i;j++)if(pf[j].fd==fd)return 1;pf[i].fd=fd;}
 unsigned char*b=mmap(NULL,(size_t)n*MAX,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(b==MAP_FAILED)return 2;
 for(int i=0;i<n;i++){if(read_all(&lengths[i],8)||lengths[i]>MAX||read_all(b+(size_t)i*MAX,lengths[i]))return 1;}
 unsigned char extra;ssize_t k;do{k=read(0,&extra,1);}while(k<0&&errno==EINTR);if(k!=0)return 1;
 for(int i=0;i<n;i++)start(&s[i],pf[i].fd,b+(size_t)i*MAX,lengths[i]);
 for(;;){
  int active=0;
  for(int i=0;i<n;i++){
   if(s[i].phase>=DONE){if(pf[i].fd>=3){close(pf[i].fd);pf[i].fd=-1;}}
   else{active++;pf[i].events=s[i].phase<REPLY?POLLOUT:POLLIN;pf[i].revents=0;}
  }
  if(!active)break;
  int rc=poll(pf,n,10);if(rc<0&&errno!=EINTR)return 2;
  for(int i=0;i<n;i++)if(s[i].phase<DONE)step(&s[i],pf[i].revents!=0);
 }
 int failed=0;for(int i=0;i<n;i++){
  unsigned char rec[24]={0};put32(rec,i);
  if(s[i].phase!=DONE){put32(rec+4,1);failed=1;}
  else{put64(rec+8,s[i].len);put64(rec+16,s[i].hash);}
  if(write_all(rec,24))return 1;
 }
 return failed;
}
