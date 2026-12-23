#define _GNU_SOURCE
#include <stdint.h>
#include <unistd.h>
#include <sys/socket.h>
#include <fcntl.h>
#include <poll.h>
#include <time.h>
#include <errno.h>
#include <string.h>
struct ctx { uint32_t version,size; int fd,pin; int64_t deadline; uint64_t reserved; };
_Static_assert(sizeof(struct ctx)==32,"abi");
static int64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;return t.tv_sec*1000000000LL+t.tv_nsec;}
int init(struct ctx *c,unsigned size,unsigned ver,int fd,int pin){
 if(!c||size!=32)return -1;
 memset(c,0,32);if(ver!=1||fd<3||pin<0)return -1;
 c->fd=fd;c->pin=pin;int64_t t=now();if(t<0)return -1;c->deadline=t+1000000000;
 int v;socklen_t l=4;if(getsockopt(fd,SOL_SOCKET,SO_DOMAIN,&v,&l)||l!=4||v!=AF_UNIX)return -1;
 l=4;if(getsockopt(fd,SOL_SOCKET,SO_TYPE,&v,&l)||l!=4||v!=SOCK_STREAM)return -1;
 struct sockaddr sa;l=2;if(getpeername(fd,&sa,&l)||l<2||sa.sa_family!=AF_UNIX)return -1;
 struct ucred p;l=sizeof(p);if(getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&p,&l)||l!=sizeof(p)||p.pid<=0||p.uid!=geteuid()||(pin&&pin!=p.pid))return -1;
 if(now()>=c->deadline)return -1;
 int f=fcntl(fd,F_GETFL);if(f<0||fcntl(fd,F_SETFL,f|O_NONBLOCK)||fcntl(fd,F_SETFD,FD_CLOEXEC))return -1;
 c->version=1;c->size=32;return 0;
}
static int span(struct ctx*c,void*b,size_t n,int mode){
 if(!c||c->version!=1||c->size!=32)return -1;
 if(c->fd<3||c->reserved||n>4096||(n&&!b))goto bad;
 for(;;){
  int64_t t=now(),left=c->deadline-t;if(t<0||left<=0)goto bad;
  if(!n)return 0;
  ssize_t k=mode==1?send(c->fd,b,n,MSG_NOSIGNAL):read(c->fd,b,n);
  if(k>=0){if(mode==2){t=now();if(k==0&&t>=0&&t<c->deadline)return 0;goto bad;}if(k==0)goto bad;b=(char*)b+k;n-=k;continue;}
  if(errno==EINTR)continue;if(errno!=EAGAIN&&errno!=EWOULDBLOCK)goto bad;
  struct pollfd p={c->fd,mode==1?POLLOUT:POLLIN,0};
  do{t=now();left=c->deadline-t;if(t<0||left<=0)goto bad;k=poll(&p,1,(left+999999)/1000000);}while(k<0&&errno==EINTR);
  if(k<=0)goto bad;
 }
 bad:c->version=c->size=0;return -1;
}
int receive(struct ctx*c,void*b,size_t n){return span(c,b,n,0);}
int transmit(struct ctx*c,void*b,size_t n){return span(c,b,n,1);}
int end(struct ctx*c){char b;return span(c,&b,1,2);}
