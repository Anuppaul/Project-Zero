/* Optimized conventional comparison only. No native bytes generated from C. */
#define _GNU_SOURCE
#include <stdint.h>
#include <unistd.h>
#include <sys/socket.h>
#include <arpa/inet.h>
#include <errno.h>
#include <string.h>
#include <stdlib.h>
#include <poll.h>
#include <time.h>
#include <sys/un.h>
#include <fcntl.h>
#include <limits.h>
static int64_t now(void) {
    struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;
    return (int64_t)t.tv_sec*1000000000+t.tv_nsec;
}
static int64_t remaining(int64_t dl) {
    int64_t t=now();return t<0||t>=dl?-1:dl-t;
}
static int64_t start(void) {int64_t t=now();return t<0?-1:t+1000000000;}
static int waitfd(int fd,short ev,int64_t dl) {
    struct pollfd p={fd,ev,0};
    for(;;){int64_t n=remaining(dl);if(n<0)return -1;
        int r=poll(&p,1,(int)((n+999999)/1000000));
        if(r<0&&errno==EINTR)continue;
        return r>0?0:-1;}
}
static int port(const char *s) {
    unsigned v=0;for(;*s;s++){unsigned d=(unsigned char)*s-'0';if(d>9)return -1;
    v=v*10+d;if(v>65535)return -1;}return v>=1024?(int)v:-1;
}
static int positive(const char*s){uint64_t n=0;for(;*s;s++){unsigned d=(unsigned char)*s-'0';if(d>9)return -1;n=n*10+d;if(n>INT_MAX)return -1;}return n?(int)n:-1;}
static int opening(int p,int server,int64_t dl) {
    int fd=socket(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK,0);if(fd<0)return -1;
    struct sockaddr_un a={.sun_family=AF_UNIX};memcpy(a.sun_path+1,"pz.r22c.",8);
    a.sun_path[9]=(unsigned)p>>8;a.sun_path[10]=p;
    if(server){if(bind(fd,(void*)&a,13)||listen(fd,1))goto bad;}
    else if(connect(fd,(void*)&a,13)){
        if(errno!=EINPROGRESS&&errno!=EINTR)goto bad;
        if(waitfd(fd,POLLOUT,dl))goto bad;int err=0;socklen_t len=sizeof err;
        if(getsockopt(fd,SOL_SOCKET,SO_ERROR,&err,&len)||err)goto bad;
    }return fd;
bad:close(fd);return -1;
}
static int adopt(int fd){
    int flags=fcntl(fd,F_GETFL);if(flags<0||fcntl(fd,F_SETFL,flags|O_NONBLOCK)||fcntl(fd,F_SETFD,FD_CLOEXEC))return -1;return fd;
}
static int peer(int fd,int pin,int64_t dl){
    int v;socklen_t len=4;
    if(getsockopt(fd,SOL_SOCKET,SO_DOMAIN,&v,&len)||len!=4||v!=AF_UNIX)return -1;
    len=4;if(getsockopt(fd,SOL_SOCKET,SO_TYPE,&v,&len)||len!=4||v!=SOCK_STREAM)return -1;
    sa_family_t family;len=sizeof family;
    if(getpeername(fd,(struct sockaddr*)&family,&len)||len<sizeof family||family!=AF_UNIX)return -1;
    struct ucred u;len=sizeof u;
    if(getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&u,&len)||len!=sizeof u||u.pid<=0||u.uid!=geteuid()||(pin&&u.pid!=pin))return -1;
    return remaining(dl)>0?0:-1;
}
static int accepting(int fd,int64_t dl) {
    while(remaining(dl)>0){int n=accept4(fd,0,0,SOCK_CLOEXEC|SOCK_NONBLOCK);if(n>=0)return n;
        if(errno==EINTR)continue;
        if(errno!=EAGAIN||waitfd(fd,POLLIN,dl))break;}
    return -1;
}
static int span(int fd,unsigned char *p,size_t n,int mode,int64_t dl) {
    for(;;){if(remaining(dl)<0)return -1;if(!n)return 0;
        ssize_t k=mode==1?send(fd,p,n,MSG_NOSIGNAL):read(fd,p,n);
        if(k<0){if(errno==EINTR)continue;if(errno==EAGAIN&&!waitfd(fd,mode==1?POLLOUT:POLLIN,dl))continue;return -1;}
        if(mode==2)return k==0&&remaining(dl)>0?0:-1;
        if(!k)return -1;p+=k;n-=k;
    }
}
static int eof(int fd,int64_t dl){unsigned char b;return span(fd,&b,1,2,dl);}
static int local_write(int fd,const unsigned char*p,size_t n){while(n){ssize_t k=write(fd,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p+=k;n-=k;}return 0;}
static int collect(unsigned char *p,int cap) {
    int n=0;while(n<cap){ssize_t k=read(0,p+n,cap-n);if(k<0&&errno==EINTR)continue;if(k<0)return -1;if(!k)return n;n+=k;}return -1;
}
static uint64_t digest(const unsigned char*p,int n){uint64_t h=UINT64_C(14695981039346656037);for(int i=0;i<n;i++){h^=p[i];h*=UINT64_C(1099511628211);}return h;}
static const unsigned char req[8]={'P','Z','2','2',1,1,0,0},resp[8]={'P','Z','2','2',1,2,0,0};
static void header(unsigned char*out,const unsigned char*prefix,uint32_t n){memcpy(out,prefix,8);n=htonl(n);memcpy(out+8,&n,4);}
static void response(unsigned char*out,uint32_t n,uint64_t h){header(out,resp,n);for(int i=0;i<8;i++)out[12+i]=h>>(56-8*i);}
int main(int argc,char **argv) {
    if(argc<2)return 1;int inherited=!strcmp(argv[1],"--fd");int id,pin=0;
    if(inherited){if(argc!=3&&argc!=4)return 1;id=positive(argv[2]);if(id<3)return 1;if(argc==4&&(pin=positive(argv[3]))<0)return 1;}
    else{if(argc!=2&&argc!=3)return 1;id=port(argv[1]);if(id<0)return 1;if(argc==3&&(pin=positive(argv[2]))<0)return 1;}
    unsigned char buf[4109],res[20],want[20];int fd,n,listener=-1;uint32_t len;int64_t dl;
#ifdef SERVER
    if(inherited){dl=start();fd=id;if(dl<0||peer(fd,pin,dl)||adopt(fd)<0)return 1;}
    else{listener=opening(id,1,0);if(listener<0)return 1;dl=start();}
    if(dl<0||local_write(1,(unsigned char*)"READY\n",6))return 1;
    if(!inherited){fd=accepting(listener,dl);if(fd<0||peer(fd,pin,dl))return 1;}
    if(span(fd,buf,12,0,dl)||memcmp(buf,req,8))return 1;
    memcpy(&len,buf+8,4);len=ntohl(len);if(len>4096)return 1;n=len;
    if(span(fd,buf+12,n,0,dl)||eof(fd,dl))return 1;
    response(res,n,digest(buf+12,n));return span(fd,res,20,1,dl)!=0;
#else
    n=collect(buf+12,4097);if(n<0)return 1;
    response(want,n,digest(buf+12,n));header(buf,req,n);dl=start();if(dl<0)return 1;
    fd=inherited?id:opening(id,0,dl);if(fd<0||peer(fd,pin,dl)||(inherited&&adopt(fd)<0))return 1;
    if(span(fd,buf,n+12,1,dl)||shutdown(fd,SHUT_WR)||span(fd,res,20,0,dl)||memcmp(res,want,20)||eof(fd,dl))return 1;
    return local_write(1,res+8,12)!=0;
#endif
}
